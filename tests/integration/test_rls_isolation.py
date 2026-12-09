import os

import pytest

from db.provision_projects import load_sql


def test_rls_sql_enforces_force_rls_and_isolated_roles():
    rls_sql = load_sql("004_rls_policies.sql", "proj_01")
    assert "bim_readonly_app" in rls_sql
    assert "NOBYPASSRLS" in rls_sql
    assert "pbirs_reader_proj_01" in rls_sql
    for tbl in [
        "bim_5d_cost_ledger",
        "procurement_items",
        "version_documents",
        "saved_artifacts",
        "schedule_activities",
    ]:
        assert f"ALTER TABLE proj_01.{tbl} ENABLE ROW LEVEL SECURITY;" in rls_sql
        assert f"ALTER TABLE proj_01.{tbl} FORCE ROW LEVEL SECURITY;" in rls_sql


def test_live_rls_isolation_if_available():
    dsn = os.getenv("TEST_PG_DSN")
    if not dsn:
        pytest.skip("TEST_PG_DSN not set; skipping live PostgreSQL RLS isolation test")
    import psycopg

    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute("SET LOCAL ROLE bim_readonly_app")
            cur.execute("SET LOCAL app.allowed_domains = '4D_PLANNING'")
            cur.execute("SELECT COUNT(*) FROM proj_01.bim_5d_cost_ledger")
            assert cur.fetchone()[0] == 0
            cur.execute("SELECT COUNT(*) FROM proj_01.procurement_items")
            assert cur.fetchone()[0] == 0
            cur.execute("SELECT COUNT(*) FROM proj_01.version_documents")
            assert cur.fetchone()[0] == 0
        conn.rollback()
        with conn.cursor() as cur:
            cur.execute("SET LOCAL ROLE pbirs_reader_proj_01")
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                cur.execute("SELECT * FROM proj_02.v_4d_delayed_activities")
