import pytest

from backend.app.core.db import (
    build_ro_scope_statements,
    sanitize_allowed_domains,
    validate_project_schema,
)


def test_validate_project_schema_whitelist():
    assert validate_project_schema("proj_01", {"proj_01", "proj_02"}) == "proj_01"
    assert validate_project_schema("proj_10") == "proj_10"

    for bad in [
        "proj_01; DROP TABLE users;",
        "public",
        "core_iam_finops",
        "proj_1",
        "proj_abc",
        "../proj_01",
    ]:
        with pytest.raises(ValueError):
            validate_project_schema(bad, {"proj_01", "proj_02"})

    with pytest.raises(ValueError):
        validate_project_schema("proj_03", {"proj_01", "proj_02"})


def test_build_ro_scope_statements_uses_set_local():
    stmts = build_ro_scope_statements(
        "proj_02",
        ["4D_PLANNING", "INVALID_DOMAIN", "5D_COST"],
        registered_schemas={"proj_01", "proj_02"},
    )
    sqls = [s[0] for s in stmts]
    assert sqls[0] == "SET LOCAL ROLE bim_readonly_app"
    assert sqls[1] == "SET LOCAL search_path TO proj_02, pg_catalog"
    assert sqls[2] == "SET LOCAL app.allowed_domains = :domains"
    assert stmts[2][1] == {"domains": "4D_PLANNING,5D_COST"}
    assert sqls[3] == "SET LOCAL statement_timeout = '10000ms'"
    # Ensure SET LOCAL (transaction-scoped) is used everywhere, never session-scoped SET
    for sql in sqls:
        assert sql.startswith("SET LOCAL ")


def test_sanitize_allowed_domains():
    assert sanitize_allowed_domains(["4D_PLANNING", "DROP TABLE", "CONTRACTS_DOCS"]) == "4D_PLANNING,CONTRACTS_DOCS"
