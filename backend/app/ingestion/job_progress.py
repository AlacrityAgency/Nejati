"""
Per-Project Background Job Progress & Live ETA Tracker (T3.6)
Stores progress in Redis under project-isolated keys (`bim:jobs:{project_id}:{job_id}`)
so job status never leaks across projects.
"""
from __future__ import annotations

import time
from typing import Any

from backend.app.core.redis_client import get_session_store

JOB_KEY_PREFIX = "bim:jobs:"
JOB_INDEX_PREFIX = "bim:job_idx:"


def update_job_progress(
    project_id: str,
    job_id: str,
    total_items: int,
    processed_items: int,
    current_stage: str,
    started_at_ts: float | None = None,
) -> dict[str, Any]:
    store = get_session_store()
    now = time.time()
    start = started_at_ts or now
    pct = round((processed_items / total_items) * 100.0, 2) if total_items > 0 else 0.0

    elapsed = max(0.001, now - start)
    if processed_items > 0 and processed_items < total_items:
        rate = processed_items / elapsed
        eta_sec = round((total_items - processed_items) / rate, 1)
    elif processed_items >= total_items and total_items > 0:
        eta_sec = 0.0
    else:
        eta_sec = None

    payload = {
        "project_id": project_id,
        "job_id": job_id,
        "total_items": total_items,
        "processed_items": processed_items,
        "pct": pct,
        "estimated_remaining_sec": eta_sec,
        "current_stage": current_stage,
        "updated_at": now,
    }
    store.set_json(f"{JOB_KEY_PREFIX}{project_id}:{job_id}", payload, ttl_sec=86400)
    store.sadd(f"{JOB_INDEX_PREFIX}{project_id}", job_id)
    return payload


def list_project_jobs(project_id: str) -> list[dict[str, Any]]:
    store = get_session_store()
    job_ids = store.smembers(f"{JOB_INDEX_PREFIX}{project_id}")
    jobs: list[dict[str, Any]] = []
    for jid in sorted(job_ids):
        data = store.get_json(f"{JOB_KEY_PREFIX}{project_id}:{jid}")
        if data and data.get("project_id") == project_id:
            jobs.append(data)
    return jobs
