import uuid

from fastapi.testclient import TestClient

from backend.app.core.config import get_settings
from backend.app.core.redis_client import InMemorySessionStore, set_session_store
from backend.app.core.security import hash_password, verify_pbirs_signature
from backend.app.iam.store import (
    MembershipRecord,
    ProjectRecord,
    UserRecord,
    reset_iam_store,
)
from backend.app.main import app


def test_edge_auth_for_pbirs_and_speckle():
    set_session_store(InMemorySessionStore())
    store = reset_iam_store()

    p1 = ProjectRecord(
        project_id=str(uuid.uuid4()),
        project_code="proj_01",
        db_schema_name="proj_01",
        project_title_fa="پروژه ۰۱",
        inbox_unc_path="\\\\srv\\proj_01",
        pbirs_report_path="/reports/proj_01/Main",
        speckle_project_id="spk_01",
    )
    p2 = ProjectRecord(
        project_id=str(uuid.uuid4()),
        project_code="proj_02",
        db_schema_name="proj_02",
        project_title_fa="پروژه ۰۲",
        inbox_unc_path="\\\\srv\\proj_02",
        pbirs_report_path="/reports/proj_02/Main",
        speckle_project_id="spk_02",
    )
    store.add_project(p1)
    store.add_project(p2)

    u = UserRecord(
        user_id=str(uuid.uuid4()),
        username="viewer_01",
        password_argon2_hash=hash_password("ViewerPass!123"),
        must_change_password=False,
    )
    store.add_user(u)
    store.set_membership(
        MembershipRecord(
            project_id=p1.project_id,
            user_id=u.user_id,
            role_code="VIEWER",
            allowed_domains=["4D_PLANNING"],
        )
    )

    client = TestClient(app)
    # Unauthenticated -> 401
    assert client.get("/internal/auth/verify", headers={"X-Forwarded-Uri": "/reports/proj_01/Main"}).status_code == 401

    assert client.post("/api/v1/auth/login", json={"username": "viewer_01", "password": "ViewerPass!123"}).status_code == 200

    # Authorized PBIRS report -> 200 with HMAC-signed headers
    r_ok = client.get("/internal/auth/verify", headers={"X-Forwarded-Uri": "/reports/proj_01/Main"})
    assert r_ok.status_code == 200
    assert r_ok.headers["X-BIM-User"] == "viewer_01"
    assert r_ok.headers["X-BIM-Domains"] == "4D_PLANNING"
    assert verify_pbirs_signature(
        r_ok.headers["X-BIM-User"],
        r_ok.headers["X-BIM-Ts"],
        r_ok.headers["X-BIM-Sig"],
        get_settings().pbirs_sso_shared_secret,
    )

    # Authorized Speckle stream -> 200
    assert client.get("/internal/auth/verify", headers={"X-Forwarded-Uri": "/speckle/projects/spk_01/models"}).status_code == 200

    # Unauthorized proj_02 report or spk_02 stream -> 403
    assert client.get("/internal/auth/verify", headers={"X-Forwarded-Uri": "/reports/proj_02/Main"}).status_code == 403
    assert client.get("/internal/auth/verify", headers={"X-Forwarded-Uri": "/speckle/projects/spk_02/models"}).status_code == 403
