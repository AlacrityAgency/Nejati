"""
Read-Only Parametric SQL Tools for 4D, 5D, Procurement & CASH FLOW-STR (T6.1)
- Strictly parametric; NO execute_raw_sql tool is ever exposed to the LLM.
- Implements exact parity with PostgreSQL fn_cashflow_str_summary & DAX CASH FLOW-STR.
- Prevents M:N fan-out double counting and marks unverified links as 'تأیید نشده'.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from backend.app.ingestion.calendar_builder import (
    get_week_saturday,
    miladi_to_jalali_str,
)


@dataclass
class ProjectAnalyticsDataset:
    version_id: str
    cutoff_date_miladi: date
    cutoff_date_jalali: str
    default_euro_rate_ktmn: float
    adjustment_factor: float = 1.0
    bim_elements: dict[str, dict[str, Any]] = field(default_factory=dict)
    element_daily_cashflow: list[dict[str, Any]] = field(default_factory=list)
    schedule_activities: dict[str, dict[str, Any]] = field(default_factory=dict)
    bim_5d_cost_ledger: dict[str, dict[str, Any]] = field(default_factory=dict)
    procurement_items: dict[str, dict[str, Any]] = field(default_factory=dict)
    procurement_activity_links: list[dict[str, Any]] = field(default_factory=list)
    procurement_evidence_links: list[dict[str, Any]] = field(default_factory=list)
    activity_boq_links: list[dict[str, Any]] = field(default_factory=list)
    version_documents: dict[str, dict[str, Any]] = field(default_factory=dict)


class ReadOnlySqlTools:
    def __init__(self, dataset: ProjectAnalyticsDataset) -> None:
        self.ds = dataset

    def get_cashflow_str_summary(
        self,
        euro_rate_ktmn: float | None = None,
        discipline: str = "STR",
        start_date: date | None = None,
        end_date: date | None = None,
        cat03: str | None = None,
        cat04: str | None = None,
    ) -> list[dict[str, Any]]:
        euro = euro_rate_ktmn if euro_rate_ktmn is not None else self.ds.default_euro_rate_ktmn
        adj = self.ds.adjustment_factor
        weekly_mrls: dict[date, float] = defaultdict(float)

        for row in self.ds.element_daily_cashflow:
            d_miladi: date = row["date_miladi"]
            if start_date and d_miladi < start_date:
                continue
            if end_date and d_miladi > end_date:
                continue
            elem = self.ds.bim_elements.get(row["revit_element_id"])
            if not elem:
                continue
            if discipline and elem.get("discipline_group") != discipline:
                continue
            if cat03 and elem.get("cat03_micro_loc") != cat03:
                continue
            if cat04 and elem.get("cat04_work_package") != cat04:
                continue
            sat = get_week_saturday(d_miladi)
            weekly_mrls[sat] += float(row["periodic_cashflow_mrls"]) * adj

        out: list[dict[str, Any]] = []
        cum_mrls = 0.0
        for sat in sorted(weekly_mrls.keys()):
            per_mrls = round(weekly_mrls[sat], 2)
            cum_mrls = round(cum_mrls + per_mrls, 2)
            # 1 MRLS = 100k Toman; dividing by Euro rate in kToman multiplies by 100.0
            per_eur = round((per_mrls * 100.0) / euro, 2) if euro else 0.0
            out.append(
                {
                    "week_saturday_miladi": sat.isoformat(),
                    "week_saturday_jalali": miladi_to_jalali_str(sat),
                    "periodic_cashflow_adj_mrls": per_mrls,
                    "cumulative_cashflow_adj_mrls": cum_mrls,
                    "periodic_cost_dynamic_eur": per_eur,
                }
            )
        return out

    def get_4d_delayed_activities(
        self,
        cutoff_date: date | None = None,
        cat04: str | None = None,
        critical_only: bool = False,
    ) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for act in self.ds.schedule_activities.values():
            if act["actual_pct_at_cutoff"] >= act["planned_pct_at_cutoff"]:
                continue
            if critical_only and not act.get("is_critical_verified", False):
                continue
            if cat04 and act.get("cat04_work_package") != cat04:
                continue
            if cutoff_date and act.get("planned_start") and act["planned_start"] > cutoff_date:
                continue
            results.append(
                {
                    "activity_uid": act["activity_uid"],
                    "wbs_code": act["wbs_code"],
                    "task_name": act["task_name"],
                    "planned_pct_at_cutoff": act["planned_pct_at_cutoff"],
                    "actual_pct_at_cutoff": act["actual_pct_at_cutoff"],
                    "variance_pct": round(act["planned_pct_at_cutoff"] - act["actual_pct_at_cutoff"], 2),
                    "total_float_days": act.get("total_float_days"),
                    "is_critical_verified": act.get("is_critical_verified", False),
                }
            )
        return sorted(results, key=lambda x: x["variance_pct"], reverse=True)

    def get_5d_cost_ledger(
        self,
        boq_filter: str | None = None,
        cat04: str | None = None,
    ) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for row in self.ds.bim_5d_cost_ledger.values():
            if boq_filter and boq_filter not in row["boq_row_code"] and boq_filter not in row["item_description_fa"]:
                continue
            if cat04 and row.get("cat04_work_package") != cat04:
                continue
            out.append(dict(row))
        return out

    def get_procurement_acceptance_chain(self) -> list[dict[str, Any]]:
        """
        Controlled M:N chain traversal:
        schedule_activities -> procurement_activity_links -> procurement_items
        -> activity_boq_links -> bim_5d_cost_ledger -> procurement_evidence_links -> version_documents
        Marks any unverified or missing link explicitly as 'تأیید نشده'.
        """
        chain: list[dict[str, Any]] = []
        pal_by_proc: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for l in self.ds.procurement_activity_links:
            pal_by_proc[l["procurement_item_id"]].append(l)

        pel_by_proc: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for e in self.ds.procurement_evidence_links:
            pel_by_proc[e["procurement_item_id"]].append(e)

        boq_by_act: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for b in self.ds.activity_boq_links:
            boq_by_act[b["activity_uid"]].append(b)

        for pid, item in self.ds.procurement_items.items():
            act_links = pal_by_proc.get(pid, [])
            ev_links = pel_by_proc.get(pid, [])

            if not act_links:
                chain.append(
                    {
                        "procurement_item_id": pid,
                        "item_title_fa": item["item_title_fa"],
                        "unit_name": item.get("unit_name"),
                        "required_qty": item.get("required_qty"),
                        "activity_uid": None,
                        "task_name": None,
                        "boq_items": [],
                        "evidence": [],
                        "is_chain_verified": False,
                        "unverified_reason": "تأیید نشده",
                        "missing_pr_fields": item.get("missing_pr_fields", []),
                    }
                )
                continue

            for al in act_links:
                act_uid = al["activity_uid"]
                act = self.ds.schedule_activities.get(act_uid)
                boq_entries = []
                for bl in boq_by_act.get(act_uid, []):
                    boq_row = self.ds.bim_5d_cost_ledger.get(bl["boq_row_code"])
                    if boq_row:
                        boq_entries.append(
                            {
                                "boq_row_code": bl["boq_row_code"],
                                "allocation_ratio": bl["allocation_ratio"],
                                "approved_amount_mrls": boq_row["approved_amount_mrls"],
                                "paid_amount_mrls": boq_row["paid_amount_mrls"],
                                "is_verified": bl.get("is_verified", False),
                            }
                        )

                ev_entries = []
                for el in ev_links:
                    vdoc = self.ds.version_documents.get(el["version_doc_id"])
                    ev_entries.append(
                        {
                            "file_name": vdoc["file_name"] if vdoc else None,
                            "page_number": el["page_number"],
                            "clause_ref": el.get("clause_ref"),
                            "evidence_page": el["page_number"],
                            "evidence_clause": el.get("clause_ref"),
                            "is_verified": el.get("is_verified", False),
                        }
                    )

                all_verified = (
                    bool(al.get("is_verified"))
                    and bool(ev_entries)
                    and any(ev["is_verified"] for ev in ev_entries)
                )
                chain.append(
                    {
                        "procurement_item_id": pid,
                        "item_title_fa": item["item_title_fa"],
                        "unit_name": item.get("unit_name"),
                        "required_qty": item.get("required_qty"),
                        "activity_uid": act_uid,
                        "task_name": act["task_name"] if act else None,
                        "boq_items": boq_entries,
                        "evidence": ev_entries,
                        "is_chain_verified": all_verified,
                        "unverified_reason": None if all_verified else "تأیید نشده",
                        "missing_pr_fields": item.get("missing_pr_fields", []),
                    }
                )
        return chain


class PostgresSqlTools:
    """
    PostgreSQL-backed parametric SQL tools (A2.3).
    Executes fn_cashflow_str_summary and Semantic Views under
    SET LOCAL ROLE bim_readonly_app + app.allowed_domains RLS.
    """

    def __init__(
        self,
        project_schema: str,
        version_id: str,
        allowed_domains: list[str],
        ro_session_cm: Any = None,
    ) -> None:
        from backend.app.core.db import (
            get_project_ro_sync_session,
            validate_project_schema,
        )

        self.project_schema = validate_project_schema(project_schema)
        self.version_id = version_id
        self.allowed_domains = list(allowed_domains)
        self._ro_session_cm = ro_session_cm or get_project_ro_sync_session

    def get_cashflow_str_summary(
        self,
        euro_rate_ktmn: float | None = None,
        discipline: str = "STR",
        start_date: date | None = None,
        end_date: date | None = None,
        cat03: str | None = None,
        cat04: str | None = None,
    ) -> list[dict[str, Any]]:
        from sqlalchemy import text

        with self._ro_session_cm(self.project_schema, self.allowed_domains) as s:
            rows = s.execute(
                text(
                    "SELECT week_saturday_miladi, week_saturday_jalali, "
                    "periodic_cashflow_adj_mrls, cumulative_cashflow_adj_mrls, "
                    "periodic_cost_dynamic_eur "
                    "FROM fn_cashflow_str_summary(:vid, :euro, :disc, :sdate, :edate, :cat03, :cat04)"
                ),
                {
                    "vid": self.version_id,
                    "euro": euro_rate_ktmn,
                    "disc": discipline,
                    "sdate": start_date,
                    "edate": end_date,
                    "cat03": cat03,
                    "cat04": cat04,
                },
            ).fetchall()
            return [
                {
                    "week_saturday_miladi": r.week_saturday_miladi.isoformat()
                    if hasattr(r.week_saturday_miladi, "isoformat")
                    else str(r.week_saturday_miladi),
                    "week_saturday_jalali": r.week_saturday_jalali,
                    "periodic_cashflow_adj_mrls": float(r.periodic_cashflow_adj_mrls),
                    "cumulative_cashflow_adj_mrls": float(r.cumulative_cashflow_adj_mrls),
                    "periodic_cost_dynamic_eur": float(r.periodic_cost_dynamic_eur),
                }
                for r in rows
            ]

    def get_4d_delayed_activities(
        self,
        cutoff_date: date | None = None,
        cat04: str | None = None,
        critical_only: bool = False,
    ) -> list[dict[str, Any]]:
        from sqlalchemy import text

        with self._ro_session_cm(self.project_schema, self.allowed_domains) as s:
            rows = s.execute(
                text(
                    "SELECT v.activity_uid, v.wbs_code, v.task_name, v.planned_pct_at_cutoff, "
                    "v.actual_pct_at_cutoff, v.variance_pct, v.total_float_days, v.is_critical_verified "
                    "FROM v_4d_delayed_activities v "
                    "WHERE v.version_id = :vid "
                    "AND (:crit = FALSE OR v.is_critical_verified = TRUE) "
                    "AND (:cutoff_date IS NULL OR v.planned_start <= :cutoff_date) "
                    "AND (:cat04 IS NULL OR v.system_category_fa = :cat04 OR EXISTS ("
                    "    SELECT 1 FROM bim_4d_links l "
                    "    JOIN bim_elements e ON e.version_id = l.version_id AND e.revit_element_id = l.revit_element_id "
                    "    WHERE l.version_id = v.version_id AND l.activity_uid = v.activity_uid AND e.cat04_work_package = :cat04"
                    ")) "
                    "ORDER BY v.variance_pct DESC"
                ),
                {
                    "vid": self.version_id,
                    "crit": critical_only,
                    "cutoff_date": cutoff_date,
                    "cat04": cat04,
                },
            ).fetchall()
            return [
                {
                    "activity_uid": r.activity_uid,
                    "wbs_code": r.wbs_code,
                    "task_name": r.task_name,
                    "planned_pct_at_cutoff": float(r.planned_pct_at_cutoff),
                    "actual_pct_at_cutoff": float(r.actual_pct_at_cutoff),
                    "variance_pct": float(r.variance_pct),
                    "total_float_days": r.total_float_days,
                    "is_critical_verified": bool(r.is_critical_verified),
                }
                for r in rows
            ]

    def get_5d_cost_ledger(
        self,
        boq_filter: str | None = None,
        cat04: str | None = None,
    ) -> list[dict[str, Any]]:
        from sqlalchemy import text

        with self._ro_session_cm(self.project_schema, self.allowed_domains) as s:
            rows = s.execute(
                text(
                    "SELECT boq_row_code, wbs_code, cat04_work_package, item_description_fa, "
                    "unit_name, qty_1_model_bim, qty_2_contractual, qty_3_site_recorded, "
                    "qty_4_consultant_appr, qty_5_paid_settled, unit_rate_rls, "
                    "approved_amount_mrls, paid_amount_mrls, unpaid_approved_mrls, "
                    "payment_status_fa, source_file_sheet_row "
                    "FROM v_5d_cost_summary "
                    "WHERE version_id = :vid "
                    "AND (:cat04 IS NULL OR cat04_work_package = :cat04) "
                    "AND (:boq IS NULL OR boq_row_code ILIKE :boq_like OR item_description_fa ILIKE :boq_like)"
                ),
                {
                    "vid": self.version_id,
                    "cat04": cat04,
                    "boq": boq_filter,
                    "boq_like": f"%{boq_filter}%" if boq_filter else None,
                },
            ).fetchall()
            return [dict(r._mapping) for r in rows]

    def get_procurement_acceptance_chain(self) -> list[dict[str, Any]]:
        from sqlalchemy import text

        with self._ro_session_cm(self.project_schema, self.allowed_domains) as s:
            rows = s.execute(
                text(
                    "SELECT procurement_item_id, item_title_fa, unit_name, required_qty, "
                    "activity_uid, linked_task_name, activity_link_verified, "
                    "evidence_file_name, evidence_page, evidence_clause, evidence_link_verified, "
                    "missing_pr_fields "
                    "FROM v_procurement_overdue_chain WHERE version_id = :vid"
                ),
                {"vid": self.version_id},
            ).fetchall()
            boq_rows = s.execute(
                text(
                    "SELECT abl.activity_uid, abl.boq_row_code, abl.allocation_ratio, abl.is_verified, "
                    "l.approved_amount_mrls, l.paid_amount_mrls, l.item_description_fa, l.unit_name "
                    "FROM activity_boq_links abl "
                    "JOIN bim_5d_cost_ledger l "
                    "  ON l.version_id = abl.version_id AND l.boq_row_code = abl.boq_row_code "
                    "WHERE abl.version_id = :vid"
                ),
                {"vid": self.version_id},
            ).fetchall()

            boq_by_act: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for b in boq_rows:
                boq_by_act[b.activity_uid].append(
                    {
                        "boq_row_code": b.boq_row_code,
                        "item_description_fa": b.item_description_fa,
                        "unit_name": b.unit_name,
                        "allocation_ratio": float(b.allocation_ratio),
                        "approved_amount_mrls": float(b.approved_amount_mrls),
                        "paid_amount_mrls": float(b.paid_amount_mrls),
                        "is_verified": bool(b.is_verified),
                    }
                )

            out: list[dict[str, Any]] = []
            for r in rows:
                ev_verified = bool(getattr(r, "evidence_link_verified", False))
                act_verified = bool(r.activity_link_verified)
                ev_list = (
                    [
                        {
                            "file_name": r.evidence_file_name,
                            "page_number": r.evidence_page,
                            "clause_ref": r.evidence_clause,
                            "evidence_page": r.evidence_page,
                            "evidence_clause": r.evidence_clause,
                            "is_verified": ev_verified,
                        }
                    ]
                    if r.evidence_file_name
                    else []
                )
                is_verified = bool(act_verified and r.evidence_file_name and ev_verified)
                out.append(
                    {
                        "procurement_item_id": r.procurement_item_id,
                        "item_title_fa": r.item_title_fa,
                        "unit_name": r.unit_name,
                        "required_qty": float(r.required_qty) if r.required_qty is not None else None,
                        "activity_uid": r.activity_uid,
                        "task_name": r.linked_task_name,
                        "boq_items": boq_by_act.get(r.activity_uid, []) if r.activity_uid else [],
                        "evidence": ev_list,
                        "is_chain_verified": is_verified,
                        "unverified_reason": None if is_verified else "تأیید نشده",
                        "missing_pr_fields": list(r.missing_pr_fields or []),
                    }
                )
            return out
