import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.core.redis_client import InMemorySessionStore, set_session_store
from backend.app.core.security import hash_password
from backend.app.iam.store import (
    MembershipRecord,
    ProjectRecord,
    UserRecord,
    reset_iam_store,
)
from backend.app.main import app
from backend.app.rag.retriever import HybridRetriever
from tests.synthetic_data_gen.generate_dataset import generate_project_dataset
from workers.tasks_ocr_rag import InMemoryRagStore, index_document_incremental


def test_ac1_ten_spaces_quarantine_and_same_named_doc_isolation(tmp_path: Path):
    set_session_store(InMemorySessionStore())
    iam = reset_iam_store()
    rag = InMemoryRagStore()

    projects: list[ProjectRecord] = []
    for i in range(1, 11):
        code = f"proj_{i:02d}"
        p = ProjectRecord(
            project_id=str(uuid.uuid4()),
            project_code=code,
            db_schema_name=code,
            project_title_fa=f"پروژه {i:02d}",
            inbox_unc_path=f"\\\\srv\\{code}\\Inbox",
            pbirs_report_path=f"/reports/{code}/Main",
            speckle_project_id=f"spk_{i:02d}",
        )
        iam.add_project(p)
        projects.append(p)
        ds_dir = generate_project_dataset(tmp_path, i, scale_gb=0.0)
        contract_pdf = ds_dir / "Contract_Main.pdf"
        index_document_incremental(
            rag,
            version_id=f"v_{code}",
            file_path=contract_pdf,
            doc_canonical_key="contract_main",
            native_pages_override=[contract_pdf.read_text(encoding="utf-8")],
        )

    user = UserRecord(
        user_id=str(uuid.uuid4()),
        username="ac1_user",
        password_argon2_hash=hash_password("Ac1Pass!123"),
        must_change_password=False,
    )
    iam.add_user(user)
    iam.set_membership(MembershipRecord(project_id=projects[0].project_id, user_id=user.user_id, role_code="MANAGER"))

    client = TestClient(app)
    assert client.post("/api/v1/auth/login", json={"username": "ac1_user", "password": "Ac1Pass!123"}).status_code == 200

    # proj_01 works, direct links to proj_02..proj_10 and Speckle spk_02..spk_10 are blocked (403)
    assert client.get("/api/v1/projects/proj_01/summary").status_code == 200
    for i in range(2, 11):
        assert client.get(f"/api/v1/projects/proj_{i:02d}/summary").status_code == 403
        assert client.get("/internal/auth/verify", headers={"X-Forwarded-Uri": f"/reports/proj_{i:02d}/Main"}).status_code == 403
        assert client.get("/internal/auth/verify", headers={"X-Forwarded-Uri": f"/speckle/projects/spk_{i:02d}/models"}).status_code == 403

    # Same-named Contract_Main.pdf in proj_01 vs proj_02 never cross-contaminates
    ret = HybridRetriever(rag)
    hits_p1 = ret.search("proj_01", "v_proj_01", ["CONTRACTS_DOCS"], "قرارداد اصلی مبلغ کل", top_k=5)
    assert len(hits_p1) == 1
    assert "1000000000" in hits_p1[0]["chunk_text_clean"]
    assert "2000000000" not in hits_p1[0]["chunk_text_clean"]
