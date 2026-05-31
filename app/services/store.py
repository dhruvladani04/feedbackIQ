"""Persistence helpers over SQLAlchemy (SQLite for POC). Feedback items + briefs
live here; embeddings live in ChromaDB."""
from __future__ import annotations

from app.models.db import BriefRow, FeedbackItemRow, get_session, init_db
from app.models.schemas import Brief, Cluster, FeedbackItem


def reset_and_init() -> None:
    init_db()


def save_items(items: list[dict]) -> None:
    with get_session() as s:
        for it in items:
            s.merge(
                FeedbackItemRow(
                    id=it["id"],
                    date=it.get("date", ""),
                    source=it["source"],
                    source_label=it["source_label"],
                    text=it["text"],
                    rating=it.get("rating"),
                    primary_theme=it["primary_theme"],
                    secondary_themes=it.get("secondary_themes", []),
                    sentiment=it["sentiment"],
                    product_area=it.get("product_area", "General"),
                    confidence=it["confidence"],
                    cluster_id=it.get("cluster_id"),
                    chroma_id=it["id"],
                )
            )
        s.commit()


def load_items() -> list[FeedbackItem]:
    with get_session() as s:
        rows = s.query(FeedbackItemRow).all()
        return [
            FeedbackItem(
                id=r.id, date=r.date, source=r.source, source_label=r.source_label,
                text=r.text, rating=r.rating, primary_theme=r.primary_theme,
                secondary_themes=r.secondary_themes or [], sentiment=r.sentiment,
                product_area=r.product_area, confidence=r.confidence, cluster_id=r.cluster_id,
            )
            for r in rows
        ]


def load_clusters() -> list[Cluster]:
    """Derive clusters from persisted items (group by cluster_id)."""
    items = load_items()
    by_cluster: dict[str, list[FeedbackItem]] = {}
    for it in items:
        if it.cluster_id:
            by_cluster.setdefault(it.cluster_id, []).append(it)
    out: list[Cluster] = []
    for cid, members in by_cluster.items():
        rep = members[0]
        out.append(Cluster(id=cid, theme=rep.primary_theme, count=len(members),
                            representative_item_id=rep.id))
    return out


def item_count() -> int:
    with get_session() as s:
        return s.query(FeedbackItemRow).count()


def save_brief(brief: dict) -> None:
    with get_session() as s:
        s.merge(
            BriefRow(
                id=brief["id"], week_of=brief["week_of"], generated_at=brief["generated_at"],
                delivered_to_slack=1 if brief["delivered_to_slack"] else 0, payload=brief,
            )
        )
        s.commit()


def load_latest_brief() -> Brief | None:
    with get_session() as s:
        row = s.query(BriefRow).order_by(BriefRow.generated_at.desc()).first()
        if not row:
            return None
        return Brief.model_validate(row.payload)
