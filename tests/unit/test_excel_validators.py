from pathlib import Path

import openpyxl

from backend.app.ingestion.validators import validate_cost_5d_file


def _create_sample_cost_5d(path: Path, bad_row_14: bool = False) -> None:
    wb = openpyxl.Workbook()
    ws_meta = wb.active
    ws_meta.title = "Metadata"
    ws_meta.append(["cutoff_date", "1405-09-15"])
    ws_meta.append(["euro_rate_ktmn", 65.5])

    ws = wb.create_sheet("BOQ_5D")
    headers = [
        "boq_row_code",
        "item_description_fa",
        "unit_name",
        "qty_1_model_bim",
        "qty_2_contractual",
        "qty_3_site_recorded",
        "qty_4_consultant_appr",
        "qty_5_paid_settled",
        "unit_rate_rls",
    ]
    ws.append(headers)
    for r in range(2, 16):
        qty4 = "INVALID_TEXT" if (bad_row_14 and r == 14) else 100.0
        ws.append([f"BOQ-{r:03d}", "آرماتوربندی فونداسیون", "ton", 100.0, 105.0, 100.0, qty4, 80.0, 50000000])
    wb.save(path)


def test_cost_5d_point_level_error_reports_exact_sheet_row_col(tmp_path: Path):
    bad_file = tmp_path / "cost_5d.xlsx"
    _create_sample_cost_5d(bad_file, bad_row_14=True)

    ok, errors, _ = validate_cost_5d_file(bad_file)
    assert ok is False
    assert len(errors) == 1
    err = errors[0]
    assert err.file_name == "cost_5d.xlsx"
    assert err.sheet_name == "BOQ_5D"
    assert err.row_number == 14
    assert err.column_name == "G"  # qty_4_consultant_appr is 7th column (G)


def test_cost_5d_valid_file_passes(tmp_path: Path):
    good_file = tmp_path / "cost_5d.xlsx"
    _create_sample_cost_5d(good_file, bad_row_14=False)

    ok, errors, rows = validate_cost_5d_file(good_file)
    assert ok is True
    assert errors == []
    assert len(rows) == 14
