"""
Admin LLM Provider Management Router (T5.2)
Add/update/activate Iranian LLM providers without code changes or exposing stored keys.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from backend.app.core.config import get_settings
from backend.app.core.dependencies import AuthContext, require_system_admin
from backend.app.iam.audit import record_audit_event
from backend.app.iam.store import InMemoryIamStore, get_iam_store
from backend.app.llm.adapter import ProviderConfig, encrypt_api_key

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
    api_key: str = Field(..., min_length=4)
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


@router.post("", status_code=status.HTTP_201_CREATED)
def upsert_provider(
    body: UpsertProviderRequest,
    admin: AuthContext = Depends(require_system_admin),
    store: ProviderStore = Depends(get_provider_store),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    enc = encrypt_api_key(body.api_key, get_settings().provider_key_enc_secret)
    cfg = ProviderConfig(
        provider_code=body.provider_code,
        display_name_fa=body.display_name_fa,
        base_url=body.base_url,
        encrypted_api_key=enc,
        fast_model_name=body.fast_model_name,
        primary_model_name=body.primary_model_name,
        tokenizer_calibration=body.tokenizer_calibration,
        rate_in_micros_per_1k=body.rate_in_micros_per_1k,
        rate_out_micros_per_1k=body.rate_out_micros_per_1k,
        is_active=body.is_active,
    )
    store.upsert(cfg)
    record_audit_event(
        iam_store,
        actor_user_id=admin.user.user_id,
        action_type="PROVIDER_UPSERT",
        metadata={"provider_code": cfg.provider_code, "is_active": cfg.is_active},
    )
    return {"provider_code": cfg.provider_code, "is_active": cfg.is_active}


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
