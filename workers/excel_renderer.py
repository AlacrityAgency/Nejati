"""
3-Sheet Native Excel Workbook Renderer (T6.3)
Creates an .xlsx workbook inside jailed project paths with:
1. Sheet 'داده_معتبر': pre-calculated PostgreSQL rows
2. Sheet 'نمودار': native OpenPyXL BarChart/LineChart bound to Sheet 1
3. Sheet 'شناسنامه_مرجع': version, cutoff_date, filters, and source file references
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.chart import BarChart, LineChart, Reference

from flux_core.workspace import resolve_jailed_path


def render_three_sheet_excel(
    project_root: Path,
    relative_xlsx_path: str,
    title_fa: str,
    rows: list[dict[str, Any]],
    version_label: str,
    cutoff_date_jalali: str,
    filters_label: str,
    source_files: list[str],
    chart_kind: str = "bar",
) -> Path:
    out_path = resolve_jailed_path(project_root, relative_xlsx_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    wb = openpyxl.Workbook()

    # Sheet 1: Validated Data
    ws_data = wb.active
    ws_data.title = "داده_معتبر"
    ws_data.views.sheetView[0].rightToLeft = True

    headers = list(rows[0].keys()) if rows else ["label", "value"]
    ws_data.append(headers)
    for r in rows:
        ws_data.append([r.get(h) for h in headers])

    # Sheet 2: Native Excel Chart
    ws_chart = wb.create_sheet("نمودار")
    ws_chart.views.sheetView[0].rightToLeft = True
    chart = LineChart() if chart_kind == "line" else BarChart()
    chart.title = title_fa
    if rows and len(headers) >= 2:
        data_ref = Reference(ws_data, min_col=2, min_row=1, max_col=min(len(headers), 3), max_row=len(rows) + 1)
        cats_ref = Reference(ws_data, min_col=1, min_row=2, max_row=len(rows) + 1)
        chart.add_data(data_ref, titles_from_data=True)
        chart.set_categories(cats_ref)
    ws_chart.add_chart(chart, "B2")

    # Sheet 3: Reference Metadata (شناسنامه مرجع)
    ws_meta = wb.create_sheet("شناسنامه_مرجع")
    ws_meta.views.sheetView[0].rightToLeft = True
    ws_meta.append(["عنوان گزارش", title_fa])
    ws_meta.append(["نسخه داده", version_label])
    ws_meta.append(["تاریخ برش", cutoff_date_jalali])
    ws_meta.append(["فیلترهای اعمال‌شده", filters_label])
    ws_meta.append(["فایل‌های مبدأ", ", ".join(source_files)])

    wb.save(out_path)
    return out_path
