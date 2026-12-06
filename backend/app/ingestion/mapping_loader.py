"""
M:N Cross-Domain Mapping Loader & Integrity Verifier (T3.3)
Loads mapping_crosswalk.xlsx sheets into:
- bim_4d_links
- activity_boq_links
- procurement_activity_links
- procurement_evidence_links
Rejects or flags missing activity_uid / revit_element_id / boq_row_code with
is_verified=FALSE / mapping_is_valid=FALSE, and warns if SUM(allocation_ratio) per boq_row_code > 1.0001.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any


@dataclass
class MappingLoadResult:
    bim_4d_links: list[dict[str, Any]] = field(default_factory=list)
    activity_boq_links: list[dict[str, Any]] = field(default_factory=list)
    procurement_activity_links: list[dict[str, Any]] = field(default_factory=list)
    errors: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def load_crosswalk_mappings(
    sheets: dict[str, list[dict[str, Any]]],
    valid_activity_uids: set[str],
    valid_revit_ids: set[str],
    valid_boq_codes: set[str],
    valid_proc_ids: set[str],
    file_name: str = "mapping_crosswalk.xlsx",
) -> MappingLoadResult:
    res = MappingLoadResult()

    # 1. bim_4d_links
    for row in sheets.get("bim_4d_links", []):
        act_uid = str(row.get("activity_uid", "")).strip()
        revit_id = str(row.get("revit_element_id", "")).strip()
        ratio = float(row.get("allocation_ratio", 1.0))
        r_num = int(row.get("_row_number", 0))

        link_verified = (act_uid in valid_activity_uids) and (revit_id in valid_revit_ids)
        if not link_verified:
            res.errors.append(
                {
                    "file_name": file_name,
                    "sheet_name": "bim_4d_links",
                    "row_number": r_num,
                    "column_name": "activity_uid/revit_element_id",
                    "error_code": "MISSING_FOREIGN_KEY",
                    "message_fa": f"شناسه فعالیت ({act_uid}) یا المان ({revit_id}) در داده‌های پروژه یافت نشد.",
                }
            )
        res.bim_4d_links.append(
            {
                "activity_uid": act_uid,
                "revit_element_id": revit_id,
                "allocation_ratio": ratio,
                "link_verified": link_verified,
                "mapping_is_valid": link_verified,
            }
        )

    # 2. activity_boq_links + double-counting check
    boq_ratio_sums: dict[str, float] = defaultdict(float)
    for row in sheets.get("activity_boq_links", []):
        act_uid = str(row.get("activity_uid", "")).strip()
        boq_code = str(row.get("boq_row_code", "")).strip()
        ratio = float(row.get("allocation_ratio", 1.0))
        r_num = int(row.get("_row_number", 0))

        is_verified = (act_uid in valid_activity_uids) and (boq_code in valid_boq_codes)
        if not is_verified:
            res.errors.append(
                {
                    "file_name": file_name,
                    "sheet_name": "activity_boq_links",
                    "row_number": r_num,
                    "column_name": "activity_uid/boq_row_code",
                    "error_code": "MISSING_FOREIGN_KEY",
                    "message_fa": f"شناسه فعالیت ({act_uid}) یا ردیف برآورد ({boq_code}) یافت نشد.",
                }
            )
        boq_ratio_sums[boq_code] += ratio
        res.activity_boq_links.append(
            {
                "activity_uid": act_uid,
                "boq_row_code": boq_code,
                "allocation_ratio": ratio,
                "is_verified": is_verified,
                "mapping_source": f"{file_name}:activity_boq_links:{r_num}",
            }
        )

    for boq_code, total_ratio in boq_ratio_sums.items():
        if total_ratio > 1.0001:
            res.warnings.append(
                f"هشدار دوبارشماری هزینه: مجموع ضریب تخصیص برای ردیف {boq_code} برابر {total_ratio:.4f} (بیش از ۱.۰۰۰۱) است."
            )

    # 3. procurement_activity_links
    for row in sheets.get("procurement_activity_links", []):
        proc_id = str(row.get("procurement_item_id", "")).strip()
        act_uid = str(row.get("activity_uid", "")).strip()
        r_num = int(row.get("_row_number", 0))

        is_verified = (proc_id in valid_proc_ids) and (act_uid in valid_activity_uids)
        if not is_verified:
            res.errors.append(
                {
                    "file_name": file_name,
                    "sheet_name": "procurement_activity_links",
                    "row_number": r_num,
                    "column_name": "procurement_item_id/activity_uid",
                    "error_code": "MISSING_FOREIGN_KEY",
                    "message_fa": f"قلم خرید ({proc_id}) یا فعالیت ({act_uid}) یافت نشد.",
                }
            )
        res.procurement_activity_links.append(
            {
                "procurement_item_id": proc_id,
                "activity_uid": act_uid,
                "impact_note_fa": row.get("impact_note_fa"),
                "is_verified": is_verified,
                "mapping_source": str(row.get("mapping_source") or f"{file_name}:procurement_activity_links:{r_num}"),
            }
        )

    return res
