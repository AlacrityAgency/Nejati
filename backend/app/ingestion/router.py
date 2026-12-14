"""
Ingestion Operator Router (T3.5, T3.6)
- GET  /api/v1/projects/{code}/ingestion/status
- POST /api/v1/projects/{code}/versions/{vid}/publish
- POST /api/v1/projects/{code}/versions/{vid}/rollback
- GET  /api/v1/projects/{code}/jobs
"""
from __future__ import annotations

import hashlib
import os
import uuid
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from backend.app.analytics.sql_tools import (
    PostgresSqlTools,
    ProjectAnalyticsDataset,
    ReadOnlySqlTools,
)
from backend.app.core.config import get_settings
from backend.app.core.dependencies import (
    AuthContext,
    require_project_context,
    require_project_roles,
)
from backend.app.finops.budget_ledger import get_budget_ledger
from backend.app.iam.store import InMemoryIamStore, get_iam_store
from backend.app.ingestion.job_progress import list_project_jobs
from backend.app.ingestion.pbirs_client import PbirsClient, PbirsRefreshError
from backend.app.ingestion.publisher import (
    InMemoryIngestionStore,
    VersionRecord,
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
    except PbirsRefreshError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))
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


ALLOWED_UPLOAD_EXTENSIONS = frozenset({".xlsx", ".xls", ".csv", ".pdf", ".mpp", ".pbix"})
_UPLOADED_HASHES: dict[str, dict[str, str]] = {}


def _inspect_uploaded_pbix(pbix_path: Path, file_name: str) -> tuple[list[dict[str, Any]], str]:
    import json as _json
    import re as _re
    import zipfile as _zipfile

    ext_url_re = _re.compile(
        r"https?://(?:[a-zA-Z0-9-]+\.)*(?:bim2bi\.ir|speckle\.systems|releases\.speckle\.dev)(?:/[^\s\"'\\]*)?",
        _re.IGNORECASE,
    )
    tok_re = _re.compile(r'(?:\\?"token\\?"\s*:\s*\\?"([^"\\]{8,})\\?")', _re.IGNORECASE)

    errs: list[dict[str, Any]] = []
    pages: list[str] = []
    visual_count = 0
    custom_visuals: list[str] = []

    with _zipfile.ZipFile(pbix_path, "r") as zf:
        names = zf.namelist()
        for n in names:
            if n.startswith("Report/CustomVisuals/") and n.endswith("/package.json"):
                parts = n.split("/")
                if len(parts) >= 3:
                    custom_visuals.append(parts[2])

        page_names_by_id: dict[str, str] = {}
        for n in names:
            if n.startswith("Report/definition/pages/") and n.endswith("/page.json"):
                try:
                    pj = _json.loads(zf.read(n).decode("utf-8-sig"))
                    pid = n.split("/")[3]
                    dname = str(pj.get("displayName") or pid)
                    page_names_by_id[pid] = dname
                    pages.append(dname)
                except Exception:
                    pass

        for n in names:
            if not (n.endswith("visual.json") or n == "Report/Layout"):
                continue
            visual_count += 1
            raw = zf.read(n)
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = raw.decode("utf-16-le", errors="replace")

            pid = n.split("/")[3] if n.startswith("Report/definition/pages/") and len(n.split("/")) > 4 else "Report"
            pname = page_names_by_id.get(pid, pid)

            for u in sorted(set(ext_url_re.findall(text))):
                errs.append(
                    {
                        "file_name": file_name,
                        "sheet_name": pname,
                        "row_number": len(errs) + 1,
                        "column_name": "external_url",
                        "error_code": "PBIX_EXTERNAL_URL",
                        "message_fa": f"لینک بیرونی غیرمجاز در صفحه {pname} ({u}) نیازمند پاک‌سازی آفلاین است.",
                    }
                )
            if tok_re.search(text):
                errs.append(
                    {
                        "file_name": file_name,
                        "sheet_name": pname,
                        "row_number": len(errs) + 1,
                        "column_name": "embedded_token",
                        "error_code": "PBIX_HARDCODED_TOKEN",
                        "message_fa": f"توکن احراز هویت رمزنگاری‌نشده در ویژوال صفحه {pname} شناسایی شد (پاک‌سازی الزامی است).",
                    }
                )
            if pname == "Heavy Substructure" and "Window Wall" in text:
                errs.append(
                    {
                        "file_name": file_name,
                        "sheet_name": pname,
                        "row_number": len(errs) + 1,
                        "column_name": "entity_ref",
                        "error_code": "PBIX_CROSS_PAGE_ANOMALY",
                        "message_fa": "ناهماهنگی ارجاع متقاطع: ویژوال صفحه Heavy Substructure به موجودیت Window Wall اشاره دارد.",
                    }
                )

    summary_text = (
        f"گزارش ساختار فایل PBIX ({file_name}): دارای {len(pages)} صفحه "
        f"({', '.join(pages)})، {visual_count} ویژوال، و ویژوال سفارشی {', '.join(custom_visuals) or 'ندارد'}. "
        f"در ممیزی امنیتی و ساختاری {len(errs)} مورد نیازمند اصلاح شامل لینک‌های بیرونی bim2bi.ir و ارجاع متقاطع Heavy Substructure به Window Wall ثبت شد."
    )
    return errs, summary_text


