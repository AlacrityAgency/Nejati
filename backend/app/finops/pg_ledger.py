"""
PostgreSQL-backed FinOps Budget Ledger & LLM Provider Store (A2.1)
Implements the same interface as BudgetLedgerStore & ProviderStore against core_iam_finops.
"""
from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import date, timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from backend.app.core.db import get_sync_engine
from backend.app.finops.budget_ledger import (
    BudgetBucket,
    CallReceipt,
    ProjectBudgetExceededError,
)
from backend.app.llm.adapter import ProviderConfig
from flux_core.budget import compute_cost_micros


def _default_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_sync_engine(), expire_on_commit=False)


class PostgresBudgetLedger:
    def __init__(self, session_factory: Callable[[], Session] | None = None) -> None:
        self._session_factory = session_factory
        self._reserved_by_receipt: dict[str, int] = {}

    def _session(self) -> Session:
        if self._session_factory is None:
            self._session_factory = _default_session_factory()
        return self._session_factory()

    @staticmethod
    def _row_to_bucket(row: Any) -> BudgetBucket:
        return BudgetBucket(
            project_id=str(row.project_id),
            period_key=row.period_key,
            cap_micros=int(row.cap_micros),
            spent_micros=int(row.spent_micros),
            reserved_micros=int(row.reserved_micros),
            unknown_micros=int(row.unknown_micros),
            review_floor_micros=int(row.review_floor_micros),
        )

    @staticmethod
    def _row_to_receipt(row: Any) -> CallReceipt:
        return CallReceipt(
            receipt_id=str(row.receipt_id),
            project_id=str(row.project_id),
            period_key=row.period_key,
            user_id=str(row.user_id),
            call_category=row.call_category,
            settlement_status=row.settlement_status,
            provider_code=row.provider_code,
            model_name=row.model_name,
            rate_in_micros_per_1k=int(row.rate_in_micros_per_1k),
            rate_out_micros_per_1k=int(row.rate_out_micros_per_1k),
            reserved_micros=0,
            raw_baseline_in_local=int(row.raw_baseline_in_local),
            flux_rendered_in_local=int(row.flux_rendered_in_local),
            full_rewrite_out_est=int(row.full_rewrite_out_est),
            saved_artifact_tokens=int(row.saved_artifact_tokens),
            provider_input_tokens=row.provider_input_tokens,
            provider_output_tokens=row.provider_output_tokens,
            settled_cost_micros=row.settled_cost_micros,
            baseline_equiv_micros=int(row.baseline_equiv_micros),
            active_flux_modules=list(row.active_flux_modules or []),
            ttft_ms=row.ttft_ms,
            total_latency_ms=int(row.total_latency_ms),
            created_at=row.created_at.isoformat() if row.created_at else "",
        )

    @property
    def budgets(self) -> dict[tuple[str, str], BudgetBucket]:
        with self._session() as s:
            rows = s.execute(
                text(
                    "SELECT project_id, period_key, cap_micros, spent_micros, "
                    "reserved_micros, unknown_micros, review_floor_micros "
                    "FROM core_iam_finops.flux_project_budgets"
                )
            ).fetchall()
            return {(str(r.project_id), r.period_key): self._row_to_bucket(r) for r in rows}

    @property
    def receipts(self) -> dict[str, CallReceipt]:
        with self._session() as s:
            rows = s.execute(
                text(
                    "SELECT receipt_id, project_id, period_key, user_id, call_category, "
                    "settlement_status, provider_code, model_name, rate_in_micros_per_1k, "
                    "rate_out_micros_per_1k, raw_baseline_in_local, flux_rendered_in_local, "
                    "full_rewrite_out_est, saved_artifact_tokens, provider_input_tokens, "
                    "provider_output_tokens, settled_cost_micros, baseline_equiv_micros, "
                    "active_flux_modules, ttft_ms, total_latency_ms, created_at "
                    "FROM core_iam_finops.flux_call_receipts"
                )
            ).fetchall()
            return {str(r.receipt_id): self._row_to_receipt(r) for r in rows}

    def set_budget(self, project_id: str, period_key: str, cap_micros: int) -> BudgetBucket:
        p_start = date.today().replace(day=1)
        p_end = p_start + timedelta(days=30)
        with self._session() as s, s.begin():
            row = s.execute(
                text(
                    "INSERT INTO core_iam_finops.flux_project_budgets "
                    "(project_id, period_key, period_start, period_end, cap_micros) "
                    "VALUES (:pid, :pkey, :ps, :pe, :cap) "
                    "ON CONFLICT (project_id, period_key) DO UPDATE SET "
                    "cap_micros = EXCLUDED.cap_micros, updated_at = NOW() "
                    "RETURNING project_id, period_key, cap_micros, spent_micros, "
                    "reserved_micros, unknown_micros, review_floor_micros"
                ),
                {"pid": project_id, "pkey": period_key, "ps": p_start, "pe": p_end, "cap": cap_micros},
            ).fetchone()
            return self._row_to_bucket(row)

    def reserve_call(
        self,
        project_id: str,
        period_key: str,
        user_id: str,
        estimated_max_micros: int,
        call_category: str = "CHAT",
        provider_code: str = "default",
        model_name: str = "default",
        rate_in_micros_per_1k: int = 1000,
        rate_out_micros_per_1k: int = 2000,
        raw_baseline_in_local: int = 0,
        flux_rendered_in_local: int = 0,
        full_rewrite_out_est: int = 0,
        active_flux_modules: list[str] | None = None,
    ) -> CallReceipt:
        rid = str(uuid.uuid4())
        baseline_micros = compute_cost_micros(
            raw_baseline_in_local,
            full_rewrite_out_est,
            rate_in_micros_per_1k,
            rate_out_micros_per_1k,
        )
        with self._session() as s, s.begin():
            row = s.execute(
                text(
                    "SELECT project_id, period_key, cap_micros, spent_micros, "
                    "reserved_micros, unknown_micros, hard_stop_reached "
                    "FROM core_iam_finops.flux_project_budgets "
                    "WHERE project_id = :pid AND period_key = :pkey FOR UPDATE"
                ),
                {"pid": project_id, "pkey": period_key},
            ).fetchone()
            if not row:
                raise KeyError("BUDGET_PERIOD_NOT_CONFIGURED")
            projected = (
                int(row.spent_micros)
                + int(row.reserved_micros)
                + int(row.unknown_micros)
                + estimated_max_micros
            )
            if projected > int(row.cap_micros) or bool(row.hard_stop_reached):
                raise ProjectBudgetExceededError(
                    f"PROJECT_BUDGET_EXCEEDED for {project_id} ({period_key})"
                )
            s.execute(
                text(
                    "UPDATE core_iam_finops.flux_project_budgets "
                    "SET reserved_micros = reserved_micros + :res, updated_at = NOW() "
                    "WHERE project_id = :pid AND period_key = :pkey"
                ),
                {"res": estimated_max_micros, "pid": project_id, "pkey": period_key},
            )
            s.execute(
                text(
                    "INSERT INTO core_iam_finops.flux_call_receipts "
                    "(receipt_id, project_id, period_key, user_id, call_category, settlement_status, "
                    "provider_code, model_name, raw_baseline_in_local, flux_rendered_in_local, "
                    "full_rewrite_out_est, rate_in_micros_per_1k, rate_out_micros_per_1k, "
                    "baseline_equiv_micros, active_flux_modules, total_latency_ms) "
                    "VALUES (:rid, :pid, :pkey, :uid, :cat, 'RESERVED', :prov, :model, "
                    ":raw_in, :flux_in, :rew_out, :rin, :rout, :base_m, :mods, 0)"
                ),
                {
                    "rid": rid,
                    "pid": project_id,
                    "pkey": period_key,
                    "uid": user_id,
                    "cat": call_category,
                    "prov": provider_code,
                    "model": model_name,
                    "raw_in": raw_baseline_in_local,
                    "flux_in": flux_rendered_in_local,
                    "rew_out": full_rewrite_out_est,
                    "rin": rate_in_micros_per_1k,
                    "rout": rate_out_micros_per_1k,
                    "base_m": baseline_micros,
                    "mods": list(active_flux_modules or []),
                },
            )
        self._reserved_by_receipt[rid] = estimated_max_micros
        return CallReceipt(
            receipt_id=rid,
            project_id=project_id,
            period_key=period_key,
            user_id=user_id,
            call_category=call_category,
            settlement_status="RESERVED",
            provider_code=provider_code,
            model_name=model_name,
            rate_in_micros_per_1k=rate_in_micros_per_1k,
            rate_out_micros_per_1k=rate_out_micros_per_1k,
            reserved_micros=estimated_max_micros,
            raw_baseline_in_local=raw_baseline_in_local,
            flux_rendered_in_local=flux_rendered_in_local,
            full_rewrite_out_est=full_rewrite_out_est,
            baseline_equiv_micros=baseline_micros,
            active_flux_modules=list(active_flux_modules or []),
        )

    def settle_call(
        self,
        receipt_id: str,
        provider_in_tokens: int,
        provider_out_tokens: int,
        ttft_ms: int,
        total_latency_ms: int,
        reserved_micros: int | None = None,
    ) -> CallReceipt:
        tracked = self._reserved_by_receipt.pop(receipt_id, 0)
        res_amt = reserved_micros if reserved_micros is not None else tracked
        with self._session() as s, s.begin():
            row = s.execute(
                text(
                    "SELECT receipt_id, project_id, period_key, rate_in_micros_per_1k, rate_out_micros_per_1k "
                    "FROM core_iam_finops.flux_call_receipts WHERE receipt_id = :rid"
                ),
                {"rid": receipt_id},
            ).fetchone()
            if not row:
                raise KeyError(receipt_id)
            actual_cost = compute_cost_micros(
                provider_in_tokens,
                provider_out_tokens,
                int(row.rate_in_micros_per_1k),
                int(row.rate_out_micros_per_1k),
            )
            s.execute(
                text(
                    "UPDATE core_iam_finops.flux_project_budgets "
                    "SET reserved_micros = GREATEST(0, reserved_micros - :res), "
                    "spent_micros = spent_micros + :cost, updated_at = NOW() "
                    "WHERE project_id = :pid AND period_key = :pkey"
                ),
                {
                    "res": max(0, res_amt),
                    "cost": actual_cost,
                    "pid": str(row.project_id),
                    "pkey": row.period_key,
                },
            )
            updated = s.execute(
                text(
                    "UPDATE core_iam_finops.flux_call_receipts "
                    "SET settlement_status = 'SETTLED', provider_input_tokens = :pin, "
                    "provider_output_tokens = :pout, settled_cost_micros = :cost, "
                    "ttft_ms = :ttft, total_latency_ms = :lat "
                    "WHERE receipt_id = :rid RETURNING *"
                ),
                {
                    "pin": provider_in_tokens,
                    "pout": provider_out_tokens,
                    "cost": actual_cost,
                    "ttft": ttft_ms,
                    "lat": total_latency_ms,
                    "rid": receipt_id,
                },
            ).fetchone()
            return self._row_to_receipt(updated)

    def mark_unknown(
        self,
        receipt_id: str,
        total_latency_ms: int = 25000,
        reserved_micros: int | None = None,
    ) -> CallReceipt:
        tracked = self._reserved_by_receipt.pop(receipt_id, 0)
        res_amt = reserved_micros if reserved_micros is not None else tracked
        with self._session() as s, s.begin():
            row = s.execute(
                text(
                    "SELECT receipt_id, project_id, period_key "
                    "FROM core_iam_finops.flux_call_receipts WHERE receipt_id = :rid"
                ),
                {"rid": receipt_id},
            ).fetchone()
            if not row:
                raise KeyError(receipt_id)
            s.execute(
                text(
                    "UPDATE core_iam_finops.flux_project_budgets "
                    "SET reserved_micros = GREATEST(0, reserved_micros - :res), "
                    "unknown_micros = unknown_micros + :res, updated_at = NOW() "
                    "WHERE project_id = :pid AND period_key = :pkey"
                ),
                {"res": max(0, res_amt), "pid": str(row.project_id), "pkey": row.period_key},
            )
            updated = s.execute(
                text(
                    "UPDATE core_iam_finops.flux_call_receipts "
                    "SET settlement_status = 'HELD_UNKNOWN', total_latency_ms = :lat "
                    "WHERE receipt_id = :rid RETURNING *"
                ),
                {"lat": total_latency_ms, "rid": receipt_id},
            ).fetchone()
            return self._row_to_receipt(updated)

    def release_reservation(
        self,
        project_id: str,
        period_key: str,
        reserved_micros: int,
        receipt_id: str | None = None,
    ) -> None:
        with self._session() as s, s.begin():
            s.execute(
                text(
                    "UPDATE core_iam_finops.flux_project_budgets "
                    "SET reserved_micros = GREATEST(0, reserved_micros - :res), updated_at = NOW() "
                    "WHERE project_id = :pid AND period_key = :pkey"
                ),
                {"res": max(0, reserved_micros), "pid": project_id, "pkey": period_key},
            )
            if receipt_id:
                self._reserved_by_receipt.pop(receipt_id, None)
                s.execute(
                    text(
                        "UPDATE core_iam_finops.flux_call_receipts "
                        "SET settlement_status = 'RECONCILED', settled_cost_micros = 0 "
                        "WHERE receipt_id = :rid AND settlement_status = 'RESERVED'"
                    ),
                    {"rid": receipt_id},
                )

    def record_zero_call(
        self,
        project_id: str,
        period_key: str,
        user_id: str,
        saved_artifact_tokens: int,
        total_latency_ms: int = 5,
    ) -> CallReceipt:
        rid = str(uuid.uuid4())
        with self._session() as s, s.begin():
            row = s.execute(
                text(
                    "INSERT INTO core_iam_finops.flux_call_receipts "
                    "(receipt_id, project_id, period_key, user_id, call_category, settlement_status, "
                    "provider_code, model_name, saved_artifact_tokens, rate_in_micros_per_1k, "
                    "rate_out_micros_per_1k, settled_cost_micros, active_flux_modules, total_latency_ms) "
                    "VALUES (:rid, :pid, :pkey, :uid, 'ZERO_TOKEN_ARTIFACT_OPEN', 'ZERO_CALL', "
                    "'local_cache', 'none', :saved, 0, 0, 0, ARRAY['artifact_cache'], :lat) "
                    "RETURNING *"
                ),
                {
                    "rid": rid,
                    "pid": project_id,
                    "pkey": period_key,
                    "uid": user_id,
                    "saved": saved_artifact_tokens,
                    "lat": total_latency_ms,
                },
            ).fetchone()
            return self._row_to_receipt(row)


