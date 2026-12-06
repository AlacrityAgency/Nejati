import os
import re
import uuid
import pytest
from db.provision_projects import load_sql, validate_schema_name, provision_projects

EXPECTED_CORE_TABLES = [
    "projects",
    "users",
    "project_memberships",
    "llm_providers",
    "flux_project_budgets",
    "flux_call_receipts",
    "security_audit_logs",
]

EXPECTED_PROJECT_TABLES = [
    "data_versions",
    "dim_calendar",
    "bim_elements",
    "schedule_activities",
    "bim_4d_links",
    "task_daily_weights",
    "element_daily_cashflow",
    "bim_5d_cost_ledger",
    "procurement_items",
    "document_blobs",
    "document_chunks",
    "version_documents",
    "procurement_activity_links",
    "procurement_evidence_links",
    "activity_boq_links",
    "saved_artifacts",
    "chat_sessions",
    "chat_messages",
]


def test_sql_templates_contain_all_required_tables_and_views():
    core_sql = load_sql("001_core_iam_finops.sql")
    for tbl in EXPECTED_CORE_TABLES:
        assert f"core_iam_finops.{tbl}" in core_sql
    assert "hard_stop_reached" in core_sql
    assert "BIGINT" in core_sql

    proj_sql = load_sql("002_project_schema_template.sql", "proj_01")
    for tbl in EXPECTED_PROJECT_TABLES:
        assert f"proj_01.{tbl}" in proj_sql
    pk_lines = [line for line in proj_sql.splitlines() if "PRIMARY KEY" in line]
    assert pk_lines and all("COALESCE" not in line for line in pk_lines)

    views_sql = load_sql("003_semantic_views_and_fn.sql", "proj_01")
    assert "proj_01.fn_cashflow_str_summary" in views_sql
    assert "proj_01.v_4d_delayed_activities" in views_sql
    assert "proj_01.v_5d_cost_summary" in views_sql
    assert "proj_01.v_procurement_overdue_chain" in views_sql


def test_live_postgres_provisioning_if_available():
    dsn = os.getenv("TEST_PG_DSN")
    if not dsn:
        pytest.skip("TEST_PG_DSN not set; skipping live PostgreSQL provisioning check")
    import psycopg

    schemas = provision_projects(count=10, dsn=dsn)
    assert schemas == [f"proj_{i:02d}" for i in range(1, 11)]
    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT schema_name FROM information_schema.schemata WHERE schema_name LIKE 'proj_%' ORDER BY schema_name"
            )
            found = [r[0] for r in cur.fetchall()]
            for s in schemas:
                assert s in found
