"""Synthesizer agent — assembles the Feedback Brief (Gemini 2.5 Pro for the
executive summary) and runs the ANTI-HALLUCINATION quote verification pass (AC-4,
non-negotiable — CLAUDE.md / memory/decisions.md).

Every quote in the brief is copied verbatim from a source item, then independently
verified (difflib ratio >= 0.95) against the source corpus. If any quote fails,
the graph retries synthesis with a stricter prompt (max 2 retries); quotes still
failing after that are dropped and the brief is flagged for human review.

Theme 'pattern' and 'implication' are deterministic, source-grounded summaries
(neutral implication — resolved conflict #4), not free-form generation, so the
only model-authored prose is the executive summary.
"""
from __future__ import annotations

import difflib
import re

from app.config import get_settings
from app.pipeline.state import FeedbackState
from app.services.gemini import get_gemini

settings = get_settings()

MAX_SYNTH_ATTEMPTS = 3  # initial + 2 retries (decisions.md)
MAX_THEMES = 5
QUOTES_PER_THEME = 3


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower().strip(" \"'“”‘’.,!?"))


def quote_is_grounded(quote: str, corpus: list[str], threshold: float | None = None) -> bool:
    """True iff `quote` exists (near-)verbatim in some source item. This is the
    AC-4 gate; the corpus is the raw feedback the brief was built from."""
    threshold = threshold if threshold is not None else settings.quote_match_threshold
    nq = _norm(quote)
    for src in corpus:
        ns = _norm(src)
        if nq in ns:  # exact verbatim substring
            return True
        if difflib.SequenceMatcher(None, nq, ns).ratio() >= threshold:
            return True
        # also allow the quote to match a window of a longer source
        if len(nq) >= 10:
            best = max(
                (difflib.SequenceMatcher(None, nq, ns[i : i + len(nq) + 10]).ratio()
                 for i in range(0, max(1, len(ns) - len(nq)), 5)),
                default=0.0,
            )
            if best >= threshold:
                return True
    return False


def verify_quotes(quotes: list[str], corpus: list[str]) -> list[str]:
    """Return the subset of quotes that FAIL verification (empty == all grounded)."""
    return [q for q in quotes if not quote_is_grounded(q, corpus)]


def _build_quotes(theme_items: list[dict]) -> list[dict]:
    """Copy quotes VERBATIM from source items. Isolated so tests can inject a
    hallucinated quote and confirm the AC-4 pass catches it."""
    out = []
    for it in theme_items[:QUOTES_PER_THEME]:
        out.append(
            {
                "text": it["text"],
                "source_label": it["source_label"],
                "date": (it.get("date") or "")[:10],
                "item_id": it["id"],
            }
        )
    return out


def _pattern(theme: str, stat: dict) -> str:
    neg = stat["neg_fraction"]
    tone = "mostly negative" if neg >= 0.6 else "mixed" if neg >= 0.3 else "mostly positive"
    return (
        f"{theme} drew {stat['item_count']} item(s) this week with {tone} sentiment "
        f"({int(neg * 100)}% negative). Reports cluster around this area across sources."
    )


def _implication(theme: str, stat: dict) -> str:
    # Neutral, data-grounded observation — NOT a recommendation (resolved conflict #4).
    return (
        f"The volume and sentiment on {theme} suggest it is where this week's signal "
        f"would most directly map to PM attention."
    )


def synthesize(state: FeedbackState) -> FeedbackState:
    attempt = state.get("synth_attempts", 0) + 1
    items = state.get("items", [])
    stats = state.get("theme_stats", [])
    id_to_item = {i["id"]: i for i in items}
    corpus = [i["text"] for i in items]
    notes = list(state.get("notes", []))

    top = stats[:MAX_THEMES]
    themes_out: list[dict] = []
    all_failures: list[str] = []

    for s in top:
        theme_items = [id_to_item[i] for i in s["item_ids"] if i in id_to_item]
        quotes = _build_quotes(theme_items)
        failed = verify_quotes([q["text"] for q in quotes], corpus)
        all_failures.extend(failed)
        if failed and attempt >= MAX_SYNTH_ATTEMPTS:
            # Safety net: drop unverifiable quotes and flag (decisions.md).
            quotes = [q for q in quotes if q["text"] not in failed]
            notes.append(
                f"AC-4: dropped {len(failed)} unverifiable quote(s) in {s['theme']} after "
                f"{MAX_SYNTH_ATTEMPTS} attempts — flagged for human review."
            )
        themes_out.append(
            {
                "theme": s["theme"],
                "item_count": s["item_count"],
                "priority_score": s["priority_score"],
                "trend": s["trend"],
                "trend_pct_change": s["trend_pct_change"],
                "quotes": quotes,
                "pattern": _pattern(s["theme"], s),
                "implication": _implication(s["theme"], s),
            }
        )

    # If quotes failed and retries remain, signal the graph to re-synthesize.
    if all_failures and attempt < MAX_SYNTH_ATTEMPTS:
        return {"synth_attempts": attempt, "quote_failures": all_failures}

    # Executive summary (Gemini 2.5 Pro; prose only — no quotes to hallucinate).
    dominant = top[0]["theme"] if top else "Other"
    theme_lines = [f"{s['theme']} ({s['item_count']} items, {s['trend']})" for s in top]
    summary = get_gemini().synthesize_summary(dominant, theme_lines, stricter=attempt > 1)

    source_counts = {"csv": 0, "slack": 0, "drive": 0}
    for it in items:
        source_counts[it["source"]] = source_counts.get(it["source"], 0) + 1
    high_conf = sum(1 for i in items if i["confidence"] >= 0.8)
    pct_high = round(high_conf / len(items), 2) if items else 0.0

    brief = {
        "id": f"brief-{state.get('week_of', 'current')}",
        "week_of": state.get("week_of", ""),
        "workspace": state.get("workspace", settings.workspace_name),
        "items_processed": len(items),
        "source_counts": source_counts,
        "executive_summary": summary,
        "themes": themes_out,
        "pct_high_confidence": pct_high,
        "generated_at": "",  # set by the brief service (real elapsed time)
        "generation_seconds": 0,
        "delivered_to_slack": False,
    }
    return {"brief": brief, "synth_attempts": attempt, "quote_failures": [], "notes": notes}
