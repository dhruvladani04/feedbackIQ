"""Celery app + Beat schedule (memory/decisions.md: FastAPI + Celery; the pipeline
runs 1-3 min and must not block HTTP).

Schedule (resolved conflict #3 — hourly batch poll, not real-time):
  - hourly: poll connectors and ingest new items
  - Monday 09:00 (workspace tz): generate + deliver the weekly brief (FR-06)

POC: tasks call the service layer directly. Running the worker needs Redis; the
task FUNCTIONS are unit-testable without a broker.
"""
from __future__ import annotations

from celery import Celery
from celery.schedules import crontab

from app.config import get_settings

settings = get_settings()

celery_app = Celery("feedbackiq", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.timezone = settings.brief_timezone
celery_app.conf.beat_schedule = {
    "hourly-ingest": {
        "task": "app.workers.tasks.ingest_recent",
        "schedule": crontab(minute=0),  # top of every hour
    },
    "weekly-brief": {
        "task": "app.workers.tasks.generate_weekly_brief",
        "schedule": crontab(hour=9, minute=0, day_of_week="mon"),
    },
}


@celery_app.task(name="app.workers.tasks.ingest_recent")
def ingest_recent() -> int:
    """Pull recent connector items through the pipeline and persist them."""
    from app.services.brief import generate_brief

    brief = generate_brief(deliver=False)
    return brief.items_processed


@celery_app.task(name="app.workers.tasks.generate_weekly_brief")
def generate_weekly_brief() -> str:
    """Generate + deliver the weekly Feedback Brief (FR-06/FR-07)."""
    from app.services.brief import generate_brief

    brief = generate_brief(deliver=True)
    return brief.id
