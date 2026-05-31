"""Central settings, loaded from environment / .env (never hardcode secrets — Art. VI)."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Gemini (May 2026 lineup). Flash tier = high-volume classify/prioritize;
    # Pro tier = the weekly brief synthesis (hardest reasoning, AC-4).
    gemini_api_key: str = ""
    gemini_flash_model: str = "gemini-3.5-flash"  # frontier-class, low cost
    gemini_pro_model: str = "gemini-3.1-pro-preview"  # most capable; runs ~4x/mo
    # Gemini Embedding 2 (GA Apr 2026) — natively 3072-dim, MRL-scalable.
    # 768 is Google's recommended default; vector space is INCOMPATIBLE with older
    # embedding models (e.g. text-embedding-004) → re-embed on any model change.
    gemini_embed_model: str = "gemini-embedding-2"
    gemini_embed_dim: int = 768

    # Storage
    database_url: str = "sqlite:///./data/feedbackiq.db"
    chroma_dir: str = "./data/chroma"

    # Celery / Redis
    redis_url: str = "redis://localhost:6379/0"

    # MCP connectors
    slack_bot_token: str = ""
    slack_team_id: str = ""  # Slack workspace/team ID (T...), required by the Slack MCP server
    gdrive_credentials_path: str = ""
    monitored_slack_channels: str = "feedback,bug-report"
    slack_history_limit: int = 100  # POC: messages pulled per channel per poll

    # App
    workspace_name: str = "Acme Product Team"
    brief_timezone: str = "America/New_York"

    # Pipeline constants (see memory/decisions.md)
    classify_batch_size: int = 100  # hard cap — never exceed (CLAUDE.md)
    dedup_similarity_threshold: float = 0.92
    quote_match_threshold: float = 0.95  # AC-4 difflib ratio
    trend_threshold_pct: float = 20.0  # ±20% band for trend arrows (PM-tunable)
    min_items_for_themes: int = 30  # OQ-04 assumption

    @property
    def gemini_enabled(self) -> bool:
        """Real Gemini calls only when a key is present; otherwise deterministic mock."""
        return bool(self.gemini_api_key.strip())

    @property
    def slack_channels(self) -> list[str]:
        return [c.strip().lstrip("#") for c in self.monitored_slack_channels.split(",") if c.strip()]

    @property
    def slack_configured(self) -> bool:
        return bool(self.slack_bot_token.strip())

    @property
    def drive_configured(self) -> bool:
        return bool(self.gdrive_credentials_path.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
