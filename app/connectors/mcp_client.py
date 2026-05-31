"""MCP connectors for Slack + Google Drive (CLAUDE.md hard rule: MCP-first, never
write custom Slack/Drive OAuth/API code — see memory/decisions.md).

Slack ingestion is LIVE here: it spins up the official Slack MCP server over stdio
via `MultiServerMCPClient`, lists the monitored channels, pulls recent history, and
maps messages to RawItems (which then flow through the Preprocessor's PII redaction
before any storage). Google Drive remains a mock stub until its connector is built.

The reference Slack MCP server is lightly maintained, so tool names/arg shapes can
drift. Run discovery first to confirm them against your installed version:

    uv run python -m app.connectors.mcp_client discover

POC notes (greppable # POC):
- History is a recent-N pull per channel, not the FR-02 "last 30 days on first
  connect" window.
- Connection health is inferred from config presence, not a live ping per request.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import threading
from datetime import datetime, timezone

from app.config import get_settings
from app.connectors.sample_data import drive_samples, slack_samples
from app.pipeline.state import RawItem

settings = get_settings()

# Candidate tool names — defensive against version drift in the Slack MCP server.
_LIST_CHANNELS_NAMES = ("slack_list_channels", "list_channels", "conversations_list")
_CHANNEL_HISTORY_NAMES = ("slack_get_channel_history", "get_channel_history", "conversations_history")

# Structural message subtypes to skip (joins/leaves/topic changes — not feedback).
_SKIP_SUBTYPES = {
    "channel_join", "channel_leave", "channel_topic", "channel_purpose",
    "channel_name", "channel_archive", "channel_unarchive", "bot_add", "bot_remove",
}


def slack_configured() -> bool:
    return settings.slack_configured


def drive_configured() -> bool:
    return settings.drive_configured


def mcp_configured() -> bool:
    return slack_configured() or drive_configured()


def _run_coro(coro):
    """Run an async coroutine from sync code regardless of caller context (sync
    threadpool route, async route, or Celery task). Uses a fresh thread + event
    loop so it never collides with a running loop."""
    box: dict = {}

    def runner():
        try:
            box["value"] = asyncio.run(coro)
        except BaseException as e:  # noqa: BLE001 — surface to caller below
            box["error"] = e

    t = threading.Thread(target=runner, daemon=True)
    t.start()
    t.join()
    if "error" in box:
        raise box["error"]
    return box.get("value")


def _slack_connection() -> dict:
    # MUST merge the current environment: the MCP stdio client uses this dict
    # verbatim (no merge), and on Windows npx/node need PATH, SYSTEMROOT, etc.
    # Replacing the env stripped them, so the server failed to start.
    env = {**os.environ, "SLACK_BOT_TOKEN": settings.slack_bot_token}
    if settings.slack_team_id.strip():
        env["SLACK_TEAM_ID"] = settings.slack_team_id
    # Force Node to try IPv4 first: this network returns NAT64 IPv6 addresses for
    # api.slack.com that Node/undici picks but can't route, causing connect
    # timeouts (curl/Python fall back to IPv4 fine; Node doesn't by default).
    env["NODE_OPTIONS"] = (os.environ.get("NODE_OPTIONS", "") + " --dns-result-order=ipv4first").strip()
    return {
        "slack": {
            "command": "npx",
            "args": ["-y", "@modelcontextprotocol/server-slack"],
            "transport": "stdio",
            "env": env,
        }
    }


def _build_client(connections: dict):
    from langchain_mcp_adapters.client import MultiServerMCPClient  # lazy: mcp extra

    return MultiServerMCPClient(connections)


def _pick(tools_by_name: dict, names: tuple[str, ...]):
    for n in names:
        if n in tools_by_name:
            return tools_by_name[n]
    return None


def _parse_tool_result(result) -> dict | list:
    """Unwrap a tool result into parsed JSON. langchain-mcp-adapters returns a
    list of content blocks like [{'type': 'text', 'text': '<json>'}]; the Slack
    server's payload is JSON text inside those blocks."""
    if isinstance(result, list):
        parts = []
        for b in result:
            if isinstance(b, dict):
                parts.append(b.get("text", ""))
            elif isinstance(b, str):
                parts.append(b)
            else:
                parts.append(getattr(b, "text", "") or "")
        joined = "".join(parts)
        try:
            return json.loads(joined) if joined else {}
        except json.JSONDecodeError:
            return {}
    if isinstance(result, dict):
        return result
    if isinstance(result, str):
        try:
            return json.loads(result)
        except json.JSONDecodeError:
            return {}
    return {}


_SLACK_ENTITY = re.compile(r"<([^>]+)>")


