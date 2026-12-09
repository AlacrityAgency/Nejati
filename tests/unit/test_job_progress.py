import time

from backend.app.core.redis_client import InMemorySessionStore, set_session_store
from backend.app.ingestion.job_progress import list_project_jobs, update_job_progress


def test_job_progress_is_isolated_per_project_with_eta():
    set_session_store(InMemorySessionStore())
    t0 = time.time() - 5.0
    p1_job = update_job_progress("proj_uuid_1", "job_ocr_1", total_items=100, processed_items=50, current_stage="OCR", started_at_ts=t0)
    update_job_progress("proj_uuid_2", "job_ocr_2", total_items=10, processed_items=10, current_stage="DONE", started_at_ts=t0)

    assert p1_job["pct"] == 50.0
    assert p1_job["estimated_remaining_sec"] > 0

    j1 = list_project_jobs("proj_uuid_1")
    j2 = list_project_jobs("proj_uuid_2")
    assert len(j1) == 1 and j1[0]["job_id"] == "job_ocr_1"
    assert len(j2) == 1 and j2[0]["job_id"] == "job_ocr_2"
