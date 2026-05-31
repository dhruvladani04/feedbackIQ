"""Preprocessor PII redaction (CLAUDE.md hard rule + resolved conflict #6:
names + emails + account IDs must be redacted before any storage)."""
from __future__ import annotations

from app.pipeline.agents.preprocessor import clean_text, preprocess, redact_pii


def test_redacts_email():
    out = redact_pii("contact me at angry.user@example.com please")
    assert "@example.com" not in out
    assert "[EMAIL]" in out


def test_redacts_account_id_variants():
    assert "[ACCOUNT_ID]" in redact_pii("about account 482913")
    assert "[ACCOUNT_ID]" in redact_pii("acct_99213 is broken")
    assert "[ACCOUNT_ID]" in redact_pii("see ticket #123456")
    assert "482913" not in redact_pii("about account 482913")


def test_redacts_uuid():
    out = redact_pii("trace 550e8400-e29b-41d4-a716-446655440000 failed")
    assert "[ACCOUNT_ID]" in out
    assert "550e8400" not in out


def test_redacts_name_after_cue():
    out = redact_pii("Hi, my name is Jordan Reyes and the export times out")
    assert "Jordan Reyes" not in out
    assert "[NAME]" in out


def test_html_stripped_and_min_length_filter():
    state = {
        "raw_items": [
            {"id": "1", "date": "2026-05-26", "source": "csv", "source_label": "x.csv",
             "text": "<p>The dashboard is painfully slow to load</p>"},
            {"id": "2", "date": "2026-05-26", "source": "csv", "source_label": "x.csv",
             "text": "ok"},  # under 10 chars -> dropped
        ],
        "notes": [],
    }
    out = preprocess(state)
    assert len(out["items"]) == 1
    assert "<p>" not in out["items"][0]["text"]
    assert any("dropped" in n for n in out["notes"])


def test_clean_text_redacts_before_returning():
    cleaned = clean_text("email me bob@acme.io re account 778812")
    assert "bob@acme.io" not in cleaned and "778812" not in cleaned
