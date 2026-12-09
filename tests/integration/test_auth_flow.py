import uuid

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


def _setup_env():
    set_session_store(InMemorySessionStore())
    store = reset_iam_store()
    p1 = ProjectRecord(
        project_id=str(uuid.uuid4()),
        project_code="proj_01",
        db_schema_name="proj_01",
        project_title_fa="پروژه ۰۱",
        inbox_unc_path="\\\\srv\\proj_01",
        pbirs_report_path="/reports/proj_01/Main",
    )
    store.add_project(p1)
    u1 = UserRecord(
        user_id=str(uuid.uuid4()),
        username="ali_mgr",
        password_argon2_hash=hash_password("TempPass!123"),
        must_change_password=True,
        is_system_admin=False,
    )
    store.add_user(u1)
    store.set_membership(
        MembershipRecord(
            project_id=p1.project_id,
            user_id=u1.user_id,
            role_code="MANAGER",
            granted_by=u1.user_id,
        )
    )
    return store, p1, u1


def test_login_temp_password_blocks_project_until_changed():
    _setup_env()
    client = TestClient(app)

    # 1. Login with temporary password
    r = client.post("/api/v1/auth/login", json={"username": "ali_mgr", "password": "TempPass!123"})
    assert r.status_code == 200
    assert r.json()["must_change_password"] is True

    # 2. Accessing project endpoint before changing password must return 403 PASSWORD_CHANGE_REQUIRED
    r_proj = client.get("/api/v1/projects/proj_01/summary")
    assert r_proj.status_code == 403
    assert r_proj.json()["detail"] == "PASSWORD_CHANGE_REQUIRED"

    # 3. Change password
    r_chg = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "TempPass!123", "new_password": "StrongNewPass!456"},
    )
    assert r_chg.status_code == 200
    assert r_chg.json()["must_change_password"] is False

    # 4. Now project endpoint succeeds
    r_proj_ok = client.get("/api/v1/projects/proj_01/summary")
    assert r_proj_ok.status_code == 200
    assert r_proj_ok.json()["project_code"] == "proj_01"
