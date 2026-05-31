"""SQLAlchemy persistence. POC: SQLite on disk — swap DATABASE_URL to Postgres for prod.
Feedback items + briefs persist here; embeddings persist separately in ChromaDB."""
from __future__ import annotations

import json
import os

from sqlalchemy import JSON, Float, Integer, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.config import get_settings

settings = get_settings()

# Ensure the SQLite directory exists.
if settings.database_url.startswith("sqlite:///"):
    db_path = settings.database_url.replace("sqlite:///", "", 1)
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class FeedbackItemRow(Base):
    __tablename__ = "feedback_items"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    date: Mapped[str] = mapped_column(String)
    source: Mapped[str] = mapped_column(String)
    source_label: Mapped[str] = mapped_column(String)
    text: Mapped[str] = mapped_column(String)  # cleaned + PII-redacted text only
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    primary_theme: Mapped[str] = mapped_column(String)
    secondary_themes: Mapped[list] = mapped_column(JSON, default=list)
    sentiment: Mapped[int] = mapped_column(Integer)
    product_area: Mapped[str] = mapped_column(String)
    confidence: Mapped[float] = mapped_column(Float)
    cluster_id: Mapped[str | None] = mapped_column(String, nullable=True)
    chroma_id: Mapped[str | None] = mapped_column(String, nullable=True)


class BriefRow(Base):
    __tablename__ = "briefs"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    week_of: Mapped[str] = mapped_column(String)
    generated_at: Mapped[str] = mapped_column(String)
    delivered_to_slack: Mapped[bool] = mapped_column(Integer, default=0)
    payload: Mapped[dict] = mapped_column(JSON)  # full serialized Brief schema


def init_db() -> None:
    Base.metadata.create_all(engine)


def get_session() -> Session:
    return SessionLocal()


# Tiny helper so JSON columns round-trip cleanly on all backends.
def _dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False)
