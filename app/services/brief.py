"""Brief service — orchestrates a full pipeline run and persists the results.
This is the seam the API and Celery beat both call (CLAUDE.md: endpoints stay
thin, business logic lives here)."""
from __future__ import annotations

import threading
import time
from datetime import datetime, timedelta, timezone

from app.config import get_settings
from app.models.schemas import Brief, FeedbackItem
from app.pipeline.graph import get_pipeline
from app.pipeline.state import RawItem
from app.services import store
from app.services.ingestion import collect_connector_items

settings = get_settings()

# POC: prior-week theme counts for trend computation. Real version reads the
# previous BriefRow / week-over-week aggregates (GAP-04) — replace before prod.
_PRIOR_WEEK_BASELINE = {
    "Feature Request": 6, "Performance": 4, "Onboarding": 5,
    "Integration": 4, "UI/UX": 5, "Bug Report": 4,
}


def _monday_of_current_week() -> str:
    today = datetime.now().date()
    monday = today - timedelta(days=today.weekday())
    return monday.isoformat()


def deliver_to_slack(brief: dict) -> bool:
    """POC: mock Slack delivery — real version posts via the Slack MCP tool and
    logs confirmation (FR-07). Returns delivery success."""
    return True


def run_pipeline(raw_items: list[RawItem], week_of: str | None = None) -> dict:
    week_of = week_of or _monday_of_current_week()
    initial = {
        "raw_items": raw_items,
        "workspace": settings.workspace_name,
        "week_of": week_of,
        "prior_week_counts": _PRIOR_WEEK_BASELINE,
        "synth_attempts": 0,
        "notes": [],
    }
    return get_pipeline().invoke(initial)


def generate_brief(extra_raw: list[RawItem] | None = None, deliver: bool = True) -> Brief:
    raw = [*collect_connector_items(), *(extra_raw or [])]
    started = time.perf_counter()
    final = run_pipeline(raw)
    elapsed = max(1, round(time.perf_counter() - started))

    items = final.get("items", [])
    store.save_items(items)

    brief = final.get("brief") or {}
    brief["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    brief["generation_seconds"] = elapsed
    if deliver:
        brief["delivered_to_slack"] = deliver_to_slack(brief)
    store.save_brief(brief)
    return Brief.model_validate(brief)


def ensure_seeded() -> None:
    """Seed the dashboard on first boot so it isn't empty (POC convenience)."""
    store.reset_and_init()
    if store.item_count() == 0:
        generate_brief()


def get_feedback(theme: str | None = None) -> list[FeedbackItem]:
    items = store.load_items()
    if theme:
        items = [i for i in items if i.primary_theme == theme or theme in i.secondary_themes]
    return items


def get_latest_brief() -> Brief | None:
    return store.load_latest_brief()


# --- Async regeneration job ----------------------------------------------------
# The full pipeline (Slack fetch + embeddings + Gemini synthesis) runs ~1 min, far
# too long to block an HTTP request. We run it in a background thread and expose a
# pollable status so the UI shows progress instead of appearing frozen. POC:
# in-process single-job state (one uvicorn worker); production routes this to Celery.
_regen_lock = threading.Lock()
_regen_state: dict = {"running": False, "error": None, "finished_at": None, "brief_id": None}


def regeneration_status() -> dict:
    return dict(_regen_state)


def _run_regeneration() -> None:
    try:
        b = generate_brief(deliver=True)
        _regen_state["brief_id"] = b.id
        _regen_state["error"] = None
    except Exception as e:  # noqa: BLE001 — report to the poller, don't crash the thread
        _regen_state["error"] = str(e)
    finally:
        _regen_state["running"] = False
        _regen_state["finished_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def start_regeneration() -> dict:
    """Start a background regeneration if one isn't already running. Returns the
    current status immediately (non-blocking)."""
    with _regen_lock:
        if _regen_state["running"]:
            return regeneration_status()
        _regen_state.update(running=True, error=None, finished_at=None, brief_id=None)
    threading.Thread(target=_run_regeneration, daemon=True).start()
    return regeneration_status()
