#!/usr/bin/env python3
"""
Idempotent Project Schema Provisioner (T1.2)
Creates core_iam_finops tables and provisions proj_01 .. proj_N isolated schemas,
semantic views, fn_cashflow_str_summary, and RLS policies.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import uuid
from pathlib import Path

SCHEMA_RE = re.compile(r"^proj_[0-9]{2,4}$")
MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


def validate_schema_name(schema_name: str) -> str:
    if not SCHEMA_RE.match(schema_name):
        raise ValueError(f"Invalid project schema name: {schema_name!r}")
    return schema_name


def load_sql(filename: str, schema_name: str | None = None) -> str:
    sql = (MIGRATIONS_DIR / filename).read_text(encoding="utf-8")
    if schema_name is not None:
        validate_schema_name(schema_name)
        sql = sql.replace("{SCHEMA_NAME}", schema_name)
    return sql


def get_dsn() -> str:
    host = os.getenv("POSTGRES_HOST", "127.0.0.1")
    port = os.getenv("POSTGRES_PORT", "5432")
    db = os.getenv("POSTGRES_DB", "bim_portal")
    user = os.getenv("POSTGRES_USER", "bim_admin")
    password = os.getenv("POSTGRES_PASSWORD", "")
    return f"postgresql://{user}:{password}@{host}:{port}/{db}"


def provision_projects(count: int = 10, dsn: str | None = None) -> list[str]:
    import psycopg  # type: ignore

    if count < 1 or count > 9999:
        raise ValueError("count must be between 1 and 9999")

    conn_str = dsn or get_dsn()
    created_schemas: list[str] = []

    with psycopg.connect(conn_str, autocommit=False) as conn:
        with conn.cursor() as cur:
            # 1. Core IAM & FinOps schema
            cur.execute(load_sql("001_core_iam_finops.sql"))

            # 2. Provision proj_01 .. proj_NN
            for idx in range(1, count + 1):
                code = f"proj_{idx:02d}"
                validate_schema_name(code)
                cur.execute(load_sql("002_project_schema_template.sql", code))
                cur.execute(load_sql("003_semantic_views_and_fn.sql", code))
                cur.execute(load_sql("004_rls_policies.sql", code))

                project_uuid = uuid.uuid5(uuid.NAMESPACE_DNS, f"bim-portal.{code}")
                cur.execute(
                    """
                    INSERT INTO core_iam_finops.projects (
                        project_id, project_code, db_schema_name, project_title_fa,
                        inbox_unc_path, pbirs_report_path
                    ) VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (project_code) DO NOTHING
                    """,
                    (
                        str(project_uuid),
                        code,
                        code,
                        f"پروژه {idx:02d}",
                        f"\\\\server\\BIM_Portal_Data\\Projects\\Proj_{idx:02d}\\Inbox",
                        f"/reports/{code}/MainReport",
                    ),
                )
                created_schemas.append(code)
        conn.commit()
    return created_schemas


def main() -> int:
    parser = argparse.ArgumentParser(description="Provision isolated BIM project schemas in PostgreSQL 16.")
    parser.add_argument("--count", type=int, default=10, help="Number of project schemas (default: 10)")
    parser.add_argument("--dsn", help="Optional PostgreSQL DSN")
    args = parser.parse_args()

    schemas = provision_projects(count=args.count, dsn=args.dsn)
    print(f"Provisioned {len(schemas)} schemas: {', '.join(schemas)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
