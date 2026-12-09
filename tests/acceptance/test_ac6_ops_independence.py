import io
import uuid
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.core.redis_client import InMemorySessionStore, set_session_store
from backend.app.core.security import hash_password
from backend.app.iam.store import UserRecord, reset_iam_store
from backend.app.main import app
from backend.app.ops.router import append_ops_log, clear_ops_logs


def test_ac6_ops_independence_and_redacted_diagnostics():
    set_session_store(InMemorySessionStore())
    iam = reset_iam_store()
    clear_ops_logs()

    admin = UserRecord(user_id=str(uuid.uuid4()), username="ac6_admin", password_argon2_hash=hash_password("AdminPass!123"), must_change_password=False, is_system_admin=True)
    iam.add_user(admin)
    append_ops_log("ERROR token=eyJhbGciOiJIUzI1NiJ9.payload.sig")

    client = TestClient(app)
    assert client.post("/api/v1/auth/login", json={"username": "ac6_admin", "password": "AdminPass!123"}).status_code == 200

    assert client.get("/api/v1/admin/ops/health").status_code == 200
    assert client.post("/api/v1/admin/ops/backup-trigger").status_code == 200

    r_diag = client.get("/api/v1/admin/ops/diagnostics-bundle")
    assert r_diag.status_code == 200
    with zipfile.ZipFile(io.BytesIO(r_diag.content)) as zf:
        logs = zf.read("logs_redacted.txt").decode("utf-8")
        assert "eyJhbGciOiJIUzI1NiJ9" not in logs

    # Verify two-mode uninstall.ps1 exists with KeepData default & DELETE guard
    uninstall_ps1 = (Path(__file__).resolve().parents[2] / "scripts" / "uninstall.ps1").read_text(encoding="utf-8")
    assert 'Mode = "KeepData"' in uninstall_ps1
    assert '"DELETE"' in uninstall_ps1
