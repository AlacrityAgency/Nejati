"""
Chart Bridge & Auto Top-N Builder (T6.3)
Builds ECharts options strictly from PostgreSQL numeric rows (zero LLM numbers)
and invokes workers/chart_renderer/render.mjs inside jailed project artifact paths.
"""
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from flux_core.workspace import resolve_jailed_path

SUPPORTED_TEMPLATES = frozenset(
    {
        "S_CURVE",
        "BIM_5D_FIVE_LAYER",
        "DELAY_MINI_GANTT",
        "BUDGET_WATERFALL",
        "PARETO",
        "DUAL_AXIS_CASHFLOW",
    }
)

RENDER_SCRIPT = Path(__file__).resolve().parents[3] / "workers" / "chart_renderer" / "render.mjs"


def apply_auto_top_n(
    rows: list[dict[str, Any]],
    label_key: str,
    value_key: str,
    top_n: int = 8,
) -> list[dict[str, Any]]:
    if len(rows) <= top_n:
        return list(rows)
    sorted_rows = sorted(rows, key=lambda r: float(r.get(value_key, 0)), reverse=True)
    head = list(sorted_rows[:top_n])
    other_sum = sum(float(r.get(value_key, 0)) for r in sorted_rows[top_n:])
    head.append({label_key: "سایر", value_key: round(other_sum, 2)})
    return head


def build_echarts_option(
    template: str,
    title_fa: str,
    rows: list[dict[str, Any]],
    version_label: str,
    cutoff_date_jalali: str,
    filters_label: str,
    source_label: str,
) -> dict[str, Any]:
    if template not in SUPPORTED_TEMPLATES:
        raise ValueError(f"Unsupported chart template: {template!r}")

    footer = f"نسخه: {version_label} | تاریخ برش: {cutoff_date_jalali} | فیلتر: {filters_label} | منبع: {source_label}"
    x_labels = [str(r.get("week_saturday_jalali") or r.get("label") or r.get("boq_row_code") or idx) for idx, r in enumerate(rows)]
    y_vals = [float(r.get("periodic_cashflow_adj_mrls") or r.get("value") or r.get("approved_amount_mrls") or 0) for r in rows]

    return {
        "title": {"text": title_fa, "subtext": footer, "right": 16, "textStyle": {"fontFamily": "Vazirmatn"}},
        "tooltip": {"trigger": "axis"},
        "xAxis": {"type": "category", "data": x_labels},
        "yAxis": {"type": "value"},
        "series": [
            {
                "name": title_fa,
                "type": "line" if template in ("S_CURVE", "DUAL_AXIS_CASHFLOW") else "bar",
                "data": y_vals,
            }
        ],
    }


def render_chart_to_png(
    project_root: Path,
    relative_png_path: str,
    template: str,
    title_fa: str,
    rows: list[dict[str, Any]],
    version_label: str,
    cutoff_date_jalali: str,
    filters_label: str,
    source_label: str,
) -> tuple[Path, dict[str, Any]]:
    out_png = resolve_jailed_path(project_root, relative_png_path)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    echarts_option = build_echarts_option(
        template, title_fa, rows, version_label, cutoff_date_jalali, filters_label, source_label
    )
    payload = {
        "template": template,
        "title_fa": title_fa,
        "version_label": version_label,
        "cutoff_date_jalali": cutoff_date_jalali,
        "filters_label": filters_label,
        "source_label": source_label,
        "echarts_option": echarts_option,
    }
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as tf:
        json.dump(payload, tf, ensure_ascii=False)
        tf_path = tf.name

    try:
        subprocess.run(
            ["node", str(RENDER_SCRIPT), tf_path, str(out_png)],
            check=True,
            capture_output=True,
            text=True,
        )
    finally:
        Path(tf_path).unlink(missing_ok=True)

    return out_png, echarts_option