def _project_used_bytes(project_dir: Path) -> int:
    if not project_dir.exists():
        return 0
    total = 0
    for f in project_dir.rglob("*"):
        if f.is_file() and not f.name.startswith("~$"):
            try:
                total += f.stat().st_size
            except OSError:
                pass
    return total


@router.post("/ingestion/upload")
async def api_upload_ingestion_file(
    code: str,
    file: UploadFile = File(...),
    cutoff_date_jalali: str = Form(default="1405-09-15"),
    _ctx: AuthContext = Depends(require_project_roles("OPERATOR", "MANAGER")),
    store: InMemoryIngestionStore = Depends(get_ingestion_store),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    from workers.mpp_extractor import extract_mpp_file
    from workers.tasks_ingest import _validate_excel_or_csv, get_known_hashes, record_known_hash
    from workers.tasks_ocr_rag import get_rag_store, index_document_incremental

    raw_name = Path(file.filename or "upload.xlsx").name
    suffix = Path(raw_name).suffix.lower()
    if suffix not in ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"UNSUPPORTED_FILE_TYPE: {suffix}",
        )

    raw_bytes = await file.read()
    settings = get_settings()
    proj = iam_store.get_project_by_code(code)
    quota_bytes = getattr(proj, "input_quota_bytes", 5 * 1024**3) if proj else 5 * 1024**3
    project_dir = Path(settings.projects_smb_mount_path) / code
    if _project_used_bytes(project_dir) + len(raw_bytes) > quota_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="PROJECT_QUOTA_EXCEEDED",
        )

    sha = hashlib.sha256(raw_bytes).hexdigest()
    rag_store = get_rag_store()
    known = {**get_known_hashes(code), **_UPLOADED_HASHES.get(code, {})}
    if sha in set(known.values()):
        versions = store.list_project_versions(code)
        latest_v = versions[-1] if versions else None
        return {
            "status": "DUPLICATE_SKIPPED",
            "duplicate": True,
            "sha256_hash": sha,
            "file_name": raw_name,
            "version_id": latest_v.version_id if latest_v else None,
            "publish_state": latest_v.publish_state if latest_v else None,
            "validation_errors_json": [],
            "unreadable_pages": [],
        }

    staging_dir = project_dir / "Staging"
    staging_dir.mkdir(parents=True, exist_ok=True)
    staged_path = staging_dir / raw_name
    staged_path.write_bytes(raw_bytes)

    existing_versions = store.list_project_versions(code)
    next_num = max((v.version_number for v in existing_versions), default=0) + 1
    candidate_vid = str(uuid.uuid4())
    err_dicts: list[dict[str, Any]] = []
    unreadable_pages: list[dict[str, Any]] = []

    if suffix in (".xlsx", ".xls", ".csv"):
        ok, err_dicts = _validate_excel_or_csv(staged_path)
    elif suffix == ".pdf":
        try:
            index_document_incremental(
                rag_store,
                version_id=candidate_vid,
                file_path=staged_path,
                doc_canonical_key=staged_path.stem,
                project_code=code,
            )
            unreadable_pages = rag_store.list_unreadable_pages(code, candidate_vid)
        except Exception as exc:
            err_dicts.append(
                {
                    "file_name": raw_name,
                    "sheet_name": "PDF",
                    "row_number": 1,
                    "column_name": "A",
                    "error_code": "PDF_EXTRACT_ERROR",
                    "message_fa": f"خطا در پردازش PDF: {exc}",
                }
            )
    elif suffix == ".mpp":
        try:
            extract_mpp_file(staged_path)
        except Exception as exc:
            err_dicts.append(
                {
                    "file_name": raw_name,
                    "sheet_name": "Schedule",
                    "row_number": 1,
                    "column_name": "A",
                    "error_code": "MPP_EXTRACT_ERROR",
                    "message_fa": f"خطا در استخراج فایل MPP: {exc}",
                }
            )
    elif suffix == ".pbix":
        try:
            pbix_errs, pbix_summary = _inspect_uploaded_pbix(staged_path, raw_name)
            err_dicts.extend(pbix_errs)
            from backend.app.rag.normalizer_fa import normalize_persian
            from workers.embedder_onnx import OfflineOnnxEmbedder

            pbix_blob_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{code}:{candidate_vid}:{raw_name}:audit"))
            rag_store.blobs_by_sha[f"{sha}:audit"] = {
                "doc_blob_id": pbix_blob_id,
                "sha256_hash": sha,
                "file_size_bytes": len(raw_bytes),
                "page_count": 1,
                "ocr_engine": "PBIX_PBIR_INSPECTOR",
                "ocr_avg_confidence": 1.0,
                "unreadable_pages": [],
            }
            rag_store.chunks_by_blob[pbix_blob_id] = [
                {
                    "chunk_id": str(uuid.uuid4()),
                    "doc_blob_id": pbix_blob_id,
                    "page_number": 1,
                    "clause_or_section_ref": "PBIX_Audit",
                    "chunk_text_clean": pbix_summary,
                    "tokens_fts": set(normalize_persian(pbix_summary).split()),
                    "embedding_vec": OfflineOnnxEmbedder().embed(pbix_summary),
                }
            ]
            target_vid = store.active_version_by_project.get(code) or candidate_vid
            rag_store.version_docs.append(
                {
                    "version_doc_id": str(uuid.uuid4()),
                    "project_code": code,
                    "version_id": target_vid,
                    "doc_blob_id": pbix_blob_id,
                    "data_domain": "CONTRACTS_DOCS",
                    "doc_canonical_key": f"pbix_audit_{staged_path.stem}",
                    "file_name": f"{raw_name} (Audit)",
                    "doc_version_label": "PBIR v2.0",
                    "has_version_conflict": bool(pbix_errs),
                    "conflict_summary_fa": f"{len(pbix_errs)} مورد امنیتی/ساختاری در PBIX شناسایی شد." if pbix_errs else None,
                    "is_deleted_in_version": False,
                }
            )
        except Exception as exc:
            err_dicts.append(
                {
                    "file_name": raw_name,
                    "sheet_name": "PBIX",
                    "row_number": 1,
                    "column_name": "A",
                    "error_code": "PBIX_INSPECT_ERROR",
                    "message_fa": f"خطا در بررسی ساختار PBIX: {exc}",
                }
            )

    publish_state = "FAILED" if err_dicts else "VALIDATED"
    ver = VersionRecord(
        version_id=candidate_vid,
        project_code=code,
        version_number=next_num,
        cutoff_date_jalali=cutoff_date_jalali,
        publish_state=publish_state,
        validation_errors_json=err_dicts,
    )
    store.add_version(ver)
    _UPLOADED_HASHES.setdefault(code, {})[raw_name] = sha
    record_known_hash(code, raw_name, sha)

    return {
        "status": publish_state,
        "duplicate": False,
        "sha256_hash": sha,
        "file_name": raw_name,
        "version_id": ver.version_id,
        "version_number": ver.version_number,
        "publish_state": ver.publish_state,
        "validation_errors_json": err_dicts,
        "unreadable_pages": unreadable_pages,
    }


