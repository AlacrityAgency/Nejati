from datetime import date
import jdatetime
from backend.app.ingestion.calendar_builder import (
    build_calendar_rows,
    get_week_saturday,
    miladi_to_jalali_str,
)


def test_saturday_anchor_all_weekdays():
    # 2026-03-21 is Saturday (Nowruz 1405-01-01)
    sat = date(2026, 3, 21)
    assert sat.weekday() == 5  # Python Saturday
    assert get_week_saturday(sat) == sat
    assert get_week_saturday(date(2026, 3, 22)) == sat  # Sunday
    assert get_week_saturday(date(2026, 3, 27)) == sat  # Friday
    # Next Saturday
    next_sat = date(2026, 3, 28)
    assert get_week_saturday(next_sat) == next_sat


def test_jalali_leap_year_boundary():
    # 1403 was a Jalali leap year (Esfand 30 = 2025-03-20)
    d_leap = date(2025, 3, 20)
    assert miladi_to_jalali_str(d_leap) == "1403-12-30"
    d_nowruz = date(2025, 3, 21)
    assert miladi_to_jalali_str(d_nowruz) == "1404-01-01"


def test_build_calendar_rows_range():
    rows = build_calendar_rows(date(2026, 3, 20), date(2026, 3, 28))
    assert len(rows) == 9
    assert rows[1].date_jalali == "1405-01-01"
    assert rows[1].jalali_year_month == "1405-01"
    assert rows[1].week_saturday_date == date(2026, 3, 21)
