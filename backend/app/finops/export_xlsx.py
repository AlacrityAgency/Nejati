"""
FinOps Excel/CSV Exporter (T5.5)
"""
from __future__ import annotations

import csv
import io
from typing import Any

import openpyxl


def export_finops_csv(summary_rows: list[dict[str, Any]]) -> bytes:
    buf = io.StringIO()
    if not summary_rows:
        return b""
    fieldnames = list(summary_rows[0].keys())
    writer = csv.DictWriter(buf, fieldnames=fieldnames)
    writer.writeheader()
    for row in summary_rows:
        writer.writerow(row)
    return buf.getvalue().encode("utf-8-sig")


def export_finops_xlsx(summary_rows: list[dict[str, Any]]) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "FinOps_Summary"
    ws.views.sheetView[0].rightToLeft = True

    if summary_rows:
        headers = list(summary_rows[0].keys())
        ws.append(headers)
        for row in summary_rows:
            ws.append([row.get(h) for h in headers])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
