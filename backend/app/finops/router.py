"""
FinOps Reporting & Budget Cap Admin Router (T5.5)
- GET /api/v1/admin/finops/summary?project_id=&period_key=
- PUT /api/v1/admin/finops/budget
- GET /api/v1/admin/finops/export?format=xlsx|csv
Strictly separates SETTLED (قطعی - رسید API) from HELD_UNKNOWN (تراکنش‌های نامعلوم).
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel, Field

from backend.app.core.dependencies import AuthContext, require_system_admin
from backend.app.finops.budget_ledger import BudgetLedgerStore, get_budget_ledger
from backend.app.finops.export_xlsx import export_finops_csv, export_finops_xlsx
from backend.app.iam.audit import record_audit_event
from backend.app.iam.store import InMemoryIamStore, get_iam_store

router = APIRouter(prefix="/api/v1/admin/finops", tags=["finops"])


class UpdateBudgetRequest(BaseModel):
    project_id: str
    period_key: str
    cap_micros: int = Field(..., ge=0)


def compute_finops_summary(
    ledger: BudgetLedgerStore,
    project_id: str | None = None,
    period_key: str | None = None,
) -> list[dict[str, Any]]:
    # Group by (project_id, period_key)
    keys = sorted(
        {
            (b.project_id, b.period_key)
            for b in ledger.budgets.values()
            if (not project_id or b.project_id == project_id)
            and (not period_key or b.period_key == period_key)
        }
    )

    rows: list[dict[str, Any]] = []
    for pid, pkey in keys:
        bucket = ledger.budgets[(pid, pkey)]
        recs = [
            r for r in ledger.receipts.values()
            if r.project_id == pid and r.period_key == pkey
        ]
        settled = [r for r in recs if r.settlement_status == "SETTLED"]
        held_unknown = [r for r in recs if r.settlement_status == "HELD_UNKNOWN"]
        zero_calls = [r for r in recs if r.settlement_status == "ZERO_CALL"]

        # Exact Section 9.2 formulas over SETTLED only (HELD_UNKNOWN excluded from numerator & denominator)
        sum_raw_base = sum(r.raw_baseline_in_local for r in settled)
        sum_prov_in = sum(r.provider_input_tokens or 0 for r in settled)
        sum_prov_out = sum(r.provider_output_tokens or 0 for r in settled)
        sum_base_micros = sum(r.baseline_equiv_micros for r in settled)
        sum_settled_micros = sum(r.settled_cost_micros or 0 for r in settled)

        input_reduction_pct = (
            round(((sum_raw_base - sum_prov_in) / sum_raw_base) * 100.0, 2)
            if sum_raw_base > 0
            else 0.0
        )
        cost_reduction_pct = (
            round(((sum_base_micros - sum_settled_micros) / sum_base_micros) * 100.0, 2)
            if sum_base_micros > 0
            else 0.0
        )
        saved_artifact_tokens_total = sum(r.saved_artifact_tokens for r in zero_calls)

        rows.append(
            {
                "project_id": pid,
                "period_key": pkey,
                "cap_micros": bucket.cap_micros,
                "spent_micros_settled": bucket.spent_micros,
                "reserved_micros": bucket.reserved_micros,
                "held_unknown_micros": bucket.unknown_micros,
                "held_unknown_count": len(held_unknown),
                "hard_stop_reached": bucket.hard_stop_reached,
                "settled_provider_input_tokens": sum_prov_in,
                "settled_provider_output_tokens": sum_prov_out,
                "estimated_baseline_in_local": sum_raw_base,
                "input_reduction_pct": input_reduction_pct,
                "cost_reduction_pct": cost_reduction_pct,
                "saved_artifact_tokens_zero_call": saved_artifact_tokens_total,
                "calls_chat": sum(1 for r in recs if r.call_category == "CHAT"),
                "calls_paid_indexing": sum(1 for r in recs if r.call_category == "PAID_INDEXING"),
                "calls_retry_escalation": sum(1 for r in recs if r.call_category == "RETRY_ESCALATION"),
                "calls_zero_token_artifact_open": len(zero_calls),
            }
        )
    return rows


@router.get("/summary")
def get_finops_summary(
    project_id: str | None = Query(default=None),
    period_key: str | None = Query(default=None),
    _admin: AuthContext = Depends(require_system_admin),
    ledger: BudgetLedgerStore = Depends(get_budget_ledger),
):
    return {"items": compute_finops_summary(ledger, project_id, period_key)}


@router.put("/budget")
def update_project_budget(
    body: UpdateBudgetRequest,
    admin: AuthContext = Depends(require_system_admin),
    ledger: BudgetLedgerStore = Depends(get_budget_ledger),
    iam_store: InMemoryIamStore = Depends(get_iam_store),
):
    bucket = ledger.set_budget(body.project_id, body.period_key, body.cap_micros)
    record_audit_event(
        iam_store,
        actor_user_id=admin.user.user_id,
        action_type="BUDGET_CAP_UPDATE",
        project_id=body.project_id,
        metadata={"period_key": body.period_key, "cap_micros": body.cap_micros},
    )
    return {
        "project_id": bucket.project_id,
        "period_key": bucket.period_key,
        "cap_micros": bucket.cap_micros,
        "hard_stop_reached": bucket.hard_stop_reached,
    }


@router.get("/export")
def export_finops(
    format: str = Query(default="xlsx", pattern="^(xlsx|csv)$"),
    project_id: str | None = Query(default=None),
    period_key: str | None = Query(default=None),
    _admin: AuthContext = Depends(require_system_admin),
    ledger: BudgetLedgerStore = Depends(get_budget_ledger),
):
    rows = compute_finops_summary(ledger, project_id, period_key)
    if format == "csv":
        content = export_finops_csv(rows)
        return Response(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="finops_summary.csv"'},
        )
    content = export_finops_xlsx(rows)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="finops_summary.xlsx"'},
    )
