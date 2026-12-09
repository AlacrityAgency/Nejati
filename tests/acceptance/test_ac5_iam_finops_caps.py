import uuid

import pytest
from fastapi.testclient import TestClient

from backend.app.core.redis_client import InMemorySessionStore, set_session_store
from backend.app.core.security import hash_password
from backend.app.finops.budget_ledger import (
    ProjectBudgetExceededError,
    reset_budget_ledger,
)
from backend.app.iam.store import (
    ProjectRecord,
    UserRecord,
    reset_iam_store,
)
from backend.app.main import app


def test_ac5_iam_instant_revocation_and_independent_project_caps():
    set_session_store(InMemorySessionStore())
    iam = reset_iam_store()
    ledger = reset_budget_ledger()

    p1 = ProjectRecord(project_id=str(uuid.uuid4()), project_code="proj_01", db_schema_name="proj_01", project_title_fa="پ۱", inbox_unc_path="x", pbirs_report_path="/reports/proj_01/M")
    p2 = ProjectRecord(project_id=str(uuid.uuid4()), project_code="proj_02", db_schema_name="proj_02", project_title_fa="پ۲", inbox_unc_path="y", pbirs_report_path="/reports/proj_02/M")
    iam.add_project(p1)
    iam.add_project(p2)

    admin = UserRecord(user_id=str(uuid.uuid4()), username="admin", password_argon2_hash=hash_password("AdminPass!123"), must_change_password=False, is_system_admin=True)
    iam.add_user(admin)

    admin_c = TestClient(app)
    user_c = TestClient(app)
    assert admin_c.post("/api/v1/auth/login", json={"username": "admin", "password": "AdminPass!123"}).status_code == 200

    cr = admin_c.post("/api/v1/admin/users", json={"username": "u_ac5", "is_system_admin": False}).json()
    uid, temp_pw = cr["user_id"], cr["one_time_temp_password"]
    admin_c.put(f"/api/v1/admin/users/{uid}/memberships", json={"memberships": [{"project_id": p1.project_id, "role_code": "OPERATOR"}]})

    assert user_c.post("/api/v1/auth/login", json={"username": "u_ac5", "password": temp_pw}).status_code == 200
    assert user_c.post("/api/v1/auth/change-password", json={"current_password": temp_pw, "new_password": "NewPass!789"}).status_code == 200
    assert user_c.get("/api/v1/projects/proj_01/summary").status_code == 200

    # Instant disable
    admin_c.post(f"/api/v1/admin/users/{uid}/disable")
    assert user_c.get("/api/v1/projects/proj_01/summary").status_code == 401

    # Independent project caps
    ledger.set_budget("proj_01", "1405-09", cap_micros=5000)
    ledger.set_budget("proj_02", "1405-09", cap_micros=5000)
    r1 = ledger.reserve_call("proj_01", "1405-09", uid, estimated_max_micros=5000)
    ledger.settle_call(r1.receipt_id, 5000, 0, 100, 200)
    with pytest.raises(ProjectBudgetExceededError):
        ledger.reserve_call("proj_01", "1405-09", uid, estimated_max_micros=1000)

    # proj_02 remains unaffected
    r2 = ledger.reserve_call("proj_02", "1405-09", uid, estimated_max_micros=1000)
    assert r2.settlement_status == "RESERVED"
