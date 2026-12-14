"""
Celery Application Configuration (T3.4, T4.2)
Routes fast polling/validation tasks to 'fast' queue and heavy OCR/embedding to 'slow' queue.
"""
from __future__ import annotations

import os

try:
    from celery import Celery
except ImportError:  # pragma: no cover - fallback when celery is not installed
    class _FallbackConf(dict):
        def update(self, *args, **kwargs) -> None:
            super().update(*args, **kwargs)

    class Celery:  # type: ignore[no-redef]
        def __init__(self, *_args, **_kwargs) -> None:
            self.conf = _FallbackConf()

        def task(self, *_args, **_kwargs):
            def _decorator(fn):
                return fn

            return _decorator

REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")

celery_app = Celery(
    "bim_portal_workers",
    broker=REDIS_URL,
    backend=REDIS_URL,
)

celery_app.conf.update(
    imports=("workers.tasks_ingest", "workers.tasks_ocr_rag"),
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Asia/Tehran",
    enable_utc=True,
    task_routes={
        "workers.tasks_ingest.*": {"queue": "fast"},
        "workers.tasks_ocr_rag.*": {"queue": "slow"},
    },
    beat_schedule={
        "poll-smb-inboxes-every-10s": {
            "task": "workers.tasks_ingest.poll_all_project_inboxes",
            "schedule": 10.0,
        }
    },
)
