"""
Atomic Version Publisher & Rollback Manager (T3.5)
Lifecycle: STAGING -> VALIDATED -> PBIRS_REFRESHING -> PUBLISHED (or FAILED / ROLLED_BACK).
Guarantees core_iam_finops.projects.active_version_id is updated ONLY upon verified
validation AND successful PBIRS Model.Refresh.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from backend.app.ingestion.pbirs_client import PbirsClient, PbirsRefreshError


@dataclass
class VersionRecord:
    version_id: str
    project_code: str
    version_number: int
    cutoff_date_jalali: str
    publish_state: str = "STAGING"  # STAGING, VALIDATED, PBIRS_REFRESHING, PUBLISHED, FAILED, ROLLED_BACK
    validation_errors_json: list[dict[str, Any]] = field(default_factory=list)
    published_at: str | None = None


class InMemoryIngestionStore:
    def __init__(self) -> None:
        self.versions: dict[str, VersionRecord] = {}
        self.active_version_by_project: dict[str, str] = {}

    def add_version(self, v: VersionRecord) -> None:
        self.versions[v.version_id] = v

    def get_version(self, version_id: str) -> VersionRecord | None:
        return self.versions.get(version_id)

    def list_project_versions(self, project_code: str) -> list[VersionRecord]:
        return sorted(
            [v for v in self.versions.values() if v.project_code == project_code],
            key=lambda x: x.version_number,
        )


_ingestion_store: InMemoryIngestionStore | None = None


def get_ingestion_store() -> InMemoryIngestionStore:
    global _ingestion_store
    if _ingestion_store is None:
        _ingestion_store = InMemoryIngestionStore()
    return _ingestion_store


def reset_ingestion_store() -> InMemoryIngestionStore:
    global _ingestion_store
    _ingestion_store = InMemoryIngestionStore()
    return _ingestion_store


def publish_version(
    store: InMemoryIngestionStore,
    pbirs: PbirsClient,
    project_code: str,
    version_id: str,
    report_path: str,
    iam_project: Any = None,
) -> VersionRecord:
    ver = store.get_version(version_id)
    if not ver or ver.project_code != project_code:
        raise KeyError("VERSION_NOT_FOUND")

    if ver.validation_errors_json or ver.publish_state != "VALIDATED":
        ver.publish_state = "FAILED"
        raise ValueError("VERSION_HAS_VALIDATION_ERRORS_OR_NOT_VALIDATED")

    ver.publish_state = "PBIRS_REFRESHING"
    try:
        pbirs.trigger_model_refresh(report_path)
    except PbirsRefreshError:
        ver.publish_state = "FAILED"
        raise

    # Atomic pointer swap ONLY after PBIRS refresh succeeds
    ver.publish_state = "PUBLISHED"
    ver.published_at = datetime.now(timezone.utc).isoformat()
    store.active_version_by_project[project_code] = ver.version_id
    if iam_project is not None:
        iam_project.active_version_id = ver.version_id
    return ver


def rollback_version(
    store: InMemoryIngestionStore,
    pbirs: PbirsClient,
    project_code: str,
    target_version_id: str | None = None,
    report_path: str = "",
    iam_project: Any = None,
) -> VersionRecord:
    current_vid = store.active_version_by_project.get(project_code)
    versions = store.list_project_versions(project_code)

    if target_version_id:
        target = store.get_version(target_version_id)
    else:
        candidates = [
            v for v in reversed(versions)
            if v.publish_state == "PUBLISHED" and v.version_id != current_vid
        ]
        target = candidates[0] if candidates else None

    if not target or target.project_code != project_code:
        raise KeyError("NO_PREVIOUS_HEALTHY_VERSION")

    if current_vid and current_vid in store.versions and current_vid != target.version_id:
        store.versions[current_vid].publish_state = "ROLLED_BACK"

    pbirs.trigger_model_refresh(report_path)
    target.publish_state = "PUBLISHED"
    store.active_version_by_project[project_code] = target.version_id
    if iam_project is not None:
        iam_project.active_version_id = target.version_id
    return target
