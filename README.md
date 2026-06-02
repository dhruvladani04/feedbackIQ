# FeedbackIQ

AI-powered product feedback synthesizer. It ingests feedback from Slack, CSV
uploads, and Google Drive, then classifies, deduplicates, prioritizes, and
synthesizes it into a weekly **Feedback Brief** — turning hours of manual triage
into a quick read.

## Features

- **Multi-source ingestion** — Slack and Google Drive via MCP connectors, plus CSV upload.
- **Multi-agent pipeline** — preprocess (PII redaction) → classify → deduplicate → prioritize → synthesize.
- **Anti-hallucination** — every quote in a brief is verified verbatim against the source feedback before it ships.
- **Semantic dedup + search** — vector embeddings cluster near-duplicate feedback and power search.
- **Weekly brief** — top themes with volume, trend, priority score, and representative quotes; delivered to Slack.
- **Dashboard** — theme breakdown charts, a filterable feedback table with drill-down, and the brief view.

## Tech stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI, Celery + Redis, SQLAlchemy (SQLite) |
| Pipeline | LangGraph state machine |
| AI | Gemini 3.5 Flash (classification), Gemini 3.1 Pro (synthesis), `gemini-embedding-2` |
| Vector store | ChromaDB |
| Connectors | Model Context Protocol (Slack, Google Drive) |
| Frontend | React 18, Vite, TypeScript, Tailwind CSS |

## Project structure

```
feedbackiq/
├── app/        FastAPI backend
│   ├── api/         HTTP routes
│   ├── pipeline/    LangGraph graph + agents
│   ├── services/    Gemini adapter, vector store, ingestion, brief orchestration
│   ├── connectors/  MCP connectors (Slack, Drive)
│   ├── workers/     Celery tasks + schedule
│   └── models/      Pydantic schemas + SQLAlchemy models
├── frontend/   React + Vite dashboard
└── tests/      Backend test suite
```

## Setup

**Backend** (Python 3.12, [uv](https://docs.astral.sh/uv/)):

```bash
uv sync --extra gemini --extra mcp
cp .env.example .env        # fill in keys/tokens (optional — see below)
```

**Frontend:**

```bash
cd frontend && npm install
```

## Running

```bash
# backend (from the repo root)
uv run uvicorn app.main:app --reload      # http://localhost:8000

# frontend
cd frontend && npm run dev                # http://localhost:5173
```

The app runs **fully offline** on built-in sample data when no credentials are set.
Add `GEMINI_API_KEY` for live classification/synthesis, and `SLACK_BOT_TOKEN` +
`SLACK_TEAM_ID` to ingest from Slack. To pull sample feedback into Slack channels
for testing: `uv run python -m app.connectors.seed_slack` (needs the `chat:write` scope).

## Testing

```bash
uv run pytest               # backend
cd frontend && npm test     # frontend
```

## Configuration

All configuration is via environment variables — see [.env.example](.env.example):
Gemini models/key, database URL, ChromaDB directory, Redis URL, and Slack/Drive
connector credentials.

## Connector status

- **Slack** — live (MCP): ingests recent messages from the configured channels.
- **CSV upload** — live.
- **Google Drive** — not enabled yet (see note below). `fetch_drive()` is a stub;
  keep `GDRIVE_CREDENTIALS_PATH` blank until it's implemented.

### Why Google Drive isn't wired up yet

The intent is to ingest one **designated Drive folder** of feedback docs (surveys,
interview notes, exports). Neither available Drive MCP server can scope to a folder:

- `@modelcontextprotocol/server-gdrive` (reference, deprecated) — lists the whole
  Drive (no folder filter, no `parents` field, 10 results/page); its `search` tool
  returns file names as text with **no file IDs**, so it can't drive a read.
- `@isaacphi/mcp-gdrive` — returns IDs and paginates, but `search` builds a
  `name contains '<query>'` query and also omits `parents`. Still no folder scoping.

Listing the whole Drive would ingest unrelated/personal files (a privacy issue, not
just noise), so Drive ingestion is parked. The intended path forward is a small
**read-only Drive API client scoped to a folder ID** (`q="'<folderId>' in parents"`),
reusing the OAuth token, plus per-type splitting (CSV → rows; Docs/PDF/`.docx` →
extraction). Content reads via MCP already work fine (Google Docs export to
markdown, Sheets to CSV); it's folder-scoped *listing* that the servers lack.
