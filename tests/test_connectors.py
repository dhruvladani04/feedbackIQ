"""Connector selection logic in ingestion.collect_connector_items.
Live Slack is used when configured; mock only when nothing is connected; a
failing connector degrades to zero items rather than crashing or masking with mock."""
from __future__ import annotations

import app.connectors.mcp_client as mcp
import app.services.ingestion as ingestion
from app.connectors.mcp_client import _unwrap_slack_markup
from app.pipeline.agents.preprocessor import clean_text


def test_unwrap_slack_markup():
    assert _unwrap_slack_markup("at <mailto:a@b.com|a@b.com> now") == "at a@b.com now"
    assert _unwrap_slack_markup("see <https://x.io/docs|the docs>") == "see the docs"
    assert _unwrap_slack_markup("plain <https://x.io>") == "plain https://x.io"
    assert _unwrap_slack_markup("no markup here") == "no markup here"


def test_slack_email_markup_survives_to_pii_redaction():
    # The real-data bug: Slack wraps emails as <mailto:..|..>; after unwrap, the
    # generic preprocessor must redact the email to [EMAIL] (not silently delete it).
    raw = "email me at <mailto:dana@example.com|dana@example.com> about account 583922"
    cleaned = clean_text(_unwrap_slack_markup(raw))
    assert "dana@example.com" not in cleaned
    assert "[EMAIL]" in cleaned and "[ACCOUNT_ID]" in cleaned


def test_nothing_configured_uses_full_mock(monkeypatch):
    monkeypatch.setattr(mcp, "slack_configured", lambda: False)
    monkeypatch.setattr(mcp, "drive_configured", lambda: False)
    items = ingestion.collect_connector_items()
    assert len(items) >= 30  # full offline sample set


def test_live_slack_replaces_mock(monkeypatch):
    monkeypatch.setattr(mcp, "slack_configured", lambda: True)
    monkeypatch.setattr(mcp, "drive_configured", lambda: False)
    fake = [
        {"id": "slack-C1-1.0", "date": "2026-05-27T08:20:00Z", "source": "slack",
         "source_label": "#feedback", "text": "real slack message about slow dashboard", "rating": None},
    ]
    monkeypatch.setattr(mcp, "fetch_slack", lambda: fake)
    items = ingestion.collect_connector_items()
    assert items == fake  # only live data, no mock padding


def test_failing_slack_degrades_to_empty(monkeypatch):
    monkeypatch.setattr(mcp, "slack_configured", lambda: True)
    monkeypatch.setattr(mcp, "drive_configured", lambda: False)

    def boom():
        raise RuntimeError("MCP server unreachable")

    monkeypatch.setattr(mcp, "fetch_slack", boom)
    items = ingestion.collect_connector_items()
    assert items == []  # no crash, no mock masking
