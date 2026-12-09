import io
import uuid
import zipfile

from fastapi.testclient import TestClient

from backend.app.core.redis_client import InMemorySessionStore, set_session_store
from backend.app.core.security import hash_password
from backend.app.iam.store import UserRecord, reset_iam_store
from backend.app.main import app
from backend.app.ops.router import append_ops_log, clear_ops_logs


def test_ops_diagnostics_bundle_redacts_tokens_filenames_and_persian_docs():
    set_session_store(InMemorySessionStore())
    iam = reset_iam_store()
    clear_ops_logs()

    admin = UserRecord(
        user_id=str(uuid.uuid4()),
        username="ops_admin",
        password_argon2_hash=hash_password("AdminPass!123"),
        must_change_password=False,
        is_system_admin=True,
    )
    iam.add_user(admin)

    # Inject synthetic token, filename, and Persian document content into ops log
    append_ops_log(
        "ERROR reading Contract_Secret_Rev2.pdf with api_key=sk-proj-secret1234567890: "
        "متن محرمانه قرارداد پیمانکار درباره مبلغ جریمه تاخیر در بند پنجم"
    )

    client = TestClient(app)
    assert client.post("/api/v1/auth/login", json={"username": "ops_admin", "password": "AdminPass!123"}).status_code == 200

    r_bundle = client.get("/api/v1/admin/ops/diagnostics-bundle")
    assert r_bundle.status_code == 200

    with zipfile.ZipFile(io.BytesIO(r_bundle.content)) as zf:
        logs = zf.read("logs_redacted.txt").decode("utf-8")
        assert "sk-proj-secret1234567890" not in logs
        assert "Contract_Secret_Rev2.pdf" not in logs
        assert "متن محرمانه قرارداد پیمانکار" not in logs
        assert "[REDACTED" in logs
