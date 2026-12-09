from pathlib import Path

import openpyxl

from backend.app.analytics.chart_bridge import apply_auto_top_n, render_chart_to_png
from workers.excel_renderer import render_three_sheet_excel


def test_chart_png_and_three_sheet_excel_render(tmp_path: Path):
    proj_root = tmp_path / "proj_01"
    proj_root.mkdir()

    rows = [
        {"week_saturday_jalali": f"1405-01-{i:02d}", "periodic_cashflow_adj_mrls": float(i * 10)}
        for i in range(1, 12)
    ]
    top_rows = apply_auto_top_n(rows, "week_saturday_jalali", "periodic_cashflow_adj_mrls", top_n=8)
    assert len(top_rows) == 9
    assert top_rows[-1]["week_saturday_jalali"] == "سایر"

    png_path, spec = render_chart_to_png(
        project_root=proj_root,
        relative_png_path="Artifacts/cashflow.png",
        template="S_CURVE",
        title_fa="منحنی نقدینگی سازه",
        rows=top_rows,
        version_label="v1",
        cutoff_date_jalali="1405-09-15",
        filters_label="STR | 65kToman/EUR",
        source_label="fn_cashflow_str_summary",
    )
    assert png_path.exists()
    raw_bytes = png_path.read_bytes()
    assert raw_bytes[:8] == b"\x89PNG\r\n\x1a\n"
    assert "نسخه: v1" in spec["title"]["subtext"]

    xlsx_path = render_three_sheet_excel(
        project_root=proj_root,
        relative_xlsx_path="Artifacts/cashflow.xlsx",
        title_fa="گزارش نقدینگی سازه",
        rows=top_rows,
        version_label="v1",
        cutoff_date_jalali="1405-09-15",
        filters_label="STR | 65kToman/EUR",
        source_files=["cost_5d.xlsx", "schedule.mpp"],
    )
    assert xlsx_path.exists()
    wb = openpyxl.load_workbook(xlsx_path)
    assert wb.sheetnames == ["داده_معتبر", "نمودار", "شناسنامه_مرجع"]
    assert len(wb["نمودار"]._charts) == 1
