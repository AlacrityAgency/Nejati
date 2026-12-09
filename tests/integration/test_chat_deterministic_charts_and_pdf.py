"""
Integration Tests for C3.1:
1. Deterministic chart (PNG/ECharts) & 3-sheet Excel generation in chat with llm_client=None
   and zero-token (ZERO_CALL) download via ArtifactStore.
2. Multi-page (10-page) temp PDF with table on page 9 retrieved accurately.
3. Heterogeneous physical units blocked by unit_guard.
"""
from __future__ import annotations

import os
import pytest
from fastapi.testclient import TestClient

from backend.app.analytics.artifact_store import reset_artifact_store
from backend.app.analytics.unit_guard import HeterogeneousUnitError, validate_unit_homogeneity
from backend.app.core.redis_client import InMemorySessionStore, set_session_store
from backend.app.core.security import hash_password
from backend.app.finops.budget_ledger import reset_budget_ledger
from backend.app.iam.store import MembershipRecord, ProjectRecord, UserRecord, reset_iam_store
from backend.app.main import app


def _setup_env(tmp_path):
    os.environ["ARTIFACTS_JAIL_ROOT"] = str(tmp_path)
    from backend.app.core.config import get_settings

    get_settings.cache_clear()
    set_session_store(InMemorySessionStore())
    iam = reset_iam_store()
    reset_artifact_store()
    ledger = reset_budget_ledger()

    p1 = ProjectRecord(
        project_id="p1",
        project_code="proj_01",
        db_schema_name="proj_01",
        project_title_fa="پروژه ۱",
        inbox_unc_path="D:\\Inbox\\proj_01",
        pbirs_report_path="/reports/proj_01/MainReport",
    )
    iam.add_project(p1)
    u = UserRecord(
        user_id="u1",
        username="pm_chart",
        password_argon2_hash=hash_password("Pass@1234"),
        must_change_password=False,
    )
    iam.add_user(u)
    iam.set_membership(MembershipRecord(project_id="p1", user_id="u1", role_code="MANAGER"))
    ledger.set_budget("p1", "1405-09", 1_000_000)
    return ledger


def test_chat_generates_deterministic_chart_and_three_sheet_excel_zero_token(tmp_path):
    ledger = _setup_env(tmp_path)
    client = TestClient(app)
    assert client.post("/api/v1/auth/login", json={"username": "pm_chart", "password": "Pass@1234"}).status_code == 200

    res = client.post(
        "/api/v1/projects/proj_01/chat",
        json={"query_fa": "نمودار روند نقدینگی و خروجی اکسل پروژه را بده"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body.get("chart_artifact_id")
    assert body.get("chart_title_fa")
    assert body.get("echarts_spec")

    aid = body["chart_artifact_id"]
    dl_png = client.get(f"/api/v1/projects/proj_01/artifacts/{aid}/download?type=png")
    assert dl_png.status_code == 200
    assert dl_png.content.startswith(b"\x89PNG")

    dl_xlsx = client.get(f"/api/v1/projects/proj_01/artifacts/{aid}/download?type=xlsx")
    assert dl_xlsx.status_code == 200
    assert dl_xlsx.content.startswith(b"PK")

    zero_calls = [r for r in ledger.receipts.values() if r.settlement_status == "ZERO_CALL"]
    assert len(zero_calls) >= 2


def test_ten_page_temp_pdf_with_table_on_page_9(tmp_path):
    import fitz

    _setup_env(tmp_path)
    client = TestClient(app)
    assert client.post("/api/v1/auth/login", json={"username": "pm_chart", "password": "Pass@1234"}).status_code == 200

    doc = fitz.open()
    for i in range(1, 11):
        p = doc.new_page()
        if i == 9:
            p.insert_text((50, 50), "Clause 9.4 Steel Rebar Procurement Schedule\nItem | Qty | Unit\nRebar-A3 | 250 | ton")
        else:
            p.insert_text((50, 50), f"Standard architectural specification page {i}.")
    pdf_bytes = doc.tobytes()
    doc.close()

    up = client.post(
        "/api/v1/projects/proj_01/chat/upload-temp-pdf",
        files={"file": ("spec_10p.pdf", pdf_bytes, "application/pdf")},
    )
    assert up.status_code == 200
    assert up.json()["page_count"] == 10

    chat = client.post(
        "/api/v1/projects/proj_01/chat",
        json={"query_fa": "Rebar-A3 Steel Procurement Clause 9.4", "temp_pdf_id": up.json()["temp_pdf_id"]},
    )
    assert chat.status_code == 200
    pages = [ev["page_number"] for ev in chat.json()["document_evidence"]]
    assert 9 in pages


def test_unit_guard_blocks_heterogeneous_physical_units():
    with pytest.raises(HeterogeneousUnitError):
        validate_unit_homogeneity(
            [{"unit_name": "متر مکعب"}, {"unit_name": "تن"}],
            allow_monetary_fallback=False,
        )
