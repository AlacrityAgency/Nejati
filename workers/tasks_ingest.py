"""
Windows SMB Polling Watcher (T3.4)
- Never relies on watchdog/inotify alone over SMB.
- Two-stage stability check: records (size, mtime) across two scans >= stability_delay_sec apart
  and attempts non-blocking open before staging.
- Computes SHA-256 and skips reprocessing unchanged files (reusing prior version reference).
- Enforces per-project 5 GB input quota with early warning.
"""
from __future__ import annotations

import hashlib
import shutil
import time
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from workers.celery_app import celery_app

DEFAULT_QUOTA_BYTES = 5 * 1024 * 1024 * 1024  # 5 GB

_WATCHER_LAST_SCAN_AT: dict[str, str] = {}
_WATCHER_KNOWN_HASHES: dict[str, dict[str, str]] = {}


def record_known_hash(project_code: str, file_name: str, sha256_hash: str) -> None:
    _WATCHER_KNOWN_HASHES.setdefault(project_code, {})[file_name] = sha256_hash


def get_known_hashes(project_code: str) -> dict[str, str]:
    return dict(_WATCHER_KNOWN_HASHES.get(project_code, {}))


def get_watcher_status(project_code: str, inbox_path: str) -> dict[str, Any]:
    return {
        "project_code": project_code,
        "inbox_path": inbox_path,
        "watcher_active": True,
        "poll_interval_sec": 30,
        "dedup_hashes_count": len(_WATCHER_KNOWN_HASHES.get(project_code, {})),
        "last_scan_at": _WATCHER_LAST_SCAN_AT.get(project_code),
    }


@dataclass
class FileProbeState:
    size: int
    mtime_ns: int
    first_seen_ts: float


@dataclass
class IngestScanResult:
    staged_files: list[dict[str, Any]] = field(default_factory=list)
    skipped_unchanged: list[str] = field(default_factory=list)
    pending_copy: list[str] = field(default_factory=list)
    quota_warning: str | None = None
    quota_exceeded: bool = False


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


class SmbPollingWatcher:
    def __init__(
        self,
        stability_delay_sec: float = 3.0,
        quota_bytes: int = DEFAULT_QUOTA_BYTES,
    ) -> None:
        self.stability_delay_sec = stability_delay_sec
        self.quota_bytes = quota_bytes
        self._probes: dict[str, FileProbeState] = {}

    def scan_inbox(
        self,
        project_code: str,
        inbox_dir: Path,
        staging_dir: Path,
        known_hashes: dict[str, str] | None = None,
        now_ts: float | None = None,
    ) -> IngestScanResult:
        """
        Scans `inbox_dir` for files. A file is staged ONLY after two consecutive scans
        at least `stability_delay_sec` apart show identical (size, mtime_ns) and readable access.
        """
        result = IngestScanResult()
        known_hashes = known_hashes or {}
        now = now_ts if now_ts is not None else time.monotonic()

        if not inbox_dir.exists():
            return result

        staging_dir.mkdir(parents=True, exist_ok=True)
        total_bytes = 0
        project_root = inbox_dir.parent
        quota_dirs = [
            inbox_dir,
            staging_dir,
            project_root / "Versions",
            project_root / "Artifacts",
        ]
        seen_dirs: set[Path] = set()
        for qdir in quota_dirs:
            resolved = qdir.resolve()
            if resolved in seen_dirs or not qdir.exists():
                continue
            seen_dirs.add(resolved)
            for item_path in qdir.rglob("*"):
                if item_path.is_file() and not item_path.name.startswith("~$"):
                    try:
                        total_bytes += item_path.stat().st_size
                    except OSError:
                        pass

        candidates = sorted(p for p in inbox_dir.iterdir() if p.is_file() and not p.name.startswith("~$"))
        _WATCHER_LAST_SCAN_AT[project_code] = datetime.now(UTC).isoformat()

        if total_bytes > self.quota_bytes:
            result.quota_exceeded = True
            result.quota_warning = (
                f"حجم ورودی پروژه {project_code} ({total_bytes / (1024**3):.2f} GB) از سقف ۵ گیگابایت فراتر رفته است."
            )
            return result
        elif total_bytes >= int(self.quota_bytes * 0.85):
            result.quota_warning = (
                f"هشدار ظرفیت: {total_bytes / (1024**3):.2f} GB از ۵ گیگابایت سهمیه پروژه {project_code} مصرف شده است."
            )

        for fpath in candidates:
            st = fpath.stat()
            key = f"{project_code}:{fpath.name}"
            prev = self._probes.get(key)

            if prev is None or prev.size != st.st_size or prev.mtime_ns != st.st_mtime_ns:
                self._probes[key] = FileProbeState(
                    size=st.st_size,
                    mtime_ns=st.st_mtime_ns,
                    first_seen_ts=now,
                )
                result.pending_copy.append(fpath.name)
                continue

            if (now - prev.first_seen_ts) < self.stability_delay_sec:
                result.pending_copy.append(fpath.name)
                continue

            # Try non-blocking open to confirm writer released lock
            try:
                with fpath.open("rb") as fh:
                    fh.read(1)
            except OSError:
                result.pending_copy.append(fpath.name)
                continue

            sha = compute_sha256(fpath)
            if known_hashes.get(fpath.name) == sha:
                result.skipped_unchanged.append(fpath.name)
                self._probes.pop(key, None)
                continue

            staged_path = staging_dir / fpath.name
            shutil.copy2(fpath, staged_path)
            record_known_hash(project_code, fpath.name, sha)
            result.staged_files.append(
                {
                    "file_name": fpath.name,
                    "staged_path": str(staged_path),
                    "sha256_hash": sha,
                    "size_bytes": st.st_size,
                }
            )
            self._probes.pop(key, None)

        return result


