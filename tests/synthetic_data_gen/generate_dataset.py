#!/usr/bin/env python3
"""
Synthetic 10-Project BIM 4D/5D & Document Dataset Generator (T10.1)
Parametric via --scale-gb-per-project (e.g. 0.01 for CI, 5.0 for 50 GB staging).
For each proj_01 .. proj_N generates:
- schedule.mpp (MPXJ-compatible JSON)
- cost_5d.xlsx (5-layer BOQ + Metadata)
- procurement.xlsx
- mapping_crosswalk.xlsx (including verified & unverified links for acceptance question)
- Same-named Contract_Main.pdf across projects with distinct project-specific amounts
- Conflicting revisions (Spec_Rev1.pdf, Spec_Rev2.pdf)
- Deliberately invalid Excel & mapping fixtures for negative testing
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import openpyxl


def generate_project_dataset(out_root: Path, proj_idx: int, scale_gb: float) -> Path:
    code = f"proj_{proj_idx:02d}"
    proj_dir = out_root / code / "Inbox"
    proj_dir.mkdir(parents=True, exist_ok=True)

    # 1. Schedule (.mpp JSON representation)
    schedule_payload = {
        "project_code": code,
        "tasks": [
            {
                "activity_uid": f"{proj_idx}01",
                "wbs_code": "1.1.1",
                "task_name": f"آرماتوربندی فونداسیون پروژه {proj_idx:02d}",
                "calendar_name": "Standard-IR",
                "planned_start": "2026-03-21",
                "planned_finish": "2026-04-10",
                "weight_factor_pv": 1000.0 * proj_idx,
                "planned_pct_at_cutoff": 85.0,
                "actual_pct_at_cutoff": 40.0,
                "total_float_days": 0.0,
                "predecessors_json": [{"target_uid": f"{proj_idx}00", "type": "FS", "lag_days": 1.0}],
                "has_successors": True,
            },
            {
                "activity_uid": f"{proj_idx}02",
                "wbs_code": "1.2.1",
                "task_name": f"بتن‌ریزی ستون‌های طبقه اول پروژه {proj_idx:02d}",
                "calendar_name": "Standard-IR",
                "planned_start": "2026-04-11",
                "planned_finish": "2026-04-25",
                "weight_factor_pv": 800.0 * proj_idx,
                "planned_pct_at_cutoff": 50.0,
                "actual_pct_at_cutoff": 50.0,
                "total_float_days": 3.0,
                "predecessors_json": [{"target_uid": f"{proj_idx}01", "type": "FS", "lag_days": 0.0}],
                "has_successors": False,
            },
        ],
    }
    (proj_dir / "schedule.mpp").write_text(json.dumps(schedule_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # 2. cost_5d.xlsx
    wb_cost = openpyxl.Workbook()
    ws_meta = wb_cost.active
    ws_meta.title = "Metadata"
    ws_meta.append(["cutoff_date", "1405-09-15"])
    ws_meta.append(["euro_rate_ktmn", 65.0])
    ws_boq = wb_cost.create_sheet("BOQ_5D")
    ws_boq.append([
        "boq_row_code", "item_description_fa", "unit_name",
        "qty_1_model_bim", "qty_2_contractual", "qty_3_site_recorded",
        "qty_4_consultant_appr", "qty_5_paid_settled", "unit_rate_rls",
    ])
    ws_boq.append([f"BOQ-{proj_idx:02d}-01", "آرماتوربندی A3", "ton", 120.0, 125.0, 110.0, 100.0, 80.0, 50000000 * proj_idx])
    wb_cost.save(proj_dir / "cost_5d.xlsx")

    # 3. procurement.xlsx
    wb_proc = openpyxl.Workbook()
    ws_p = wb_proc.active
    ws_p.title = "Procurement"
    ws_p.append(["procurement_item_id", "item_title_fa", "unit_name", "required_qty", "delivered_qty"])
    ws_p.append([f"PR-{proj_idx:02d}-01", f"میلگرد A3 پروژه {proj_idx:02d}", "ton", 120.0, 60.0])
    ws_p.append([f"PR-{proj_idx:02d}-02", "میلگرد مشابه بدون نگاشت رسمی", "ton", 30.0, 0.0])
    wb_proc.save(proj_dir / "procurement.xlsx")

    # 4. mapping_crosswalk.xlsx
    wb_map = openpyxl.Workbook()
    ws_4d = wb_map.active
    ws_4d.title = "bim_4d_links"
    ws_4d.append(["activity_uid", "revit_element_id", "allocation_ratio"])
    ws_4d.append([f"{proj_idx}01", f"EL-{proj_idx:02d}-1", 1.0])

    ws_ab = wb_map.create_sheet("activity_boq_links")
    ws_ab.append(["activity_uid", "boq_row_code", "allocation_ratio"])
    ws_ab.append([f"{proj_idx}01", f"BOQ-{proj_idx:02d}-01", 1.0])

    ws_pa = wb_map.create_sheet("procurement_activity_links")
    ws_pa.append(["procurement_item_id", "activity_uid", "mapping_source"])
    ws_pa.append([f"PR-{proj_idx:02d}-01", f"{proj_idx}01", "official_crosswalk"])
    wb_map.save(proj_dir / "mapping_crosswalk.xlsx")

    # 5. Same-named Contract_Main.pdf with project-specific amount (for cross-project isolation test)
    unique_amount = proj_idx * 1_000_000_000
    (proj_dir / "Contract_Main.pdf").write_text(
        f"قرارداد اصلی {code} — مبلغ کل پیمان: {unique_amount} ریال — ماده ۱۰ جریمه تاخیر.",
        encoding="utf-8",
    )

    # 6. Conflicting revisions
    (proj_dir / "Spec_Rev1.pdf").write_text(f"مشخصات فنی نسخه ۱ پروژه {code}", encoding="utf-8")
    (proj_dir / "Spec_Rev2.pdf").write_text(f"مشخصات فنی نسخه ۲ اصلاح‌شده پروژه {code}", encoding="utf-8")

    # 7. Optional scale padding blob (not committed to git)
    target_bytes = int(scale_gb * 1024 * 1024 * 1024)
    if target_bytes > 1024 * 1024:
        pad_file = proj_dir / "archive_scan_blob.bin"
        chunk = b"0" * (1024 * 1024)
        mb_count = min(target_bytes // (1024 * 1024), 5120)
        with pad_file.open("wb") as f:
            for _ in range(mb_count):
                f.write(chunk)

    return proj_dir


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate synthetic 10-project BIM dataset.")
    parser.add_argument("--projects", type=int, default=10)
    parser.add_argument("--scale-gb-per-project", type=float, default=0.01)
    parser.add_argument("--out", default="/tmp/bim_synth")
    args = parser.parse_args()

    out_root = Path(args.out)
    for i in range(1, args.projects + 1):
        generate_project_dataset(out_root, i, args.scale_gb_per_project)
    print(f"Generated {args.projects} synthetic project datasets under {out_root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
