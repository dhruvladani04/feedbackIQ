"""HTTP endpoints — thin (CLAUDE.md: no business logic here; delegate to services).
JSON shapes match frontend/src/lib/types.ts so the React client wires in directly."""
from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, Query, UploadFile

from app.config import get_settings
from app.models.schemas import (
    Brief,
    Cluster,
    FeedbackItem,
    SourceConnection,
    UploadResult,
)
from app.services import brief as brief_svc
from app.services import search as search_svc
from app.services import store
from app.services.ingestion import parse_csv

router = APIRouter(prefix="/api")
settings = get_settings()


@router.get("/feedback", response_model=list[FeedbackItem])
def get_feedback(theme: str | None = Query(default=None)) -> list[FeedbackItem]:
    return brief_svc.get_feedback(theme)


@router.get("/clusters", response_model=list[Cluster])
def get_clusters() -> list[Cluster]:
    return store.load_clusters()


@router.get("/brief/latest", response_model=Brief)
def get_latest_brief() -> Brief:
    b = brief_svc.get_latest_brief()
    if b is None:
        raise HTTPException(status_code=404, detail="No brief generated yet.")
    return b


@router.post("/brief/generate")
def generate_brief() -> dict:
    # FR-06 manual trigger. Non-blocking: starts a background job (the pipeline
    # runs ~1 min) and returns immediately. Poll /brief/status for completion.
    return brief_svc.start_regeneration()


@router.get("/brief/status")
def brief_status() -> dict:
    return brief_svc.regeneration_status()


@router.get("/search", response_model=list[FeedbackItem])
def search(q: str = Query(default="")) -> list[FeedbackItem]:
    return search_svc.search(q)


@router.post("/upload", response_model=UploadResult)
async def upload_csv(file: UploadFile = File(...)) -> UploadResult:
    content = await file.read()
    try:
        raw = parse_csv(content, file.filename or "upload.csv")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    # Only run the (expensive, live) pipeline when there's something to ingest.
    if raw:
        brief_svc.generate_brief(extra_raw=raw, deliver=False)
    return UploadResult(accepted=len(raw), file_name=file.filename or "upload.csv")


@router.get("/connections", response_model=list[SourceConnection])
def get_connections() -> list[SourceConnection]:
    # POC: state reflects whether credentials are configured. A live MCP health
    # ping per request would be too slow; real status would come from the last
    # ingest result (NFR-R-02).
    channels = ", ".join(f"#{c}" for c in settings.slack_channels)
    slack = (
        SourceConnection(kind="slack", label="Slack", state="connected",
                         detail=f"Live · {len(settings.slack_channels)} channels: {channels}")
        if settings.slack_configured
        else SourceConnection(kind="slack", label="Slack", state="disconnected",
                              detail="Not connected — add SLACK_BOT_TOKEN to .env")
    )
    drive = (
        SourceConnection(kind="drive", label="Google Drive", state="connected",
                         detail="Folder synced hourly")
        if settings.drive_configured
        else SourceConnection(kind="drive", label="Google Drive", state="disconnected",
                              detail="Not connected — add GDRIVE_CREDENTIALS_PATH to .env")
    )
    return [
        slack,
        drive,
        SourceConnection(kind="csv", label="CSV Upload", state="connected",
                         detail="Upload anytime from Settings"),
    ]
