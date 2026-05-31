"""End-to-end pipeline run on sample data (offline adapters, real ChromaDB).
Exercises every node and verifies the load-bearing guarantees together."""
from __future__ import annotations

import pytest

from app.connectors.sample_data import all_samples
from app.pipeline.agents.synthesizer import quote_is_grounded
from app.pipeline.graph import build_graph
from app.services.vectorstore import get_vectorstore


@pytest.fixture(scope="module")
def final_state():
    get_vectorstore().reset()  # clean corpus for deterministic dedup/search
    graph = build_graph()
    return graph.invoke(
        {
            "raw_items": all_samples(),
            "workspace": "Test WS",
            "week_of": "2026-05-25",
            "prior_week_counts": {"Performance": 4, "Onboarding": 5, "UI/UX": 5,
                                  "Feature Request": 6, "Integration": 4, "Bug Report": 4},
            "synth_attempts": 0,
            "notes": [],
        }
    )


def test_produces_brief_over_min_volume(final_state):
    assert final_state["brief"] is not None
    assert final_state["brief"]["items_processed"] >= 30  # OQ-04 threshold


def test_brief_has_at_most_five_themes_each_with_quotes(final_state):
    themes = final_state["brief"]["themes"]
    assert 0 < len(themes) <= 5
    for t in themes:
        assert t["quotes"], f"{t['theme']} has no quotes"
        assert 1 <= t["priority_score"] <= 10


def test_ac4_every_brief_quote_is_grounded(final_state):
    corpus = [i["text"] for i in final_state["items"]]
    for t in final_state["brief"]["themes"]:
        for q in t["quotes"]:
            assert quote_is_grounded(q["text"], corpus), f"ungrounded: {q['text']}"


def test_pii_redacted_before_storage(final_state):
    blob = " ".join(i["text"] for i in final_state["items"])
    assert "angry.user@example.com" not in blob  # email
    assert "482913" not in blob                   # account id
    assert "Jordan Reyes" not in blob             # name
    assert "[EMAIL]" in blob and "[ACCOUNT_ID]" in blob and "[NAME]" in blob


def test_dedup_merges_near_duplicates(final_state):
    # s001 and s010 are near-identical → at least one cluster has >1 member.
    assert any(c["count"] > 1 for c in final_state["clusters"])


def test_new_theme_gets_new_trend(final_state):
    # Billing is absent from prior_week_counts → must be trend "new" if present.
    for t in final_state["brief"]["themes"]:
        if t["theme"] == "Billing":
            assert t["trend"] == "new"
