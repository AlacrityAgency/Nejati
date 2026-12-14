"""
FinOps Reporting & Budget Cap Admin Router (T5.5)
- GET /api/v1/admin/finops/summary?project_id=&period_key=
- PUT /api/v1/admin/finops/budget
- GET /api/v1/admin/finops/export?format=xlsx|csv
Strictly separates SETTLED (قطعی - رسید API) from HELD_UNKNOWN (تراکنش‌های نامعلوم).
"""
from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field

from backend.app.core.dependencies import AuthContext, require_system_admin
from backend.app.finops.budget_ledger import BudgetLedgerStore, get_budget_ledger
from backend.app.finops.export_xlsx import export_finops_csv, export_finops_xlsx
from backend.app.finops.provider_admin_router import get_provider_store
from backend.app.iam.audit import record_audit_event
from backend.app.iam.store import InMemoryIamStore, get_iam_store

router = APIRouter(prefix="/api/v1/admin/finops", tags=["finops"])


class UpdateBudgetRequest(BaseModel):
    project_id: str
    period_key: str
    cap_micros: int = Field(..., ge=0)


def _parse_optional_date(raw: str | None) -> date | None:
    if not raw:
        return None
    try:
        return date.fromisoformat(raw.strip()[:10])
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="INVALID_DATE_FILTER",
        ) from exc


def compute_finops_summary(
    ledger: BudgetLedgerStore,
    project_id: str | None = None,
    period_key: str | None = None,
    from_date: str | None = None,
    to_date: str | None = None,
) -> list[dict[str, Any]]:
    f_date = _parse_optional_date(from_date)
    t_date = _parse_optional_date(to_date)

    # Group by (project_id, period_key)
    keys = sorted(
        {
            (b.project_id, b.period_key)
            for b in ledger.budgets.values()
            if (not project_id or b.project_id == project_id)
            and (not period_key or b.period_key == period_key)
        }
    )

    active_provider = get_provider_store().get_active()
    all_receipts = list(ledger.receipts.values())

    rows: list[dict[str, Any]] = []
    for pid, pkey in keys:
        bucket = ledger.budgets[(pid, pkey)]
        recs = [
            r for r in all_receipts
            if r.project_id == pid and r.period_key == pkey
        ]
        if f_date or t_date:
            filtered_recs = []
            for r in recs:
                if not r.created_at:
                    continue
                try:
                    r_date = date.fromisoformat(str(r.created_at)[:10])
                except ValueError:
                    continue
                if f_date and r_date < f_date:
                    continue
                if t_date and r_date > t_date:
                    continue
                filtered_recs.append(r)
            recs = filtered_recs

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

        spent_val = sum_settled_micros if (f_date or t_date) else bucket.spent_micros
        remaining_cap = max(
            0,
            bucket.cap_micros - (bucket.spent_micros + bucket.reserved_micros + bucket.unknown_micros),
        )
        if active_provider is not None:
            rate_in = int(active_provider.rate_in_micros_per_1k)
            rate_out = int(active_provider.rate_out_micros_per_1k)
        elif settled:
            rate_in = int(settled[-1].rate_in_micros_per_1k)
            rate_out = int(settled[-1].rate_out_micros_per_1k)
        else:
            rate_in = 1000
            rate_out = 2000

        if settled and held_unknown:
            cost_basis_label = "قطعی - رسید API (همراه با تراکنش نامعلوم)"
        elif settled:
            cost_basis_label = "قطعی - رسید API"
        elif held_unknown:
            cost_basis_label = "نامعلوم - در انتظار تطبیق"
        else:
            cost_basis_label = "بدون تماس پولی"

        rows.append(
            {
                "project_id": pid,
                "period_key": pkey,
                "cap_micros": bucket.cap_micros,
                "remaining_cap_micros": remaining_cap,
                "spent_micros_settled": spent_val,
                "spent_micros": spent_val,
                "estimated_cost_micros": sum_base_micros,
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
                "calls_total": len(recs),
                "calls_chat": sum(1 for r in recs if r.call_category == "CHAT"),
                "calls_paid_indexing": sum(1 for r in recs if r.call_category == "PAID_INDEXING"),
                "calls_retry_escalation": sum(1 for r in recs if r.call_category == "RETRY_ESCALATION"),
                "calls_zero_token_artifact_open": len(zero_calls),
                "cost_basis_label": cost_basis_label,
                "tariff_rate_in_micros_per_1k": rate_in,
                "tariff_rate_out_micros_per_1k": rate_out,
            }
        )
    return rows


@router.get("/summary")
def get_finops_summary(
    project_id: str | None = Query(default=None),
    period_key: str | None = Query(default=None),
    from_date: str | None = Query(default=None),
    to_date: str | None = Query(default=None),
    _admin: AuthContext = Depends(require_system_admin),
    ledger: BudgetLedgerStore = Depends(get_budget_ledger),
):
    return {"items": compute_finops_summary(ledger, project_id, period_key, from_date, to_date)}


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
    from_date: str | None = Query(default=None),
    to_date: str | None = Query(default=None),
    _admin: AuthContext = Depends(require_system_admin),
    ledger: BudgetLedgerStore = Depends(get_budget_ledger),
):
    rows = compute_finops_summary(ledger, project_id, period_key, from_date, to_date)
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
