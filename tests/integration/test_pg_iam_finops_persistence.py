"""
Integration test for A2.1: Dual-Mode Repository Pattern & PostgreSQL IAM/FinOps Persistence.
"""
from __future__ import annotations

import uuid
from types import SimpleNamespace

from backend.app.core.config import get_settings
from backend.app.finops.budget_ledger import (
    BudgetLedgerStore,
    get_budget_ledger,
    reset_budget_ledger,
)
from backend.app.finops.pg_ledger import PostgresBudgetLedger, PostgresProviderStore
from backend.app.iam.pg_store import PostgresIamStore
from backend.app.iam.store import (
    InMemoryIamStore,
    MembershipRecord,
    ProjectRecord,
    UserRecord,
    get_iam_store,
    reset_iam_store,
)


class _FakeResult:
    def __init__(self, rows=None):
        self._rows = rows or []

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def fetchall(self):
        return list(self._rows)


class _FakeTx:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _FakeSession:
    def __init__(self, executed: list[tuple[str, dict]]):
        self.executed = executed

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def begin(self):
        return _FakeTx()

    def execute(self, stmt, params=None):
        sql = str(stmt)
        p = dict(params or {})
        self.executed.append((sql, p))
        if "RETURNING session_epoch" in sql:
            return _FakeResult([SimpleNamespace(session_epoch=2)])
        if "FROM core_iam_finops.flux_project_budgets" in sql and "FOR UPDATE" in sql:
            return _FakeResult(
                [
                    SimpleNamespace(
                        project_id=p["pid"],
                        period_key=p["pkey"],
                        cap_micros=50000,
                        spent_micros=0,
                        reserved_micros=0,
                        unknown_micros=0,
                        hard_stop_reached=False,
                    )
                ]
            )
        if "RETURNING project_id, period_key, cap_micros" in sql:
            return _FakeResult(
                [
                    SimpleNamespace(
                        project_id=p["pid"],
                        period_key=p["pkey"],
                        cap_micros=p["cap"],
                        spent_micros=0,
                        reserved_micros=0,
                        unknown_micros=0,
                        review_floor_micros=0,
                    )
                ]
            )
        return _FakeResult([])


def test_dual_mode_selector_switches_between_inmemory_and_postgres(monkeypatch):
    get_settings.cache_clear()
    monkeypatch.setenv("USE_POSTGRES_STORE", "false")
    reset_iam_store(None)
    # Force re-eval by clearing module global
    import backend.app.finops.budget_ledger as fin_mod
    import backend.app.iam.store as iam_mod

    iam_mod._default_iam_store = None
    fin_mod._ledger_store = None
    assert isinstance(get_iam_store(), InMemoryIamStore)
    assert isinstance(get_budget_ledger(), BudgetLedgerStore)

    get_settings.cache_clear()
    monkeypatch.setenv("USE_POSTGRES_STORE", "true")
    iam_mod._default_iam_store = None
    fin_mod._ledger_store = None
    assert isinstance(get_iam_store(), PostgresIamStore)
    assert isinstance(get_budget_ledger(), PostgresBudgetLedger)

    # Restore clean InMemory state for subsequent tests
    get_settings.cache_clear()
    monkeypatch.setenv("USE_POSTGRES_STORE", "false")
    reset_iam_store()
    reset_budget_ledger()


def test_postgres_iam_and_finops_sql_operations():
    executed: list[tuple[str, dict]] = []
    iam = PostgresIamStore(session_factory=lambda: _FakeSession(executed))
    ledger = PostgresBudgetLedger(session_factory=lambda: _FakeSession(executed))
    _ = PostgresProviderStore(session_factory=lambda: _FakeSession(executed))

    pid = str(uuid.uuid4())
    uid = str(uuid.uuid4())
    iam.add_project(
        ProjectRecord(
            project_id=pid,
            project_code="proj_01",
            db_schema_name="proj_01",
            project_title_fa="پروژه ۱",
            inbox_unc_path="\\\\srv\\inbox",
            pbirs_report_path="/reports/proj_01",
        )
    )
    iam.add_user(UserRecord(user_id=uid, username="pm1", password_argon2_hash="hash"))
    iam.set_membership(MembershipRecord(project_id=pid, user_id=uid, role_code="MANAGER"))
    assert iam.increment_session_epoch(uid) == 2

    bucket = ledger.set_budget(pid, "1405-09", 50000)
    assert bucket.cap_micros == 50000
    rec = ledger.reserve_call(pid, "1405-09", uid, estimated_max_micros=1000)
    assert rec.settlement_status == "RESERVED"
    assert any("INSERT INTO core_iam_finops.projects" in s for s, _ in executed)
    assert any("INSERT INTO core_iam_finops.flux_call_receipts" in s for s, _ in executed)
