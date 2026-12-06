"""
Point-Level Excel/CSV Validators (T3.1)
Validates cost_5d.xlsx, procurement.xlsx, mapping_crosswalk.xlsx (and CSV equivalents)
with OpenPyXL (read_only=True, data_only=True).
Every error returns structured:
{file_name, sheet_name, row_number, column_name, error_code, message_fa}
"""
from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.utils import get_column_letter


@dataclass
class ValidationErrorItem:
    file_name: str
    sheet_name: str
    row_number: int
    column_name: str
    error_code: str
    message_fa: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


COST_5D_REQUIRED_COLS = [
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

COST_5D_NUMERIC_COLS = [
    "qty_1_model_bim",
    "qty_2_contractual",
    "qty_3_site_recorded",
    "qty_4_consultant_appr",
    "qty_5_paid_settled",
    "unit_rate_rls",
]

PROCUREMENT_REQUIRED_COLS = [
    "procurement_item_id",
    "item_title_fa",
    "unit_name",
    "required_qty",
    "delivered_qty",
]

MAPPING_REQUIRED_SHEETS = {
    "bim_4d_links": ["activity_uid", "revit_element_id", "allocation_ratio"],
    "activity_boq_links": ["activity_uid", "boq_row_code", "allocation_ratio"],
    "procurement_activity_links": ["procurement_item_id", "activity_uid", "mapping_source"],
}


def _is_valid_nonneg_number(val: Any) -> bool:
    if val is None or isinstance(val, bool):
        return False
    try:
        num = float(val)
        return num >= 0.0
    except (TypeError, ValueError):
        return False


def _validate_metadata_sheet(wb: openpyxl.Workbook, file_name: str, errors: list[ValidationErrorItem]) -> dict[str, Any]:
    meta: dict[str, Any] = {}
    if "Metadata" not in wb.sheetnames:
        errors.append(
            ValidationErrorItem(
                file_name=file_name,
                sheet_name="Metadata",
                row_number=1,
                column_name="A",
                error_code="MISSING_SHEET",
                message_fa="شیت الزامی Metadata در فایل وجود ندارد.",
            )
        )
        return meta

    ws = wb["Metadata"]
    for row_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
        if row and row[0] is not None:
            key = str(row[0]).strip()
            val = row[1] if len(row) > 1 else None
            meta[key] = val

    if not meta.get("cutoff_date"):
        errors.append(
            ValidationErrorItem(
                file_name=file_name,
                sheet_name="Metadata",
                row_number=1,
                column_name="B",
                error_code="MISSING_CUTOFF_DATE",
                message_fa="تاریخ برش (cutoff_date) در شیت Metadata وارد نشده است.",
            )
        )
    euro = meta.get("euro_rate_ktmn")
    if euro is None or not _is_valid_nonneg_number(euro) or float(euro) <= 0:
        errors.append(
            ValidationErrorItem(
                file_name=file_name,
                sheet_name="Metadata",
                row_number=2,
                column_name="B",
                error_code="INVALID_EURO_RATE",
                message_fa="نرخ یورو (euro_rate_ktmn) در شیت Metadata نامعتبر است.",
            )
        )
    return meta


def validate_cost_5d_file(path: Path) -> tuple[bool, list[ValidationErrorItem], list[dict[str, Any]]]:
    errors: list[ValidationErrorItem] = []
    rows_out: list[dict[str, Any]] = []
    file_name = path.name

    if path.suffix.lower() == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = list(csv.reader(f))
        if not reader:
            errors.append(ValidationErrorItem(file_name, "CSV", 1, "A", "EMPTY_FILE", "فایل CSV خالی است."))
            return False, errors, rows_out
        headers = [str(h).strip() for h in reader[0]]
        col_map = {h: idx for idx, h in enumerate(headers)}
        for req in COST_5D_REQUIRED_COLS:
            if req not in col_map:
                errors.append(ValidationErrorItem(file_name, "CSV", 1, req, "MISSING_COLUMN", f"ستون الزامی {req} وجود ندارد."))
        if errors:
            return False, errors, rows_out
        for r_idx, row in enumerate(reader[1:], start=2):
            rec = {}
            row_ok = True
            for col in COST_5D_NUMERIC_COLS:
                c_idx = col_map[col]
                val = row[c_idx] if c_idx < len(row) else None
                if not _is_valid_nonneg_number(val):
                    col_letter = get_column_letter(c_idx + 1)
                    errors.append(
                        ValidationErrorItem(
                            file_name, "CSV", r_idx, col_letter, "INVALID_NUMERIC",
                            f"مقدار غیرعددی یا منفی در ستون {col} (ردیف {r_idx}، ستون {col_letter}).",
                        )
                    )
                    row_ok = False
                else:
                    rec[col] = float(val)
            if row_ok:
                rec["boq_row_code"] = row[col_map["boq_row_code"]]
                rec["item_description_fa"] = row[col_map["item_description_fa"]]
                rec["unit_name"] = row[col_map["unit_name"]]
                rows_out.append(rec)
        return len(errors) == 0, errors, rows_out

    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        _validate_metadata_sheet(wb, file_name, errors)
        sheet_name = "BOQ_5D" if "BOQ_5D" in wb.sheetnames else wb.sheetnames[0]
        if sheet_name == "Metadata" and len(wb.sheetnames) == 1:
            errors.append(ValidationErrorItem(file_name, "BOQ_5D", 1, "A", "MISSING_SHEET", "شیت داده‌های 5D یافت نشد."))
            return False, errors, rows_out

        ws = wb[sheet_name]
        row_iter = ws.iter_rows(values_only=True)
        header_row = next(row_iter, None)
        if not header_row:
            errors.append(ValidationErrorItem(file_name, sheet_name, 1, "A", "EMPTY_SHEET", "شیت فاقد سرستون است."))
            return False, errors, rows_out

        headers = [str(h).strip() if h is not None else "" for h in header_row]
        col_map = {h: idx for idx, h in enumerate(headers) if h}

        for req in COST_5D_REQUIRED_COLS:
            if req not in col_map:
                errors.append(
                    ValidationErrorItem(
                        file_name, sheet_name, 1, req, "MISSING_COLUMN",
                        f"ستون الزامی {req} در شیت {sheet_name} وجود ندارد.",
                    )
                )
        if any(e.error_code == "MISSING_COLUMN" for e in errors):
            return False, errors, rows_out

        for r_idx, row in enumerate(row_iter, start=2):
            if all(v is None for v in row):
                continue
            rec: dict[str, Any] = {}
            row_ok = True
            for col in COST_5D_NUMERIC_COLS:
                c_idx = col_map[col]
                val = row[c_idx] if c_idx < len(row) else None
                if not _is_valid_nonneg_number(val):
                    col_letter = get_column_letter(c_idx + 1)
                    errors.append(
                        ValidationErrorItem(
                            file_name=file_name,
                            sheet_name=sheet_name,
                            row_number=r_idx,
                            column_name=col_letter,
                            error_code="INVALID_NUMERIC_OR_UNRESOLVED_FORMULA",
                            message_fa=f"مقدار نامعتبر یا فرمول حل‌نشده در ستون {col} (شیت {sheet_name}، ردیف {r_idx}، ستون {col_letter}).",
                        )
                    )
                    row_ok = False
                else:
                    rec[col] = float(val)
            if row_ok:
                rec["boq_row_code"] = str(row[col_map["boq_row_code"]]).strip()
                rec["item_description_fa"] = str(row[col_map["item_description_fa"]] or "").strip()
                rec["unit_name"] = str(row[col_map["unit_name"]] or "").strip()
                rec["source_file_sheet_row"] = f"{file_name}:{sheet_name}:{r_idx}"
                rows_out.append(rec)
    finally:
        wb.close()

    return len(errors) == 0, errors, rows_out


def validate_procurement_file(path: Path) -> tuple[bool, list[ValidationErrorItem], list[dict[str, Any]]]:
    errors: list[ValidationErrorItem] = []
    rows_out: list[dict[str, Any]] = []
    file_name = path.name
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        sheet_name = "Procurement" if "Procurement" in wb.sheetnames else wb.sheetnames[0]
        ws = wb[sheet_name]
        row_iter = ws.iter_rows(values_only=True)
        header_row = next(row_iter, None)
        if not header_row:
            errors.append(ValidationErrorItem(file_name, sheet_name, 1, "A", "EMPTY_SHEET", "شیت تدارکات خالی است."))
            return False, errors, rows_out
        headers = [str(h).strip() if h is not None else "" for h in header_row]
        col_map = {h: idx for idx, h in enumerate(headers) if h}
        for req in PROCUREMENT_REQUIRED_COLS:
            if req not in col_map:
                errors.append(ValidationErrorItem(file_name, sheet_name, 1, req, "MISSING_COLUMN", f"ستون {req} یافت نشد."))
        if errors:
            return False, errors, rows_out

        for r_idx, row in enumerate(row_iter, start=2):
            if all(v is None for v in row):
                continue
            req_qty = row[col_map["required_qty"]] if col_map["required_qty"] < len(row) else None
            deliv_qty = row[col_map["delivered_qty"]] if col_map["delivered_qty"] < len(row) else 0
            if req_qty is not None and not _is_valid_nonneg_number(req_qty):
                c_let = get_column_letter(col_map["required_qty"] + 1)
                errors.append(ValidationErrorItem(file_name, sheet_name, r_idx, c_let, "INVALID_NUMERIC", "مقدار درخواستی نامعتبر است."))
                continue
            if not _is_valid_nonneg_number(deliv_qty):
                c_let = get_column_letter(col_map["delivered_qty"] + 1)
                errors.append(ValidationErrorItem(file_name, sheet_name, r_idx, c_let, "INVALID_NUMERIC", "مقدار تحویلی نامعتبر است."))
                continue
            rows_out.append(
                {
                    "procurement_item_id": str(row[col_map["procurement_item_id"]]).strip(),
                    "item_title_fa": str(row[col_map["item_title_fa"]] or "").strip(),
                    "unit_name": str(row[col_map["unit_name"]] or "").strip(),
                    "required_qty": float(req_qty) if req_qty is not None else None,
                    "delivered_qty": float(deliv_qty),
                    "source_reference": f"{file_name}:{sheet_name}:{r_idx}",
                }
            )
    finally:
        wb.close()
    return len(errors) == 0, errors, rows_out


def validate_mapping_crosswalk_file(path: Path) -> tuple[bool, list[ValidationErrorItem], dict[str, list[dict[str, Any]]]]:
    errors: list[ValidationErrorItem] = []
    sheets_out: dict[str, list[dict[str, Any]]] = {}
    file_name = path.name
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        for sheet_name, req_cols in MAPPING_REQUIRED_SHEETS.items():
            if sheet_name not in wb.sheetnames:
                errors.append(
                    ValidationErrorItem(file_name, sheet_name, 1, "A", "MISSING_SHEET", f"شیت نگاشت {sheet_name} وجود ندارد.")
                )
                continue
            ws = wb[sheet_name]
            row_iter = ws.iter_rows(values_only=True)
            header_row = next(row_iter, None)
            if not header_row:
                errors.append(ValidationErrorItem(file_name, sheet_name, 1, "A", "EMPTY_SHEET", f"شیت {sheet_name} خالی است."))
                continue
            headers = [str(h).strip() if h is not None else "" for h in header_row]
            col_map = {h: idx for idx, h in enumerate(headers) if h}
            missing = [c for c in req_cols if c not in col_map]
            if missing:
                for m in missing:
                    errors.append(ValidationErrorItem(file_name, sheet_name, 1, m, "MISSING_COLUMN", f"ستون {m} در {sheet_name} یافت نشد."))
                continue

            parsed_rows: list[dict[str, Any]] = []
            for r_idx, row in enumerate(row_iter, start=2):
                if all(v is None for v in row):
                    continue
                rec = {h: (row[idx] if idx < len(row) else None) for h, idx in col_map.items()}
                if "allocation_ratio" in rec:
                    val = rec["allocation_ratio"]
                    if not _is_valid_nonneg_number(val) or float(val) <= 0 or float(val) > 1.0:
                        c_let = get_column_letter(col_map["allocation_ratio"] + 1)
                        errors.append(
                            ValidationErrorItem(
                                file_name, sheet_name, r_idx, c_let, "INVALID_ALLOCATION_RATIO",
                                "ضریب تخصیص باید بین ۰ تا ۱ باشد.",
                            )
                        )
                        continue
                    rec["allocation_ratio"] = float(val)
                rec["_row_number"] = r_idx
                parsed_rows.append(rec)
            sheets_out[sheet_name] = parsed_rows
    finally:
        wb.close()
    return len(errors) == 0, errors, sheets_out