def _validate_excel_or_csv(fpath: Path) -> tuple[bool, list[dict[str, Any]]]:
    import openpyxl

    from backend.app.ingestion.validators import (
        validate_cost_5d_file,
        validate_mapping_crosswalk_file,
        validate_procurement_file,
    )

    if fpath.suffix.lower() == ".csv":
        ok, errs, _ = validate_cost_5d_file(fpath)
        return ok, [e.to_dict() for e in errs]

    lower = fpath.name.lower()
    sheets: list[str] = []
    try:
        wb = openpyxl.load_workbook(fpath, read_only=True, data_only=True)
        sheets = list(wb.sheetnames)
        wb.close()
    except Exception as exc:
        return False, [
            {
                "file_name": fpath.name,
                "sheet_name": "Workbook",
                "row_number": 1,
                "column_name": "A",
                "error_code": "INVALID_WORKBOOK",
                "message_fa": f"خطا در خواندن فایل اکسل: {exc}",
            }
        ]

    if "Procurement" in sheets or "procure" in lower:
        ok, errs, _ = validate_procurement_file(fpath)
    elif {"bim_4d_links", "activity_boq_links", "procurement_activity_links"} & set(sheets) or (
        "mapping" in lower or "crosswalk" in lower
    ):
        ok, errs, _ = validate_mapping_crosswalk_file(fpath)
    else:
        ok, errs, _ = validate_cost_5d_file(fpath)
    return ok, [e.to_dict() for e in errs]


