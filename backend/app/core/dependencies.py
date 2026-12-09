"""
FastAPI Auth & Workspace Isolation Dependencies (T2.1, T2.2, T2.3)
- Enforces Redis session existence + PostgreSQL session_epoch + is_active check
- Enforces must_change_password = TRUE -> 403 PASSWORD_CHANGE_REQUIRED
- Enforces require_project_context -> 403 FORBIDDEN on cross-project URL access
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from fastapi import Cookie, Depends, HTTPException, Path, Request, status

from backend.app.core.redis_client import get_user_session
from backend.app.iam.store import InMemoryIamStore, UserRecord, get_iam_store

SESSION_COOKIE_NAME = "bim_sid"


@dataclass
class AuthContext:
    sid: str
    user: UserRecord
    session_data: dict[str, Any]
    active_project_id: str | None
    active_project_code: str | None
    role_code: str | None
    allowed_domains: list[str]


def _extract_sid(
    request: Request,
    bim_sid: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> str:
    if bim_sid:
        return bim_sid
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth[7:].strip()
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="UNAUTHENTICATED")


def get_current_auth(
    request: Request,
    bim_sid: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
) -> AuthContext:
    sid = _extract_sid(request, bim_sid)
    sess = get_user_session(sid)
    if not sess:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="SESSION_REVOKED_OR_EXPIRED")

    user = iam_store.get_user_by_id(sess["user_id"])
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="USER_DISABLED")

    if user.session_epoch != sess.get("session_epoch"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="SESSION_EPOCH_REVOKED")

    # Block all endpoints except change-password and logout if must_change_password is True
    path = request.url.path
    if user.must_change_password and path not in (
        "/api/v1/auth/change-password",
        "/api/v1/auth/logout",
        "/api/v1/auth/me",
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="PASSWORD_CHANGE_REQUIRED",
        )

    active_pid = sess.get("active_project_id")
    active_pcode = None
    role_code = None
    allowed_domains: list[str] = []

    if active_pid:
        proj = iam_store.get_project_by_id(active_pid)
        if proj:
            active_pcode = proj.project_code
        mem = iam_store.get_active_membership(active_pid, user.user_id)
        if mem:
            role_code = mem.role_code
            allowed_domains = list(mem.allowed_domains)
        elif not user.is_system_admin:
            active_pid = None
            active_pcode = None

    return AuthContext(
        sid=sid,
        user=user,
        session_data=sess,
        active_project_id=active_pid,
        active_project_code=active_pcode,
        role_code=role_code,
        allowed_domains=allowed_domains,
    )


def require_system_admin(ctx: AuthContext = Depends(get_current_auth)) -> AuthContext:
    if not ctx.user.is_system_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="SYSTEM_ADMIN_REQUIRED")
    return ctx


def require_project_roles(*allowed_roles: str):
    """Enforces project context AND that user has one of allowed_roles (or is_system_admin)."""
    allowed_set = frozenset(allowed_roles)

    def _checker(ctx: AuthContext = Depends(require_project_context)) -> AuthContext:
        if ctx.user.is_system_admin:
            return ctx
        if ctx.role_code not in allowed_set:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="INSUFFICIENT_PROJECT_ROLE",
            )
        return ctx

    return _checker


def require_project_context(
    code: str = Path(..., description="Project code e.g. proj_01"),
    ctx: AuthContext = Depends(get_current_auth),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
) -> AuthContext:
    proj = iam_store.get_project_by_code(code)
    if not proj or not proj.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PROJECT_NOT_FOUND")

    # Strict quarantine: URL project_code MUST match active_project_id in Redis session
    if ctx.active_project_id != proj.project_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="FORBIDDEN: Project does not match active workspace. Switch workspace explicitly first.",
        )

    if not ctx.user.is_system_admin:
        mem = iam_store.get_active_membership(proj.project_id, ctx.user.user_id)
        if not mem:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="PROJECT_ACCESS_REVOKED")

    return ctx


def require_project_roles(*allowed_roles: str):
    """Enforces project context AND that user has one of allowed_roles (or is_system_admin)."""
    allowed_set = frozenset(allowed_roles)

    def _checker(ctx: AuthContext = Depends(require_project_context)) -> AuthContext:
        if ctx.user.is_system_admin:
            return ctx
        if ctx.role_code not in allowed_set:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="INSUFFICIENT_PROJECT_ROLE",
            )
        return ctx

    return _checker
