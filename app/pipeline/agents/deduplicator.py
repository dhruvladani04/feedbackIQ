"""Deduplicator agent — embeds items (text-embedding-004 via adapter), PERSISTS
them to ChromaDB on disk (durable search corpus + hard rule), then clusters
near-duplicates at cosine >= 0.92 and picks a representative per cluster.

Clustering uses the current batch's embeddings directly (deterministic per-run),
while ChromaDB holds the durable corpus that the search endpoint queries."""
from __future__ import annotations

import math

from app.config import get_settings
from app.pipeline.state import FeedbackState
from app.services.gemini import get_gemini
from app.services.vectorstore import get_vectorstore

settings = get_settings()


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


def deduplicate(state: FeedbackState) -> FeedbackState:
    items = state.get("items", [])
    if not items:
        return {"items": items, "clusters": []}

    gemini = get_gemini()
    ids = [it["id"] for it in items]
    texts = [it["text"] for it in items]
    embs = gemini.embed(texts)

    # Persist embeddings to ChromaDB on disk (CLAUDE.md hard rule).
    get_vectorstore().add(ids, embs, texts)

    threshold = settings.dedup_similarity_threshold
    assigned: dict[str, str] = {}
    clusters: list[dict] = []

    for i, item in enumerate(items):
        if item["id"] in assigned:
            continue
        cluster_id = f"clu-{item['id']}"
        members = [item["id"]]
        assigned[item["id"]] = cluster_id
        for j in range(i + 1, len(items)):
            other = items[j]
            if other["id"] in assigned:
                continue
            if _cosine(embs[i], embs[j]) >= threshold:
                assigned[other["id"]] = cluster_id
                members.append(other["id"])
        clusters.append(
            {
                "id": cluster_id,
                "theme": item["primary_theme"],
                "count": len(members),
                "representative_item_id": item["id"],
            }
        )

    for it in items:
        it["cluster_id"] = assigned.get(it["id"])

    return {"items": items, "clusters": clusters}
