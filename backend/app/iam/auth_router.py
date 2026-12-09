"""
Auth Router (T2.1): login, change-password, logout, me
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field

from backend.app.core.config import get_settings
from backend.app.core.dependencies import (
    SESSION_COOKIE_NAME,
    AuthContext,
    get_current_auth,
)
from backend.app.core.redis_client import revoke_session, save_user_session
from backend.app.core.security import (
    generate_session_id,
    hash_password,
    verify_password,
)
from backend.app.iam.audit import record_audit_event
from backend.app.iam.store import InMemoryIamStore, get_iam_store

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)


@router.post("/login")
def login(
    body: LoginRequest,
    response: Response,
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    user = iam_store.get_user_by_username(body.username)
    if not user or not user.is_active or not verify_password(body.password, user.password_argon2_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="INVALID_CREDENTIALS")

    memberships = iam_store.list_user_active_memberships(user.user_id)
    active_project_id = memberships[0].project_id if len(memberships) == 1 else None

    sid = generate_session_id()
    session_payload = {
        "user_id": user.user_id,
        "session_epoch": user.session_epoch,
        "active_project_id": active_project_id,
        "is_system_admin": user.is_system_admin,
        "must_change_password": user.must_change_password,
    }
    save_user_session(sid, session_payload)

    secure_cookie = get_settings().app_env == "production"
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=sid,
        httponly=True,
        secure=secure_cookie,
        samesite="lax",
        path="/",
    )
    record_audit_event(iam_store, user.user_id, "USER_LOGIN", target_user_id=user.user_id)
    return {
        "user_id": user.user_id,
        "username": user.username,
        "must_change_password": user.must_change_password,
        "is_system_admin": user.is_system_admin,
        "active_project_id": active_project_id,
    }


@router.post("/change-password")
def change_password(
    body: ChangePasswordRequest,
    ctx: AuthContext = Depends(get_current_auth),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    if not verify_password(body.current_password, ctx.user.password_argon2_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="INVALID_CURRENT_PASSWORD")
    if body.current_password == body.new_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="NEW_PASSWORD_MUST_DIFFER")

    new_hash = hash_password(body.new_password)
    iam_store.update_user_password(ctx.user.user_id, new_hash, must_change_password=False)

    updated_sess = dict(ctx.session_data)
    updated_sess["must_change_password"] = False
    save_user_session(ctx.sid, updated_sess)

    record_audit_event(iam_store, ctx.user.user_id, "PASSWORD_CHANGED", target_user_id=ctx.user.user_id)
    return {"status": "PASSWORD_UPDATED", "must_change_password": False}


@router.post("/logout")
def logout(
    response: Response,
    ctx: AuthContext = Depends(get_current_auth),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    revoke_session(ctx.sid)
    response.delete_cookie(SESSION_COOKIE_NAME, path="/")
    record_audit_event(iam_store, ctx.user.user_id, "USER_LOGOUT", target_user_id=ctx.user.user_id)
    return {"status": "LOGGED_OUT"}


@router.get("/me")
def me(ctx: AuthContext = Depends(get_current_auth), iam_store: InMemoryIamStore = Depends(get_iam_store)):
    memberships = iam_store.list_user_active_memberships(ctx.user.user_id)
    projects = []
    for m in memberships:
        p = iam_store.get_project_by_id(m.project_id)
        if p:
            projects.append(
                {
                    "project_id": p.project_id,
                    "project_code": p.project_code,
                    "project_title_fa": p.project_title_fa,
                    "role_code": m.role_code,
                    "allowed_domains": m.allowed_domains,
                }
            )
    return {
        "user_id": ctx.user.user_id,
        "username": ctx.user.username,
        "must_change_password": ctx.user.must_change_password,
        "is_system_admin": ctx.user.is_system_admin,
        "active_project_id": ctx.active_project_id,
        "active_project_code": ctx.active_project_code,
        "projects": projects,
    }
