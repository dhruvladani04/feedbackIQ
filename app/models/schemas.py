"""Pydantic schemas — the API contract. JSON is camelCase to match the frontend
(frontend/src/lib/types.ts); Python code uses snake_case via populate_by_name."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

# Fixed 8-category taxonomy (resolved conflict #1 — hardcoded enum for POC)
Theme = Literal[
    "Onboarding",
    "Performance",
    "UI/UX",
    "Feature Request",
    "Billing",
    "Integration",
    "Bug Report",
    "Other",
]
THEMES: tuple[Theme, ...] = (
    "Onboarding",
    "Performance",
    "UI/UX",
    "Feature Request",
    "Billing",
    "Integration",
    "Bug Report",
    "Other",
)

Sentiment = Literal[-1, 0, 1]
SourceKind = Literal["csv", "slack", "drive"]
Trend = Literal["up", "down", "flat", "new"]  # ↑ ↓ → ✦ (resolved conflict #7)
ConnectionState = Literal["connected", "reconnect", "error", "disconnected"]


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class FeedbackItem(CamelModel):
    id: str
    date: str  # ISO
    source: SourceKind
    source_label: str
    text: str
    rating: int | None = None
    primary_theme: Theme
    secondary_themes: list[Theme] = []
    sentiment: Sentiment
    product_area: str
    confidence: float
    cluster_id: str | None = None


class Cluster(CamelModel):
    id: str
    theme: Theme
    count: int
    representative_item_id: str


class BriefQuote(CamelModel):
    text: str
    source_label: str
    date: str
    item_id: str


class BriefTheme(CamelModel):
    theme: Theme
    item_count: int
    priority_score: int
    trend: Trend
    trend_pct_change: float
    quotes: list[BriefQuote]
    pattern: str
    implication: str


class Brief(CamelModel):
    id: str
    week_of: str
    workspace: str
    items_processed: int
    source_counts: dict[str, int]
    executive_summary: str
    themes: list[BriefTheme]
    pct_high_confidence: float
    generated_at: str
    generation_seconds: int
    delivered_to_slack: bool


class SourceConnection(CamelModel):
    kind: SourceKind
    label: str
    state: ConnectionState
    detail: str


class UploadResult(CamelModel):
    accepted: int
    file_name: str
