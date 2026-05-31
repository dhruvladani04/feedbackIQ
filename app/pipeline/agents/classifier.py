"""Classifier agent — assigns theme/sentiment/product_area/confidence via Gemini
2.5 Flash. CLAUDE.md hard rule: never send >100 items per Flash call. We chunk
to settings.classify_batch_size and assert the cap so a regression fails loudly."""
from __future__ import annotations

from app.config import get_settings
from app.pipeline.state import FeedbackState
from app.services.gemini import get_gemini

settings = get_settings()


def _chunks(seq: list, size: int):
    for i in range(0, len(seq), size):
        yield seq[i : i + size]


def classify(state: FeedbackState) -> FeedbackState:
    gemini = get_gemini()
    items = state.get("items", [])
    cap = settings.classify_batch_size
    classified: list[dict] = []

    for batch in _chunks(items, cap):
        assert len(batch) <= cap, f"Flash batch {len(batch)} exceeds cap {cap}"  # hard rule
        results = gemini.classify_batch([it["text"] for it in batch])
        for it, res in zip(batch, results):
            classified.append(
                {
                    **it,
                    "primary_theme": res["primary_theme"],
                    "secondary_themes": res.get("secondary_themes", []),
                    "sentiment": res["sentiment"],
                    "product_area": res.get("product_area", "General"),
                    "confidence": float(res["confidence"]),
                }
            )
    return {"items": classified}
