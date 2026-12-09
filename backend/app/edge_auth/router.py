"""
Edge Auth Verification Endpoint (T2.4)
Called by Reverse Proxy (Caddy forward_auth / IIS ARR) before routing to PBIRS or Speckle.
- Strips/ignores any client-supplied X-BIM-* headers (handled by proxy + signed output)
- Verifies active Redis session + user.is_active + session_epoch
- Verifies requested URI (/reports/{project_code}/... or /speckle/projects/{speckle_id}/...)
  matches active_project_id and active membership
- Returns signed X-BIM-User, X-BIM-Ts, X-BIM-Sig, X-BIM-Domains
"""
from __future__ import annotations

import re

from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Response, status

from backend.app.core.config import get_settings
from backend.app.core.dependencies import SESSION_COOKIE_NAME
from backend.app.core.redis_client import get_user_session
from backend.app.core.security import sign_pbirs_headers
from backend.app.iam.store import InMemoryIamStore, get_iam_store

router = APIRouter(prefix="/internal/auth", tags=["edge-auth"])

REPORTS_PATH_RE = re.compile(r"^/reports/([^/]+)(?:/|$)")
SPECKLE_PATH_RE = re.compile(r"^/speckle/projects/([^/]+)(?:/|$)")


@router.get("/verify")
def edge_verify(
    response: Response,
    bim_sid: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    x_forwarded_uri: str | None = Header(default=None, alias="X-Forwarded-Uri"),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    if not bim_sid:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="MISSING_SESSION")

    sess = get_user_session(bim_sid)
    if not sess:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="SESSION_REVOKED")

    user = iam_store.get_user_by_id(sess["user_id"])
    if not user or not user.is_active or user.session_epoch != sess.get("session_epoch"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="USER_OR_EPOCH_INVALID")

    if user.must_change_password:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="PASSWORD_CHANGE_REQUIRED")

    active_pid = sess.get("active_project_id")
    uri = x_forwarded_uri or ""

    target_project = None
    m_rep = REPORTS_PATH_RE.match(uri)
    m_spk = SPECKLE_PATH_RE.match(uri)

    if m_rep:
        target_project = iam_store.get_project_by_code(m_rep.group(1))
        if not target_project:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="UNKNOWN_REPORT_PROJECT")
    elif m_spk:
        target_project = iam_store.get_project_by_speckle_id(m_spk.group(1))
        if not target_project:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="UNKNOWN_SPECKLE_PROJECT")

    allowed_domains = ["4D_PLANNING", "5D_COST", "PROCUREMENT", "CONTRACTS_DOCS"]
    if target_project:
        if active_pid != target_project.project_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="ACTIVE_WORKSPACE_MISMATCH")
        if not user.is_system_admin:
            mem = iam_store.get_active_membership(target_project.project_id, user.user_id)
            if not mem:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="PROJECT_MEMBERSHIP_REVOKED")
            allowed_domains = list(mem.allowed_domains)

    signed = sign_pbirs_headers(user.username, get_settings().pbirs_sso_shared_secret)
    for k, v in signed.items():
        response.headers[k] = v
    response.headers["X-BIM-Domains"] = ",".join(allowed_domains)
    return {"status": "OK", "username": user.username}
