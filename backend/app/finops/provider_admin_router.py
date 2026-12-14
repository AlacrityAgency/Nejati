"""
Admin LLM Provider Management Router (T5.2)
Add/update/activate Iranian LLM providers without code changes or exposing stored keys.
"""
from __future__ import annotations

import time
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from backend.app.core.config import get_settings
from backend.app.core.dependencies import AuthContext, require_system_admin
from backend.app.iam.audit import record_audit_event
from backend.app.iam.store import InMemoryIamStore, get_iam_store
from backend.app.llm.adapter import ProviderConfig, decrypt_api_key, encrypt_api_key

router = APIRouter(prefix="/api/v1/admin/llm-providers", tags=["admin-llm-providers"])


class ProviderStore:
    def __init__(self) -> None:
        self.providers: dict[str, ProviderConfig] = {}

    def upsert(self, cfg: ProviderConfig) -> None:
        if cfg.is_active:
            for p in self.providers.values():
                p.is_active = False
        self.providers[cfg.provider_code] = cfg

    def activate(self, code: str) -> ProviderConfig:
        if code not in self.providers:
            raise KeyError("PROVIDER_NOT_FOUND")
        for p in self.providers.values():
            p.is_active = p.provider_code == code
        return self.providers[code]

    def get_active(self) -> ProviderConfig | None:
        for p in self.providers.values():
            if p.is_active:
                return p
        return None


_provider_store: Any = None


def get_provider_store() -> Any:
    global _provider_store
    if _provider_store is None:
        if get_settings().use_postgres_store:
            from backend.app.finops.pg_ledger import PostgresProviderStore

            _provider_store = PostgresProviderStore()
        else:
            _provider_store = ProviderStore()
    return _provider_store


def reset_provider_store(store: Any = None) -> Any:
    global _provider_store
    _provider_store = store if store is not None else ProviderStore()
    return _provider_store


class UpsertProviderRequest(BaseModel):
    provider_code: str = Field(..., min_length=2, max_length=50)
    display_name_fa: str
    base_url: str
    api_key: str | None = None
    fast_model_name: str
    primary_model_name: str
    tokenizer_calibration: float = 1.0
    rate_in_micros_per_1k: int = 1000
    rate_out_micros_per_1k: int = 2000
    is_active: bool = False


class UpdateProviderRequest(BaseModel):
    provider_code: str | None = Field(default=None, min_length=2, max_length=50)
    display_name_fa: str
    base_url: str
    api_key: str | None = None
    fast_model_name: str
    primary_model_name: str
    tokenizer_calibration: float = 1.0
    rate_in_micros_per_1k: int = 1000
    rate_out_micros_per_1k: int = 2000
    is_active: bool = False


@router.get("")
def list_providers(
    _admin: AuthContext = Depends(require_system_admin),
    store: ProviderStore = Depends(get_provider_store),
):
    # NEVER return encrypted_api_key or decrypted key in GET responses
    return [
        {
            "provider_code": p.provider_code,
            "display_name_fa": p.display_name_fa,
            "base_url": p.base_url,
            "fast_model_name": p.fast_model_name,
            "primary_model_name": p.primary_model_name,
            "tokenizer_calibration": p.tokenizer_calibration,
            "rate_in_micros_per_1k": p.rate_in_micros_per_1k,
            "rate_out_micros_per_1k": p.rate_out_micros_per_1k,
            "is_active": p.is_active,
            "has_api_key": bool(p.encrypted_api_key),
        }
        for p in store.providers.values()
    ]


def _save_provider(
    provider_code: str,
    display_name_fa: str,
    base_url: str,
    api_key: str | None,
    fast_model_name: str,
    primary_model_name: str,
    tokenizer_calibration: float,
    rate_in_micros_per_1k: int,
    rate_out_micros_per_1k: int,
    is_active: bool,
    admin: AuthContext,
    store: ProviderStore,
    iam_store: InMemoryIamStore,
) -> ProviderConfig:
    existing = store.providers.get(provider_code)
    cleaned_key = (api_key or "").strip()
    if cleaned_key:
        if len(cleaned_key) < 4:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="API_KEY_TOO_SHORT",
            )
        enc = encrypt_api_key(cleaned_key, get_settings().provider_key_enc_secret)
    elif existing is not None:
        enc = existing.encrypted_api_key
    else:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="API_KEY_REQUIRED",
        )

    cfg = ProviderConfig(
        provider_code=provider_code,
        display_name_fa=display_name_fa,
        base_url=base_url,
        encrypted_api_key=enc,
        fast_model_name=fast_model_name,
        primary_model_name=primary_model_name,
        tokenizer_calibration=tokenizer_calibration,
        rate_in_micros_per_1k=rate_in_micros_per_1k,
        rate_out_micros_per_1k=rate_out_micros_per_1k,
        is_active=is_active,
    )
    store.upsert(cfg)
    record_audit_event(
        iam_store,
        actor_user_id=admin.user.user_id,
        action_type="PROVIDER_UPSERT",
        metadata={"provider_code": cfg.provider_code, "is_active": cfg.is_active},
    )
    return cfg


