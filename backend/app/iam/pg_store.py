"""
PostgreSQL-backed IAM & Project Registry Store (A2.1)
Implements the same interface as InMemoryIamStore against core_iam_finops schema.
"""
from __future__ import annotations

import json
import uuid
from collections.abc import Callable
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from backend.app.core.db import get_sync_engine
from backend.app.iam.store import MembershipRecord, ProjectRecord, UserRecord


def _default_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_sync_engine(), expire_on_commit=False)


class PostgresIamStore:
    def __init__(self, session_factory: Callable[[], Session] | None = None) -> None:
        self._session_factory = session_factory

    def _session(self) -> Session:
        if self._session_factory is None:
            self._session_factory = _default_session_factory()
        return self._session_factory()

    @staticmethod
    def _row_to_project(row: Any) -> ProjectRecord:
        return ProjectRecord(
            project_id=str(row.project_id),
            project_code=row.project_code,
            db_schema_name=row.db_schema_name,
            project_title_fa=row.project_title_fa,
            inbox_unc_path=row.inbox_unc_path,
            pbirs_report_path=row.pbirs_report_path,
            active_version_id=str(row.active_version_id) if row.active_version_id else None,
            speckle_project_id=row.speckle_project_id,
            is_active=bool(row.is_active),
            input_quota_bytes=int(getattr(row, "input_quota_bytes", 5 * 1024**3) or (5 * 1024**3)),
        )

    @staticmethod
    def _row_to_user(row: Any) -> UserRecord:
        return UserRecord(
            user_id=str(row.user_id),
            username=row.username,
            password_argon2_hash=row.password_argon2_hash,
            must_change_password=bool(row.must_change_password),
            is_system_admin=bool(row.is_system_admin),
            is_active=bool(row.is_active),
            session_epoch=int(row.session_epoch),
            created_by=str(row.created_by) if row.created_by else None,
        )

    @staticmethod
    def _row_to_membership(row: Any) -> MembershipRecord:
        return MembershipRecord(
            project_id=str(row.project_id),
            user_id=str(row.user_id),
            role_code=row.role_code,
            allowed_domains=list(row.allowed_domains or []),
            granted_by=str(row.granted_by),
            revoked_at=row.revoked_at.isoformat() if row.revoked_at else None,
        )

    @property
    def users_by_id(self) -> dict[str, UserRecord]:
        with self._session() as s:
            rows = s.execute(
                text(
                    "SELECT user_id, username, password_argon2_hash, must_change_password, "
                    "is_system_admin, is_active, session_epoch, created_by "
                    "FROM core_iam_finops.users"
                )
            ).fetchall()
            return {str(r.user_id): self._row_to_user(r) for r in rows}

    @property
    def projects_by_code(self) -> dict[str, ProjectRecord]:
        with self._session() as s:
            rows = s.execute(
                text(
                    "SELECT project_id, project_code, db_schema_name, project_title_fa, "
                    "inbox_unc_path, pbirs_report_path, input_quota_bytes, "
                    "active_version_id, speckle_project_id, is_active "
                    "FROM core_iam_finops.projects"
                )
            ).fetchall()
            return {r.project_code: self._row_to_project(r) for r in rows}

    @property
    def audit_logs(self) -> list[dict[str, Any]]:
        with self._session() as s:
            rows = s.execute(
                text(
                    "SELECT log_id, actor_user_id, target_user_id, project_id, action_type, "
                    "metadata_json, created_at FROM core_iam_finops.security_audit_logs "
                    "ORDER BY log_id ASC"
                )
            ).fetchall()
            return [
                {
                    "log_id": r.log_id,
                    "actor_user_id": str(r.actor_user_id),
                    "target_user_id": str(r.target_user_id) if r.target_user_id else None,
                    "project_id": str(r.project_id) if r.project_id else None,
                    "action_type": r.action_type,
                    "metadata": r.metadata_json,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in rows
            ]

    def add_project(self, proj: ProjectRecord) -> None:
        with self._session() as s, s.begin():
            s.execute(
                text(
                    "INSERT INTO core_iam_finops.projects "
                    "(project_id, project_code, db_schema_name, project_title_fa, inbox_unc_path, "
                    "pbirs_report_path, input_quota_bytes, active_version_id, speckle_project_id, is_active) "
                    "VALUES (:pid, :code, :schema, :title, :inbox, :pbirs, :quota, :avid, :speckle, :active) "
                    "ON CONFLICT (project_id) DO UPDATE SET "
                    "project_title_fa = EXCLUDED.project_title_fa, "
                    "input_quota_bytes = EXCLUDED.input_quota_bytes, "
                    "active_version_id = EXCLUDED.active_version_id, "
                    "is_active = EXCLUDED.is_active"
                ),
                {
                    "pid": proj.project_id,
                    "code": proj.project_code,
                    "schema": proj.db_schema_name,
                    "title": proj.project_title_fa,
                    "inbox": proj.inbox_unc_path,
                    "pbirs": proj.pbirs_report_path,
                    "quota": proj.input_quota_bytes,
                    "avid": proj.active_version_id,
                    "speckle": proj.speckle_project_id,
                    "active": proj.is_active,
                },
            )

    def get_project_by_code(self, code: str) -> ProjectRecord | None:
        with self._session() as s:
            row = s.execute(
                text(
                    "SELECT project_id, project_code, db_schema_name, project_title_fa, "
                    "inbox_unc_path, pbirs_report_path, input_quota_bytes, "
                    "active_version_id, speckle_project_id, is_active "
                    "FROM core_iam_finops.projects WHERE project_code = :code"
                ),
                {"code": code},
            ).fetchone()
            return self._row_to_project(row) if row else None

    def get_project_by_id(self, project_id: str) -> ProjectRecord | None:
        with self._session() as s:
            row = s.execute(
                text(
                    "SELECT project_id, project_code, db_schema_name, project_title_fa, "
                    "inbox_unc_path, pbirs_report_path, input_quota_bytes, "
                    "active_version_id, speckle_project_id, is_active "
                    "FROM core_iam_finops.projects WHERE project_id = :pid"
                ),
                {"pid": project_id},
            ).fetchone()
            return self._row_to_project(row) if row else None

    def get_project_by_speckle_id(self, speckle_id: str) -> ProjectRecord | None:
        with self._session() as s:
            row = s.execute(
                text(
                    "SELECT project_id, project_code, db_schema_name, project_title_fa, "
                    "inbox_unc_path, pbirs_report_path, input_quota_bytes, "
                    "active_version_id, speckle_project_id, is_active "
                    "FROM core_iam_finops.projects WHERE speckle_project_id = :sid"
                ),
                {"sid": speckle_id},
            ).fetchone()
            return self._row_to_project(row) if row else None

    def add_user(self, user: UserRecord) -> None:
        with self._session() as s, s.begin():
            s.execute(
                text(
                    "INSERT INTO core_iam_finops.users "
                    "(user_id, username, password_argon2_hash, must_change_password, "
                    "is_system_admin, is_active, session_epoch, created_by) "
                    "VALUES (:uid, :uname, :pwhash, :mcp, :admin, :active, :epoch, :cby) "
                    "ON CONFLICT (user_id) DO UPDATE SET "
                    "password_argon2_hash = EXCLUDED.password_argon2_hash, "
                    "must_change_password = EXCLUDED.must_change_password, "
                    "is_active = EXCLUDED.is_active, "
                    "session_epoch = EXCLUDED.session_epoch"
                ),
                {
                    "uid": user.user_id,
                    "uname": user.username,
                    "pwhash": user.password_argon2_hash,
                    "mcp": user.must_change_password,
                    "admin": user.is_system_admin,
                    "active": user.is_active,
                    "epoch": user.session_epoch,
                    "cby": user.created_by,
                },
            )

    def get_user_by_username(self, username: str) -> UserRecord | None:
        with self._session() as s:
            row = s.execute(
                text(
                    "SELECT user_id, username, password_argon2_hash, must_change_password, "
                    "is_system_admin, is_active, session_epoch, created_by "
                    "FROM core_iam_finops.users WHERE username = :uname"
                ),
                {"uname": username},
            ).fetchone()
            return self._row_to_user(row) if row else None

    def get_user_by_id(self, user_id: str) -> UserRecord | None:
        with self._session() as s:
            row = s.execute(
                text(
                    "SELECT user_id, username, password_argon2_hash, must_change_password, "
                    "is_system_admin, is_active, session_epoch, created_by "
                    "FROM core_iam_finops.users WHERE user_id = :uid"
                ),
                {"uid": user_id},
            ).fetchone()
            return self._row_to_user(row) if row else None

    def update_user_password(self, user_id: str, password_hash: str, must_change_password: bool) -> None:
        with self._session() as s, s.begin():
            s.execute(
                text(
                    "UPDATE core_iam_finops.users "
                    "SET password_argon2_hash = :h, must_change_password = :mcp "
                    "WHERE user_id = :uid"
                ),
                {"h": password_hash, "mcp": must_change_password, "uid": user_id},
            )

    def disable_user(self, user_id: str) -> None:
        with self._session() as s, s.begin():
            s.execute(
                text("UPDATE core_iam_finops.users SET is_active = FALSE WHERE user_id = :uid"),
                {"uid": user_id},
            )

    def enable_user(self, user_id: str) -> None:
        with self._session() as s, s.begin():
            s.execute(
                text("UPDATE core_iam_finops.users SET is_active = TRUE WHERE user_id = :uid"),
                {"uid": user_id},
            )

    def revoke_user_sessions(self, user_id: str) -> int:
        from backend.app.core.redis_client import revoke_all_user_sessions

        self.increment_session_epoch(user_id)
        return revoke_all_user_sessions(user_id)

    def set_membership(self, mem: MembershipRecord) -> None:
        with self._session() as s, s.begin():
            s.execute(
                text(
                    "INSERT INTO core_iam_finops.project_memberships "
                    "(project_id, user_id, role_code, allowed_domains, granted_by, revoked_at) "
                    "VALUES (:pid, :uid, :role, :domains, :gby, NULL) "
                    "ON CONFLICT (project_id, user_id) DO UPDATE SET "
                    "role_code = EXCLUDED.role_code, "
                    "allowed_domains = EXCLUDED.allowed_domains, "
                    "granted_by = EXCLUDED.granted_by, "
                    "revoked_at = NULL"
                ),
                {
                    "pid": mem.project_id,
                    "uid": mem.user_id,
                    "role": mem.role_code,
                    "domains": list(mem.allowed_domains),
                    "gby": mem.granted_by or mem.user_id,
                },
            )

    def get_active_membership(self, project_id: str, user_id: str) -> MembershipRecord | None:
        with self._session() as s:
            row = s.execute(
                text(
                    "SELECT project_id, user_id, role_code, allowed_domains, granted_by, revoked_at "
                    "FROM core_iam_finops.project_memberships "
                    "WHERE project_id = :pid AND user_id = :uid AND revoked_at IS NULL"
                ),
                {"pid": project_id, "uid": user_id},
            ).fetchone()
            return self._row_to_membership(row) if row else None

    def list_user_active_memberships(self, user_id: str) -> list[MembershipRecord]:
        with self._session() as s:
            rows = s.execute(
                text(
                    "SELECT project_id, user_id, role_code, allowed_domains, granted_by, revoked_at "
                    "FROM core_iam_finops.project_memberships "
                    "WHERE user_id = :uid AND revoked_at IS NULL"
                ),
                {"uid": user_id},
            ).fetchall()
            return [self._row_to_membership(r) for r in rows]

    def revoke_membership(self, project_id: str, user_id: str) -> None:
        with self._session() as s, s.begin():
            s.execute(
                text(
                    "UPDATE core_iam_finops.project_memberships SET revoked_at = NOW() "
                    "WHERE project_id = :pid AND user_id = :uid"
                ),
                {"pid": project_id, "uid": user_id},
            )

    def increment_session_epoch(self, user_id: str) -> int:
        with self._session() as s, s.begin():
            row = s.execute(
                text(
                    "UPDATE core_iam_finops.users SET session_epoch = session_epoch + 1 "
                    "WHERE user_id = :uid RETURNING session_epoch"
                ),
                {"uid": user_id},
            ).fetchone()
            if not row:
                raise KeyError(f"User not found: {user_id}")
            return int(row.session_epoch)

    def append_audit_log(self, entry: dict[str, Any]) -> None:
        with self._session() as s, s.begin():
            s.execute(
                text(
                    "INSERT INTO core_iam_finops.security_audit_logs "
                    "(actor_user_id, target_user_id, project_id, action_type, metadata_json) "
                    "VALUES (:actor, :target, :pid, :action, CAST(:meta AS jsonb))"
                ),
                {
                    "actor": entry.get("actor_user_id") or str(uuid.UUID(int=0)),
                    "target": entry.get("target_user_id"),
                    "pid": entry.get("project_id"),
                    "action": entry.get("action_type", "UNKNOWN"),
                    "meta": json.dumps(
                        entry.get("metadata_json") or entry.get("metadata") or {},
                        ensure_ascii=False,
                    ),
                },
            )

    def list_audit_logs(self, action_code: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        from backend.app.iam.audit import sanitize_audit_metadata

        with self._session() as s:
            rows = s.execute(
                text(
                    "SELECT log_id, actor_user_id, target_user_id, project_id, action_type, "
                    "metadata_json, created_at FROM core_iam_finops.security_audit_logs "
                    "WHERE (:action IS NULL OR action_type = :action) "
                    "ORDER BY log_id DESC LIMIT :lim"
                ),
                {"action": action_code, "lim": max(1, int(limit))},
            ).fetchall()
            return [
                {
                    "log_id": r.log_id,
                    "actor_user_id": str(r.actor_user_id),
                    "target_user_id": str(r.target_user_id) if r.target_user_id else None,
                    "project_id": str(r.project_id) if r.project_id else None,
                    "action_type": r.action_type,
                    "metadata": sanitize_audit_metadata(
                        r.metadata_json if isinstance(r.metadata_json, dict) else {}
                    ),
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in rows
            ]
