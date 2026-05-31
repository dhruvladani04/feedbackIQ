"""Classifier batch cap (CLAUDE.md hard rule: never >100 items per Flash call)
plus taxonomy sanitization of raw LLM output (FR-04)."""
from __future__ import annotations

import app.pipeline.agents.classifier as classifier_mod
from app.services.gemini import coerce_theme, sanitize_classification


class _RecordingGemini:
    def __init__(self) -> None:
        self.batch_sizes: list[int] = []

    def classify_batch(self, texts: list[str]) -> list[dict]:
        self.batch_sizes.append(len(texts))
        return [
            {"primary_theme": "Other", "secondary_themes": [], "sentiment": 0,
             "product_area": "General", "confidence": 0.8}
            for _ in texts
        ]


def test_no_flash_batch_exceeds_100(monkeypatch):
    fake = _RecordingGemini()
    monkeypatch.setattr(classifier_mod, "get_gemini", lambda: fake)

    items = [{"id": f"i{n}", "text": f"feedback number {n}", "source": "csv",
              "source_label": "x.csv", "date": "2026-05-26", "rating": None}
             for n in range(250)]

    out = classifier_mod.classify({"items": items})

    assert len(out["items"]) == 250
    assert fake.batch_sizes == [100, 100, 50]
    assert max(fake.batch_sizes) <= 100


def test_sanitize_drops_invented_themes():
    # The exact failure seen live: gemini returned 'Dashboard' as a secondary theme.
    raw = {
        "primary_theme": "Performance",
        "secondary_themes": ["Dashboard", "UI/UX", "Performance"],  # invalid + dup-of-primary
        "sentiment": -1,
        "product_area": "Dashboard",
        "confidence": 0.95,
    }
    out = sanitize_classification(raw)
    assert out["primary_theme"] == "Performance"
    assert out["secondary_themes"] == ["UI/UX"]  # 'Dashboard' dropped, primary de-duped
    assert out["product_area"] == "Dashboard"  # product_area is free text, kept


def test_sanitize_coerces_invalid_primary_and_ranges():
    out = sanitize_classification(
        {"primary_theme": "Telemetry", "secondary_themes": None, "sentiment": 5, "confidence": 2.0}
    )
    assert out["primary_theme"] == "Other"  # unknown theme → Other
    assert out["secondary_themes"] == []
    assert out["sentiment"] == 1  # clamped
    assert out["confidence"] == 1.0  # clamped


def test_coerce_theme():
    assert coerce_theme("Billing") == "Billing"
    assert coerce_theme("Dashboard") == "Other"
    assert coerce_theme(None) == "Other"