@router.post("", status_code=status.HTTP_201_CREATED)
def upsert_provider(
    body: UpsertProviderRequest,
    admin: AuthContext = Depends(require_system_admin),
    store: ProviderStore = Depends(get_provider_store),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    cfg = _save_provider(
        provider_code=body.provider_code,
        display_name_fa=body.display_name_fa,
        base_url=body.base_url,
        api_key=body.api_key,
        fast_model_name=body.fast_model_name,
        primary_model_name=body.primary_model_name,
        tokenizer_calibration=body.tokenizer_calibration,
        rate_in_micros_per_1k=body.rate_in_micros_per_1k,
        rate_out_micros_per_1k=body.rate_out_micros_per_1k,
        is_active=body.is_active,
        admin=admin,
        store=store,
        iam_store=iam_store,
    )
    return {"provider_code": cfg.provider_code, "is_active": cfg.is_active}


@router.put("")
def put_upsert_provider(
    body: UpsertProviderRequest,
    admin: AuthContext = Depends(require_system_admin),
    store: ProviderStore = Depends(get_provider_store),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    cfg = _save_provider(
        provider_code=body.provider_code,
        display_name_fa=body.display_name_fa,
        base_url=body.base_url,
        api_key=body.api_key,
        fast_model_name=body.fast_model_name,
        primary_model_name=body.primary_model_name,
        tokenizer_calibration=body.tokenizer_calibration,
        rate_in_micros_per_1k=body.rate_in_micros_per_1k,
        rate_out_micros_per_1k=body.rate_out_micros_per_1k,
        is_active=body.is_active,
        admin=admin,
        store=store,
        iam_store=iam_store,
    )
    return {"provider_code": cfg.provider_code, "is_active": cfg.is_active}


@router.put("/{code}")
def update_provider(
    code: str,
    body: UpdateProviderRequest,
    admin: AuthContext = Depends(require_system_admin),
    store: ProviderStore = Depends(get_provider_store),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    pcode = body.provider_code or code
    cfg = _save_provider(
        provider_code=pcode,
        display_name_fa=body.display_name_fa,
        base_url=body.base_url,
        api_key=body.api_key,
        fast_model_name=body.fast_model_name,
        primary_model_name=body.primary_model_name,
        tokenizer_calibration=body.tokenizer_calibration,
        rate_in_micros_per_1k=body.rate_in_micros_per_1k,
        rate_out_micros_per_1k=body.rate_out_micros_per_1k,
        is_active=body.is_active,
        admin=admin,
        store=store,
        iam_store=iam_store,
    )
    return {"provider_code": cfg.provider_code, "is_active": cfg.is_active}


@router.post("/{provider_code}/test")
def test_provider_reachability(
    provider_code: str,
    _admin: AuthContext = Depends(require_system_admin),
    store: ProviderStore = Depends(get_provider_store),
):
    provider = store.providers.get(provider_code)
    if provider is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PROVIDER_NOT_FOUND")

    plain_key = decrypt_api_key(provider.encrypted_api_key, get_settings().provider_key_enc_secret)
    t0 = time.perf_counter()
    reachable = False
    status_code: int | None = None
    detail_fa = ""
    try:
        with httpx.Client(timeout=httpx.Timeout(8.0)) as client:
            resp = client.get(
                f"{provider.base_url.rstrip('/')}/models",
                headers={"Authorization": f"Bearer {plain_key}"},
            )
            status_code = resp.status_code
            if 200 <= resp.status_code < 300:
                reachable = True
                detail_fa = "اتصال به سرویس‌دهنده با موفقیت برقرار شد."
            elif resp.status_code in (401, 403):
                reachable = False
                detail_fa = f"سرور پاسخ داد اما احراز هویت با خطا مواجه شد (کد {resp.status_code})."
            elif resp.status_code < 500:
                reachable = True
                detail_fa = f"سرویس‌دهنده در دسترس است (کد پاسخ {resp.status_code})."
            else:
                reachable = False
                detail_fa = f"خطای داخلی سرویس‌دهنده (کد {resp.status_code})."
    except httpx.TimeoutException:
        detail_fa = "مهلت زمانی اتصال (۳ ثانیه) به پایان رسید."
    except httpx.RequestError:
        detail_fa = "خطا در برقراری ارتباط شبکه با سرویس‌دهنده."
    latency_ms = int((time.perf_counter() - t0) * 1000)

    return {
        "provider_code": provider_code,
        "reachable": reachable,
        "status_code": status_code,
        "latency_ms": latency_ms,
        "detail_fa": detail_fa,
    }


@router.put("/{code}/activate")
def activate_provider(
    code: str,
    admin: AuthContext = Depends(require_system_admin),
    store: ProviderStore = Depends(get_provider_store),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    try:
        cfg = store.activate(code)
    except KeyError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PROVIDER_NOT_FOUND")
    record_audit_event(
        iam_store,
        actor_user_id=admin.user.user_id,
        action_type="PROVIDER_SWITCH",
        metadata={"provider_code": code},
    )
    return {"provider_code": cfg.provider_code, "is_active": cfg.is_active}