def _unwrap_slack_markup(text: str) -> str:
    """Convert Slack mrkdwn entities to plain text so the generic preprocessor
    (HTML strip + PII redaction) sees real content, not <mailto:...>/<url|label>/
    <@U123> markup. Without this, the HTML stripper deletes whole entities (e.g. an
    email wrapped as <mailto:..|..> never reaches the PII redactor)."""
    def repl(m: "re.Match") -> str:
        inner = m.group(1)
        if "|" in inner:  # <target|label> → label
            return inner.split("|", 1)[1]
        if inner.startswith("mailto:"):  # <mailto:a@b.com> → a@b.com (→ [EMAIL])
            return inner[len("mailto:") :]
        return inner  # plain URL, @mention id, or #channel id

    return _SLACK_ENTITY.sub(repl, text)


def _ts_to_iso(ts: str) -> str:
    try:
        return datetime.fromtimestamp(float(ts), tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        return ""


async def _afetch_slack() -> list[RawItem]:
    client = _build_client(_slack_connection())
    tools = await client.get_tools(server_name="slack")
    by_name = {t.name: t for t in tools}

    list_tool = _pick(by_name, _LIST_CHANNELS_NAMES)
    history_tool = _pick(by_name, _CHANNEL_HISTORY_NAMES)
    if list_tool is None or history_tool is None:
        raise RuntimeError(
            "Slack MCP tools not found. Available: "
            + ", ".join(sorted(by_name)) + ". Run discovery and update _*_NAMES."
        )

    channels_raw = _parse_tool_result(await list_tool.ainvoke({}))
    if isinstance(channels_raw, dict) and channels_raw.get("error"):
        raise RuntimeError(f"Slack API error listing channels: {channels_raw['error']}")
    channels = channels_raw.get("channels", channels_raw) if isinstance(channels_raw, dict) else channels_raw
    # name(lowercased) -> id, scoped to the monitored set
    wanted = set(settings.slack_channels)
    name_to_id = {
        c.get("name", "").lower(): c.get("id")
        for c in channels
        if isinstance(c, dict) and c.get("name", "").lower() in wanted
    }

    items: list[RawItem] = []
    for ch_name in settings.slack_channels:
        ch_id = name_to_id.get(ch_name)
        if not ch_id:
            continue
        hist = _parse_tool_result(
            await history_tool.ainvoke({"channel_id": ch_id, "limit": settings.slack_history_limit})
        )
        messages = hist.get("messages", []) if isinstance(hist, dict) else []
        for m in messages:
            if not isinstance(m, dict):
                continue
            text = _unwrap_slack_markup(m.get("text") or "").strip()
            # Skip empties and structural events. We deliberately do NOT skip
            # bot-authored messages — the seed utility posts via the bot, and
            # dedicated #feedback/#bug-report channels rarely carry bot noise.
            # POC: a chattier channel may need an app-id allow/deny filter.
            if not text or m.get("subtype") in _SKIP_SUBTYPES:
                continue
            ts = m.get("ts", "")
            items.append(
                {
                    "id": f"slack-{ch_id}-{ts}",
                    "date": _ts_to_iso(ts),
                    "source": "slack",
                    "source_label": f"#{ch_name}",
                    "text": text,
                    "rating": None,
                }
            )
    return items


def fetch_slack() -> list[RawItem]:
    """Sync wrapper over the live Slack pull. Raises on connection/tool errors so
    callers can decide whether to surface or degrade."""
    return _run_coro(_afetch_slack())


async def _adiscover_slack() -> list[tuple[str, str]]:
    client = _build_client(_slack_connection())
    tools = await client.get_tools(server_name="slack")
    return [(t.name, (t.description or "").split("\n")[0][:80]) for t in tools]


def discover_slack_tools() -> list[tuple[str, str]]:
    return _run_coro(_adiscover_slack())


# --- Google Drive (mock until its connector is built — Slack-first) -------------
def fetch_drive() -> list[RawItem]:
    # POC: not yet implemented — returns mock samples. Build alongside the Slack pattern.
    return drive_samples()


def fetch_via_mcp() -> list[RawItem]:
    """Legacy aggregate entry. Prefer ingestion.collect_connector_items()."""
    items: list[RawItem] = []
    items += fetch_slack() if slack_configured() else slack_samples()
    items += fetch_drive() if drive_configured() else drive_samples()
    return items


if __name__ == "__main__":
    # `uv run python -m app.connectors.mcp_client discover`
    cmd = sys.argv[1] if len(sys.argv) > 1 else "discover"
    if not slack_configured():
        print("SLACK_BOT_TOKEN not set in .env — nothing to discover.")
        raise SystemExit(1)
    if cmd == "discover":
        print(f"Connecting to Slack MCP server (team={settings.slack_team_id or 'unset'})...")
        for name, desc in discover_slack_tools():
            print(f"  {name:32} {desc}")
    elif cmd == "fetch":
        rows = fetch_slack()
        print(f"Fetched {len(rows)} message(s) from {settings.slack_channels}")
        for r in rows[:5]:
            print(f"  [{r['source_label']}] {r['text'][:70]}")
