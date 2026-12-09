"""
PostgreSQL-backed Ingestion & Version Store (A2.2)
Persists data_versions in {project_schema}.data_versions and active_version_id in
core_iam_finops.projects.
"""
from __future__ import annotations

import json
import uuid
from collections.abc import Callable
from datetime import date, datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from backend.app.core.db import get_sync_engine, validate_project_schema
from backend.app.ingestion.publisher import VersionRecord


def _default_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_sync_engine(), expire_on_commit=False)


class PostgresIngestionStore:
    def __init__(self, session_factory: Callable[[], Session] | None = None) -> None:
        self._session_factory = session_factory

    def _session(self) -> Session:
        if self._session_factory is None:
            self._session_factory = _default_session_factory()
        return self._session_factory()

    @staticmethod
    def _row_to_version(row: Any, project_code: str) -> VersionRecord:
        return VersionRecord(
            version_id=str(row.version_id),
            project_code=project_code,
            version_number=int(row.version_number),
            cutoff_date_jalali=row.cutoff_date_jalali,
            publish_state=row.publish_state,
            validation_errors_json=list(row.validation_errors_json or []),
            published_at=row.published_at.isoformat() if row.published_at else None,
        )

    @property
    def active_version_by_project(self) -> dict[str, str]:
        with self._session() as s:
            rows = s.execute(
                text(
                    "SELECT project_code, active_version_id FROM core_iam_finops.projects "
                    "WHERE active_version_id IS NOT NULL"
                )
            ).fetchall()
            return {r.project_code: str(r.active_version_id) for r in rows}

    def add_version(self, v: VersionRecord) -> None:
        schema = validate_project_schema(v.project_code)
        with self._session() as s, s.begin():
            s.execute(
                text(
                    f"INSERT INTO {schema}.data_versions "
                    "(version_id, version_number, cutoff_date_miladi, cutoff_date_jalali, "
                    "default_euro_rate_ktmn, publish_state, validation_errors_json, published_by, published_at) "
                    "VALUES (:vid, :vnum, :cmil, :cjal, 75.000, :state, CAST(:errs AS jsonb), :pby, :pat) "
                    "ON CONFLICT (version_id) DO UPDATE SET "
                    "publish_state = EXCLUDED.publish_state, "
                    "validation_errors_json = EXCLUDED.validation_errors_json, "
                    "published_at = EXCLUDED.published_at"
                ),
                {
                    "vid": v.version_id,
                    "vnum": v.version_number,
                    "cmil": date.today(),
                    "cjal": v.cutoff_date_jalali,
                    "state": v.publish_state,
                    "errs": json.dumps(v.validation_errors_json, ensure_ascii=False),
                    "pby": str(uuid.UUID(int=0)),
                    "pat": v.published_at,
                },
            )

    def get_version(self, version_id: str, project_code: str | None = None) -> VersionRecord | None:
        with self._session() as s:
            if project_code:
                schemas = [validate_project_schema(project_code)]
            else:
                rows = s.execute(text("SELECT project_code FROM core_iam_finops.projects")).fetchall()
                schemas = [validate_project_schema(r.project_code) for r in rows]
            for schema in schemas:
                row = s.execute(
                    text(
                        f"SELECT version_id, version_number, cutoff_date_jalali, publish_state, "
                        f"validation_errors_json, published_at FROM {schema}.data_versions "
                        "WHERE version_id = :vid"
                    ),
                    {"vid": version_id},
                ).fetchone()
                if row:
                    return self._row_to_version(row, schema)
        return None

    def list_project_versions(self, project_code: str) -> list[VersionRecord]:
        schema = validate_project_schema(project_code)
        with self._session() as s:
            rows = s.execute(
                text(
                    f"SELECT version_id, version_number, cutoff_date_jalali, publish_state, "
                    f"validation_errors_json, published_at FROM {schema}.data_versions "
                    "ORDER BY version_number ASC"
                )
            ).fetchall()
            return [self._row_to_version(r, project_code) for r in rows]

    def set_version_state(
        self,
        project_code: str,
        version_id: str,
        publish_state: str,
        published_at: datetime | None = None,
    ) -> None:
        schema = validate_project_schema(project_code)
        with self._session() as s, s.begin():
            s.execute(
                text(
                    f"UPDATE {schema}.data_versions "
                    "SET publish_state = :st, published_at = COALESCE(:pat, published_at) "
                    "WHERE version_id = :vid"
                ),
                {"st": publish_state, "pat": published_at, "vid": version_id},
            )

    def set_active_version(self, project_code: str, version_id: str) -> None:
        with self._session() as s, s.begin():
            s.execute(
                text(
                    "UPDATE core_iam_finops.projects SET active_version_id = :vid "
                    "WHERE project_code = :code"
                ),
                {"vid": version_id, "code": project_code},
            )
