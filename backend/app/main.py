"""
FastAPI Application Entrypoint (T1.4 - T7.6)
"""
from __future__ import annotations

import os
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.app.analytics.router import router as analytics_router
from backend.app.core.config import get_settings
from backend.app.core.logging_redact import install_redacting_filter
from backend.app.core.redis_client import get_session_store
from backend.app.core.security import hash_password
from backend.app.edge_auth.router import router as edge_auth_router
from backend.app.finops.budget_ledger import get_budget_ledger
from backend.app.finops.provider_admin_router import router as provider_admin_router
from backend.app.finops.router import router as finops_router
from backend.app.iam.admin_router import router as admin_iam_router
from backend.app.iam.audit import record_audit_event
from backend.app.iam.auth_router import router as auth_router
from backend.app.iam.store import (
    MembershipRecord,
    ProjectRecord,
    UserRecord,
    get_iam_store,
)
from backend.app.ingestion.publisher import VersionRecord, get_ingestion_store
from backend.app.ingestion.router import router as ingestion_router
from backend.app.llm.chat_router import router as chat_router
from backend.app.llm.draft_service import router as drafts_router
from backend.app.ops.router import router as ops_router
from backend.app.projects.workspace_switch import router as workspace_router

install_redacting_filter()

def _seed_sample_rag_docs(v1_id: str, v2_id: str) -> None:
    import hashlib

    from backend.app.rag.normalizer_fa import normalize_persian
    from workers.embedder_onnx import OfflineOnnxEmbedder
    from workers.tasks_ocr_rag import get_rag_store

    rag = get_rag_store()
    if rag.version_docs:
        return
    emb = OfflineOnnxEmbedder()
    samples = [
        (
            "proj_01",
            v1_id,
            "4D_PLANNING",
            "schedule_phase2_rev14",
            "Schedule_Phase2_Rev14.mpp",
            "Rev14",
            "برنامه زمان‌بندی فاز دوم برج مسکونی پارس شامل فعالیت فونداسیون زون A و اسکلت فلزی با شناوری بحرانی -۱۲ روز.",
        ),
        (
            "proj_01",
            v1_id,
            "CONTRACTS_DOCS",
            "contract_addendum_03",
            "Contract_Addendum_03.pdf",
            "Addendum-03",
            "ماده ۵ الحاقیه شماره ۳ قرارداد پارس: جریمه تأخیر روزانه و الزام به تأمین آرماتور A3 طبق برنامه مصوب.",
        ),
        (
            "proj_01",
            v1_id,
            "PROCUREMENT",
            "procurement_tracker_1403q3",
            "Procurement_Tracker_1403Q3.xlsx",
            "1403Q3",
            "فهرست تدارکات سه‌ماهه سوم پروژه پارس: تحویل میلگرد سایز ۲۰ و اتصالات پیچ‌ومهره‌ای سازه فلزی.",
        ),
        (
            "proj_01",
            v1_id,
            "CONTRACTS_DOCS",
            "pbix_structure_summary",
            "Nejati_BIM_Report.pbix",
            "PBIR v2.0",
            "فایل گزارش Power BI شامل ۶ صفحه STR، CASH FLOW-STR، Window Wall، Heavy Substructure، Page 1 و Page 2 با ۵۷ ویژوال و ویژوال SynchronizedPowerBiVisual و جدول Euro Rate و Cumulative Cash Flow (adj MRls) است.",
        ),
        (
            "proj_02",
            v2_id,
            "4D_PLANNING",
            "sepehr_schedule_rev08",
            "Sepehr_Schedule_Rev08.mpp",
            "Rev08",
            "برنامه زمان‌بندی مجتمع اداری سپهر شامل عملیات گودبرداری، اجرای شمع‌ها و سقف عرشه فولادی.",
        ),
        (
            "proj_01",
            v1_id,
            "CONTRACTS_DOCS",
            "pbix_structure_summary",
            "Nejati_BIM_Report.pbix",
            "PBIR v2.0",
            "فایل گزارش Power BI شامل ۶ صفحه STR، CASH FLOW-STR، Window Wall، Heavy Substructure، Page 1 و Page 2 با ۵۷ ویژوال و ویژوال SynchronizedPowerBiVisual و جدول Euro Rate و Cumulative Cash Flow (adj MRls) است.",
        ),
        (
            "proj_02",
            v2_id,
            "CONTRACTS_DOCS",
            "sepehr_contract_main",
            "Sepehr_Contract_Main.pdf",
            "Rev01",
            "قرارداد اصلی مجتمع اداری سپهر بند ۸ مربوط به شرایط تعدیل و صورت‌وضعیت‌های ماهانه.",
        ),
    ]
    for pcode, vid, domain, ckey, fname, label, text_fa in samples:
        sha = hashlib.sha256(f"{pcode}:{vid}:{fname}".encode()).hexdigest()
        blob_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{pcode}:{fname}"))
        rag.blobs_by_sha[sha] = {
            "doc_blob_id": blob_id,
            "sha256_hash": sha,
            "file_size_bytes": len(text_fa.encode("utf-8")),
            "page_count": 1,
            "ocr_engine": "NATIVE_PYMUPDF",
            "ocr_avg_confidence": 1.0,
            "unreadable_pages": [],
        }
        rag.chunks_by_blob[blob_id] = [
            {
                "chunk_id": str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{pcode}:{fname}:c1")),
                "doc_blob_id": blob_id,
                "page_number": 1,
                "clause_or_section_ref": label,
                "chunk_text_clean": text_fa,
                "tokens_fts": set(normalize_persian(text_fa).split()),
                "embedding_vec": emb.embed(text_fa),
            }
        ]
        rag.version_docs.append(
            {
                "version_doc_id": str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{pcode}:{vid}:{fname}")),
                "project_code": pcode,
                "version_id": vid,
                "doc_blob_id": blob_id,
                "data_domain": domain,
                "doc_canonical_key": ckey,
                "file_name": fname,
                "doc_version_label": label,
                "has_version_conflict": False,
                "conflict_summary_fa": None,
                "is_deleted_in_version": False,
            }
        )


