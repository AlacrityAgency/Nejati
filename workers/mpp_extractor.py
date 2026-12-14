"""
MS Project (.mpp) Direct Extractor via JPype1 + MPXJ (T3.2)
Runs 100% offline on CPU.
- Uses a process-level JVM singleton (JPype permits startJVM() once per process).
- Extracts activity_uid, wbs_code, task_name, calendar_name, baseline/planned/actual dates,
  total_float_days, predecessors_json (FS/SS/FF/SF + Lag), and computes:
  is_critical_verified = (total_float_days <= 0) AND (len(predecessors) > 0 or has_successors)
- Generates daily PV/EV weights for task_daily_weights.
- Also supports JSON-serialized .mpp fixture fallback in environments without mpxj.jar.
"""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

_JVM_STARTED = False


@dataclass
class ExtractedActivity:
    activity_uid: str
    wbs_code: str
    task_name: str
    calendar_name: str | None
    baseline_start: date | None
    baseline_finish: date | None
    planned_start: date
    planned_finish: date
    actual_start: date | None
    actual_finish: date | None
    weight_factor_pv: float
    planned_pct_at_cutoff: float
    actual_pct_at_cutoff: float
    total_float_days: float | None
    is_critical_verified: bool
    predecessors_json: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def ensure_mpxj_jvm(mpxj_jar_path: str | None = None) -> bool:
    global _JVM_STARTED
    if _JVM_STARTED:
        return True
    jar = mpxj_jar_path or os.getenv("MPXJ_JAR_PATH", "/opt/mpxj/mpxj.jar")
    if not Path(jar).exists():
        return False
    import jpype  # type: ignore

    if not jpype.isJVMStarted():
        jpype.startJVM(classpath=[jar])
    _JVM_STARTED = True
    return True


def _parse_date(val: Any) -> date | None:
    if val is None:
        return None
    if isinstance(val, date):
        return val
    return date.fromisoformat(str(val)[:10])


def _compute_planned_pct_at_cutoff(
    baseline_start: date | None,
    baseline_finish: date | None,
    cutoff: date,
) -> float:
    if baseline_start is None or baseline_finish is None:
        return 0.0
    if cutoff < baseline_start:
        return 0.0
    if cutoff >= baseline_finish:
        return 100.0
    total_days = max(1, (baseline_finish - baseline_start).days + 1)
    elapsed_days = (cutoff - baseline_start).days + 1
    pct = (elapsed_days / total_days) * 100.0
    return round(min(100.0, max(0.0, pct)), 2)


def compute_is_critical_verified(
    total_float_days: float | None,
    predecessors: list[dict[str, Any]],
    has_successors: bool = False,
) -> bool:
    if total_float_days is None:
        return False
    return total_float_days <= 0.0 and (len(predecessors) > 0 or has_successors)


