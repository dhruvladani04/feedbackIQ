"""Semantic search service (FR-08) — embeds the query, finds nearest items in
ChromaDB, and resolves them back to persisted feedback items (top 5)."""
from __future__ import annotations

from app.models.schemas import FeedbackItem
from app.services import store
from app.services.gemini import get_gemini
from app.services.vectorstore import get_vectorstore


def search(query: str, n: int = 5) -> list[FeedbackItem]:
    query = query.strip()
    if not query:
        return []
    embedding = get_gemini().embed([query])[0]
    hits = get_vectorstore().nearest(embedding, n=n)
    by_id = {i.id: i for i in store.load_items()}
    results: list[FeedbackItem] = []
    for item_id, _sim in hits:
        if item_id in by_id:
            results.append(by_id[item_id])
    return results[:n]
