"""ChromaDB wrapper. Embeddings ALWAYS persist to disk (CLAUDE.md hard rule —
never in-memory only). Cosine space so the 0.92 dedup threshold is meaningful.
Embeddings are supplied explicitly by the Gemini adapter, so Chroma's bundled
embedder is never invoked."""
from __future__ import annotations

import os

import chromadb

from app.config import get_settings

settings = get_settings()
_COLLECTION = "feedback"


class VectorStore:
    def __init__(self, path: str | None = None) -> None:
        chroma_dir = path or settings.chroma_dir
        os.makedirs(chroma_dir, exist_ok=True)
        self._client = chromadb.PersistentClient(path=chroma_dir)
        self._col = self._client.get_or_create_collection(
            name=_COLLECTION, metadata={"hnsw:space": "cosine"}
        )

    def add(self, ids: list[str], embeddings: list[list[float]], documents: list[str]) -> None:
        if not ids:
            return
        if not (len(ids) == len(embeddings) == len(documents)):
            raise ValueError(
                "vectorstore.add length mismatch: "
                f"ids={len(ids)} embeddings={len(embeddings)} documents={len(documents)} "
                "(embedder must return one vector per item)"
            )
        self._col.upsert(ids=ids, embeddings=embeddings, documents=documents)

    def nearest(self, embedding: list[float], n: int = 5, exclude_id: str | None = None) -> list[tuple[str, float]]:
        """Return [(item_id, cosine_similarity)] most similar to the embedding."""
        res = self._col.query(query_embeddings=[embedding], n_results=n)
        ids = res.get("ids", [[]])[0]
        dists = res.get("distances", [[]])[0]
        out: list[tuple[str, float]] = []
        for i, d in zip(ids, dists):
            if exclude_id is not None and i == exclude_id:
                continue
            out.append((i, 1.0 - d))  # cosine distance -> similarity
        return out

    def count(self) -> int:
        return self._col.count()

    def reset(self) -> None:
        """POC/test helper — drop and recreate the collection."""
        self._client.delete_collection(_COLLECTION)
        self._col = self._client.get_or_create_collection(
            name=_COLLECTION, metadata={"hnsw:space": "cosine"}
        )


_store: VectorStore | None = None


def get_vectorstore() -> VectorStore:
    global _store
    if _store is None:
        _store = VectorStore()
    return _store
