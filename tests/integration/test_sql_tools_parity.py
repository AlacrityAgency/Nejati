from datetime import date

from backend.app.analytics.sql_tools import ProjectAnalyticsDataset, ReadOnlySqlTools


def test_cashflow_str_parity_and_mn_no_double_counting():
    ds = ProjectAnalyticsDataset(
        version_id="v1",
        cutoff_date_miladi=date(2026, 3, 25),
        cutoff_date_jalali="1405-01-05",
        default_euro_rate_ktmn=50.0,
        adjustment_factor=1.1,
        bim_elements={
            "E1": {"discipline_group": "STR", "cat03_micro_loc": "Z1", "cat04_work_package": "WP1"},
            "E2": {"discipline_group": "WINDOW_WALL", "cat03_micro_loc": "Z1", "cat04_work_package": "WP2"},
        },
        element_daily_cashflow=[
            {"date_miladi": date(2026, 3, 21), "revit_element_id": "E1", "periodic_cashflow_mrls": 100.0},
            {"date_miladi": date(2026, 3, 22), "revit_element_id": "E1", "periodic_cashflow_mrls": 50.0},
            # WINDOW_WALL must be excluded when discipline='STR'
            {"date_miladi": date(2026, 3, 22), "revit_element_id": "E2", "periodic_cashflow_mrls": 999.0},
        ],
    )
    tools = ReadOnlySqlTools(ds)
    rows = tools.get_cashflow_str_summary(euro_rate_ktmn=50.0, discipline="STR")
    assert len(rows) == 1
    r = rows[0]
    assert r["week_saturday_jalali"] == "1405-01-01"
    # (100 + 50) * 1.1 = 165.0 MRLS
    assert r["periodic_cashflow_adj_mrls"] == 165.0
    assert r["cumulative_cashflow_adj_mrls"] == 165.0
    # 165.0 * 100 / 50.0 = 330.0 EUR
    assert r["periodic_cost_dynamic_eur"] == 330.0
