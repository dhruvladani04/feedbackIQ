"""AC-4 — anti-hallucination. The non-negotiable guarantee: no quote reaches a
brief unless it exists verbatim in the source feedback. This is the most
important test in the suite (CLAUDE.md)."""
from __future__ import annotations

import app.pipeline.agents.synthesizer as synth
from app.pipeline.agents.synthesizer import (
    quote_is_grounded,
    synthesize,
    verify_quotes,
)

CORPUS = [
    "Dashboard takes over ten seconds to load every morning, it's painful.",
    "Please add a way to tag feedback items and filter by those tags.",
    "We really need Jira integration so themes can become tickets automatically.",
]


def test_verbatim_quote_is_grounded():
    assert quote_is_grounded(CORPUS[0], CORPUS) is True


def test_near_verbatim_passes_threshold():
    # trivial punctuation/case difference still grounds
    assert quote_is_grounded("dashboard takes over ten seconds to load every morning it's painful", CORPUS) is True


def test_fabricated_quote_is_rejected():
    assert quote_is_grounded("Our users adore the brand new holographic interface.", CORPUS) is False


def test_verify_quotes_returns_only_failures():
    quotes = [CORPUS[1], "This statistic was invented by the model: 73% churn."]
    failures = verify_quotes(quotes, CORPUS)
    assert failures == ["This statistic was invented by the model: 73% churn."]


def _state_with(items):
    stats = [{
        "theme": "Performance", "item_count": len(items), "priority_score": 8,
        "trend": "up", "trend_pct_change": 25.0, "neg_fraction": 0.8,
        "item_ids": [i["id"] for i in items],
    }]
    return {
        "items": items, "theme_stats": stats, "synth_attempts": 0,
        "week_of": "2026-05-25", "workspace": "Test WS", "notes": [],
    }


SAMPLE_ITEMS = [
    {"id": "a1", "date": "2026-05-26", "source": "slack", "source_label": "#bug-report",
     "text": CORPUS[0], "primary_theme": "Performance", "secondary_themes": [],
     "sentiment": -1, "product_area": "Dashboard", "confidence": 0.95, "cluster_id": "c1"},
]


def test_real_brief_has_only_grounded_quotes():
    out = synthesize(_state_with(SAMPLE_ITEMS))
    brief = out["brief"]
    corpus = [i["text"] for i in SAMPLE_ITEMS]
    for theme in brief["themes"]:
        for q in theme["quotes"]:
            assert quote_is_grounded(q["text"], corpus), f"ungrounded quote slipped through: {q['text']}"
    assert out["quote_failures"] == []


def test_hallucinated_quote_triggers_retry_then_is_dropped_and_flagged(monkeypatch):
    """If the quote builder ever emits a fabricated quote, the AC-4 pass must
    flag retries and ultimately drop it + note it — never ship it."""
    bad = {"text": "Completely fabricated quote not in any source item.",
           "source_label": "#x", "date": "2026-05-26", "item_id": "a1"}
    monkeypatch.setattr(synth, "_build_quotes", lambda items: [bad])

    # attempts 1 and 2: retry signalled (no brief yet)
    s = _state_with(SAMPLE_ITEMS)
    r1 = synthesize(s)
    assert r1.get("brief") is None and r1["quote_failures"]
    assert r1["synth_attempts"] == 1

    s2 = {**s, "synth_attempts": 1}
    r2 = synthesize(s2)
    assert r2.get("brief") is None and r2["synth_attempts"] == 2

    # attempt 3 (final): brief built, bad quote dropped, flagged in notes
    s3 = {**s, "synth_attempts": 2}
    r3 = synthesize(s3)
    brief = r3["brief"]
    assert brief is not None
    all_quotes = [q for t in brief["themes"] for q in t["quotes"]]
    assert all(q["text"] != bad["text"] for q in all_quotes)
    assert any("AC-4" in n for n in r3["notes"])