def _seed_dev_data() -> None:
    if os.getenv("PYTEST_CURRENT_TEST") or get_settings().app_env != "development":
        return
    iam = get_iam_store()
    if iam.get_user_by_username("admin") is not None:
        return

    p1_id = str(uuid.UUID("00000000-0000-0000-0000-000000000101"))
    p2_id = str(uuid.UUID("00000000-0000-0000-0000-000000000102"))
    v1_id = str(uuid.UUID("00000000-0000-0000-0000-000000001001"))
    v2_id = str(uuid.UUID("00000000-0000-0000-0000-000000001002"))
    quota_5gb = 5 * 1024**3

    iam.add_project(
        ProjectRecord(
            project_id=p1_id,
            project_code="proj_01",
            db_schema_name="proj_01",
            project_title_fa="پروژه برج مسکونی پارس",
            inbox_unc_path="\\\\nas\\bim\\proj_01\\Inbox",
            pbirs_report_path="/reports/proj_01/MainReport?rs:embed=true",
            active_version_id=v1_id,
            input_quota_bytes=quota_5gb,
        )
    )
    iam.add_project(
        ProjectRecord(
            project_id=p2_id,
            project_code="proj_02",
            db_schema_name="proj_02",
            project_title_fa="پروژه مجتمع اداری سپهر",
            inbox_unc_path="\\\\nas\\bim\\proj_02\\Inbox",
            pbirs_report_path="/reports/proj_02/MainReport?rs:embed=true",
            active_version_id=v2_id,
            input_quota_bytes=quota_5gb,
        )
    )

    extra_projects = [
        ("03", "پروژه برج تجاری آسمان"),
        ("04", "پروژه بیمارستان تخصصی شفا"),
        ("05", "پروژه نیروگاه خورشیدی کویر"),
        ("06", "پروژه ایستگاه مترو ونک"),
        ("07", "پروژه مجتمع پتروشیمی خلیج"),
        ("08", "پروژه پل معلق کارون"),
        ("09", "پروژه شهرک صنعتی توس"),
        ("10", "پروژه ترمینال مسافربری مهر"),
    ]
    extra_project_ids: list[tuple[str, str, str]] = []
    for num, title_fa in extra_projects:
        code = f"proj_{num}"
        pid = str(uuid.UUID(f"00000000-0000-0000-0000-0000000001{num}"))
        vid = f"v_{code}_001"
        iam.add_project(
            ProjectRecord(
                project_id=pid,
                project_code=code,
                db_schema_name=code,
                project_title_fa=title_fa,
                inbox_unc_path=f"\\\\nas\\bim\\{code}\\Inbox",
                pbirs_report_path=f"/reports/{code}/MainReport?rs:embed=true",
                active_version_id=vid,
                input_quota_bytes=quota_5gb,
            )
        )
        extra_project_ids.append((pid, code, vid))

    dev_users = [
        ("00000000-0000-0000-0000-000000000001", "admin", "Admin@1234", True),
        ("00000000-0000-0000-0000-000000000002", "pm_pars", "PmPars@1234", False),
        ("00000000-0000-0000-0000-000000000003", "operator_pars", "OpPars@1234", False),
        ("00000000-0000-0000-0000-000000000004", "viewer_pars", "ViewPars@1234", False),
        ("00000000-0000-0000-0000-000000000005", "pm_sepehr", "Sepehr@1234", False),
    ]
    for uid, uname, pw, is_admin in dev_users:
        iam.add_user(
            UserRecord(
                user_id=uid,
                username=uname,
                password_argon2_hash=hash_password(pw),
                must_change_password=False,
                is_system_admin=is_admin,
            )
        )

    all_domains = ["4D_PLANNING", "5D_COST", "PROCUREMENT", "CONTRACTS_DOCS"]
    iam.set_membership(MembershipRecord(project_id=p1_id, user_id=dev_users[0][0], role_code="MANAGER", allowed_domains=all_domains))
    iam.set_membership(MembershipRecord(project_id=p2_id, user_id=dev_users[0][0], role_code="MANAGER", allowed_domains=all_domains))
    iam.set_membership(MembershipRecord(project_id=p1_id, user_id=dev_users[1][0], role_code="MANAGER", allowed_domains=all_domains))
    iam.set_membership(MembershipRecord(project_id=p1_id, user_id=dev_users[2][0], role_code="OPERATOR", allowed_domains=all_domains))
    iam.set_membership(MembershipRecord(project_id=p1_id, user_id=dev_users[3][0], role_code="VIEWER", allowed_domains=["4D_PLANNING", "5D_COST"]))
    iam.set_membership(MembershipRecord(project_id=p2_id, user_id=dev_users[4][0], role_code="MANAGER", allowed_domains=all_domains))

    ing = get_ingestion_store()
    ing.add_version(
        VersionRecord(
            version_id=v1_id,
            project_code="proj_01",
            version_number=1,
            cutoff_date_jalali="1405-09-15",
            publish_state="PUBLISHED",
        )
    )
    ing.set_active_version("proj_01", v1_id)

    ing.add_version(
        VersionRecord(
            version_id=v2_id,
            project_code="proj_02",
            version_number=1,
            cutoff_date_jalali="1405-09-15",
            publish_state="PUBLISHED",
        )
    )
    ing.set_active_version("proj_02", v2_id)

    ledger = get_budget_ledger()
    ledger.set_budget(p1_id, "1405-09", 5_000_000)
    ledger.set_budget(p2_id, "1405-09", 5_000_000)
    for pid, code, vid in extra_project_ids:
        ing.add_version(
            VersionRecord(
                version_id=vid,
                project_code=code,
                version_number=1,
                cutoff_date_jalali="1405-09-15",
                publish_state="PUBLISHED",
            )
        )
        ing.set_active_version(code, vid)
        ledger.set_budget(pid, "1405-09", 5_000_000)

    _seed_sample_rag_docs(v1_id, v2_id)

    record_audit_event(
        iam,
        actor_user_id=dev_users[0][0],
        action_type="SYSTEM_SEED",
        project_id=p1_id,
        metadata={"seeded_projects": 10, "seeded_users": len(dev_users)},
    )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    if settings.redis_url and not os.getenv("PYTEST_CURRENT_TEST"):
        if settings.app_env == "production":
            get_session_store(settings.redis_url)
        else:
            try:
                get_session_store(settings.redis_url)
            except Exception:
                pass
    _seed_dev_data()
    yield


app = FastAPI(
    title="BIM 4D/5D & Document AI Portal API",
    version="4.0.0",
    lifespan=lifespan,
)

app.include_router(auth_router)
app.include_router(admin_iam_router)
app.include_router(ingestion_router)
app.include_router(workspace_router)
app.include_router(analytics_router)
app.include_router(chat_router)
app.include_router(drafts_router)
app.include_router(provider_admin_router)
app.include_router(finops_router)
app.include_router(ops_router)
app.include_router(edge_auth_router)


@app.get("/api/v1/health")
def health():
    return {"status": "healthy", "version": "4.0.0"}
