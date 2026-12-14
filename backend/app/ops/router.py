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
import os
import re
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, Depends, Response

from backend.app.core.config import get_settings
from backend.app.core.dependencies import AuthContext, require_system_admin
from backend.app.core.logging_redact import redact_sensitive_text
from backend.app.core.redis_client import InMemorySessionStore, get_session_store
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


def _ping_http(url: str, timeout: float = 1.5) -> str:
    try:
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return "UP" if resp.status < 500 else "DOWN"
    except Exception:
        return "DOWN"


def _ping_postgres() -> str:
    settings = get_settings()
    if not settings.use_postgres_store:
        return "IN_MEMORY"
    try:
        from sqlalchemy import text

        from backend.app.core.db import get_sync_engine

        with get_sync_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return "UP"
    except Exception:
        return "DOWN"


def _ping_redis() -> str:
    try:
        store = get_session_store()
        if isinstance(store, InMemorySessionStore):
            return "IN_MEMORY"
        return "UP" if store._client.ping() else "DOWN"
    except Exception:
        return "DOWN"


def _dir_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    total = 0
    for f in path.rglob("*"):
        if f.is_file():
            try:
                total += f.stat().st_size
            except OSError:
                pass
    return total


@router.get("/health")
def ops_health(
    _admin: AuthContext = Depends(require_system_admin),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    settings = get_settings()
    mount_root = Path(settings.projects_smb_mount_path)
    usage_target = mount_root if mount_root.exists() else Path(tempfile.gettempdir())
    disk = shutil.disk_usage(usage_target)

    from workers.tasks_ocr_rag import get_rag_store

    rag_store = get_rag_store()
    projects_disk = []
    for p in iam_store.projects_by_code.values():
        try:
            docs_indexed = rag_store.count_indexed_docs(p.project_code, p.active_version_id)
        except Exception:
            docs_indexed = 0
        quota_bytes = getattr(p, "input_quota_bytes", 5 * 1024**3)
        projects_disk.append(
            {
                "project_code": p.project_code,
                "is_active": p.is_active,
                "active_version_id": p.active_version_id,
                "docs_indexed": docs_indexed,
                "quota_gb": round(quota_bytes / (1024**3), 2),
                "used_bytes": _dir_size_bytes(mount_root / p.project_code),
            }
        )
    return {
        "services": {
            "backend": "UP",
            "postgres": _ping_postgres(),
            "redis": _ping_redis(),
            "pbirs": "MOCK" if settings.mock_pbi_mode else _ping_http(settings.pbirs_internal_url),
            "speckle": _ping_http(settings.speckle_internal_url),
        },
        "disk": {
            "total_bytes": disk.total,
            "used_bytes": disk.used,
            "free_bytes": disk.free,
        },
        "projects": projects_disk,
        "timestamp": datetime.now(UTC).isoformat(),
    }


@router.post("/backup-trigger")
def trigger_backup(
    admin: AuthContext = Depends(require_system_admin),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    settings = get_settings()
    ts = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    backup_rel = f"Backups/{ts}"
    pg_dump_bin = shutil.which("pg_dump")

    if not settings.use_postgres_store:
        backup_dir = Path(tempfile.gettempdir()) / "bim_backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        out_file = backup_dir / f"bim_backup_{ts}.json"
        snapshot = {
            "backup_id": ts,
            "created_at": datetime.now(UTC).isoformat(),
            "mode": "IN_MEMORY",
            "projects": [
                {
                    "project_id": p.project_id,
                    "project_code": p.project_code,
                    "project_title_fa": p.project_title_fa,
                    "active_version_id": p.active_version_id,
                    "is_active": p.is_active,
                    "input_quota_bytes": getattr(p, "input_quota_bytes", 5 * 1024**3),
                }
                for p in iam_store.projects_by_code.values()
            ],
            "users": [
                {
                    "user_id": u.user_id,
                    "username": u.username,
                    "is_system_admin": u.is_system_admin,
                    "is_active": u.is_active,
                    "must_change_password": u.must_change_password,
                    "session_epoch": u.session_epoch,
                }
                for u in iam_store.users_by_id.values()
            ],
            "audit_logs": iam_store.list_audit_logs(limit=200),
            "logs_redacted": [scrub_diagnostic_line(l) for l in _runtime_error_logs],
        }
        out_file.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
        size_bytes = out_file.stat().st_size
        record_audit_event(
            iam_store,
            actor_user_id=admin.user.user_id,
            action_type="BACKUP_TRIGGERED",
            metadata={"backup_id": ts, "status": "BACKUP_COMPLETED", "size_bytes": size_bytes},
        )
        return {
            "status": "BACKUP_COMPLETED",
            "backup_id": ts,
            "target_dir": str(backup_dir),
            "backup_file": str(out_file),
            "size_bytes": size_bytes,
        }

    if not pg_dump_bin:
        detail = "pg_dump binary not found on PATH"
        append_ops_log(f"pg_dump failed: {detail}")
        record_audit_event(
            iam_store,
            actor_user_id=admin.user.user_id,
            action_type="BACKUP_TRIGGERED",
            metadata={"backup_id": ts, "status": "BACKUP_FAILED"},
        )
        return {
            "status": "BACKUP_FAILED",
            "backup_id": ts,
            "target_dir": backup_rel,
            "detail": detail,
        }

    target_dir = Path(settings.projects_smb_mount_path) / backup_rel
    target_dir.mkdir(parents=True, exist_ok=True)
    dump_file = target_dir / f"{settings.postgres_db}_{ts}.sql"
    env = dict(os.environ)
    if settings.postgres_password:
        env["PGPASSWORD"] = settings.postgres_password
    try:
        subprocess.run(
            [
                pg_dump_bin,
                "-h",
                settings.postgres_host,
                "-p",
                str(settings.postgres_port),
                "-U",
                settings.postgres_user,
                "-d",
                settings.postgres_db,
                "-f",
                str(dump_file),
            ],
            env=env,
            check=True,
            capture_output=True,
            timeout=30,
        )
        record_audit_event(
            iam_store,
            actor_user_id=admin.user.user_id,
            action_type="BACKUP_TRIGGERED",
            metadata={"backup_id": ts, "status": "BACKUP_COMPLETED"},
        )
        return {
            "status": "BACKUP_COMPLETED",
            "backup_id": ts,
            "target_dir": backup_rel,
            "backup_file": str(dump_file),
            "size_bytes": dump_file.stat().st_size if dump_file.exists() else 0,
        }
    except Exception as exc:
        err_detail = scrub_diagnostic_line(str(exc))
        append_ops_log(f"pg_dump failed: {err_detail}")
        record_audit_event(
            iam_store,
            actor_user_id=admin.user.user_id,
            action_type="BACKUP_TRIGGERED",
            metadata={"backup_id": ts, "status": "BACKUP_FAILED"},
        )
        return {
            "status": "BACKUP_FAILED",
            "backup_id": ts,
            "target_dir": backup_rel,
            "detail": err_detail,
        }


@router.get("/diagnostics-bundle")
def download_diagnostics_bundle(
    _admin: AuthContext = Depends(require_system_admin),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    scrubbed_logs = "\n".join(scrub_diagnostic_line(l) for l in _runtime_error_logs)
    metrics = {
        "generated_at": datetime.now(UTC).isoformat(),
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
