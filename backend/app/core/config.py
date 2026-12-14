"""
Backend Core Configuration (T1.4)
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_env: str = os.getenv("APP_ENV", "development")
    mock_pbi_mode: bool = os.getenv("MOCK_PBI_MODE", "true").lower() == "true"
    use_postgres_store: bool = False
    portal_domain: str = os.getenv("PORTAL_DOMAIN", "localhost")

    postgres_host: str = os.getenv("POSTGRES_HOST", "127.0.0.1")
    postgres_port: int = int(os.getenv("POSTGRES_PORT", "5432"))
    postgres_db: str = os.getenv("POSTGRES_DB", "bim_portal")
    postgres_user: str = os.getenv("POSTGRES_USER", "bim_admin")
    postgres_password: str = os.getenv("POSTGRES_PASSWORD", "")

    redis_url: str = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")

    jwt_local_signing_key: str = os.getenv("JWT_LOCAL_SIGNING_KEY", "dev-only-change-in-prod")
    provider_key_enc_secret: str = os.getenv("PROVIDER_KEY_ENC_SECRET", "dev-only-32byte-fernet-key-change")
    pbirs_sso_shared_secret: str = os.getenv("PBIRS_SSO_SHARED_SECRET", "dev-only-pbirs-hmac-secret")

    pbirs_internal_url: str = os.getenv("PBIRS_INTERNAL_URL", "http://127.0.0.1:8080")
    speckle_internal_url: str = os.getenv("SPECKLE_INTERNAL_URL", "http://127.0.0.1:3001")

    projects_smb_mount_path: str = os.getenv("PROJECTS_SMB_MOUNT_PATH", "/tmp/bim_projects")
    artifacts_jail_root: str = os.getenv("ARTIFACTS_JAIL_ROOT", "/tmp/bim_projects")

    ocr_confidence_threshold: float = float(os.getenv("OCR_CONFIDENCE_THRESHOLD", "0.65"))
    embedding_onnx_model_path: str = os.getenv("EMBEDDING_ONNX_MODEL_PATH", "/opt/models/onnx-multilingual-e5-int8")
    tiktoken_cache_dir: str = os.getenv(
        "TIKTOKEN_CACHE_DIR",
        str(Path(__file__).resolve().parents[3] / "flux_core" / "tokenizer_cache"),
    )

    @property
    def async_database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def sync_database_url(self) -> str:
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
