"""
Zero-Token Artifact Store (T6.4)
Stores CHART_BUNDLE, EXCEL_EXPORT, PURCHASE_REQ_DRAFT, LETTER_DRAFT in saved_artifacts.
Re-opening or downloading PNG/XLSX records ZERO_TOKEN_ARTIFACT_OPEN (ZERO_CALL) in
flux_call_receipts and makes ZERO calls to any LLM.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from flux_core.workspace import resolve_jailed_path


@dataclass
class SavedArtifactRecord:
    artifact_id: str
    project_code: str
    version_id: str
    created_by: str
    data_domain: str
    artifact_type: str  # CHART_BUNDLE, EXCEL_EXPORT, PURCHASE_REQ_DRAFT, LETTER_DRAFT
    title_fa: str
    applied_filters_json: dict[str, Any]
    source_citations_json: list[dict[str, Any]]
    echarts_spec_json: dict[str, Any] | None = None
    png_jailed_path: str | None = None
    xlsx_jailed_path: str | None = None
    editable_markdown_body: str | None = None
    missing_pr_fields: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class ArtifactStore:
    def __init__(self) -> None:
        self.artifacts: dict[str, SavedArtifactRecord] = {}

    def save(self, rec: SavedArtifactRecord) -> SavedArtifactRecord:
        self.artifacts[rec.artifact_id] = rec
        return rec

    def list_for_project(self, project_code: str, allowed_domains: list[str]) -> list[SavedArtifactRecord]:
        allowed = set(allowed_domains)
        return [
            a
            for a in self.artifacts.values()
            if a.project_code == project_code and a.data_domain in allowed
        ]

    def get_scoped(
        self, project_code: str, artifact_id: str, allowed_domains: list[str]
    ) -> SavedArtifactRecord | None:
        a = self.artifacts.get(artifact_id)
        if not a or a.project_code != project_code:
            return None
        if a.data_domain not in set(allowed_domains):
            raise PermissionError("DOMAIN_RLS_FORBIDDEN")
        return a

    def resolve_download_file(self, project_root: Path, rec: SavedArtifactRecord, file_type: str) -> Path:
        raw_path = rec.png_jailed_path if file_type == "png" else rec.xlsx_jailed_path
        if not raw_path:
            raise FileNotFoundError(f"Artifact has no {file_type} file")
        p = resolve_jailed_path(project_root, raw_path)
        if not p.exists():
            raise FileNotFoundError(f"File missing on disk: {p}")
        return p


_artifact_store: Any = None


def get_artifact_store() -> Any:
    global _artifact_store
    if _artifact_store is None:
        from backend.app.core.config import get_settings

        if get_settings().use_postgres_store:
            from backend.app.analytics.pg_artifact_store import PostgresArtifactStore

            _artifact_store = PostgresArtifactStore()
        else:
            _artifact_store = ArtifactStore()
    return _artifact_store


def reset_artifact_store(store: Any = None) -> Any:
    global _artifact_store
    _artifact_store = store if store is not None else ArtifactStore()
    return _artifact_store
