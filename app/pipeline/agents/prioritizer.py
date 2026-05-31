"""Prioritizer agent — aggregates classified items into themes, scores each with
the priority formula (glossary), and assigns a 4-state trend vs. the prior week.

Priority = 0.4·volume_norm + 0.3·urgency + 0.2·sentiment_weight + 0.1·recency  (→ 1..10)

POC: 'urgency' and 'recency' inputs are not defined by any source (GAP-05) —
urgency is proxied by negative-sentiment share + bug/billing weighting, recency
by item age within the week. Marked for spec follow-up before prod.
"""
from __future__ import annotations

from datetime import datetime

from app.config import get_settings
from app.pipeline.state import FeedbackState

settings = get_settings()

# POC: urgency weighting per theme — replace with a sourced urgency signal.
_URGENT_THEMES = {"Bug Report": 1.0, "Billing": 0.9, "Performance": 0.7, "Integration": 0.6}


def _trend(current: int, prior: int | None) -> tuple[str, float]:
    if not prior:  # None or 0 → brand new theme this week
        return "new", 100.0
    pct = (current - prior) / prior * 100.0
    band = settings.trend_threshold_pct
    if pct > band:
        return "up", round(pct, 1)
    if pct < -band:
        return "down", round(pct, 1)
    return "flat", round(pct, 1)


def _recency(dates: list[str], week_of: str) -> float:
    """1.0 = all items on the week's Monday, decaying with age across ~7 days."""
    try:
        anchor = datetime.fromisoformat(week_of)
    except ValueError:
        return 0.5
    ages = []
    for d in dates:
        try:
            dt = datetime.fromisoformat(d.replace("Z", "+00:00")).replace(tzinfo=None)
            ages.append(abs((anchor - dt).days))
        except ValueError:
            continue
    if not ages:
        return 0.5
    avg_age = sum(ages) / len(ages)
    return max(0.0, 1.0 - avg_age / 7.0)


def prioritize(state: FeedbackState) -> FeedbackState:
    items = state.get("items", [])
    prior = state.get("prior_week_counts", {}) or {}
    week_of = state.get("week_of", "")

    by_theme: dict[str, list[dict]] = {}
    for it in items:
        by_theme.setdefault(it["primary_theme"], []).append(it)

    max_count = max((len(v) for v in by_theme.values()), default=1)
    stats: list[dict] = []

    for theme, theme_items in by_theme.items():
        count = len(theme_items)
        volume_norm = count / max_count
        neg_fraction = sum(1 for i in theme_items if i["sentiment"] == -1) / count
        urgency = max(neg_fraction, _URGENT_THEMES.get(theme, 0.3))
        sentiment_weight = neg_fraction
        recency = _recency([i["date"] for i in theme_items], week_of)

        score01 = 0.4 * volume_norm + 0.3 * urgency + 0.2 * sentiment_weight + 0.1 * recency
        priority = max(1, min(10, round(score01 * 10)))
        trend, pct = _trend(count, prior.get(theme))

        # Order items so the most negative + most confident surface as quotes.
        ranked = sorted(theme_items, key=lambda i: (i["sentiment"], -i["confidence"]))
        stats.append(
            {
                "theme": theme,
                "item_count": count,
                "priority_score": priority,
                "trend": trend,
                "trend_pct_change": pct,
                "neg_fraction": round(neg_fraction, 2),
                "item_ids": [i["id"] for i in ranked],
            }
        )

    stats.sort(key=lambda s: s["priority_score"], reverse=True)
    return {"theme_stats": stats}
