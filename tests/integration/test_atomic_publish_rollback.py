import uuid

import pytest

from backend.app.iam.store import ProjectRecord
from backend.app.ingestion.pbirs_client import PbirsClient, PbirsRefreshError
from backend.app.ingestion.publisher import (
    VersionRecord,
    publish_version,
    reset_ingestion_store,
    rollback_version,
)


def test_atomic_publish_failure_and_rollback():
    store = reset_ingestion_store()
    pbirs = PbirsClient(mock_mode=True)
    proj = ProjectRecord(
        project_id=str(uuid.uuid4()),
        project_code="proj_01",
        db_schema_name="proj_01",
        project_title_fa="پروژه ۰۱",
        inbox_unc_path="\\\\srv\\proj_01",
        pbirs_report_path="/reports/proj_01/Main",
    )

    # V1: healthy publish
    v1 = VersionRecord(version_id=str(uuid.uuid4()), project_code="proj_01", version_number=1, cutoff_date_jalali="1405-09-01", publish_state="VALIDATED")
    store.add_version(v1)
    publish_version(store, pbirs, "proj_01", v1.version_id, proj.pbirs_report_path, iam_project=proj)
    assert store.active_version_by_project["proj_01"] == v1.version_id
    assert proj.active_version_id == v1.version_id

    # Scenario 1: Defective file (validation errors) cannot replace V1
    v2_bad = VersionRecord(
        version_id=str(uuid.uuid4()),
        project_code="proj_01",
        version_number=2,
        cutoff_date_jalali="1405-09-08",
        publish_state="STAGING",
        validation_errors_json=[{"file_name": "cost_5d.xlsx", "row_number": 14}],
    )
    store.add_version(v2_bad)
    with pytest.raises(ValueError):
        publish_version(store, pbirs, "proj_01", v2_bad.version_id, proj.pbirs_report_path, iam_project=proj)
    assert store.active_version_by_project["proj_01"] == v1.version_id

    # Scenario 2: PBIRS Refresh failure sets FAILED and preserves V1
    v3_pbirs_fail = VersionRecord(
        version_id=str(uuid.uuid4()),
        project_code="proj_01",
        version_number=3,
        cutoff_date_jalali="1405-09-15",
        publish_state="VALIDATED",
    )
    store.add_version(v3_pbirs_fail)
    pbirs.inject_failure = True
    with pytest.raises(PbirsRefreshError):
        publish_version(store, pbirs, "proj_01", v3_pbirs_fail.version_id, proj.pbirs_report_path, iam_project=proj)
    assert v3_pbirs_fail.publish_state == "FAILED"
    assert store.active_version_by_project["proj_01"] == v1.version_id
    pbirs.inject_failure = False

    # Scenario 3: V4 publishes, then Rollback restores V1 immediately
    v4 = VersionRecord(
        version_id=str(uuid.uuid4()),
        project_code="proj_01",
        version_number=4,
        cutoff_date_jalali="1405-09-22",
        publish_state="VALIDATED",
    )
    store.add_version(v4)
    publish_version(store, pbirs, "proj_01", v4.version_id, proj.pbirs_report_path, iam_project=proj)
    assert store.active_version_by_project["proj_01"] == v4.version_id

    rolled = rollback_version(store, pbirs, "proj_01", report_path=proj.pbirs_report_path, iam_project=proj)
    assert rolled.version_id == v1.version_id
    assert store.active_version_by_project["proj_01"] == v1.version_id
    assert v4.publish_state == "ROLLED_BACK"


def test_viewer_cannot_publish_or_rollback_version():
    from fastapi.testclient import TestClient

    from backend.app.core.redis_client import InMemorySessionStore, set_session_store
    from backend.app.core.security import hash_password
    from backend.app.iam.store import MembershipRecord, UserRecord, reset_iam_store
    from backend.app.main import app

    set_session_store(InMemorySessionStore())
    iam = reset_iam_store()
    ing = reset_ingestion_store()

    pid = str(uuid.uuid4())
    iam.add_project(
        ProjectRecord(
            project_id=pid,
            project_code="proj_01",
            db_schema_name="proj_01",
            project_title_fa="پروژه ۱",
            inbox_unc_path="\\\\srv\\proj_01",
            pbirs_report_path="/reports/proj_01/Main",
        )
    )
    viewer_id = str(uuid.uuid4())
    op_id = str(uuid.uuid4())
    iam.add_user(UserRecord(user_id=viewer_id, username="viewer1", password_argon2_hash=hash_password("Pass@1234"), must_change_password=False))
    iam.add_user(UserRecord(user_id=op_id, username="op1", password_argon2_hash=hash_password("Pass@1234"), must_change_password=False))
    iam.set_membership(MembershipRecord(project_id=pid, user_id=viewer_id, role_code="VIEWER"))
    iam.set_membership(MembershipRecord(project_id=pid, user_id=op_id, role_code="OPERATOR"))

    vid = str(uuid.uuid4())
    ing.add_version(VersionRecord(version_id=vid, project_code="proj_01", version_number=1, cutoff_date_jalali="1405-09-15", publish_state="VALIDATED"))

    c_view = TestClient(app)
    assert c_view.post("/api/v1/auth/login", json={"username": "viewer1", "password": "Pass@1234"}).status_code == 200
    assert c_view.post(f"/api/v1/projects/proj_01/versions/{vid}/publish").status_code == 403
    assert c_view.post(f"/api/v1/projects/proj_01/versions/{vid}/rollback").status_code == 403

    c_op = TestClient(app)
    assert c_op.post("/api/v1/auth/login", json={"username": "op1", "password": "Pass@1234"}).status_code == 200
    assert c_op.post(f"/api/v1/projects/proj_01/versions/{vid}/publish").status_code == 200
