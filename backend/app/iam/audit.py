"""
Security Audit Logger (T2.2, T2.5)
Append-only audit trail into core_iam_finops.security_audit_logs (never logs passwords or API keys).
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from backend.app.core.logging_redact import redact_sensitive_text


FORBIDDEN_AUDIT_KEYS = frozenset({"password", "temp_password", "api_key", "secret", "token"})


def sanitize_audit_metadata(meta: dict[str, Any] | None) -> dict[str, Any]:
    if not meta:
        return {}
    cleaned: dict[str, Any] = {}
    for k, v in meta.items():
        if k.lower() in FORBIDDEN_AUDIT_KEYS:
            cleaned[k] = "[REDACTED]"
        elif isinstance(v, str):
            cleaned[k] = redact_sensitive_text(v)
        else:
            cleaned[k] = v
    return cleaned


def record_audit_event(
    store: Any,
    actor_user_id: str,
    action_type: str,
    target_user_id: str | None = None,
    project_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    entry = {
        "actor_user_id": actor_user_id,
        "target_user_id": target_user_id,
        "project_id": project_id,
        "action_type": action_type,
        "metadata_json": sanitize_audit_metadata(metadata),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    store.append_audit_log(entry)
    return entry
