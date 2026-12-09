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


def test_workspace_quarantine_blocks_cross_project_direct_link():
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
    p2 = ProjectRecord(
        project_id=str(uuid.uuid4()),
        project_code="proj_02",
        db_schema_name="proj_02",
        project_title_fa="پروژه ۰۲",
        inbox_unc_path="\\\\srv\\proj_02",
        pbirs_report_path="/reports/proj_02/Main",
    )
    store.add_project(p1)
    store.add_project(p2)

    u = UserRecord(
        user_id=str(uuid.uuid4()),
        username="dual_mgr",
        password_argon2_hash=hash_password("ManagerPass!123"),
        must_change_password=False,
    )
    store.add_user(u)
    store.set_membership(MembershipRecord(project_id=p1.project_id, user_id=u.user_id, role_code="MANAGER"))
    store.set_membership(MembershipRecord(project_id=p2.project_id, user_id=u.user_id, role_code="MANAGER"))

    client = TestClient(app)
    assert client.post("/api/v1/auth/login", json={"username": "dual_mgr", "password": "ManagerPass!123"}).status_code == 200

    # Explicitly switch to proj_01
    r_sw1 = client.post("/api/v1/workspaces/switch", json={"project_code": "proj_01"})
    assert r_sw1.status_code == 200
    assert client.get("/api/v1/projects/proj_01/summary").status_code == 200

    # Direct link to proj_02 MUST be 403 while active_project_id is proj_01
    r_cross = client.get("/api/v1/projects/proj_02/summary")
    assert r_cross.status_code == 403

    # Explicitly switch to proj_02 -> now proj_02 works and proj_01 is blocked
    r_sw2 = client.post("/api/v1/workspaces/switch", json={"project_code": "proj_02"})
    assert r_sw2.status_code == 200
    assert client.get("/api/v1/projects/proj_02/summary").status_code == 200
    assert client.get("/api/v1/projects/proj_01/summary").status_code == 403
