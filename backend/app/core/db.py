"""
Database Session & Transaction-Scoped Isolation (T1.4)
Provides get_project_ro_session(project_schema, allowed_domains) using
SET LOCAL search_path, SET LOCAL ROLE bim_readonly_app, SET LOCAL app.allowed_domains,
and statement_timeout = '10000ms'.
Zero state leaks across pooled connections after commit/rollback.
"""
from __future__ import annotations

import re
from contextlib import asynccontextmanager, contextmanager
from typing import AsyncIterator, Iterator, Sequence

from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.app.core.config import get_settings

PROJECT_SCHEMA_RE = re.compile(r"^proj_[0-9]{2,4}$")
VALID_DOMAINS = frozenset({"4D_PLANNING", "5D_COST", "PROCUREMENT", "CONTRACTS_DOCS"})


def validate_project_schema(
    project_schema: str,
    registered_schemas: set[str] | None = None,
) -> str:
    """Whitelist project schema name against ^proj_[0-9]{2,4}$ and optional registry."""
    if not PROJECT_SCHEMA_RE.match(project_schema):
        raise ValueError(f"Invalid project schema identifier: {project_schema!r}")
    if registered_schemas is not None and project_schema not in registered_schemas:
        raise ValueError(f"Unregistered project schema: {project_schema!r}")
    return project_schema


def sanitize_allowed_domains(allowed_domains: Sequence[str]) -> str:
    cleaned = [d for d in allowed_domains if d in VALID_DOMAINS]
    return ",".join(cleaned)


def build_ro_scope_statements(
    project_schema: str,
    allowed_domains: Sequence[str],
    registered_schemas: set[str] | None = None,
) -> list[tuple[str, dict]]:
    """
    Returns ordered (sql, params) statements to lock down a read-only transaction
    with SET LOCAL so pooled connections never leak tenant/domain state.
    """
    schema = validate_project_schema(project_schema, registered_schemas)
    domains_csv = sanitize_allowed_domains(allowed_domains)
    return [
        ("SET LOCAL ROLE bim_readonly_app", {}),
        (f"SET LOCAL search_path TO {schema}, pg_catalog", {}),
        ("SET LOCAL app.allowed_domains = :domains", {"domains": domains_csv}),
        ("SET LOCAL statement_timeout = '10000ms'", {}),
    ]


_sync_engine = None
_async_engine = None


def get_sync_engine():
    global _sync_engine
    if _sync_engine is None:
        _sync_engine = create_engine(
            get_settings().sync_database_url,
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20,
        )
    return _sync_engine


def get_async_engine():
    global _async_engine
    if _async_engine is None:
        _async_engine = create_async_engine(
            get_settings().async_database_url,
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20,
        )
    return _async_engine


@contextmanager
def get_project_ro_sync_session(
    project_schema: str,
    allowed_domains: Sequence[str],
    registered_schemas: set[str] | None = None,
) -> Iterator[Session]:
    SessionLocal = sessionmaker(bind=get_sync_engine(), expire_on_commit=False)
    session = SessionLocal()
    try:
        with session.begin():
            for sql, params in build_ro_scope_statements(
                project_schema, allowed_domains, registered_schemas
            ):
                session.execute(text(sql), params)
            yield session
    finally:
        session.close()


@asynccontextmanager
async def get_project_ro_session(
    project_schema: str,
    allowed_domains: Sequence[str],
    registered_schemas: set[str] | None = None,
) -> AsyncIterator[AsyncSession]:
    AsyncSessionLocal = async_sessionmaker(bind=get_async_engine(), expire_on_commit=False)
    async with AsyncSessionLocal() as session:
        async with session.begin():
            for sql, params in build_ro_scope_statements(
                project_schema, allowed_domains, registered_schemas
            ):
                await session.execute(text(sql), params)
            yield session