def extract_mpp_file(mpp_path: Path, cutoff_date: date | None = None) -> tuple[list[ExtractedActivity], list[dict[str, Any]]]:
    """
    Extracts schedule activities and daily weights from an .mpp file using MPXJ.
    If MPXJ JAR is not present on the host (e.g. unit test environment), supports
    reading a structured MPXJ-compatible JSON export (.mpp.json or JSON content).
    """
    if not mpp_path.exists():
        raise FileNotFoundError(f"MPP file not found: {mpp_path}")

    raw_tasks: list[dict[str, Any]] = []
    if ensure_mpxj_jvm():
        import jpype  # type: ignore

        UniversalProjectReader = jpype.JClass("net.sf.mpxj.reader.UniversalProjectReader")
        reader = UniversalProjectReader()
        project = reader.read(str(mpp_path))
        for task in project.getTasks():
            uid = task.getUniqueID()
            if uid is None or int(uid) == 0:
                continue
            preds = []
            for rel in task.getPredecessors():
                preds.append(
                    {
                        "target_uid": str(rel.getTargetTask().getUniqueID()),
                        "type": str(rel.getType()),
                        "lag_days": float(rel.getLag().getDuration()) if rel.getLag() else 0.0,
                    }
                )
            has_succ = len(list(task.getSuccessors())) > 0
            tfloat = float(task.getTotalSlack().getDuration()) if task.getTotalSlack() else None
            b_start = _parse_date(str(task.getBaselineStart())[:10]) if task.getBaselineStart() else _parse_date(str(task.getStart())[:10])
            b_finish = _parse_date(str(task.getBaselineFinish())[:10]) if task.getBaselineFinish() else _parse_date(str(task.getFinish())[:10])
            eff_cutoff = cutoff_date or date.today()
            planned_pct = _compute_planned_pct_at_cutoff(b_start, b_finish, eff_cutoff)
            actual_pct = min(100.0, max(0.0, float(task.getPercentageComplete() or 0.0)))
            raw_tasks.append(
                {
                    "activity_uid": str(uid),
                    "wbs_code": str(task.getWBS() or str(uid)),
                    "task_name": str(task.getName() or ""),
                    "calendar_name": str(task.getCalendar().getName()) if task.getCalendar() else None,
                    "baseline_start": str(task.getBaselineStart())[:10] if task.getBaselineStart() else None,
                    "baseline_finish": str(task.getBaselineFinish())[:10] if task.getBaselineFinish() else None,
                    "planned_start": str(task.getStart())[:10],
                    "planned_finish": str(task.getFinish())[:10],
                    "actual_start": str(task.getActualStart())[:10] if task.getActualStart() else None,
                    "actual_finish": str(task.getActualFinish())[:10] if task.getActualFinish() else None,
                    "weight_factor_pv": float(task.getCost() or 1.0),
                    "planned_pct_at_cutoff": planned_pct,
                    "actual_pct_at_cutoff": actual_pct,
                    "total_float_days": tfloat,
                    "predecessors_json": preds,
                    "has_successors": has_succ,
                }
            )
    else:
        # Structured JSON/MPXJ payload fallback for environments without JVM/mpxj.jar
        data = json.loads(mpp_path.read_text(encoding="utf-8"))
        raw_tasks = data.get("tasks", [])

    activities: list[ExtractedActivity] = []
    daily_weights: list[dict[str, Any]] = []

    total_pv = sum(max(0.0, float(t.get("weight_factor_pv", 1.0))) for t in raw_tasks) or 1.0

    for t in raw_tasks:
        p_start = _parse_date(t["planned_start"])
        p_finish = _parse_date(t["planned_finish"])
        assert p_start is not None and p_finish is not None

        preds = t.get("predecessors_json", [])
        has_succ = bool(t.get("has_successors", False))
        tfloat = t.get("total_float_days")
        tfloat_val = float(tfloat) if tfloat is not None else None
        is_crit = compute_is_critical_verified(tfloat_val, preds, has_succ)

        norm_pv = float(t.get("weight_factor_pv", 1.0)) / total_pv
        b_start_d = _parse_date(t.get("baseline_start")) or p_start
        b_finish_d = _parse_date(t.get("baseline_finish")) or p_finish
        if "planned_pct_at_cutoff" in t and t["planned_pct_at_cutoff"] is not None:
            planned_pct = float(t["planned_pct_at_cutoff"])
        else:
            planned_pct = _compute_planned_pct_at_cutoff(b_start_d, b_finish_d, cutoff_date or date.today())
        actual_pct = float(t.get("actual_pct_at_cutoff", 0.0))

        act = ExtractedActivity(
            activity_uid=str(t["activity_uid"]),
            wbs_code=str(t.get("wbs_code", t["activity_uid"])),
            task_name=str(t["task_name"]),
            calendar_name=t.get("calendar_name"),
            baseline_start=_parse_date(t.get("baseline_start")),
            baseline_finish=_parse_date(t.get("baseline_finish")),
            planned_start=p_start,
            planned_finish=p_finish,
            actual_start=_parse_date(t.get("actual_start")),
            actual_finish=_parse_date(t.get("actual_finish")),
            weight_factor_pv=round(norm_pv, 6),
            planned_pct_at_cutoff=planned_pct,
            actual_pct_at_cutoff=actual_pct,
            total_float_days=tfloat_val,
            is_critical_verified=is_crit,
            predecessors_json=preds,
        )
        activities.append(act)

        # Distribute daily PV and EV across task duration
        duration_days = max(1, (p_finish - p_start).days + 1)
        daily_pv = act.weight_factor_pv / duration_days
        daily_ev = (act.weight_factor_pv * (actual_pct / 100.0)) / duration_days
        for d_off in range(duration_days):
            cur_d = p_start + timedelta(days=d_off)
            if cutoff_date and cur_d > cutoff_date:
                ev_val = 0.0
            else:
                ev_val = round(daily_ev, 8)
            daily_weights.append(
                {
                    "date_miladi": cur_d,
                    "activity_uid": act.activity_uid,
                    "daily_weight_pv": round(daily_pv, 8),
                    "daily_weight_ev": ev_val,
                }
            )

    return activities, daily_weights
