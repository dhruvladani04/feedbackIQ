"""Shared state threaded through the LangGraph pipeline.

Flow: preprocess -> classify -> deduplicate -> prioritize -> synthesize,
with a conditional retry edge from synthesize back to itself when the
anti-hallucination check (AC-4) fails."""
from __future__ import annotations

from typing import TypedDict


class RawItem(TypedDict, total=False):
    id: str
    date: str
    source: str  # csv | slack | drive
    source_label: str
    text: str  # raw text (pre-redaction)
    rating: int | None


class FeedbackState(TypedDict, total=False):
    raw_items: list[RawItem]
    items: list[dict]  # classified FeedbackItem dicts (PII-redacted text only)
    clusters: list[dict]
    theme_stats: list[dict]  # per-theme aggregates from the Prioritizer
    prior_week_counts: dict[str, int]  # theme -> count last week (for trend)
    brief: dict | None
    quote_failures: list[str]  # quotes that failed AC-4 verification this attempt
    synth_attempts: int
    workspace: str
    week_of: str
    notes: list[str]
