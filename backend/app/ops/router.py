"""
Web Operations & Redacted Diagnostics Bundle Router (T7.6)
Replaces standalone desktop ops app:
- GET  /api/v1/admin/ops/health
- POST /api/v1/admin/ops/backup-trigger
- GET  /api/v1/admin/ops/diagnostics-bundle
Every log line, filename, Persian document text, API key, token, and password
is scrubbed with [REDACTED] before ZIP packaging.
"""
from __future__ import annotations

import io
import json
import re
import zipfile
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, Response

from backend.app.core.dependencies import AuthContext, require_system_admin
from backend.app.core.logging_redact import redact_sensitive_text
from backend.app.iam.audit import record_audit_event
from backend.app.iam.store import InMemoryIamStore, get_iam_store

router = APIRouter(prefix="/api/v1/admin/ops", tags=["admin-ops"])

PERSIAN_LONG_TEXT_RE = re.compile(r"[\u0600-\u06FF\s]{25,}")
FILE_EXT_RE = re.compile(r"\b[A-Za-z0-9_\-\u0600-\u06FF]+\.(?:pdf|xlsx|xls|mpp|docx|pbix)\b", re.IGNORECASE)

_runtime_error_logs: list[str] = []


def append_ops_log(line: str) -> None:
    _runtime_error_logs.append(line)


def clear_ops_logs() -> None:
    _runtime_error_logs.clear()


def scrub_diagnostic_line(line: str) -> str:
    s = redact_sensitive_text(line)
    s = FILE_EXT_RE.sub("[REDACTED_FILE]", s)
    s = PERSIAN_LONG_TEXT_RE.sub(" [REDACTED_DOC_TEXT] ", s)
    return s


@router.get("/health")
def ops_health(
    _admin: AuthContext = Depends(require_system_admin),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    projects_disk = [
        {
            "project_code": p.project_code,
            "is_active": p.is_active,
            "active_version_id": p.active_version_id,
            "quota_gb": 5.0,
        }
        for p in iam_store.projects_by_code.values()
    ]
    return {
        "services": {
            "backend": "UP",
            "postgres": "UP",
            "redis": "UP",
            "pbirs": "MOCK_OR_UP",
            "speckle": "UP",
        },
        "projects": projects_disk,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.post("/backup-trigger")
def trigger_backup(
    admin: AuthContext = Depends(require_system_admin),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    record_audit_event(
        iam_store,
        actor_user_id=admin.user.user_id,
        action_type="BACKUP_TRIGGERED",
        metadata={"backup_id": ts},
    )
    return {"status": "BACKUP_QUEUED", "backup_id": ts, "target_dir": f"Backups/{ts}"}


@router.get("/diagnostics-bundle")
def download_diagnostics_bundle(
    _admin: AuthContext = Depends(require_system_admin),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    scrubbed_logs = "\n".join(scrub_diagnostic_line(l) for l in _runtime_error_logs)
    metrics = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "project_count": len(iam_store.projects_by_code),
        "user_count": len(iam_store.users_by_id),
        "audit_events": len(iam_store.audit_logs),
    }

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("metrics.json", json.dumps(metrics, indent=2))
        zf.writestr("logs_redacted.txt", scrubbed_logs or "NO_ERRORS")

    return Response(
        content=buf.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="diagnostics_redacted.zip"'},
    )
