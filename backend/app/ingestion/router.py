"""
Ingestion Operator Router (T3.5, T3.6)
- GET  /api/v1/projects/{code}/ingestion/status
- POST /api/v1/projects/{code}/versions/{vid}/publish
- POST /api/v1/projects/{code}/versions/{vid}/rollback
- GET  /api/v1/projects/{code}/jobs
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from backend.app.core.dependencies import (
    AuthContext,
    require_project_context,
    require_project_roles,
)
from backend.app.iam.store import InMemoryIamStore, get_iam_store
from backend.app.ingestion.job_progress import list_project_jobs
from backend.app.ingestion.pbirs_client import PbirsClient, PbirsRefreshError
from backend.app.ingestion.publisher import (
    InMemoryIngestionStore,
    get_ingestion_store,
    publish_version,
    rollback_version,
)

router = APIRouter(prefix="/api/v1/projects/{code}", tags=["ingestion"])

_pbirs_client = PbirsClient()


def get_pbirs_client() -> PbirsClient:
    return _pbirs_client


@router.get("/ingestion/status")
def get_ingestion_status(
    code: str,
    _ctx: AuthContext = Depends(require_project_context),
    store: InMemoryIngestionStore = Depends(get_ingestion_store),
):
    from workers.tasks_ocr_rag import get_rag_store

    versions = store.list_project_versions(code)
    active_vid = store.active_version_by_project.get(code)
    target_vid = active_vid or (versions[-1].version_id if versions else None)
    unreadable_pages = get_rag_store().list_unreadable_pages(code, target_vid) if target_vid else []
    return {
        "project_code": code,
        "active_version_id": active_vid,
        "unreadable_pages": unreadable_pages,
        "versions": [
            {
                "version_id": v.version_id,
                "version_number": v.version_number,
                "cutoff_date_jalali": v.cutoff_date_jalali,
                "publish_state": v.publish_state,
                "validation_errors_json": v.validation_errors_json,
                "published_at": v.published_at,
            }
            for v in versions
        ],
    }


@router.post("/versions/{vid}/publish")
def api_publish_version(
    code: str,
    vid: str,
    _ctx: AuthContext = Depends(require_project_roles("OPERATOR", "MANAGER")),
    store: InMemoryIngestionStore = Depends(get_ingestion_store),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
    pbirs: PbirsClient = Depends(get_pbirs_client),
):
    proj = iam_store.get_project_by_code(code)
    report_path = proj.pbirs_report_path if proj else f"/reports/{code}/Main"
    try:
        ver = publish_version(store, pbirs, code, vid, report_path, iam_project=proj)
    except KeyError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="VERSION_NOT_FOUND")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except PbirsRefreshError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))
    return {"version_id": ver.version_id, "publish_state": ver.publish_state, "active_version_id": store.active_version_by_project.get(code)}


@router.post("/versions/{vid}/rollback")
def api_rollback_version(
    code: str,
    vid: str,
    _ctx: AuthContext = Depends(require_project_roles("OPERATOR", "MANAGER")),
    store: InMemoryIngestionStore = Depends(get_ingestion_store),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
    pbirs: PbirsClient = Depends(get_pbirs_client),
):
    proj = iam_store.get_project_by_code(code)
    report_path = proj.pbirs_report_path if proj else f"/reports/{code}/Main"
    target_vid = None if vid == "latest-healthy" else vid
    try:
        ver = rollback_version(store, pbirs, code, target_vid, report_path, iam_project=proj)
    except KeyError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="NO_PREVIOUS_HEALTHY_VERSION")
    return {"version_id": ver.version_id, "publish_state": ver.publish_state, "active_version_id": store.active_version_by_project.get(code)}


@router.get("/jobs")
def api_list_project_jobs(
    code: str,
    _ctx: AuthContext = Depends(require_project_context),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    proj = iam_store.get_project_by_code(code)
    assert proj is not None
    return {"project_code": code, "jobs": list_project_jobs(proj.project_id)}