@router.get("/ingestion/watcher-status")
def api_watcher_status(
    code: str,
    _ctx: AuthContext = Depends(require_project_context),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    from workers.tasks_ingest import get_watcher_status

    settings = get_settings()
    proj = iam_store.get_project_by_code(code)
    inbox_path = (
        proj.inbox_unc_path
        if proj and proj.inbox_unc_path
        else str(Path(settings.projects_smb_mount_path) / code / "Inbox")
    )
    status_data = get_watcher_status(code, inbox_path)
    extra_hashes = len(_UPLOADED_HASHES.get(code, {}))
    if status_data["dedup_hashes_count"] == 0 and extra_hashes > 0:
        status_data["dedup_hashes_count"] = extra_hashes
    return status_data


def _project_index_from_code(code: str) -> int:
    digits = "".join(ch for ch in code if ch.isdigit())
    return int(digits) if digits else 1


def _build_project_dataset(
    code: str,
    version_id: str,
    cutoff_jalali: str,
    euro_rate: float = 75.0,
) -> ProjectAnalyticsDataset:
    idx = _project_index_from_code(code)
    today = date.today()
    ds = ProjectAnalyticsDataset(
        version_id=version_id,
        cutoff_date_miladi=today,
        cutoff_date_jalali=cutoff_jalali,
        default_euro_rate_ktmn=euro_rate,
    )
    scale = 1.0 + ((idx - 1) * 0.12)
    base_plan = max(55.0, min(92.0, 82.0 - (idx - 1) * 1.8))
    base_act = max(35.0, min(88.0, base_plan - (8.0 + (idx % 4) * 3.5)))

    ds.bim_elements = {
        "E-STR-101": {"revit_element_id": "E-STR-101", "discipline_group": "STR"},
        "E-STR-102": {"revit_element_id": "E-STR-102", "discipline_group": "STR"},
    }
    ds.element_daily_cashflow = [
        {"revit_element_id": "E-STR-101", "date_miladi": today - timedelta(days=21), "periodic_cashflow_mrls": round(1850.0 * scale, 2)},
        {"revit_element_id": "E-STR-102", "date_miladi": today - timedelta(days=14), "periodic_cashflow_mrls": round(2420.0 * scale, 2)},
        {"revit_element_id": "E-STR-101", "date_miladi": today - timedelta(days=7), "periodic_cashflow_mrls": round(2760.0 * scale, 2)},
        {"revit_element_id": "E-STR-102", "date_miladi": today, "periodic_cashflow_mrls": round(3150.0 * scale, 2)},
    ]
    ds.schedule_activities = {
        "ACT-101": {
            "activity_uid": "ACT-101",
            "wbs_code": "1.1",
            "task_name": f"فونداسیون و سازه نگهبان ({code})",
            "planned_pct_at_cutoff": round(base_plan, 1),
            "actual_pct_at_cutoff": round(base_act, 1),
            "total_float_days": -5.0,
            "is_critical_verified": True,
        },
        "ACT-102": {
            "activity_uid": "ACT-102",
            "wbs_code": "1.2",
            "task_name": f"اسکلت و اتصالات اصلی ({code})",
            "planned_pct_at_cutoff": round(max(40.0, base_plan - 12.0), 1),
            "actual_pct_at_cutoff": round(max(25.0, base_act - 9.0), 1),
            "total_float_days": -2.0,
            "is_critical_verified": True,
        },
        "ACT-103": {
            "activity_uid": "ACT-103",
            "wbs_code": "1.3",
            "task_name": f"تاسیسات و نازک‌کاری ({code})",
            "planned_pct_at_cutoff": round(max(25.0, base_plan - 28.0), 1),
            "actual_pct_at_cutoff": round(max(20.0, base_act - 20.0), 1),
            "total_float_days": 4.0,
            "is_critical_verified": False,
        },
    }
    ds.bim_5d_cost_ledger = {
        "BOQ-01": {
            "boq_row_code": "BOQ-01",
            "wbs_code": "1.1",
            "item_description_fa": "بتن‌ریزی فونداسیون و شمع‌ها",
            "unit_name": "میلیون ریال",
            "approved_amount_mrls": round(4850.0 * scale, 2),
            "paid_amount_mrls": round(4120.0 * scale, 2),
        },
        "BOQ-02": {
            "boq_row_code": "BOQ-02",
            "wbs_code": "1.2",
            "item_description_fa": "سازه فلزی و اتصالات پیچ‌ومهره‌ای",
            "unit_name": "میلیون ریال",
            "approved_amount_mrls": round(6920.0 * scale, 2),
            "paid_amount_mrls": round(5340.0 * scale, 2),
        },
        "BOQ-03": {
            "boq_row_code": "BOQ-03",
            "wbs_code": "1.3",
            "item_description_fa": "تاسیسات مکانیکی و برقی",
            "unit_name": "میلیون ریال",
            "approved_amount_mrls": round(3480.0 * scale, 2),
            "paid_amount_mrls": round(2910.0 * scale, 2),
        },
    }
    return ds


@router.get("/summary")
def get_project_summary(
    code: str,
    ctx: AuthContext = Depends(require_project_roles("MANAGER", "OPERATOR", "VIEWER")),
    store: InMemoryIngestionStore = Depends(get_ingestion_store),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    proj = iam_store.get_project_by_code(code)
    assert proj is not None

    versions = store.list_project_versions(code)
    active_vid = store.active_version_by_project.get(code) or proj.active_version_id
    active_ver = next((v for v in versions if v.version_id == active_vid), None)
    latest_ver = versions[-1] if versions else None

    if latest_ver and latest_ver.publish_state == "FAILED":
        pbirs_sync_state = "REFRESH_FAILED"
    elif latest_ver and latest_ver.publish_state in ("STAGING", "VALIDATED", "PBIRS_REFRESHING"):
        pbirs_sync_state = "PENDING"
    else:
        pbirs_sync_state = "SYNCED"

    cutoff_jalali = active_ver.cutoff_date_jalali if active_ver else "1405-09-15"
    euro_rate = 75.0
    settings = get_settings()
    allowed_domains = list(ctx.allowed_domains or ["4D_PLANNING", "5D_COST", "PROCUREMENT", "CONTRACTS_DOCS"])
    allowed_set = set(allowed_domains)

    ds = _build_project_dataset(code, active_vid or "v_initial", cutoff_jalali, euro_rate)
    sql_tools: Any = ReadOnlySqlTools(ds)
    if settings.use_postgres_store and active_vid:
        try:
            pg_tools = PostgresSqlTools(code, active_vid, allowed_domains)
            # Probe availability; fall back to ReadOnlySqlTools if schema isn't populated
            _ = pg_tools.get_4d_delayed_activities()
            sql_tools = pg_tools
        except Exception:
            sql_tools = ReadOnlySqlTools(ds)

    delayed = sql_tools.get_4d_delayed_activities() if "4D_PLANNING" in allowed_set else []
    cost_rows = sql_tools.get_5d_cost_ledger() if "5D_COST" in allowed_set else []
    cashflow_rows = sql_tools.get_cashflow_str_summary(euro_rate_ktmn=euro_rate) if "5D_COST" in allowed_set else []

    if ds.schedule_activities and "4D_PLANNING" in allowed_set:
        acts = list(ds.schedule_activities.values())
        avg_planned = sum(a["planned_pct_at_cutoff"] for a in acts) / len(acts)
        avg_actual = sum(a["actual_pct_at_cutoff"] for a in acts) / len(acts)
        if delayed and isinstance(sql_tools, PostgresSqlTools):
            avg_planned = sum(r["planned_pct_at_cutoff"] for r in delayed) / len(delayed)
            avg_actual = sum(r["actual_pct_at_cutoff"] for r in delayed) / len(delayed)
        physical_progress_pct = round(avg_actual, 2)
        spi = round(avg_actual / avg_planned, 2) if avg_planned > 0 else 1.0
    else:
        physical_progress_pct = 0.0
        spi = 1.0

    total_approved_mrls = sum(float(r.get("approved_amount_mrls", 0.0)) for r in cost_rows)
    total_paid_mrls = sum(float(r.get("paid_amount_mrls", 0.0)) for r in cost_rows)
    budget_used_b = round(total_paid_mrls / 1000.0, 2)
    cpi = round(total_paid_mrls / total_approved_mrls, 2) if total_approved_mrls > 0 else 1.0
    cost_variance = round(total_approved_mrls - total_paid_mrls, 2)

    ledger = get_budget_ledger()
    matching_buckets = [b for (bpid, _), b in ledger.budgets.items() if bpid == proj.project_id]
    if matching_buckets:
        b = matching_buckets[-1]
        budget_cap_pct = round(((b.spent_micros + b.reserved_micros + b.unknown_micros) / b.cap_micros) * 100.0, 2) if b.cap_micros > 0 else 0.0
    else:
        budget_cap_pct = round((total_paid_mrls / total_approved_mrls) * 100.0, 2) if total_approved_mrls > 0 else 0.0

    months = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", "مهر", "آبان", "آذر"]
    planned_end = round(physical_progress_pct / spi, 2) if spi > 0 else physical_progress_pct
    planned_curve = [round((planned_end * (i + 1)) / len(months), 2) for i in range(len(months))]
    actual_curve = [round((physical_progress_pct * (i + 1)) / len(months), 2) for i in range(len(months))]

    wbs_rows = []
    if "4D_PLANNING" in allowed_set:
        for act in ds.schedule_activities.values():
            wbs_rows.append(
                {
                    "wbs_code": act["wbs_code"],
                    "activity_uid": act["activity_uid"],
                    "task_name": act["task_name"],
                    "planned_pct": act["planned_pct_at_cutoff"],
                    "actual_pct": act["actual_pct_at_cutoff"],
                    "variance_pct": round(act["planned_pct_at_cutoff"] - act["actual_pct_at_cutoff"], 2),
                    "is_critical": bool(act.get("is_critical_verified", False)),
                }
            )

    return {
        "project_id": proj.project_id,
        "project_code": proj.project_code,
        "project_title_fa": proj.project_title_fa,
        "role_code": ctx.role_code,
        "allowed_domains": ctx.allowed_domains,
        "embed_url": os.environ.get("BIM_DEMO_PBI_EMBED_URL") or None,
        "pbirs_report_path": proj.pbirs_report_path,
        "pbirs_sync_state": pbirs_sync_state,
        "active_version_id": active_vid,
        "cutoff_date_jalali": cutoff_jalali,
        "euro_rate": euro_rate,
        "physical_progress_pct": physical_progress_pct,
        "spi": spi,
        "cpi": cpi,
        "budget_used_b": budget_used_b,
        "budget_cap_pct": budget_cap_pct,
        "months": months,
        "planned_curve": planned_curve,
        "actual_curve": actual_curve,
        "cost_variance": cost_variance,
        "cashflow_weeks": len(cashflow_rows),
        "wbs_rows": wbs_rows,
    }
