"""
Explicit Workspace Switch & Project-Scoped Endpoints (T2.3)
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from backend.app.core.dependencies import (
    AuthContext,
    get_current_auth,
    require_project_context,
)
from backend.app.core.redis_client import save_user_session
from backend.app.iam.audit import record_audit_event
from backend.app.iam.store import InMemoryIamStore, get_iam_store

router = APIRouter(tags=["workspaces"])


class SwitchWorkspaceRequest(BaseModel):
    project_id: str | None = None
    project_code: str | None = None


@router.post("/api/v1/workspaces/switch")
def switch_workspace(
    body: SwitchWorkspaceRequest,
    ctx: AuthContext = Depends(get_current_auth),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    proj = None
    if body.project_id:
        proj = iam_store.get_project_by_id(body.project_id)
    elif body.project_code:
        proj = iam_store.get_project_by_code(body.project_code)

    if not proj or not proj.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PROJECT_NOT_FOUND")

    if not ctx.user.is_system_admin:
        mem = iam_store.get_active_membership(proj.project_id, ctx.user.user_id)
        if not mem:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="NO_PROJECT_MEMBERSHIP")

    updated_sess = dict(ctx.session_data)
    updated_sess["active_project_id"] = proj.project_id
    save_user_session(ctx.sid, updated_sess)

    record_audit_event(
        iam_store,
        actor_user_id=ctx.user.user_id,
        action_type="WORKSPACE_SWITCH",
        project_id=proj.project_id,
        metadata={"project_code": proj.project_code},
    )
    return {
        "active_project_id": proj.project_id,
        "active_project_code": proj.project_code,
        "project_title_fa": proj.project_title_fa,
    }


@router.get("/api/v1/projects/{code}/summary")
def get_project_summary(
    code: str,
    ctx: AuthContext = Depends(require_project_context),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    proj = iam_store.get_project_by_code(code)
    assert proj is not None
    return {
        "project_id": proj.project_id,
        "project_code": proj.project_code,
        "project_title_fa": proj.project_title_fa,
        "active_version_id": proj.active_version_id,
        "role_code": ctx.role_code,
        "allowed_domains": ctx.allowed_domains,
    }
