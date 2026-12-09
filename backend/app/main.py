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
from backend.app.core.security import hash_password
from backend.app.edge_auth.router import router as edge_auth_router
from backend.app.finops.budget_ledger import get_budget_ledger
from backend.app.finops.provider_admin_router import router as provider_admin_router
from backend.app.finops.router import router as finops_router
from backend.app.iam.admin_router import router as admin_iam_router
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

def _seed_dev_data() -> None:
    if os.getenv("PYTEST_CURRENT_TEST") or get_settings().app_env != "development":
        return
    iam = get_iam_store()
    if iam.get_user_by_username("admin") is not None:
        return

    p1_id = str(uuid.UUID("00000000-0000-0000-0000-000000000101"))
    p2_id = str(uuid.UUID("00000000-0000-0000-0000-000000000102"))
    iam.add_project(
        ProjectRecord(
            project_id=p1_id,
            project_code="proj_01",
            db_schema_name="proj_01",
            project_title_fa="پروژه برج مسکونی پارس",
            inbox_unc_path="\\\\nas\\bim\\proj_01\\Inbox",
            pbirs_report_path="/reports/proj_01/MainReport",
        )
    )
    iam.add_project(
        ProjectRecord(
            project_id=p2_id,
            project_code="proj_02",
            db_schema_name="proj_02",
            project_title_fa="پروژه مجتمع اداری سپهر",
            inbox_unc_path="\\\\nas\\bim\\proj_02\\Inbox",
            pbirs_report_path="/reports/proj_02/MainReport",
        )
    )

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
    v1_id = str(uuid.UUID("00000000-0000-0000-0000-000000001001"))
    ing.add_version(
        VersionRecord(
            version_id=v1_id,
            project_code="proj_01",
            version_number=1,
            cutoff_date_jalali="1405-09-15",
            publish_state="VALIDATED",
        )
    )
    get_budget_ledger().set_budget(p1_id, "1405-09", 5_000_000)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _seed_dev_data()
    yield


app = FastAPI(
    title="BIM 4D/5D & Document AI Portal API",
    version="4.0.0",
    lifespan=lifespan,
)

app.include_router(auth_router)
app.include_router(admin_iam_router)
app.include_router(workspace_router)
app.include_router(ingestion_router)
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
