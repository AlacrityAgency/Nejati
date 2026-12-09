"""
PostgreSQL-backed Zero-Token Artifact Store (A2.2)
Reads enforce SET LOCAL ROLE bim_readonly_app + app.allowed_domains via get_project_ro_sync_session
so 004_rls_policies.sql domain isolation is enforced at the database layer.
"""
from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from backend.app.analytics.artifact_store import SavedArtifactRecord
from backend.app.core.db import (
    get_project_ro_sync_session,
    get_sync_engine,
    validate_project_schema,
)
from flux_core.workspace import resolve_jailed_path


def _default_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_sync_engine(), expire_on_commit=False)


class PostgresArtifactStore:
    def __init__(
        self,
        session_factory: Callable[[], Session] | None = None,
        ro_session_cm: Callable[[str, list[str]], Any] | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._ro_session_cm = ro_session_cm or get_project_ro_sync_session

    def _session(self) -> Session:
        if self._session_factory is None:
            self._session_factory = _default_session_factory()
        return self._session_factory()

    @staticmethod
    def _row_to_record(row: Any, project_code: str) -> SavedArtifactRecord:
        return SavedArtifactRecord(
            artifact_id=str(row.artifact_id),
            project_code=project_code,
            version_id=str(row.version_id),
            created_by=str(row.created_by),
            data_domain=row.data_domain,
            artifact_type=row.artifact_type,
            title_fa=row.title_fa,
            applied_filters_json=dict(row.applied_filters_json or {}),
            source_citations_json=list(row.source_citations_json or []),
            echarts_spec_json=dict(row.echarts_spec_json) if row.echarts_spec_json else None,
            png_jailed_path=row.png_jailed_path,
            xlsx_jailed_path=row.xlsx_jailed_path,
            editable_markdown_body=row.editable_markdown_body,
            created_at=row.created_at.isoformat() if getattr(row, "created_at", None) else "",
        )

    def save(self, rec: SavedArtifactRecord) -> SavedArtifactRecord:
        schema = validate_project_schema(rec.project_code)
        with self._session() as s, s.begin():
            s.execute(
                text(
                    f"INSERT INTO {schema}.saved_artifacts "
                    "(artifact_id, version_id, created_by, data_domain, artifact_type, title_fa, "
                    "applied_filters_json, source_citations_json, echarts_spec_json, "
                    "png_jailed_path, xlsx_jailed_path, editable_markdown_body) "
                    "VALUES (:aid, :vid, :cby, :dom, :atype, :title, "
                    "CAST(:filters AS jsonb), CAST(:cites AS jsonb), CAST(:echart AS jsonb), "
                    ":png, :xlsx, :body) "
                    "ON CONFLICT (artifact_id) DO UPDATE SET "
                    "editable_markdown_body = EXCLUDED.editable_markdown_body, "
                    "png_jailed_path = EXCLUDED.png_jailed_path, "
                    "xlsx_jailed_path = EXCLUDED.xlsx_jailed_path"
                ),
                {
                    "aid": rec.artifact_id,
                    "vid": rec.version_id,
                    "cby": rec.created_by,
                    "dom": rec.data_domain,
                    "atype": rec.artifact_type,
                    "title": rec.title_fa,
                    "filters": json.dumps(rec.applied_filters_json, ensure_ascii=False),
                    "cites": json.dumps(rec.source_citations_json, ensure_ascii=False),
                    "echart": json.dumps(rec.echarts_spec_json, ensure_ascii=False)
                    if rec.echarts_spec_json is not None
                    else None,
                    "png": rec.png_jailed_path,
                    "xlsx": rec.xlsx_jailed_path,
                    "body": rec.editable_markdown_body,
                },
            )
        return rec

    def list_for_project(self, project_code: str, allowed_domains: list[str]) -> list[SavedArtifactRecord]:
        schema = validate_project_schema(project_code)
        with self._ro_session_cm(schema, allowed_domains) as s:
            rows = s.execute(
                text(
                    "SELECT artifact_id, version_id, created_by, data_domain, artifact_type, "
                    "title_fa, applied_filters_json, source_citations_json, echarts_spec_json, "
                    "png_jailed_path, xlsx_jailed_path, editable_markdown_body, created_at "
                    "FROM saved_artifacts ORDER BY created_at DESC"
                )
            ).fetchall()
            return [self._row_to_record(r, project_code) for r in rows]

    def get_scoped(
        self, project_code: str, artifact_id: str, allowed_domains: list[str]
    ) -> SavedArtifactRecord | None:
        schema = validate_project_schema(project_code)
        with self._ro_session_cm(schema, allowed_domains) as s:
            row = s.execute(
                text(
                    "SELECT artifact_id, version_id, created_by, data_domain, artifact_type, "
                    "title_fa, applied_filters_json, source_citations_json, echarts_spec_json, "
                    "png_jailed_path, xlsx_jailed_path, editable_markdown_body, created_at "
                    "FROM saved_artifacts WHERE artifact_id = :aid"
                ),
                {"aid": artifact_id},
            ).fetchone()
            if not row:
                return None
            rec = self._row_to_record(row, project_code)
            if rec.data_domain not in set(allowed_domains):
                raise PermissionError("DOMAIN_RLS_FORBIDDEN")
            return rec

    def resolve_download_file(self, project_root: Path, rec: SavedArtifactRecord, file_type: str) -> Path:
        raw_path = rec.png_jailed_path if file_type == "png" else rec.xlsx_jailed_path
        if not raw_path:
            raise FileNotFoundError(f"Artifact has no {file_type} file")
        p = resolve_jailed_path(project_root, raw_path)
        if not p.exists():
            raise FileNotFoundError(f"File missing on disk: {p}")
        return p
