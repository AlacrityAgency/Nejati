"""
Admin IAM Router (T2.2)
System Admin endpoints for user creation (one-time random temp password),
password reset, membership/domain updates, and instant account disablement
with immediate Redis + session_epoch revocation.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from backend.app.core.dependencies import AuthContext, require_system_admin
from backend.app.core.redis_client import revoke_all_user_sessions
from backend.app.core.security import generate_temp_password, hash_password
from backend.app.iam.audit import record_audit_event
from backend.app.iam.store import (
    InMemoryIamStore,
    MembershipRecord,
    UserRecord,
    get_iam_store,
)

router = APIRouter(prefix="/api/v1/admin/users", tags=["admin-iam"])


class CreateUserRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=64)
    is_system_admin: bool = False


class MembershipItem(BaseModel):
    project_id: str
    role_code: str = Field(..., pattern="^(MANAGER|OPERATOR|VIEWER)$")
    allowed_domains: list[str] = Field(
        default_factory=lambda: ["4D_PLANNING", "5D_COST", "PROCUREMENT", "CONTRACTS_DOCS"]
    )


class UpdateMembershipsRequest(BaseModel):
    memberships: list[MembershipItem]


def _revoke_user_now(iam_store: InMemoryIamStore, user_id: str) -> int:
    iam_store.increment_session_epoch(user_id)
    return revoke_all_user_sessions(user_id)


@router.get("")
def list_users(
    _admin: AuthContext = Depends(require_system_admin),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    return [
        {
            "user_id": u.user_id,
            "username": u.username,
            "is_system_admin": u.is_system_admin,
            "is_active": u.is_active,
            "must_change_password": u.must_change_password,
            "session_epoch": u.session_epoch,
        }
        for u in iam_store.users_by_id.values()
    ]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_user(
    body: CreateUserRequest,
    admin: AuthContext = Depends(require_system_admin),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    if iam_store.get_user_by_username(body.username):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="USERNAME_EXISTS")

    temp_pw = generate_temp_password()
    user = UserRecord(
        user_id=str(uuid.uuid4()),
        username=body.username,
        password_argon2_hash=hash_password(temp_pw),
        must_change_password=True,
        is_system_admin=body.is_system_admin,
        is_active=True,
        session_epoch=1,
        created_by=admin.user.user_id,
    )
    iam_store.add_user(user)
    record_audit_event(
        iam_store,
        actor_user_id=admin.user.user_id,
        action_type="USER_CREATE",
        target_user_id=user.user_id,
        metadata={"username": user.username, "is_system_admin": user.is_system_admin},
    )
    # One-time temp password returned ONLY on creation; never stored or retrievable later
    return {
        "user_id": user.user_id,
        "username": user.username,
        "one_time_temp_password": temp_pw,
        "must_change_password": True,
    }


@router.post("/{user_id}/reset-password")
def reset_password(
    user_id: str,
    admin: AuthContext = Depends(require_system_admin),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    user = iam_store.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="USER_NOT_FOUND")

    temp_pw = generate_temp_password()
    iam_store.update_user_password(user_id, hash_password(temp_pw), must_change_password=True)
    revoked_count = _revoke_user_now(iam_store, user_id)

    record_audit_event(
        iam_store,
        actor_user_id=admin.user.user_id,
        action_type="TEMP_PASS_RESET",
        target_user_id=user_id,
        metadata={"revoked_sessions": revoked_count},
    )
    return {
        "user_id": user_id,
        "one_time_temp_password": temp_pw,
        "must_change_password": True,
        "revoked_sessions": revoked_count,
    }


@router.put("/{user_id}/memberships")
def update_memberships(
    user_id: str,
    body: UpdateMembershipsRequest,
    admin: AuthContext = Depends(require_system_admin),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    user = iam_store.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="USER_NOT_FOUND")

    # Revoke existing memberships not in new list
    new_pids = {m.project_id for m in body.memberships}
    for existing in iam_store.list_user_active_memberships(user_id):
        if existing.project_id not in new_pids:
            iam_store.revoke_membership(existing.project_id, user_id)

    for item in body.memberships:
        if not iam_store.get_project_by_id(item.project_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"PROJECT_NOT_FOUND:{item.project_id}")
        iam_store.set_membership(
            MembershipRecord(
                project_id=item.project_id,
                user_id=user_id,
                role_code=item.role_code,
                allowed_domains=item.allowed_domains,
                granted_by=admin.user.user_id,
            )
        )

    revoked_count = _revoke_user_now(iam_store, user_id)
    record_audit_event(
        iam_store,
        actor_user_id=admin.user.user_id,
        action_type="ROLE_CHANGE",
        target_user_id=user_id,
        metadata={"project_ids": list(new_pids), "revoked_sessions": revoked_count},
    )
    return {"user_id": user_id, "updated_projects": list(new_pids), "revoked_sessions": revoked_count}


@router.post("/{user_id}/disable")
def disable_user(
    user_id: str,
    admin: AuthContext = Depends(require_system_admin),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    user = iam_store.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="USER_NOT_FOUND")

    iam_store.disable_user(user_id)
    revoked_count = _revoke_user_now(iam_store, user_id)
    record_audit_event(
        iam_store,
        actor_user_id=admin.user.user_id,
        action_type="ACCESS_REVOKE",
        target_user_id=user_id,
        metadata={"revoked_sessions": revoked_count},
    )
    return {"user_id": user_id, "is_active": False, "revoked_sessions": revoked_count}
