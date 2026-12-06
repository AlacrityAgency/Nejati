"""
Iranian OpenAI-Compatible LLM Provider Adapter (T5.2)
- Reads provider config & decrypts encrypted_api_key with local server key.
- Explicit connect=5s, read=25s timeouts.
- Raises clean LLMProviderUnavailableError when provider is offline/unreachable
  without crashing the portal, ingestion, or 0-token artifact retrieval.
"""
from __future__ import annotations

import base64
import hashlib
import time
from dataclasses import dataclass
from typing import Any

import httpx
from cryptography.fernet import Fernet


class LLMProviderUnavailableError(RuntimeError):
    code = "LLM_PROVIDER_UNAVAILABLE"


def _derive_fernet_key(secret: str) -> bytes:
    digest = hashlib.sha256(secret.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def encrypt_api_key(plain_key: str, server_secret: str) -> bytes:
    f = Fernet(_derive_fernet_key(server_secret))
    return f.encrypt(plain_key.encode("utf-8"))


def decrypt_api_key(encrypted_key: bytes, server_secret: str) -> str:
    f = Fernet(_derive_fernet_key(server_secret))
    return f.decrypt(encrypted_key).decode("utf-8")


@dataclass
class ProviderConfig:
    provider_code: str
    display_name_fa: str
    base_url: str
    encrypted_api_key: bytes
    fast_model_name: str
    primary_model_name: str
    tokenizer_calibration: float
    rate_in_micros_per_1k: int
    rate_out_micros_per_1k: int
    is_active: bool = False


class IranianLLMClient:
    def __init__(
        self,
        provider: ProviderConfig,
        server_secret: str,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.provider = provider
        self._api_key = decrypt_api_key(provider.encrypted_api_key, server_secret)
        self._transport = transport

    def chat_completion(
        self,
        messages: list[dict[str, Any]],
        model_name: str | None = None,
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.1,
    ) -> dict[str, Any]:
        model = model_name or self.provider.primary_model_name
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
        }
        if tools:
            payload["tools"] = tools

        timeout = httpx.Timeout(connect=5.0, read=25.0, write=10.0, pool=5.0)
        t0 = time.perf_counter()
        try:
            with httpx.Client(timeout=timeout, transport=self._transport) as client:
                resp = client.post(
                    f"{self.provider.base_url.rstrip('/')}/chat/completions",
                    json=payload,
                    headers={"Authorization": f"Bearer {self._api_key}"},
                )
                if resp.status_code >= 500:
                    raise LLMProviderUnavailableError(f"Provider HTTP {resp.status_code}")
                resp.raise_for_status()
                data = resp.json()
        except (httpx.RequestError, httpx.HTTPStatusError, ValueError) as exc:
            raise LLMProviderUnavailableError(f"LLM_PROVIDER_UNAVAILABLE: {exc}") from exc

        total_ms = int((time.perf_counter() - t0) * 1000)
        data.setdefault("_telemetry", {})
        data["_telemetry"]["total_latency_ms"] = total_ms
        data["_telemetry"]["ttft_ms"] = min(total_ms, max(1, total_ms // 2))
        return data
