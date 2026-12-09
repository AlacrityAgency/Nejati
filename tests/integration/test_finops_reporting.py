import io
import uuid

import openpyxl
from fastapi.testclient import TestClient

from backend.app.core.redis_client import InMemorySessionStore, set_session_store
from backend.app.core.security import hash_password
from backend.app.finops.budget_ledger import reset_budget_ledger
from backend.app.iam.store import UserRecord, reset_iam_store
from backend.app.main import app


def test_finops_reporting_math_and_xlsx_export():
    set_session_store(InMemorySessionStore())
    iam = reset_iam_store()
    ledger = reset_budget_ledger()

    admin = UserRecord(
        user_id=str(uuid.uuid4()),
        username="finops_admin",
        password_argon2_hash=hash_password("AdminPass!123"),
        must_change_password=False,
        is_system_admin=True,
    )
    iam.add_user(admin)
    ledger.set_budget("proj_01", "1405-09", cap_micros=500_000)

    # Settled call: raw_baseline=1000, actual_in=250 (75% input reduction)
    r1 = ledger.reserve_call(
        "proj_01", "1405-09", admin.user_id,
        estimated_max_micros=10_000,
        rate_in_micros_per_1k=1000,
        rate_out_micros_per_1k=2000,
        raw_baseline_in_local=1000,
        flux_rendered_in_local=250,
        full_rewrite_out_est=500,
    )
    ledger.settle_call(r1.receipt_id, provider_in_tokens=250, provider_out_tokens=100, ttft_ms=300, total_latency_ms=700)

    # HELD_UNKNOWN call: MUST NOT pollute settled reduction percentage
    r2 = ledger.reserve_call(
        "proj_01", "1405-09", admin.user_id,
        estimated_max_micros=20_000,
        raw_baseline_in_local=5000,
    )
    ledger.mark_unknown(r2.receipt_id)

    # Zero-token artifact open
    ledger.record_zero_call("proj_01", "1405-09", admin.user_id, saved_artifact_tokens=1200)

    client = TestClient(app)
    assert client.post("/api/v1/auth/login", json={"username": "finops_admin", "password": "AdminPass!123"}).status_code == 200

    res = client.get("/api/v1/admin/finops/summary?project_id=proj_01&period_key=1405-09")
    assert res.status_code == 200
    item = res.json()["items"][0]

    assert item["input_reduction_pct"] == 75.0
    assert item["held_unknown_micros"] == 20_000
    assert item["held_unknown_count"] == 1
    assert item["calls_zero_token_artifact_open"] == 1
    assert item["saved_artifact_tokens_zero_call"] == 1200

    # XLSX export
    xlsx_resp = client.get("/api/v1/admin/finops/export?format=xlsx&project_id=proj_01&period_key=1405-09")
    assert xlsx_resp.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(xlsx_resp.content))
    ws = wb["FinOps_Summary"]
    assert ws.max_row == 2
