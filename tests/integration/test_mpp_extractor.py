import json
from datetime import date
from pathlib import Path

from workers.mpp_extractor import compute_is_critical_verified, extract_mpp_file


def test_mpp_extractor_preserves_wbs_predecessors_and_critical_rule(tmp_path: Path):
    payload = {
        "tasks": [
            {
                "activity_uid": "101",
                "wbs_code": "1.1.1",
                "task_name": "حفاری و تحکیم جداره",
                "calendar_name": "Standard-IR",
                "baseline_start": "2026-03-21",
                "baseline_finish": "2026-03-25",
                "planned_start": "2026-03-21",
                "planned_finish": "2026-03-25",
                "actual_start": "2026-03-21",
                "actual_finish": None,
                "weight_factor_pv": 500.0,
                "planned_pct_at_cutoff": 100.0,
                "actual_pct_at_cutoff": 60.0,
                "total_float_days": 0.0,
                "predecessors_json": [{"target_uid": "100", "type": "FS", "lag_days": 2.0}],
                "has_successors": True,
            },
            {
                "activity_uid": "102",
                "wbs_code": "1.1.2",
                "task_name": "فعالیت ایزوله بدون پیش‌نیاز",
                "calendar_name": "Standard-IR",
                "planned_start": "2026-03-21",
                "planned_finish": "2026-03-22",
                "weight_factor_pv": 100.0,
                "planned_pct_at_cutoff": 100.0,
                "actual_pct_at_cutoff": 100.0,
                "total_float_days": 0.0,
                "predecessors_json": [],
                "has_successors": False,
            },
        ]
    }
    mpp_file = tmp_path / "schedule.mpp"
    mpp_file.write_text(json.dumps(payload), encoding="utf-8")

    activities, weights = extract_mpp_file(mpp_file, cutoff_date=date(2026, 3, 24))
    assert len(activities) == 2
    a1, a2 = activities
    assert a1.wbs_code == "1.1.1"
    assert a1.predecessors_json[0]["type"] == "FS"
    assert a1.predecessors_json[0]["lag_days"] == 2.0
    assert a1.is_critical_verified is True

    # Isolated task with 0 float but NO predecessors/successors MUST NOT be critical_verified
    assert a2.is_critical_verified is False
    assert len(weights) == 7  # 5 days for 101 + 2 days for 102
    assert compute_is_critical_verified(0.0, [], False) is False
