import time
import uuid

from fastapi.testclient import TestClient

from backend.app.core.redis_client import InMemorySessionStore, set_session_store
from backend.app.core.security import hash_password
from backend.app.iam.store import (
    ProjectRecord,
    UserRecord,
    reset_iam_store,
)
from backend.app.main import app


def test_instant_session_revocation_on_disable():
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

    admin = UserRecord(
        user_id=str(uuid.uuid4()),
        username="sysadmin",
        password_argon2_hash=hash_password("AdminPass!999"),
        must_change_password=False,
        is_system_admin=True,
    )
    store.add_user(admin)

    user_client = TestClient(app)
    admin_client = TestClient(app)

    # Admin logs in & creates user with one-time temp password
    assert admin_client.post("/api/v1/auth/login", json={"username": "sysadmin", "password": "AdminPass!999"}).status_code == 200
    r_create = admin_client.post("/api/v1/admin/users", json={"username": "reza_op", "is_system_admin": False})
    assert r_create.status_code == 201
    uid = r_create.json()["user_id"]
    temp_pw = r_create.json()["one_time_temp_password"]

    # Assign membership
    r_mem = admin_client.put(
        f"/api/v1/admin/users/{uid}/memberships",
        json={"memberships": [{"project_id": p1.project_id, "role_code": "OPERATOR"}]},
    )
    assert r_mem.status_code == 200

    # User logs in & changes password
    assert user_client.post("/api/v1/auth/login", json={"username": "reza_op", "password": temp_pw}).status_code == 200
    assert user_client.post(
        "/api/v1/auth/change-password",
        json={"current_password": temp_pw, "new_password": "RezaNewPass!789"},
    ).status_code == 200
    assert user_client.get("/api/v1/projects/proj_01/summary").status_code == 200

    # Admin disables user -> immediate revocation in < 1s
    t0 = time.perf_counter()
    r_dis = admin_client.post(f"/api/v1/admin/users/{uid}/disable")
    assert r_dis.status_code == 200
    assert r_dis.json()["revoked_sessions"] >= 1

    # User's next request with existing cookie MUST immediately fail with 401
    r_after = user_client.get("/api/v1/projects/proj_01/summary")
    elapsed = time.perf_counter() - t0
    assert r_after.status_code == 401
    assert elapsed < 1.0
