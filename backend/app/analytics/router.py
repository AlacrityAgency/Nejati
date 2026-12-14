"""
Zero-Token Artifact Router (T6.4)
- GET /api/v1/projects/{code}/artifacts
- GET /api/v1/projects/{code}/artifacts/{id}
- GET /api/v1/projects/{code}/artifacts/{id}/download?type=png|xlsx
"""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from backend.app.analytics.artifact_store import ArtifactStore, get_artifact_store
from backend.app.core.config import get_settings
from backend.app.core.dependencies import AuthContext, require_project_context
from backend.app.finops.budget_ledger import BudgetLedgerStore, get_budget_ledger
from flux_core.retrieval import count_tokens_offline

router = APIRouter(prefix="/api/v1/projects/{code}/artifacts", tags=["artifacts"])


@router.get("")
def list_artifacts(
    code: str,
    ctx: AuthContext = Depends(require_project_context),
    store: ArtifactStore = Depends(get_artifact_store),
):
    items = store.list_for_project(code, ctx.allowed_domains)
    return {
        "project_code": code,
        "items": [
            {
                "artifact_id": a.artifact_id,
                "artifact_type": a.artifact_type,
                "title_fa": a.title_fa,
                "data_domain": a.data_domain,
                "created_at": a.created_at,
            }
            for a in items
        ],
    }


@router.get("/{artifact_id}")
def get_artifact(
    code: str,
    artifact_id: str,
    period_key: str = Query(default="1405-09"),
    ctx: AuthContext = Depends(require_project_context),
    store: ArtifactStore = Depends(get_artifact_store),
    ledger: BudgetLedgerStore = Depends(get_budget_ledger),
):
    try:
        rec = store.get_scoped(code, artifact_id, ctx.allowed_domains)
    except PermissionError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="DOMAIN_RLS_FORBIDDEN")
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="ARTIFACT_NOT_FOUND")

    saved_toks = max(250, count_tokens_offline(rec.editable_markdown_body or rec.title_fa))
    ledger.record_zero_call(
        project_id=ctx.active_project_id or code,
        period_key=period_key,
        user_id=ctx.user.user_id,
        saved_artifact_tokens=saved_toks,
    )
    return {
        "artifact_id": rec.artifact_id,
        "artifact_type": rec.artifact_type,
        "title_fa": rec.title_fa,
        "version_id": rec.version_id,
        "data_domain": rec.data_domain,
        "applied_filters_json": rec.applied_filters_json,
        "source_citations_json": rec.source_citations_json,
        "missing_pr_fields": rec.missing_pr_fields,
        "editable_markdown_body": rec.editable_markdown_body,
        "echarts_spec_json": rec.echarts_spec_json,
        "has_png": bool(rec.png_jailed_path),
        "has_xlsx": bool(rec.xlsx_jailed_path),
        "created_at": rec.created_at,
        "zero_token_cached": True,
    }


@router.get("/{artifact_id}/download")
def download_artifact(
    code: str,
    artifact_id: str,
    type: str = Query(..., pattern="^(png|xlsx)$"),
    period_key: str = Query(default="1405-09"),
    ctx: AuthContext = Depends(require_project_context),
    store: ArtifactStore = Depends(get_artifact_store),
    ledger: BudgetLedgerStore = Depends(get_budget_ledger),
):
    try:
        rec = store.get_scoped(code, artifact_id, ctx.allowed_domains)
    except PermissionError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="DOMAIN_RLS_FORBIDDEN")
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="ARTIFACT_NOT_FOUND")

    proj_root = Path(get_settings().artifacts_jail_root) / code
    try:
        file_path = store.resolve_download_file(proj_root, rec, type)
    except FileNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="ARTIFACT_FILE_MISSING")

    ledger.record_zero_call(
        project_id=ctx.active_project_id or code,
        period_key=period_key,
        user_id=ctx.user.user_id,
        saved_artifact_tokens=500,
    )
    media = "image/png" if type == "png" else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return Response(
        content=file_path.read_bytes(),
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{artifact_id}.{type}"'},
    )
