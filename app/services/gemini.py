"""Gemini adapter — the ONLY module that talks to Gemini (CLAUDE.md: never call
Gemini from app/api/). Flash for classification/priority, Pro for synthesis,
text-embedding-004 for embeddings (see memory/decisions.md).

POC: when GEMINI_API_KEY is absent, every method falls back to a DETERMINISTIC
mock so the pipeline runs and tests pass offline. Each mock is marked. Replace
nothing — wiring a real key flips these to live calls automatically.
"""
from __future__ import annotations

import hashlib
import math
import re

from app.config import get_settings
from app.models.schemas import THEMES, Sentiment, Theme

settings = get_settings()

# Keyword heuristics powering the offline mock classifier. POC: stand-in for the
# Gemini Flash few-shot classifier — replace before prod.
_THEME_KEYWORDS: dict[Theme, list[str]] = {
    "Onboarding": ["onboard", "setup", "wizard", "invite", "first", "getting started", "checklist"],
    "Performance": ["slow", "lag", "load", "timeout", "hang", "spinner", "freeze", "snappy", "fast"],
    "UI/UX": ["ui", "ux", "design", "layout", "button", "menu", "navigation", "color", "confusing", "scroll"],
    "Feature Request": ["please add", "would love", "need", "feature", "request", "wish", "can you", "ability to", "api"],
    "Billing": ["charge", "billing", "invoice", "price", "pricing", "payment", "plan", "subscription", "refund"],
    "Integration": ["integration", "connector", "slack", "drive", "jira", "sync", "connect", "oauth", "webhook"],
    "Bug Report": ["bug", "broken", "error", "crash", "wrong", "doesn't work", "fails", "duplicate", "flipped"],
}

_POSITIVE = ["love", "great", "helpful", "easy", "better", "snappy", "responsive", "nice", "thanks", "good", "friendly"]
_NEGATIVE = ["slow", "painful", "stuck", "broken", "wrong", "hate", "confusing", "nasty", "fails", "can't", "never", "silently"]


def _hash_embed(text: str, dim: int | None = None) -> list[float]:
    """Deterministic character-4-gram embedding. POC: stands in for
    gemini-embedding-2 so ChromaDB dedup/search work offline. Character n-grams
    approximate semantic nearness far better than word bags for the 0.92 dedup
    threshold (near-identical text → high cosine; unrelated → low). Dimension is
    aligned with the real embed dim so the Chroma collection shape matches in
    both modes. Replace before prod."""
    dim = dim or settings.gemini_embed_dim
    norm_text = re.sub(r"[^a-z0-9 ]", "", text.lower())
    norm_text = re.sub(r"\s+", " ", norm_text).strip()
    vec = [0.0] * dim
    grams = [norm_text[i : i + 4] for i in range(max(1, len(norm_text) - 3))]
    for g in grams:
        h = int(hashlib.md5(g.encode()).hexdigest(), 16)
        vec[h % dim] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


