"""
Saturday-Anchored Jalali-Miladi Engineering Calendar Builder (T1.5)
Matches DATES.Saturday in the reference .pbix.
In Python: Monday=0 .. Friday=4, Saturday=5, Sunday=6.
Offset back to Saturday: (d.weekday() - 5) % 7
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

import jdatetime


@dataclass(frozen=True)
class CalendarRow:
    date_miladi: date
    date_jalali: str
    week_saturday_date: date
    week_saturday_jalali: str
    jalali_year_month: str


def miladi_to_jalali_str(d: date) -> str:
    jd = jdatetime.date.fromgregorian(date=d)
    return f"{jd.year:04d}-{jd.month:02d}-{jd.day:02d}"


def get_week_saturday(d: date) -> date:
    offset = (d.weekday() - 5) % 7
    return d - timedelta(days=offset)


def build_calendar_rows(start_date: date, end_date: date) -> list[CalendarRow]:
    if end_date < start_date:
        raise ValueError("end_date must be >= start_date")
    rows: list[CalendarRow] = []
    cur = start_date
    while cur <= end_date:
        j_str = miladi_to_jalali_str(cur)
        sat = get_week_saturday(cur)
        sat_j_str = miladi_to_jalali_str(sat)
        rows.append(
            CalendarRow(
                date_miladi=cur,
                date_jalali=j_str,
                week_saturday_date=sat,
                week_saturday_jalali=sat_j_str,
                jalali_year_month=j_str[:7],
            )
        )
        cur += timedelta(days=1)
    return rows


def upsert_dim_calendar(conn, schema_name: str, start_date: date, end_date: date) -> int:
    rows = build_calendar_rows(start_date, end_date)
    with conn.cursor() as cur:
        cur.executemany(
            f"""
            INSERT INTO {schema_name}.dim_calendar (
                date_miladi, date_jalali, week_saturday_date, week_saturday_jalali, jalali_year_month
            ) VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (date_miladi) DO UPDATE SET
                date_jalali = EXCLUDED.date_jalali,
                week_saturday_date = EXCLUDED.week_saturday_date,
                week_saturday_jalali = EXCLUDED.week_saturday_jalali,
                jalali_year_month = EXCLUDED.jalali_year_month
            """,
            [
                (
                    r.date_miladi,
                    r.date_jalali,
                    r.week_saturday_date,
                    r.week_saturday_jalali,
                    r.jalali_year_month,
                )
                for r in rows
            ],
        )
    return len(rows)
