"""
IAM & Project Registry Store (T2.1 - T2.4)
Provides a clean in-memory / PostgreSQL-backed store for users, project memberships,
projects, and security audit logs.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass
class UserRecord:
    user_id: str
    username: str
    password_argon2_hash: str
    must_change_password: bool = True
    is_system_admin: bool = False
    is_active: bool = True
    session_epoch: int = 1
    created_by: str | None = None


@dataclass
class ProjectRecord:
    project_id: str
    project_code: str
    db_schema_name: str
    project_title_fa: str
    inbox_unc_path: str
    pbirs_report_path: str
    active_version_id: str | None = None
    speckle_project_id: str | None = None
    is_active: bool = True
    input_quota_bytes: int = 5 * 1024**3


@dataclass
class MembershipRecord:
    project_id: str
    user_id: str
    role_code: str  # 'MANAGER', 'OPERATOR', 'VIEWER'
    allowed_domains: list[str] = field(
        default_factory=lambda: ["4D_PLANNING", "5D_COST", "PROCUREMENT", "CONTRACTS_DOCS"]
    )
    granted_by: str = ""
    revoked_at: str | None = None


class InMemoryIamStore:
    def __init__(self) -> None:
        self.users_by_id: dict[str, UserRecord] = {}
        self.users_by_name: dict[str, UserRecord] = {}
        self.projects_by_id: dict[str, ProjectRecord] = {}
        self.projects_by_code: dict[str, ProjectRecord] = {}
        self.memberships: dict[tuple[str, str], MembershipRecord] = {}
        self.audit_logs: list[dict[str, Any]] = []

    def add_project(self, proj: ProjectRecord) -> None:
        self.projects_by_id[proj.project_id] = proj
        self.projects_by_code[proj.project_code] = proj

    def get_project_by_code(self, code: str) -> ProjectRecord | None:
        return self.projects_by_code.get(code)

    def get_project_by_id(self, project_id: str) -> ProjectRecord | None:
        return self.projects_by_id.get(project_id)

    def get_project_by_speckle_id(self, speckle_id: str) -> ProjectRecord | None:
        for p in self.projects_by_id.values():
            if p.speckle_project_id == speckle_id:
                return p
        return None

    def add_user(self, user: UserRecord) -> None:
        self.users_by_id[user.user_id] = user
        self.users_by_name[user.username] = user

    def get_user_by_username(self, username: str) -> UserRecord | None:
        return self.users_by_name.get(username)

    def get_user_by_id(self, user_id: str) -> UserRecord | None:
        return self.users_by_id.get(user_id)

    def set_membership(self, mem: MembershipRecord) -> None:
        self.memberships[(mem.project_id, mem.user_id)] = mem

    def get_active_membership(self, project_id: str, user_id: str) -> MembershipRecord | None:
        mem = self.memberships.get((project_id, user_id))
        if mem and mem.revoked_at is None:
            return mem
        return None

    def list_user_active_memberships(self, user_id: str) -> list[MembershipRecord]:
        return [
            m
            for (_, uid), m in self.memberships.items()
            if uid == user_id and m.revoked_at is None
        ]

    def revoke_membership(self, project_id: str, user_id: str) -> None:
        mem = self.memberships.get((project_id, user_id))
        if mem:
            mem.revoked_at = datetime.now(UTC).isoformat()

    def increment_session_epoch(self, user_id: str) -> int:
        user = self.users_by_id[user_id]
        user.session_epoch += 1
        return user.session_epoch

    def update_user_password(self, user_id: str, password_hash: str, must_change_password: bool) -> None:
        user = self.users_by_id[user_id]
        user.password_argon2_hash = password_hash
        user.must_change_password = must_change_password

    def disable_user(self, user_id: str) -> None:
        user = self.users_by_id[user_id]
        user.is_active = False

    def enable_user(self, user_id: str) -> None:
        user = self.users_by_id[user_id]
        user.is_active = True

    def revoke_user_sessions(self, user_id: str) -> int:
        from backend.app.core.redis_client import revoke_all_user_sessions

        self.increment_session_epoch(user_id)
        return revoke_all_user_sessions(user_id)

    def append_audit_log(self, entry: dict[str, Any]) -> None:
        self.audit_logs.append(entry)

    def list_audit_logs(self, action_code: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        from backend.app.iam.audit import sanitize_audit_metadata

        items = self.audit_logs
        if action_code:
            items = [e for e in items if e.get("action_type") == action_code]
        result: list[dict[str, Any]] = []
        for entry in reversed(items):
            meta = entry.get("metadata_json") if "metadata_json" in entry else entry.get("metadata")
            result.append(
                {
                    "log_id": entry.get("log_id"),
                    "actor_user_id": entry.get("actor_user_id"),
                    "target_user_id": entry.get("target_user_id"),
                    "project_id": entry.get("project_id"),
                    "action_type": entry.get("action_type"),
                    "metadata": sanitize_audit_metadata(meta if isinstance(meta, dict) else {}),
                    "created_at": entry.get("created_at"),
                }
            )
            if limit > 0 and len(result) >= limit:
                break
        return result


_default_iam_store: Any = None


def get_iam_store() -> Any:
    global _default_iam_store
    if _default_iam_store is None:
        from backend.app.core.config import get_settings

        if get_settings().use_postgres_store:
            from backend.app.iam.pg_store import PostgresIamStore

            _default_iam_store = PostgresIamStore()
        else:
            _default_iam_store = InMemoryIamStore()
    return _default_iam_store


def reset_iam_store(store: Any = None) -> Any:
    global _default_iam_store
    _default_iam_store = store if store is not None else InMemoryIamStore()
    return _default_iam_store
