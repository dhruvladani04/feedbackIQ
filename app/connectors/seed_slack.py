"""DEV/TEST UTILITY — posts sample feedback to your Slack channels as individual
messages (one per item) so the connector has realistic, granular data to ingest.

This WRITES to your workspace, so it requires the bot to have the `chat:write`
scope (add it in api.slack.com → OAuth & Permissions, then reinstall the app).
It is not part of the runtime pipeline — purely for seeding a demo.

    uv run python -m app.connectors.seed_slack            # post to both channels
    uv run python -m app.connectors.seed_slack --dry-run  # just print what it would post
"""
from __future__ import annotations

import sys

from app.config import get_settings
from app.connectors.mcp_client import (
    _build_client,
    _parse_tool_result,
    _pick,
    _run_coro,
    _slack_connection,
    slack_configured,
)

settings = get_settings()

_POST_TOOL_NAMES = ("slack_post_message", "post_message", "chat_postMessage")

SAMPLE: dict[str, list[str]] = {
    "feedback": [
        "The setup wizard skipped the workspace step and I ended up with no team, had to start over.",
        "Onboarding tooltips were genuinely helpful, I was up and running in five minutes.",
        "I can never find the settings page, it's buried three menus deep.",
        "The new color scheme is much easier on the eyes during long sessions.",
        "Please add a way to tag feedback items and filter by those tags.",
        "We really need Jira integration so themes can turn into tickets automatically.",
        "Would love a full dark mode for the whole app, not just the sidebar.",
        "An API to pull themes into our own BI dashboard would be huge for us.",
        "I was double-charged this month, email me at dana.feedback@example.com about account 583922.",
        "The pricing page doesn't explain what counts as an active workspace.",
        "Connecting Slack was genuinely three clicks like the docs promised, nice work.",
        "An onboarding checklist would help, right now I'm guessing the next step.",
        "Just want to say the support team has been super responsive this week.",
        "Performance feels much snappier after the latest release, dashboards load fast now.",
        "Hi, my name is Priya Nair and I'd love scheduled briefs per team instead of one global time.",
    ],
    "bug-report": [
        "Dashboard takes over ten seconds to load every morning, it's painful.",
        "Dashboard takes over ten seconds to load every morning, it is really painful.",
        "The Slack connector silently stopped ingesting and I never got an alert.",
        "Clicking a theme in the brief opens the wrong filtered list about half the time.",
        "Sentiment is sometimes flipped, a clearly angry message shows up as positive.",
        "Exporting to CSV hangs for large workspaces and eventually times out.",
        "Buttons on mobile web overlap and I keep tapping the wrong one.",
        "The Google Drive reconnect button does nothing when the token expires.",
        "Duplicate feedback items aren't being merged even when they're identical.",
        "Search is really slow once I have a few thousand items loaded.",
        "Filtering by date resets the calendar widget every time I scroll.",
        "The app crashed when I uploaded a CSV with a missing column header.",
    ],
}


async def _aseed(dry_run: bool) -> int:
    client = _build_client(_slack_connection())
    tools = await client.get_tools(server_name="slack")
    by_name = {t.name: t for t in tools}

    list_tool = _pick(by_name, ("slack_list_channels", "list_channels"))
    post_tool = _pick(by_name, _POST_TOOL_NAMES)
    if post_tool is None:
        raise RuntimeError(
            "No post-message tool found (need chat:write scope). Tools: " + ", ".join(sorted(by_name))
        )

    res = _parse_tool_result(await list_tool.ainvoke({}))
    if isinstance(res, dict) and res.get("error"):
        raise RuntimeError(f"Slack error: {res['error']}")
    channels = res.get("channels", []) if isinstance(res, dict) else res
    name_to_id = {c.get("name", "").lower(): c.get("id") for c in channels if isinstance(c, dict)}

    posted = 0
    for channel_name, messages in SAMPLE.items():
        ch_id = name_to_id.get(channel_name)
        if not ch_id:
            print(f"  ! channel #{channel_name} not found — skipping")
            continue
        for msg in messages:
            if dry_run:
                print(f"  [dry] #{channel_name}: {msg[:60]}")
            else:
                await post_tool.ainvoke({"channel_id": ch_id, "text": msg})
                print(f"  posted #{channel_name}: {msg[:60]}")
            posted += 1
    return posted


def main() -> None:
    if not slack_configured():
        print("SLACK_BOT_TOKEN not set in .env.")
        raise SystemExit(1)
    dry = "--dry-run" in sys.argv
    print(("DRY RUN — " if dry else "Posting ") + "sample feedback to Slack...")
    n = _run_coro(_aseed(dry))
    print(f"{'Would post' if dry else 'Posted'} {n} message(s).")
    if not dry:
        print("Now run:  uv run python -m app.connectors.mcp_client fetch   (or Regenerate in the app)")


if __name__ == "__main__":
    main()
