"""
Deterministic Chat Chart & 3-Sheet Excel Report Builder (C2.1)
Builds ECharts/PNG charts and 3-sheet .xlsx workbooks strictly from grounded
PostgreSQL/SQL-tool numbers (zero LLM numbers) and stores them as CHART_BUNDLE
in ArtifactStore for zero-token (ZERO_CALL) reopening and download.
"""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from backend.app.analytics.artifact_store import SavedArtifactRecord, get_artifact_store
from backend.app.analytics.chart_bridge import (
    RENDER_SCRIPT,
    apply_auto_top_n,
    build_echarts_option,
    render_chart_to_png,
)
from backend.app.analytics.unit_guard import validate_unit_homogeneity
from backend.app.core.config import get_settings
from workers.excel_renderer import render_three_sheet_excel

CHART_KEYWORDS = (
    "نمودار",
    "اکسل",
    "excel",
    "روند",
    "مقایسه",
    "پارتو",
    "گانت",
    "آبشاری",
    "گزارش تصویری",
    "s-curve",
)


def wants_chart_or_excel(query_fa: str) -> bool:
    q = (query_fa or "").lower()
    return any(k in q for k in CHART_KEYWORDS)


def select_chart_template(query_fa: str) -> str:
    q = (query_fa or "").lower()
    if "گانت" in q or "تاخیر" in q or "تأخیر" in q:
        return "DELAY_MINI_GANTT"
    if "پارتو" in q:
        return "PARETO"
    if "آبشاری" in q or "بودجه" in q:
        return "BUDGET_WATERFALL"
    if "دو محوره" in q or "یورو" in q:
        return "DUAL_AXIS_CASHFLOW"
    if "۵d" in q or "5d" in q or "پنج لایه" in q or "برآورد" in q:
        return "BIM_5D_FIVE_LAYER"
    return "S_CURVE"


def _prepare_chart_rows(
    calculated_numbers: dict[str, Any],
    template: str,
) -> tuple[str, list[dict[str, Any]], str]:
    cashflow = calculated_numbers.get("cashflow_str_summary") or []
    cost_5d = calculated_numbers.get("cost_5d_summary") or []
    delayed_4d = calculated_numbers.get("delayed_4d_activities") or []

    if template in ("S_CURVE", "DUAL_AXIS_CASHFLOW") and cashflow:
        rows = [
            {
                "label": r.get("week_saturday_jalali", ""),
                "value": float(r.get("periodic_cashflow_adj_mrls", 0)),
                "cumulative_mrls": float(r.get("cumulative_cashflow_adj_mrls", 0)),
                "eur": float(r.get("periodic_cost_dynamic_eur", 0)),
            }
            for r in cashflow
        ]
        return "روند جریان نقدینگی هفتگی (CASH FLOW-STR)", rows, "line"

    if template in ("BIM_5D_FIVE_LAYER", "BUDGET_WATERFALL", "PARETO") and cost_5d:
        validate_unit_homogeneity(cost_5d, unit_key="unit_name", allow_monetary_fallback=True)
        raw_rows = [
            {
                "label": r.get("item_description_fa") or r.get("boq_row_code") or "ردیف",
                "value": float(r.get("approved_amount_mrls", 0)),
                "paid_amount_mrls": float(r.get("paid_amount_mrls", 0)),
            }
            for r in cost_5d
        ]
        rows = apply_auto_top_n(raw_rows, label_key="label", value_key="value", top_n=8)
        return "مقایسه مالی ۵D (مبلغ مصوب به تفکیک ردیف)", rows, "bar"

    if delayed_4d:
        raw_rows = [
            {
                "label": r.get("task_name") or r.get("activity_uid") or "فعالیت",
                "value": float(r.get("variance_pct", 0)),
            }
            for r in delayed_4d
        ]
        rows = apply_auto_top_n(raw_rows, label_key="label", value_key="value", top_n=8)
        return "فعالیت‌های دارای تاخیر ۴D (درصد انحراف)", rows, "bar"

    # Grounded baseline fallback when project has no ingested rows yet
    return (
        "خلاصه وضعیت نسخه فعال پروژه",
        [
            {"label": "فعالیت تاخیردار ۴D", "value": float(len(delayed_4d))},
            {"label": "ردیف هزینه ۵D", "value": float(len(cost_5d))},
            {"label": "بازه نقدینگی", "value": float(len(cashflow))},
        ],
        "bar",
    )


