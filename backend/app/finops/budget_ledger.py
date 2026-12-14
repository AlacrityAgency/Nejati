"""
Periodic Project Budget Ledger & HELD_UNKNOWN Manager (T5.3)
Implements atomic reserve_call, settle_call, mark_unknown, and record_zero_call
using integer micros (BIGINT) and per-(project_id, period_key) locking.
"""
from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from flux_core.budget import compute_cost_micros


class ProjectBudgetExceededError(PermissionError):
    code = "PROJECT_BUDGET_EXCEEDED"


@dataclass
class BudgetBucket:
    project_id: str
    period_key: str
    cap_micros: int
    spent_micros: int = 0
    reserved_micros: int = 0
    unknown_micros: int = 0
    review_floor_micros: int = 0

    @property
    def hard_stop_reached(self) -> bool:
        return (self.spent_micros + self.reserved_micros + self.unknown_micros) >= self.cap_micros


@dataclass
class CallReceipt:
    receipt_id: str
    project_id: str
    period_key: str
    user_id: str
    call_category: str
    settlement_status: str  # RESERVED, SETTLED, HELD_UNKNOWN, RECONCILED, ZERO_CALL
    provider_code: str
    model_name: str
    rate_in_micros_per_1k: int
    rate_out_micros_per_1k: int
    reserved_micros: int = 0
    raw_baseline_in_local: int = 0
    flux_rendered_in_local: int = 0
    full_rewrite_out_est: int = 0
    saved_artifact_tokens: int = 0
    provider_input_tokens: int | None = None
    provider_output_tokens: int | None = None
    settled_cost_micros: int | None = None
    baseline_equiv_micros: int = 0
    active_flux_modules: list[str] = field(default_factory=list)
    ttft_ms: int | None = None
    total_latency_ms: int = 0
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())


class BudgetLedgerStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.budgets: dict[tuple[str, str], BudgetBucket] = {}
        self.receipts: dict[str, CallReceipt] = {}

    def set_budget(self, project_id: str, period_key: str, cap_micros: int) -> BudgetBucket:
        with self._lock:
            key = (project_id, period_key)
            if key in self.budgets:
                self.budgets[key].cap_micros = cap_micros
            else:
                self.budgets[key] = BudgetBucket(project_id=project_id, period_key=period_key, cap_micros=cap_micros)
            return self.budgets[key]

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
        with self._lock:
            bucket = self.budgets.get((project_id, period_key))
            if not bucket:
                raise KeyError("BUDGET_PERIOD_NOT_CONFIGURED")
            projected = bucket.spent_micros + bucket.reserved_micros + bucket.unknown_micros + estimated_max_micros
            if projected > bucket.cap_micros or bucket.hard_stop_reached:
                raise ProjectBudgetExceededError(
                    f"PROJECT_BUDGET_EXCEEDED for {project_id} ({period_key})"
                )
            bucket.reserved_micros += estimated_max_micros
            rid = str(uuid.uuid4())
            baseline_micros = compute_cost_micros(
                raw_baseline_in_local,
                full_rewrite_out_est,
                rate_in_micros_per_1k,
                rate_out_micros_per_1k,
            )
            rec = CallReceipt(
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
            self.receipts[rid] = rec
            return rec

    def settle_call(
        self,
        receipt_id: str,
        provider_in_tokens: int,
        provider_out_tokens: int,
        ttft_ms: int,
        total_latency_ms: int,
        reserved_micros: int | None = None,
    ) -> CallReceipt:
        with self._lock:
            rec = self.receipts[receipt_id]
            bucket = self.budgets[(rec.project_id, rec.period_key)]
            actual_cost = compute_cost_micros(
                provider_in_tokens,
                provider_out_tokens,
                rec.rate_in_micros_per_1k,
                rec.rate_out_micros_per_1k,
            )
            res_amt = reserved_micros if reserved_micros is not None else rec.reserved_micros
            bucket.reserved_micros = max(0, bucket.reserved_micros - res_amt)
            bucket.spent_micros += actual_cost

            rec.reserved_micros = 0
            rec.settlement_status = "SETTLED"
            rec.provider_input_tokens = provider_in_tokens
            rec.provider_output_tokens = provider_out_tokens
            rec.settled_cost_micros = actual_cost
            rec.ttft_ms = ttft_ms
            rec.total_latency_ms = total_latency_ms
            return rec

    def mark_unknown(
        self,
        receipt_id: str,
        total_latency_ms: int = 25000,
        reserved_micros: int | None = None,
    ) -> CallReceipt:
        """
        On network timeout/error without provider usage receipt:
        moves reserved_micros -> unknown_micros and marks HELD_UNKNOWN so budget
        cap cannot be bypassed.
        """
        with self._lock:
            rec = self.receipts[receipt_id]
            bucket = self.budgets[(rec.project_id, rec.period_key)]
            res_amt = reserved_micros if reserved_micros is not None else rec.reserved_micros
            bucket.reserved_micros = max(0, bucket.reserved_micros - res_amt)
            bucket.unknown_micros += res_amt
            rec.reserved_micros = 0
            rec.settlement_status = "HELD_UNKNOWN"
            rec.total_latency_ms = total_latency_ms
            return rec

    def release_reservation(
        self,
        project_id: str,
        period_key: str,
        reserved_micros: int,
        receipt_id: str | None = None,
    ) -> None:
        """Release reserved micros when no live LLM call was executed (0 micros charged)."""
        with self._lock:
            bucket = self.budgets.get((project_id, period_key))
            if bucket:
                bucket.reserved_micros = max(0, bucket.reserved_micros - max(0, reserved_micros))
            if receipt_id and receipt_id in self.receipts:
                rec = self.receipts[receipt_id]
                rec.reserved_micros = 0
                rec.settlement_status = "RECONCILED"
                rec.settled_cost_micros = 0

    def record_zero_call(
        self,
        project_id: str,
        period_key: str,
        user_id: str,
        saved_artifact_tokens: int,
        total_latency_ms: int = 5,
    ) -> CallReceipt:
        with self._lock:
            rid = str(uuid.uuid4())
            rec = CallReceipt(
                receipt_id=rid,
                project_id=project_id,
                period_key=period_key,
                user_id=user_id,
                call_category="ZERO_TOKEN_ARTIFACT_OPEN",
                settlement_status="ZERO_CALL",
                provider_code="local_cache",
                model_name="none",
                rate_in_micros_per_1k=0,
                rate_out_micros_per_1k=0,
                saved_artifact_tokens=saved_artifact_tokens,
                provider_input_tokens=None,
                provider_output_tokens=None,
                settled_cost_micros=0,
                active_flux_modules=["artifact_cache"],
                total_latency_ms=total_latency_ms,
            )
            self.receipts[rid] = rec
            return rec


_ledger_store: Any = None


def get_budget_ledger() -> Any:
    global _ledger_store
    if _ledger_store is None:
        from backend.app.core.config import get_settings

        if get_settings().use_postgres_store:
            from backend.app.finops.pg_ledger import PostgresBudgetLedger

            _ledger_store = PostgresBudgetLedger()
        else:
            _ledger_store = BudgetLedgerStore()
    return _ledger_store


def reset_budget_ledger(store: Any = None) -> Any:
    global _ledger_store
    _ledger_store = store if store is not None else BudgetLedgerStore()
    return _ledger_store
