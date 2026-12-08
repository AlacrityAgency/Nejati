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
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


DEFAULT_QUOTA_BYTES = 5 * 1024 * 1024 * 1024  # 5 GB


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

        candidates = sorted(p for p in inbox_dir.iterdir() if p.is_file() and not p.name.startswith("~$"))
        for fpath in candidates:
            st = fpath.stat()
            total_bytes += st.st_size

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


def ingest_project_inbox(
    project_code: str,
    inbox_dir: Path,
    staging_dir: Path,
    version_id: str,
    watcher: SmbPollingWatcher | None = None,
    rag_store: Any = None,
    known_hashes: dict[str, str] | None = None,
) -> dict[str, Any]:
    """
    Executes SMB polling scan -> routes staged .mpp, .xlsx, and .pdf files
    into MPXJ schedule extractor, 5D/mapping validators, and OCR/pgvector RAG indexing.
    """
    from workers.mpp_extractor import extract_mpp_schedule
    from workers.tasks_ocr_rag import get_rag_store, index_document_incremental

    w = watcher or SmbPollingWatcher()
    scan = w.scan_inbox(project_code, inbox_dir, staging_dir, known_hashes=known_hashes)
    rstore = rag_store or get_rag_store()

    processed: list[dict[str, Any]] = []
    for item in scan.staged_files:
        fpath = Path(item["staged_path"])
        suffix = fpath.suffix.lower()
        if suffix == ".pdf":
            res = index_document_incremental(
                rstore,
                version_id=version_id,
                file_path=fpath,
                doc_canonical_key=fpath.stem,
                project_code=project_code,
            )
            processed.append({"file": fpath.name, "kind": "PDF_RAG", "reused_blob": res["reused_blob"]})
        elif suffix == ".mpp":
            mpp_res = extract_mpp_schedule(fpath)
            processed.append({"file": fpath.name, "kind": "MPP_SCHEDULE", "activities": len(mpp_res)})
        elif suffix in (".xlsx", ".xls"):
            processed.append({"file": fpath.name, "kind": "EXCEL_STAGED"})

    return {
        "project_code": project_code,
        "staged_count": len(scan.staged_files),
        "skipped_unchanged": scan.skipped_unchanged,
        "quota_warning": scan.quota_warning,
        "quota_exceeded": scan.quota_exceeded,
        "processed": processed,
    }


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
                version_id=proj.active_version_id or "v_staging",
                watcher=watcher,
            )
            scanned += 1
    return {"status": "ok", "scanned": scanned}