def _render_fallback_chart_png(
    out_path: Path,
    title_fa: str,
    rows: list[dict[str, Any]],
    version_label: str,
    cutoff_date_jalali: str,
) -> None:
    """Renders a crisp 900x480 PNG chart via Pillow when Node ECharts SSR is not installed."""
    from PIL import Image, ImageDraw

    w, h = 900, 480
    img = Image.new("RGB", (w, h), (248, 250, 252))
    draw = ImageDraw.Draw(img)

    # Card frame & header bar
    draw.rectangle([20, 20, w - 20, h - 20], fill=(255, 255, 255), outline=(226, 232, 240), width=2)
    draw.rectangle([20, 20, w - 20, 74], fill=(239, 246, 255), outline=(226, 232, 240), width=1)
    draw.text((40, 40), f"BIM 4D/5D Analytical Chart | Version: {version_label} | Cutoff: {cutoff_date_jalali}", fill=(29, 78, 216))

    # Plot area
    left, top, right, bottom = 80, 105, w - 50, h - 85
    draw.line([(left, bottom), (right, bottom)], fill=(148, 163, 184), width=2)
    draw.line([(left, top), (left, bottom)], fill=(148, 163, 184), width=2)
    for g in range(1, 5):
        gy = bottom - int((bottom - top) * g / 4)
        draw.line([(left, gy), (right, gy)], fill=(226, 232, 240), width=1)

    vals = [max(0.0, float(r.get("value", 0))) for r in rows] or [1.0]
    max_val = max(vals) if max(vals) > 0 else 1.0
    n = len(vals)
    slot_w = (right - left) / max(1, n)
    bar_w = min(72, int(slot_w * 0.55))

    palette = [(37, 99, 235), (15, 118, 110), (217, 119, 6), (79, 70, 229), (22, 163, 74)]
    for i, val in enumerate(vals):
        cx = int(left + slot_w * (i + 0.5))
        bar_h = max(16, int(((bottom - top - 20) * (val / max_val))))
        color = palette[i % len(palette)]
        draw.rectangle([cx - bar_w // 2, bottom - bar_h, cx + bar_w // 2, bottom - 1], fill=color)
        draw.text((cx - 14, bottom - bar_h - 18), f"{val:.1f}", fill=(15, 23, 42))
        draw.text((cx - 22, bottom + 10), f"Item {i + 1}", fill=(71, 85, 105))

    draw.text((40, h - 46), "Source: PostgreSQL Semantic Views (Zero-Token Cached Artifact)", fill=(100, 116, 139))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")


def build_chat_chart_bundle(
    project_code: str,
    version_id: str,
    cutoff_date_jalali: str,
    created_by: str,
    data_domain: str,
    query_fa: str,
    calculated_numbers: dict[str, Any],
    project_root: Path | None = None,
) -> dict[str, Any]:
    template = select_chart_template(query_fa)
    title_fa, rows, chart_kind = _prepare_chart_rows(calculated_numbers, template)

    root = project_root or (Path(get_settings().artifacts_jail_root) / project_code)
    root.mkdir(parents=True, exist_ok=True)
    artifact_id = str(uuid.uuid4())
    rel_png = f"Artifacts/{artifact_id}.png"
    rel_xlsx = f"Artifacts/{artifact_id}.xlsx"

    has_sharp = (RENDER_SCRIPT.parent / "node_modules" / "sharp").exists()
    if has_sharp:
        try:
            png_path, echarts_opt = render_chart_to_png(
                project_root=root,
                relative_png_path=rel_png,
                template=template,
                title_fa=title_fa,
                rows=rows,
                version_label=version_id,
                cutoff_date_jalali=cutoff_date_jalali,
                filters_label=data_domain,
                source_label="PostgreSQL Semantic Views",
            )
        except Exception:
            has_sharp = False
    if not has_sharp:
        echarts_opt = build_echarts_option(
            template=template,
            title_fa=title_fa,
            rows=rows,
            version_label=version_id,
            cutoff_date_jalali=cutoff_date_jalali,
            filters_label=data_domain,
            source_label="PostgreSQL Semantic Views",
        )
        png_path = root / rel_png
        _render_fallback_chart_png(png_path, title_fa, rows, version_id, cutoff_date_jalali)

    xlsx_path = render_three_sheet_excel(
        project_root=root,
        relative_xlsx_path=rel_xlsx,
        title_fa=title_fa,
        rows=rows,
        version_label=version_id,
        cutoff_date_jalali=cutoff_date_jalali,
        filters_label=data_domain,
        source_files=["PostgreSQL Semantic Views"],
        chart_kind=chart_kind,
    )

    rec = SavedArtifactRecord(
        artifact_id=artifact_id,
        project_code=project_code,
        version_id=version_id,
        created_by=created_by,
        data_domain=data_domain,
        artifact_type="CHART_BUNDLE",
        title_fa=title_fa,
        applied_filters_json={"query_fa": query_fa, "template": template},
        source_citations_json=[{"source": "PostgreSQL Semantic Views", "version_id": version_id}],
        echarts_spec_json=echarts_opt,
        png_jailed_path=rel_png if png_path.exists() else None,
        xlsx_jailed_path=rel_xlsx if xlsx_path.exists() else None,
    )
    get_artifact_store().save(rec)
    return {
        "chart_artifact_id": artifact_id,
        "chart_title_fa": title_fa,
        "chart_template": template,
        "echarts_spec": echarts_opt,
    }
