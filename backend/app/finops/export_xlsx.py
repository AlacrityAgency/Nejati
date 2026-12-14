"""
FinOps Excel/CSV Exporter (T5.5)
"""
from __future__ import annotations

import csv
import io
from typing import Any

import openpyxl


_DEFAULT_EXPORT_COLUMNS = [
    "project_id",
    "period_key",
    "cap_micros",
    "spent_micros_settled",
    "spent_micros",
    "remaining_cap_micros",
    "reserved_micros",
    "held_unknown_micros",
    "held_unknown_count",
    "estimated_cost_micros",
    "settled_provider_input_tokens",
    "settled_provider_output_tokens",
    "output_tokens",
    "estimated_baseline_in_local",
    "input_reduction_pct",
    "cost_reduction_pct",
    "calls_total",
    "calls_chat",
    "calls_paid_indexing",
    "calls_retry_escalation",
    "calls_zero_token_artifact_open",
    "saved_artifact_tokens_zero_call",
    "cost_basis_label",
    "tariff_rate_in_micros_per_1k",
    "tariff_rate_out_micros_per_1k",
    "hard_stop_reached",
]


def _normalize_export_rows(summary_rows: list[dict[str, Any]]) -> tuple[list[str], list[dict[str, Any]]]:
    if not summary_rows:
        return list(_DEFAULT_EXPORT_COLUMNS), []

    normalized: list[dict[str, Any]] = []
    seen_keys: list[str] = []
    for k in summary_rows[0].keys():
        if k not in seen_keys:
            seen_keys.append(k)
    for col in (
        "output_tokens",
        "remaining_cap_micros",
        "calls_chat",
        "calls_paid_indexing",
        "calls_retry_escalation",
        "cost_basis_label",
        "estimated_cost_micros",
    ):
        if col not in seen_keys:
            seen_keys.append(col)

    for row in summary_rows:
        r = dict(row)
        r.setdefault("output_tokens", r.get("settled_provider_output_tokens", 0))
        if "remaining_cap_micros" not in r:
            cap = int(r.get("cap_micros", 0) or 0)
            spent = int(r.get("spent_micros_settled", r.get("spent_micros", 0)) or 0)
            res = int(r.get("reserved_micros", 0) or 0)
            unk = int(r.get("held_unknown_micros", 0) or 0)
            r["remaining_cap_micros"] = max(0, cap - spent - res - unk)
        r.setdefault("calls_chat", 0)
        r.setdefault("calls_paid_indexing", 0)
        r.setdefault("calls_retry_escalation", 0)
        r.setdefault("cost_basis_label", "قطعی - رسید API")
        r.setdefault("estimated_cost_micros", 0)
        normalized.append(r)

    return seen_keys, normalized


def export_finops_csv(summary_rows: list[dict[str, Any]]) -> bytes:
    buf = io.StringIO()
    if not summary_rows:
        return b""
    fieldnames, normalized = _normalize_export_rows(summary_rows)
    writer = csv.DictWriter(buf, fieldnames=fieldnames)
    writer.writeheader()
    for row in normalized:
        writer.writerow({k: row.get(k) for k in fieldnames})
    return buf.getvalue().encode("utf-8-sig")


def export_finops_xlsx(summary_rows: list[dict[str, Any]]) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "FinOps_Summary"
    ws.views.sheetView[0].rightToLeft = True

    headers, normalized = _normalize_export_rows(summary_rows)
    ws.append(headers)
    for row in normalized:
        ws.append([row.get(h) for h in headers])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
