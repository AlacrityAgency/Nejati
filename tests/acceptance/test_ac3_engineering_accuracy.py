from datetime import date
from pathlib import Path

from backend.app.analytics.chart_bridge import render_chart_to_png
from backend.app.analytics.sql_tools import ProjectAnalyticsDataset, ReadOnlySqlTools
from backend.app.rag.conflict_detector import detect_version_conflicts
from scripts.pbix_sanitizer import sanitize_pbix_metadata, verify_clean_pbix
from workers.excel_renderer import render_three_sheet_excel


def test_ac3_engineering_accuracy_pbix_clean_and_conflicts(tmp_path: Path):
    # 1. PBIX sanitization check
    real_pbix = Path(__file__).resolve().parents[2] / "-3338294583669416189_153348618016370.pbix"
    cleaned = tmp_path / "cleaned.pbix"
    sanitize_pbix_metadata(real_pbix, cleaned)
    ok_pbix, _ = verify_clean_pbix(cleaned)
    assert ok_pbix is True

    # 2. CASH FLOW-STR parity + PNG/Excel export
    ds = ProjectAnalyticsDataset(
        version_id="v1",
        cutoff_date_miladi=date(2026, 3, 25),
        cutoff_date_jalali="1405-01-05",
        default_euro_rate_ktmn=65.0,
        bim_elements={"E1": {"discipline_group": "STR"}},
        element_daily_cashflow=[{"date_miladi": date(2026, 3, 21), "revit_element_id": "E1", "periodic_cashflow_mrls": 130.0}],
    )
    tools = ReadOnlySqlTools(ds)
    cf = tools.get_cashflow_str_summary(euro_rate_ktmn=65.0, discipline="STR")
    assert cf[0]["periodic_cost_dynamic_eur"] == 200.0  # 130 * 100 / 65 = 200

    png, _ = render_chart_to_png(tmp_path, "Artifacts/ac3.png", "S_CURVE", "نقدینگی", cf, "v1", "1405-01-05", "STR", "SQL")
    xlsx = render_three_sheet_excel(tmp_path, "Artifacts/ac3.xlsx", "نقدینگی", cf, "v1", "1405-01-05", "STR", ["cost_5d.xlsx"])
    assert png.exists() and xlsx.exists()

    # 3. Conflict detection
    docs = [
        {"version_id": "v1", "doc_blob_id": "b1", "file_name": "Spec_Rev1.pdf", "doc_version_label": "Rev1", "is_deleted_in_version": False},
        {"version_id": "v1", "doc_blob_id": "b2", "file_name": "Spec_Rev2.pdf", "doc_version_label": "Rev2", "is_deleted_in_version": False},
    ]
    assert len(detect_version_conflicts(docs)) == 2
