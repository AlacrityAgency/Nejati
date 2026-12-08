from fastapi.testclient import TestClient

from backend.app.core.security import hash_password
from backend.app.iam.store import MembershipRecord, ProjectRecord, UserRecord, get_iam_store
from backend.app.main import app


def _setup_user_and_projects():
    store = get_iam_store()
    store.projects_by_id.clear()
    store.projects_by_code.clear()
    store.users_by_id.clear()
    store.users_by_name.clear()
    store.memberships.clear()

    p1 = ProjectRecord(
        project_id="p1",
        project_code="proj_01",
        db_schema_name="proj_01",
        project_title_fa="پروژه ۰۱",
        inbox_unc_path="D:\\Inbox\\proj_01",
        pbirs_report_path="/reports/proj_01/MainReport",
    )
    p2 = ProjectRecord(
        project_id="p2",
        project_code="proj_02",
        db_schema_name="proj_02",
        project_title_fa="پروژه ۰۲",
        inbox_unc_path="D:\\Inbox\\proj_02",
        pbirs_report_path="/reports/proj_02/MainReport",
    )
    store.add_project(p1)
    store.add_project(p2)

    u = UserRecord(
        user_id="u1",
        username="pm_user",
        password_argon2_hash=hash_password("Pass1234!"),
        must_change_password=False,
        is_system_admin=False,
        is_active=True,
    )
    store.add_user(u)
    store.set_membership(MembershipRecord(project_id="p1", user_id="u1", role_code="MANAGER"))


def test_chat_api_and_temp_pdf_quarantine():
    _setup_user_and_projects()
    client = TestClient(app)

    res = client.post("/api/v1/auth/login", json={"username": "pm_user", "password": "Pass1234!"})
    assert res.status_code == 200

    # 1. Upload temporary PDF in proj_01
    up = client.post(
        "/api/v1/projects/proj_01/chat/upload-temp-pdf",
        files={"file": ("addendum.pdf", b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF", "application/pdf")},
    )
    assert up.status_code == 200
    up_data = up.json()
    assert up_data["temp_session_only"] is True
    assert up_data["file_name"] == "addendum.pdf"
    temp_pdf_id = up_data["temp_pdf_id"]

    # 2. Ask chat question referencing temp_pdf_id
    chat = client.post(
        "/api/v1/projects/proj_01/chat",
        json={"query_fa": "وضعیت تاخیر فاز ۲ چیست؟", "temp_pdf_id": temp_pdf_id},
    )
    assert chat.status_code == 200
    body = chat.json()
    assert body["temp_pdf_used"] is True
    assert "calculated_numbers" in body
    assert "document_evidence" in body
    assert "analytical_summary_or_draft" in body
    assert body["document_evidence"][0]["doc_version_label"] == "فایل موقت نشست"

    # 3. Cross-project access to proj_02 must be 403 FORBIDDEN
    forbidden = client.post(
        "/api/v1/projects/proj_02/chat",
        json={"query_fa": "تست دسترسی غیرمجاز"},
    )
    assert forbidden.status_code == 403

