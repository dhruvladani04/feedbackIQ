# FeedbackIQ

> AI feedback synthesizer that turns multi-source product feedback into a weekly,
> **citation-verified** Feedback Brief — built around a multi-agent LangGraph
> pipeline with a hard anti-hallucination guarantee.

PMs spend hours each week triaging feedback scattered across Slack, support
exports, and documents. FeedbackIQ ingests it, classifies and deduplicates it
with embeddings, prioritizes the themes, and synthesizes a brief whose every
quote is verified verbatim against the source — so the output is trustworthy
enough to put in front of stakeholders.

**Status:** proof-of-concept. The architecture is production-shaped (real
pipeline, persistence, scheduling, and quote verification); external model and
connector calls fall back to deterministic mocks so the whole system runs
offline with zero credentials. See [What's real vs. mocked](#whats-real-vs-mocked).

---

## Why it's interesting (engineering highlights)

- **Anti-hallucination by construction, not by hope.** Brief quotes are copied
  *verbatim* from source items — the LLM never authors them — then independently
  re-verified against the source corpus (`difflib` ratio ≥ 0.95). If any quote
  fails, synthesis retries with a stricter prompt and, as a last resort, drops
  the quote and flags the brief for human review. This is wired as a real
  conditional edge in the graph, not an afterthought. See
  [`synthesizer.py`](app/pipeline/agents/synthesizer.py).
- **Multi-agent pipeline as a state machine.** Five agents run as a LangGraph
  `StateGraph` with a self-looping retry edge on the synthesis step — chosen over
  a linear chain specifically for the conditional retry and checkpointing.
- **MCP connectors, with the rough edges handled.** Slack ingestion is live over
  the Model Context Protocol via `MultiServerMCPClient` — including defenses for
  real-world friction: tool-name drift across server versions, a Windows
  env/IPv4-DNS workaround, and unwrapping Slack `mrkdwn` *before* PII redaction so
  wrapped emails (`<mailto:…>`) aren't silently stripped. See
  [`mcp_client.py`](app/connectors/mcp_client.py).
- **Knowing when *not* to build.** Google Drive ingestion is deliberately parked
  because no available Drive MCP server can scope to a folder, and listing a whole
  Drive is a privacy problem — not just noise. The investigation and the path
  forward are documented in [Connector status](#connector-status).
- **Offline-adapter pattern.** Gemini and the connectors sit behind adapters that
  fall back to deterministic mocks when no credentials are present. The pipeline,
  ChromaDB persistence, SQLite, FastAPI, the Celery schedule, and the quote
  verification pass are all real; only the model/connector boundaries mock. Wiring
  a real key flips them to live calls with no code change.

## Architecture

```mermaid
flowchart LR
    SL["Slack<br/>(MCP · live)"]
    CSV["CSV upload"]
    DR["Google Drive<br/>(parked)"]:::muted

    subgraph PIPE["Pipeline — LangGraph StateGraph"]
        direction LR
        P["<b>preprocess</b><br/>PII redact · HTML strip"]
        C["<b>classify</b><br/>Gemini Flash · ≤100/call"]
        D["<b>deduplicate</b><br/>embeddings + ChromaDB · cosine ≥ 0.92"]
        PR["<b>prioritize</b><br/>priority score + trend"]
        S["<b>synthesize</b><br/>Gemini Pro + AC-4 quote verification"]
        P --> C --> D --> PR --> S
        S -. "AC-4 fail &amp; retries left → re-synthesize" .-> S
    end

    BRIEF(["Weekly Brief"])
    DASH["Dashboard (React)"]
    SLACKOUT["Slack delivery<br/>(stub)"]:::muted

    SL --> P
    CSV --> P
    DR -.-> P
    S --> BRIEF
    BRIEF --> DASH
    BRIEF --> SLACKOUT

    classDef muted stroke-dasharray:4 4,opacity:0.65;
```

Requests stay thin: HTTP routes delegate to a service layer, which drives the
pipeline. The long-running pipeline (Slack fetch → embeddings → synthesis) runs
off the request path — in a background thread for manual regeneration, and on a
Celery Beat schedule (hourly ingest + Monday-morning brief) in production.

| Layer | Component |
|-------|-----------|
| API | FastAPI — thin routes, Pydantic contracts (camelCase to match the frontend) |
| Orchestration | LangGraph `StateGraph` (`preprocess → classify → deduplicate → prioritize → synthesize` + retry edge) |
| AI | Gemini 3.5 Flash (classify/prioritize), Gemini 3.1 Pro (synthesis), `gemini-embedding-2` @ 768d |
| Vector store | ChromaDB (persistent, cosine space) for dedup + semantic search |
| Persistence | SQLAlchemy + SQLite (feedback items, briefs) |
| Background | Celery + Redis (hourly ingest, weekly brief) |
| Connectors | Model Context Protocol — Slack (live), Google Drive (parked) |
| Frontend | React 18, Vite, TypeScript, Tailwind, shadcn/ui, Recharts |

## Project structure

```
feedbackiq/
├── app/                FastAPI backend
│   ├── api/            HTTP routes (thin — no business logic)
│   ├── pipeline/       LangGraph graph, shared state, and the 5 agents
│   ├── services/       Gemini adapter, vector store, ingestion, brief orchestration, search
│   ├── connectors/     MCP client (Slack live, Drive stub) + sample data
│   ├── workers/        Celery tasks + Beat schedule
│   └── models/         Pydantic schemas + SQLAlchemy models
├── frontend/           React + Vite dashboard
└── tests/              Backend test suite (mirrors app/)
```

## Setup

**Backend** — Python 3.12, [uv](https://docs.astral.sh/uv/):

```bash
uv sync --extra gemini --extra mcp     # extras are optional; omit to run offline
cp .env.example .env                   # fill in keys/tokens, or leave blank for offline mode
```

The `gemini` and `mcp` extras are only needed for live calls; guarded imports
let the POC run without them.

**Frontend:**

```bash
cd frontend && npm install
```

## Running

```bash
# backend (from the repo root)
uv run uvicorn app.main:app --reload     # http://localhost:8000  (seeds sample data on first boot)

# frontend
cd frontend && npm run dev               # http://localhost:5173
```

With no credentials set, the app runs **fully offline** on built-in sample data.
To go live:

- `GEMINI_API_KEY` → real classification, embeddings, and synthesis.
- `SLACK_BOT_TOKEN` + `SLACK_TEAM_ID` → ingest from the configured Slack channels.

Helpers:

```bash
uv run python -m app.connectors.mcp_client discover   # confirm Slack MCP tool names for your server version
uv run python -m app.connectors.seed_slack            # post sample feedback into Slack (needs chat:write)
```

## Testing

```bash
uv run pytest               # backend — pipeline, AC-4, PII, batch cap, connectors, API contract
cd frontend && npm test     # frontend — brief integrity (AC-4) + taxonomy
```

The suite is hermetic: it forces offline adapters and throwaway storage dirs, so
it never touches real credentials or data.

## What's real vs. mocked

The point of the offline-adapter pattern is that the *architecture* is real even
without secrets. What's stubbed is clearly bounded:

| Real (regardless of credentials) | Mocked / stubbed for the POC |
|----------------------------------|------------------------------|
| LangGraph pipeline + conditional retry edge | Gemini calls → deterministic offline classifier/embeddings/summary when `GEMINI_API_KEY` is blank |
| ChromaDB persistence (on disk) + semantic search | Brief → Slack **delivery** (`deliver_to_slack` is a stub returning success) |
| SQLite persistence of items and briefs | Google Drive ingestion (parked — see below) |
| **AC-4 quote verification** (verbatim + fuzzy + retry/drop/flag) | PII **name** redaction is regex/cue-based (spaCy NER is the production target; email/account-ID/UUID redaction is robust) |
| Slack MCP **ingestion** (live with a token) | Prior-week trend baseline (hardcoded until week-over-week storage lands) |
| Celery Beat schedule (hourly ingest, weekly brief) | |

POC shortcuts are greppable in the source (`# POC:` / `// POC-UI:`).

## Configuration

All configuration is via environment variables — see [.env.example](.env.example):
Gemini models/key, database URL, ChromaDB directory, Redis URL, monitored Slack
channels, and connector credentials. No secrets live in source.

## Connector status

- **Slack** — live (MCP): ingests recent messages from the configured channels.
- **CSV upload** — live.
- **Google Drive** — not enabled. `fetch_drive()` is a stub; keep
  `GDRIVE_CREDENTIALS_PATH` blank until it's implemented.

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