class PostgresProviderStore:
    def __init__(self, session_factory: Callable[[], Session] | None = None) -> None:
        self._session_factory = session_factory

    def _session(self) -> Session:
        if self._session_factory is None:
            self._session_factory = _default_session_factory()
        return self._session_factory()

    @staticmethod
    def _row_to_cfg(row: Any) -> ProviderConfig:
        return ProviderConfig(
            provider_code=row.provider_code,
            display_name_fa=row.display_name_fa,
            base_url=row.base_url,
            encrypted_api_key=bytes(row.encrypted_api_key),
            fast_model_name=row.fast_model_name,
            primary_model_name=row.primary_model_name,
            tokenizer_calibration=float(row.tokenizer_calibration),
            rate_in_micros_per_1k=int(row.rate_in_micros_per_1k),
            rate_out_micros_per_1k=int(row.rate_out_micros_per_1k),
            is_active=bool(row.is_active),
        )

    @property
    def providers(self) -> dict[str, ProviderConfig]:
        with self._session() as s:
            rows = s.execute(text("SELECT * FROM core_iam_finops.llm_providers")).fetchall()
            return {r.provider_code: self._row_to_cfg(r) for r in rows}

    def upsert(self, cfg: ProviderConfig) -> None:
        with self._session() as s, s.begin():
            if cfg.is_active:
                s.execute(text("UPDATE core_iam_finops.llm_providers SET is_active = FALSE"))
            s.execute(
                text(
                    "INSERT INTO core_iam_finops.llm_providers "
                    "(provider_code, display_name_fa, base_url, encrypted_api_key, fast_model_name, "
                    "primary_model_name, tokenizer_calibration, rate_in_micros_per_1k, "
                    "rate_out_micros_per_1k, is_active, updated_at) "
                    "VALUES (:code, :name, :url, :key, :fast, :prim, :cal, :rin, :rout, :act, NOW()) "
                    "ON CONFLICT (provider_code) DO UPDATE SET "
                    "display_name_fa = EXCLUDED.display_name_fa, base_url = EXCLUDED.base_url, "
                    "encrypted_api_key = EXCLUDED.encrypted_api_key, "
                    "fast_model_name = EXCLUDED.fast_model_name, "
                    "primary_model_name = EXCLUDED.primary_model_name, "
                    "tokenizer_calibration = EXCLUDED.tokenizer_calibration, "
                    "rate_in_micros_per_1k = EXCLUDED.rate_in_micros_per_1k, "
                    "rate_out_micros_per_1k = EXCLUDED.rate_out_micros_per_1k, "
                    "is_active = EXCLUDED.is_active, updated_at = NOW()"
                ),
                {
                    "code": cfg.provider_code,
                    "name": cfg.display_name_fa,
                    "url": cfg.base_url,
                    "key": cfg.encrypted_api_key,
                    "fast": cfg.fast_model_name,
                    "prim": cfg.primary_model_name,
                    "cal": cfg.tokenizer_calibration,
                    "rin": cfg.rate_in_micros_per_1k,
                    "rout": cfg.rate_out_micros_per_1k,
                    "act": cfg.is_active,
                },
            )

    def activate(self, code: str) -> ProviderConfig:
        with self._session() as s, s.begin():
            row = s.execute(
                text("SELECT provider_code FROM core_iam_finops.llm_providers WHERE provider_code = :c"),
                {"c": code},
            ).fetchone()
            if not row:
                raise KeyError("PROVIDER_NOT_FOUND")
            s.execute(text("UPDATE core_iam_finops.llm_providers SET is_active = FALSE"))
            updated = s.execute(
                text(
                    "UPDATE core_iam_finops.llm_providers SET is_active = TRUE, updated_at = NOW() "
                    "WHERE provider_code = :c RETURNING *"
                ),
                {"c": code},
            ).fetchone()
            return self._row_to_cfg(updated)

    def get_active(self) -> ProviderConfig | None:
        with self._session() as s:
            row = s.execute(
                text("SELECT * FROM core_iam_finops.llm_providers WHERE is_active = TRUE LIMIT 1")
            ).fetchone()
            return self._row_to_cfg(row) if row else None
