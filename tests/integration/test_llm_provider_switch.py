import json
import uuid
import httpx
import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import get_settings
from backend.app.core.redis_client import InMemorySessionStore, set_session_store
from backend.app.core.security import hash_password
from backend.app.finops.provider_admin_router import get_provider_store, reset_provider_store
from backend.app.iam.store import UserRecord, reset_iam_store
from backend.app.llm.adapter import IranianLLMClient, LLMProviderUnavailableError
from backend.app.main import app


def test_runtime_provider_switch_and_offline_resilience():
    set_session_store(InMemorySessionStore())
    iam = reset_iam_store()
    pstore = reset_provider_store()

    admin = UserRecord(
        user_id=str(uuid.uuid4()),
        username="admin",
        password_argon2_hash=hash_password("AdminPass!123"),
        must_change_password=False,
        is_system_admin=True,
    )
    iam.add_user(admin)
    client = TestClient(app)
    assert client.post("/api/v1/auth/login", json={"username": "admin", "password": "AdminPass!123"}).status_code == 200

    # Add two Iranian providers
    assert client.post(
        "/api/v1/admin/llm-providers",
        json={
            "provider_code": "iran_p1",
            "display_name_fa": "ارائه‌دهنده اول",
            "base_url": "https://llm1.local/v1",
            "api_key": "sk-p1-secret-key-12345",
            "fast_model_name": "qwen-14b",
            "primary_model_name": "qwen-72b",
            "is_active": True,
        },
    ).status_code == 201

    assert client.post(
        "/api/v1/admin/llm-providers",
        json={
            "provider_code": "iran_p2",
            "display_name_fa": "ارائه‌دهنده دوم",
            "base_url": "https://llm2.local/v1",
            "api_key": "sk-p2-secret-key-67890",
            "fast_model_name": "llama-8b",
            "primary_model_name": "llama-70b",
            "is_active": False,
        },
    ).status_code == 201

    # Keys must NEVER be returned in GET
    listed = client.get("/api/v1/admin/llm-providers").json()
    assert len(listed) == 2
    assert "sk-p1-secret-key-12345" not in json.dumps(listed)

    # Switch active provider at runtime
    assert client.put("/api/v1/admin/llm-providers/iran_p2/activate").status_code == 200
    active = pstore.get_active()
    assert active is not None and active.provider_code == "iran_p2"

    # Mock transport returning valid response for active provider
    def ok_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": "پاسخ"}}], "usage": {"prompt_tokens": 10, "completion_tokens": 5}})

    llm_ok = IranianLLMClient(active, get_settings().provider_key_enc_secret, transport=httpx.MockTransport(ok_handler))
    res = llm_ok.chat_completion([{"role": "user", "content": "سلام"}])
    assert res["usage"]["prompt_tokens"] == 10

    # Simulate total LLM outage -> clean LLMProviderUnavailableError while portal health stays 200
    def fail_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Connection refused")

    llm_down = IranianLLMClient(active, get_settings().provider_key_enc_secret, transport=httpx.MockTransport(fail_handler))
    with pytest.raises(LLMProviderUnavailableError):
        llm_down.chat_completion([{"role": "user", "content": "سلام"}])

    assert client.get("/api/v1/health").status_code == 200
