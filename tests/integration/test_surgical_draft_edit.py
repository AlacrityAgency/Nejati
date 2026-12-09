import uuid

from fastapi.testclient import TestClient

from backend.app.analytics.artifact_store import (
    SavedArtifactRecord,
    reset_artifact_store,
)
from backend.app.core.redis_client import InMemorySessionStore, set_session_store
from backend.app.core.security import hash_password
from backend.app.iam.store import (
    MembershipRecord,
    ProjectRecord,
    UserRecord,
    reset_iam_store,
)
from backend.app.llm.draft_service import build_purchase_request_draft
from backend.app.main import app


def test_surgical_draft_edit_preserves_rest_of_long_draft():
    set_session_store(InMemorySessionStore())
    iam = reset_iam_store()
    astore = reset_artifact_store()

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

    base_draft = build_purchase_request_draft(
        item_title_fa="میلگرد A3",
        activity_uid="A-101",
        required_qty=120.0,
        unit_name="تن",
        evidence_ref="Letter_Rebar.pdf (بند ۳)",
        missing_pr_fields=["کد مرکز هزینه"],
    )
    long_body = base_draft + "\n\n" + ("توضیحات فنی تکمیلی پروژه ساختمانی. " * 200) + "\nتاریخ تحویل: ۱۵ آبان ۱۴۰۵"

    astore.save(
        SavedArtifactRecord(
            artifact_id="draft_1",
            project_code="proj_01",
            version_id="v1",
            created_by=u1.user_id,
            data_domain="PROCUREMENT",
            artifact_type="PURCHASE_REQ_DRAFT",
            title_fa="پیش‌نویس خرید میلگرد",
            applied_filters_json={},
            source_citations_json=[],
            editable_markdown_body=long_body,
            missing_pr_fields=["کد مرکز هزینه"],
        )
    )

    client = TestClient(app)
    assert client.post("/api/v1/auth/login", json={"username": "mgr", "password": "ManagerPass!123"}).status_code == 200

    patch = (
        "<flux-edit>\n"
        "<<<<<<< SEARCH\n"
        "تاریخ تحویل: ۱۵ آبان ۱۴۰۵\n"
        "=======\n"
        "تاریخ تحویل: ۳۰ آذر ۱۴۰۵\n"
        ">>>>>>> REPLACE\n"
        "</flux-edit>"
    )
    res = client.post(
        "/api/v1/projects/proj_01/artifacts/draft_1/surgical-edit",
        json={"instruction_fa": "فقط تاریخ تحویل را به ۳۰ آذر تغییر بده", "flux_edit_patch": patch},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["patches_applied"] == 1
    assert body["tokens_saved_est"] > 500
    assert "تاریخ تحویل: ۳۰ آذر ۱۴۰۵" in body["editable_markdown_body"]
    assert "اطلاعات ناقص نیازمند تکمیل" in body["editable_markdown_body"]
    assert "جهت بررسی و تأیید انسانی؛ فاقد اعتبار حقوقی خودکار" in body["editable_markdown_body"]