class GeminiAdapter:
    def __init__(self) -> None:
        self._client = None
        self._types = None
        if settings.gemini_enabled:
            # Lazy import of the new google-genai SDK so it isn't required offline.
            from google import genai  # type: ignore
            from google.genai import types  # type: ignore

            self._client = genai.Client(api_key=settings.gemini_api_key)
            self._types = types

    # --- Embeddings (gemini-embedding-2, MRL-scaled to gemini_embed_dim) ------
    def embed(self, texts: list[str]) -> list[list[float]]:
        if self._client is None:
            return [_hash_embed(t) for t in texts]  # POC offline path
        # gemini-embedding-2 is multimodal: a LIST of contents is treated as parts
        # of ONE interleaved input (→ one vector). To embed N items we call once
        # per item. POC: sequential; batch/parallelize before prod if latency hurts.
        cfg = self._types.EmbedContentConfig(output_dimensionality=settings.gemini_embed_dim)
        out: list[list[float]] = []
        for t in texts:
            resp = self._client.models.embed_content(
                model=settings.gemini_embed_model, contents=t, config=cfg
            )
            out.append(resp.embeddings[0].values)
        return out

    # --- Classification (Gemini 2.5 Flash) -----------------------------------
    def classify_batch(self, texts: list[str]) -> list[dict]:
        """Returns one dict per text: primary_theme, secondary_themes, sentiment,
        product_area, confidence. Hard cap of 100 enforced by the caller."""
        if self._client is None:
            return [self._mock_classify(t) for t in texts]  # POC offline path
        return self._gemini_classify(texts)

    def _mock_classify(self, text: str) -> dict:
        lt = text.lower()
        scores: dict[Theme, int] = {}
        for theme, kws in _THEME_KEYWORDS.items():
            scores[theme] = sum(1 for k in kws if k in lt)
        primary: Theme = max(scores, key=lambda k: scores[k]) if any(scores.values()) else "Other"
        secondary = [t for t, s in sorted(scores.items(), key=lambda kv: -kv[1]) if s > 0 and t != primary][:1]
        pos = sum(1 for w in _POSITIVE if w in lt)
        neg = sum(1 for w in _NEGATIVE if w in lt)
        sentiment: Sentiment = 1 if pos > neg else -1 if neg > pos else 0
        hit = scores.get(primary, 0)
        confidence = 0.78 if primary == "Other" else min(0.97, 0.80 + 0.05 * hit)
        return {
            "primary_theme": primary,
            "secondary_themes": secondary,
            "sentiment": sentiment,
            "product_area": _guess_area(lt),
            "confidence": round(confidence, 2),
        }

    def _gemini_classify(self, texts: list[str]) -> list[dict]:
        import json

        numbered = "\n".join(f"{i}. {t}" for i, t in enumerate(texts))
        allowed = ", ".join(THEMES)
        prompt = (
            "Classify each feedback item. Return ONLY a JSON array (no prose), one object per "
            "item IN THE SAME ORDER, with keys: primary_theme, secondary_themes (array), "
            "sentiment, product_area, confidence. "
            f"primary_theme AND every secondary_theme MUST be EXACTLY one of: {allowed}. "
            "Use 'Other' if none fit. sentiment is -1, 0, or 1. confidence is 0..1.\n\n" + numbered
        )
        resp = self._client.models.generate_content(
            model=settings.gemini_flash_model, contents=prompt
        )
        raw = re.sub(r"^```(json)?|```$", "", resp.text.strip(), flags=re.MULTILINE).strip()
        try:
            parsed = json.loads(raw)
            if not isinstance(parsed, list):
                parsed = []
        except json.JSONDecodeError:
            parsed = []
        # Guarantee one sanitized result per input, regardless of model behavior.
        out = []
        for i in range(len(texts)):
            item = parsed[i] if i < len(parsed) and isinstance(parsed[i], dict) else {}
            out.append(sanitize_classification(item))
        return out

    # --- Synthesis (Gemini 2.5 Pro) ------------------------------------------
    def synthesize_summary(self, dominant: str, theme_lines: list[str], stricter: bool = False) -> str:
        """Executive summary text. POC offline: deterministic template. The brief
        STRUCTURE (themes/quotes) is assembled by the Synthesizer agent; only the
        prose summary comes from the model so quotes stay verbatim (AC-4)."""
        if self._client is None:
            joined = "; ".join(theme_lines[:3])
            return (
                f"{dominant} is the dominant theme this week. {joined}. "
                "The data points to where PM attention would track the loudest signal."
            )
        guard = (
            " Do not invent quotes or statistics; summarize only the provided theme lines."
            if stricter
            else ""
        )
        prompt = (
            f"Write a 3-5 sentence executive summary for a product feedback brief. "
            f"Dominant theme: {dominant}. Theme signals: {'; '.join(theme_lines)}.{guard}"
        )
        resp = self._client.models.generate_content(
            model=settings.gemini_pro_model, contents=prompt
        )
        return resp.text.strip()


def coerce_theme(value: object, default: Theme = "Other") -> Theme:
    """Map any model output to a valid taxonomy member (FR-04). LLMs occasionally
    invent categories (e.g. 'Dashboard'); the fixed 8-category enum is the contract."""
    return value if value in THEMES else default  # type: ignore[return-value]


def sanitize_classification(raw: dict) -> dict:
    """Coerce a single raw model classification into the strict schema: valid
    themes only, sentiment in {-1,0,1}, confidence in [0,1]. Never trust raw LLM
    output to match the enum."""
    primary = coerce_theme(raw.get("primary_theme"))
    seen: set = set()
    secondary = []
    for t in raw.get("secondary_themes") or []:
        if t in THEMES and t != primary and t not in seen:
            seen.add(t)
            secondary.append(t)
    try:
        sentiment = max(-1, min(1, int(raw.get("sentiment", 0))))
    except (TypeError, ValueError):
        sentiment = 0
    try:
        confidence = max(0.0, min(1.0, float(raw.get("confidence", 0.5))))
    except (TypeError, ValueError):
        confidence = 0.5
    return {
        "primary_theme": primary,
        "secondary_themes": secondary,
        "sentiment": sentiment,
        "product_area": str(raw.get("product_area") or "General")[:60],
        "confidence": round(confidence, 2),
    }


def _guess_area(lt: str) -> str:
    for kw, area in [
        ("dashboard", "Dashboard"), ("search", "Search"), ("export", "Export"),
        ("onboard", "Setup"), ("setup", "Setup"), ("slack", "Connectors"),
        ("drive", "Connectors"), ("billing", "Payments"), ("charge", "Payments"),
        ("price", "Pricing"), ("brief", "Brief"), ("mobile", "Mobile"),
    ]:
        if kw in lt:
            return area
    return "General"


_adapter: GeminiAdapter | None = None


def get_gemini() -> GeminiAdapter:
    global _adapter
    if _adapter is None:
        _adapter = GeminiAdapter()
    return _adapter
