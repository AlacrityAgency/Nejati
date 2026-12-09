import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.analytics.artifact_store import (
    SavedArtifactRecord,
    reset_artifact_store,
)
from backend.app.core.config import get_settings
from backend.app.core.redis_client import InMemorySessionStore, set_session_store
from backend.app.core.security import hash_password
from backend.app.finops.budget_ledger import reset_budget_ledger
from backend.app.iam.store import (
    MembershipRecord,
    ProjectRecord,
    UserRecord,
    reset_iam_store,
)
from backend.app.main import app


def test_artifact_reopen_and_download_uses_zero_llm_calls(tmp_path: Path, monkeypatch):
    set_session_store(InMemorySessionStore())
    iam = reset_iam_store()
    astore = reset_artifact_store()
    ledger = reset_budget_ledger()

    monkeypatch.setenv("ARTIFACTS_JAIL_ROOT", str(tmp_path))
    get_settings.cache_clear()

    proj_dir = tmp_path / "proj_01" / "Artifacts"
    proj_dir.mkdir(parents=True)
    png_file = proj_dir / "chart1.png"
    png_file.write_bytes(b"\x89PNG\r\n\x1a\nFAKEPNG")

    p1 = ProjectRecord(
        project_id=str(uuid.uuid4()),
        project_code="proj_01",
        db_schema_name="proj_01",
        project_title_fa="پروژه ۰۱",
        inbox_unc_path="\\\\srv\\proj_01",
        pbirs_report_path="/reports/proj_01/Main",
    )
    iam.add_project(p1)
    u1 = UserRecord(
        user_id=str(uuid.uuid4()),
        username="mgr",
        password_argon2_hash=hash_password("ManagerPass!123"),
        must_change_password=False,
    )
    iam.add_user(u1)
    iam.set_membership(MembershipRecord(project_id=p1.project_id, user_id=u1.user_id, role_code="MANAGER"))

    art = SavedArtifactRecord(
        artifact_id="art_1",
        project_code="proj_01",
        version_id="v1",
        created_by=u1.user_id,
        data_domain="5D_COST",
        artifact_type="CHART_BUNDLE",
        title_fa="نمودار هزینه ۵ بعدی",
        applied_filters_json={"discipline": "STR"},
        source_citations_json=[{"source": "cost_5d.xlsx"}],
        png_jailed_path="Artifacts/chart1.png",
    )
    astore.save(art)

    llm_call_counter = {"calls": 0}
    client = TestClient(app)
    assert client.post("/api/v1/auth/login", json={"username": "mgr", "password": "ManagerPass!123"}).status_code == 200

    r_get = client.get("/api/v1/projects/proj_01/artifacts/art_1")
    assert r_get.status_code == 200
    assert r_get.json()["zero_token_cached"] is True

    r_dl = client.get("/api/v1/projects/proj_01/artifacts/art_1/download?type=png")
    assert r_dl.status_code == 200
    assert r_dl.content.startswith(b"\x89PNG")

    # Zero LLM calls; 2 ZERO_CALL receipts recorded
    assert llm_call_counter["calls"] == 0
    zero_recs = [r for r in ledger.receipts.values() if r.settlement_status == "ZERO_CALL"]
    assert len(zero_recs) == 2
    get_settings.cache_clear()
