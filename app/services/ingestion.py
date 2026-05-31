"""Ingestion service — turns sources (CSV bytes, MCP connectors) into raw items.
Raw items always flow through the pipeline's Preprocessor (PII redaction) before
any storage (CLAUDE.md hard rule)."""
from __future__ import annotations

import csv
import io

import logging

from app.connectors import mcp_client
from app.connectors.sample_data import all_samples
from app.pipeline.state import RawItem

log = logging.getLogger("feedbackiq.ingestion")

CSV_MAX_BYTES = 10 * 1024 * 1024  # FR-01: 10MB cap
REQUIRED_COLUMNS = {"date", "source", "text"}  # rating optional


def parse_csv(content: bytes, file_name: str) -> list[RawItem]:
    """Parse an uploaded CSV (columns: date, source, text, rating?). Raises
    ValueError with format guidance on bad input (FR-01)."""
    if len(content) > CSV_MAX_BYTES:
        raise ValueError("File exceeds the 10MB limit.")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise ValueError("CSV must be UTF-8 encoded.") from e

    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None or not REQUIRED_COLUMNS.issubset({f.strip() for f in reader.fieldnames}):
        raise ValueError("CSV needs columns: date, source, text (rating optional).")

    items: list[RawItem] = []
    for i, row in enumerate(reader):
        body = (row.get("text") or "").strip()
        if not body:
            continue
        rating_raw = (row.get("rating") or "").strip()
        items.append(
            {
                "id": f"csv-{file_name}-{i}",
                "date": (row.get("date") or "").strip(),
                "source": "csv",
                "source_label": file_name,
                "text": body,
                "rating": int(rating_raw) if rating_raw.isdigit() else None,
            }
        )
    return items


def collect_connector_items() -> list[RawItem]:
    """Pull items from configured connectors.

    - Nothing configured → full mock sample set (the offline demo / seed data).
    - Any connector configured → use ONLY live connector data (real Slack now;
      Drive once built). A failing live connector logs and contributes nothing,
      rather than silently masking the problem with mock data.
    """
    if not mcp_client.mcp_configured():
        return all_samples()

    items: list[RawItem] = []
    if mcp_client.slack_configured():
        try:
            slack_items = mcp_client.fetch_slack()
            log.info("Slack MCP ingest: %d message(s)", len(slack_items))
            items += slack_items
        except Exception:  # noqa: BLE001 — don't crash ingestion on a connector fault
            log.exception("Slack MCP ingest failed — contributing 0 items this run")
    if mcp_client.drive_configured():
        try:
            items += mcp_client.fetch_drive()
        except Exception:  # noqa: BLE001
            log.exception("Drive ingest failed — contributing 0 items this run")
    return items
