"""Preprocessor agent — the FIRST node. Cleans raw text and redacts PII BEFORE
anything is embedded or stored (CLAUDE.md hard rule; resolved conflict #6:
redact names + emails + account IDs). Also strips HTML and drops items <10 chars.

POC: regex-based PII redaction stands in for spaCy NER (glossary). Emails and
account IDs are matched robustly; name redaction is cue-based and best-effort —
replace with spaCy NER before prod (# POC).
"""
from __future__ import annotations

import re

from app.pipeline.state import FeedbackState

_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_UUID = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)
# account IDs: acct_1234 / account 12345 / user id 9999 / #123456 / standalone 5+ digit runs
_ACCOUNT = re.compile(
    r"\b(?:acct|account|customer|user|org)[ _-]?(?:id[ _-]?)?#?\d{3,}\b"
    r"|#\d{5,}\b"
    r"|\b\d{6,}\b",
    re.I,
)
# cue-based personal names (best-effort). POC: spaCy NER replaces this.
_NAME_CUES = re.compile(
    r"\b(?:i am|i'm|my name is|this is|regards,?|thanks,?|cheers,?|from|sincerely,?)\s+"
    r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
)
_HTML = re.compile(r"<[^>]+>")
_WS = re.compile(r"\s+")

MIN_LENGTH = 10


def redact_pii(text: str) -> str:
    """Redact emails, account IDs, and (best-effort) personal names. Pure function —
    exercised directly by tests (AC: nothing reaches storage un-redacted)."""
    text = _EMAIL.sub("[EMAIL]", text)
    text = _UUID.sub("[ACCOUNT_ID]", text)
    text = _ACCOUNT.sub("[ACCOUNT_ID]", text)
    text = _NAME_CUES.sub(lambda m: m.group(0).replace(m.group(1), "[NAME]"), text)
    return text


def clean_text(raw: str) -> str:
    no_html = _HTML.sub(" ", raw)
    redacted = redact_pii(no_html)
    return _WS.sub(" ", redacted).strip()


def preprocess(state: FeedbackState) -> FeedbackState:
    cleaned: list[dict] = []
    dropped = 0
    for raw in state.get("raw_items", []):
        text = clean_text(raw.get("text", ""))
        if len(text) < MIN_LENGTH:
            dropped += 1
            continue
        cleaned.append(
            {
                "id": raw["id"],
                "date": raw.get("date", ""),
                "source": raw.get("source", "csv"),
                "source_label": raw.get("source_label", raw.get("source", "csv")),
                "text": text,  # redacted + cleaned — safe to store/embed
                "rating": raw.get("rating"),
            }
        )
    notes = list(state.get("notes", []))
    if dropped:
        notes.append(f"Preprocessor dropped {dropped} item(s) under {MIN_LENGTH} chars.")
    return {"items": cleaned, "notes": notes}
