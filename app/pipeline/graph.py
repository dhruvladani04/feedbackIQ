"""LangGraph StateGraph definition (memory/decisions.md: LangGraph over raw chains
for the conditional retry edge + checkpointing).

  preprocess → classify → deduplicate → prioritize → synthesize
                                                          │
                                          (AC-4 failed & retries left)
                                                          └──► synthesize (retry)
"""
from __future__ import annotations

from functools import lru_cache

from langgraph.graph import END, StateGraph

from app.pipeline.agents.classifier import classify
from app.pipeline.agents.deduplicator import deduplicate
from app.pipeline.agents.preprocessor import preprocess
from app.pipeline.agents.prioritizer import prioritize
from app.pipeline.agents.synthesizer import MAX_SYNTH_ATTEMPTS, synthesize
from app.pipeline.state import FeedbackState


def _after_synthesis(state: FeedbackState) -> str:
    """Conditional edge: retry synthesis if AC-4 found unverifiable quotes and
    attempts remain; otherwise finish."""
    failures = state.get("quote_failures", [])
    attempts = state.get("synth_attempts", 0)
    if failures and attempts < MAX_SYNTH_ATTEMPTS:
        return "retry"
    return "done"


def build_graph():
    g = StateGraph(FeedbackState)
    g.add_node("preprocess", preprocess)
    g.add_node("classify", classify)
    g.add_node("deduplicate", deduplicate)
    g.add_node("prioritize", prioritize)
    g.add_node("synthesize", synthesize)

    g.set_entry_point("preprocess")
    g.add_edge("preprocess", "classify")
    g.add_edge("classify", "deduplicate")
    g.add_edge("deduplicate", "prioritize")
    g.add_edge("prioritize", "synthesize")
    g.add_conditional_edges("synthesize", _after_synthesis, {"retry": "synthesize", "done": END})

    return g.compile()


@lru_cache
def get_pipeline():
    return build_graph()