def ingest_project_inbox(
    project_code: str,
    inbox_dir: Path,
    staging_dir: Path,
    version_id: str,
    watcher: SmbPollingWatcher | None = None,
    rag_store: Any = None,
    known_hashes: dict[str, str] | None = None,
    ingestion_store: Any = None,
) -> dict[str, Any]:
    """
    Executes SMB polling scan -> routes staged .mpp, .xlsx, .csv, and .pdf files
    into MPXJ schedule extractor, 5D/mapping/procurement validators, and OCR/pgvector RAG indexing.
    Stages a candidate VersionRecord without mutating active_version_id.
    """
    from backend.app.ingestion.publisher import VersionRecord, get_ingestion_store
    from workers.mpp_extractor import extract_mpp_file
    from workers.tasks_ocr_rag import get_rag_store, index_document_incremental

    w = watcher or SmbPollingWatcher()
    effective_known = known_hashes if known_hashes is not None else get_known_hashes(project_code)
    scan = w.scan_inbox(project_code, inbox_dir, staging_dir, known_hashes=effective_known)
    rstore = rag_store or get_rag_store()
    istore = ingestion_store or get_ingestion_store()

    candidate_vid = version_id
    existing_ver = istore.get_version(candidate_vid)
    active_vid = istore.active_version_by_project.get(project_code)
    if existing_ver is not None or (active_vid and candidate_vid == active_vid):
        candidate_vid = str(uuid.uuid4())

    processed: list[dict[str, Any]] = []
    validation_errors: list[dict[str, Any]] = []
    for item in scan.staged_files:
        fpath = Path(item["staged_path"])
        suffix = fpath.suffix.lower()
        if suffix == ".pdf":
            try:
                res = index_document_incremental(
                    rstore,
                    version_id=candidate_vid,
                    file_path=fpath,
                    doc_canonical_key=fpath.stem,
                    project_code=project_code,
                )
                processed.append({"file": fpath.name, "kind": "PDF_RAG", "reused_blob": res["reused_blob"]})
            except Exception as exc:
                validation_errors.append(
                    {
                        "file_name": fpath.name,
                        "sheet_name": "PDF",
                        "row_number": 1,
                        "column_name": "A",
                        "error_code": "PDF_EXTRACT_ERROR",
                        "message_fa": f"خطا در استخراج فایل PDF: {exc}",
                    }
                )
        elif suffix == ".mpp":
            try:
                activities, daily_weights = extract_mpp_file(fpath)
                processed.append(
                    {
                        "file": fpath.name,
                        "kind": "MPP_SCHEDULE",
                        "activities": len(activities),
                        "daily_weights": len(daily_weights),
                    }
                )
            except Exception as exc:
                validation_errors.append(
                    {
                        "file_name": fpath.name,
                        "sheet_name": "Schedule",
                        "row_number": 1,
                        "column_name": "A",
                        "error_code": "MPP_EXTRACT_ERROR",
                        "message_fa": f"خطا در استخراج فایل زمان‌بندی MPP: {exc}",
                    }
                )
        elif suffix in (".xlsx", ".xls", ".csv"):
            ok, errs = _validate_excel_or_csv(fpath)
            validation_errors.extend(errs)
            processed.append({"file": fpath.name, "kind": "EXCEL_VALIDATED", "valid": ok, "errors": len(errs)})

    staged_version_id: str | None = None
    if scan.staged_files:
        existing_versions = istore.list_project_versions(project_code)
        next_num = max((v.version_number for v in existing_versions), default=0) + 1
        candidate_state = "FAILED" if validation_errors else "VALIDATED"
        istore.add_version(
            VersionRecord(
                version_id=candidate_vid,
                project_code=project_code,
                version_number=next_num,
                cutoff_date_jalali="1405-09-15",
                publish_state=candidate_state,
                validation_errors_json=validation_errors,
            )
        )
        staged_version_id = candidate_vid

    return {
        "project_code": project_code,
        "staged_version_id": staged_version_id,
        "staged_count": len(scan.staged_files),
        "skipped_unchanged": scan.skipped_unchanged,
        "quota_warning": scan.quota_warning,
        "quota_exceeded": scan.quota_exceeded,
        "validation_errors": validation_errors,
        "processed": processed,
    }


@celery_app.task(name="workers.tasks_ingest.ingest_project_inbox_task")
def ingest_project_inbox_task(
    project_code: str,
    inbox_dir_str: str,
    staging_dir_str: str,
    version_id: str,
) -> dict[str, Any]:
    return ingest_project_inbox(
        project_code=project_code,
        inbox_dir=Path(inbox_dir_str),
        staging_dir=Path(staging_dir_str),
        version_id=version_id,
    )


@celery_app.task(name="workers.tasks_ingest.poll_all_project_inboxes")
def poll_all_project_inboxes() -> dict[str, Any]:
    from backend.app.core.config import get_settings
    from backend.app.iam.store import get_iam_store

    settings = get_settings()
    iam = get_iam_store()
    watcher = SmbPollingWatcher()
    scanned = 0
    for proj in iam.projects_by_code.values():
        if not proj.is_active:
            continue
        base = Path(settings.projects_smb_mount_path) / proj.project_code
        inbox = base / "Inbox"
        staging = base / "Staging"
        if inbox.exists():
            ingest_project_inbox(
                proj.project_code,
                inbox,
                staging,
                version_id=str(uuid.uuid4()),
                watcher=watcher,
            )
            scanned += 1
    return {"status": "ok", "scanned": scanned}
