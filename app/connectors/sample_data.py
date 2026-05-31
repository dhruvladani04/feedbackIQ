"""Deterministic mock feedback used when MCP connectors / CSV aren't live.
RAW text (pre-redaction) — intentionally includes PII (an email, an account id,
a name) and a near-duplicate pair so the Preprocessor and Deduplicator are
exercised end-to-end. POC: replace with live MCP tool output before prod.
"""
from __future__ import annotations

from app.pipeline.state import RawItem


def slack_samples() -> list[RawItem]:
    return [
        {"id": "s001", "date": "2026-05-27T08:20:00Z", "source": "slack", "source_label": "#bug-report", "text": "Dashboard takes over ten seconds to load every morning, it's painful."},
        {"id": "s002", "date": "2026-05-27T09:40:00Z", "source": "slack", "source_label": "#bug-report", "text": "The Slack connector silently stopped ingesting and I didn't get any alert."},
        {"id": "s003", "date": "2026-05-27T10:05:00Z", "source": "slack", "source_label": "#feedback", "text": "Please add a way to tag feedback items and filter by those tags."},
        {"id": "s004", "date": "2026-05-27T12:40:00Z", "source": "slack", "source_label": "#feedback", "text": "I can never find the settings page, it's buried three menus deep."},
        {"id": "s005", "date": "2026-05-26T15:15:00Z", "source": "slack", "source_label": "#feedback", "text": "Onboarding tooltips were genuinely helpful, finished in under five minutes."},
        {"id": "s006", "date": "2026-05-25T14:10:00Z", "source": "slack", "source_label": "#feedback", "text": "Would love a dark mode for the whole app, not just the sidebar."},
        {"id": "s007", "date": "2026-05-25T09:55:00Z", "source": "slack", "source_label": "#feedback", "text": "Buttons on mobile web overlap and I keep tapping the wrong one."},
        {"id": "s008", "date": "2026-05-23T13:25:00Z", "source": "slack", "source_label": "#feedback", "text": "An API to pull themes into our own BI tool would be huge for us."},
        {"id": "s009", "date": "2026-05-24T15:00:00Z", "source": "slack", "source_label": "#feedback", "text": "Connecting Slack was genuinely three clicks like the docs promised, great job."},
        # near-duplicate of s001 (should merge in dedup)
        {"id": "s010", "date": "2026-05-26T08:25:00Z", "source": "slack", "source_label": "#bug-report", "text": "Dashboard takes over ten seconds to load every morning, it is painful."},
        # contains a personal name cue (PII → redacted by preprocessor)
        {"id": "s011", "date": "2026-05-24T11:00:00Z", "source": "slack", "source_label": "#feedback", "text": "Hi, my name is Jordan Reyes and the export keeps timing out for big workspaces."},
        {"id": "s012", "date": "2026-05-22T10:15:00Z", "source": "slack", "source_label": "#feedback", "text": "The brief executive summary is exactly the signal I need before roadmap sync."},
        {"id": "s013", "date": "2026-05-21T13:45:00Z", "source": "slack", "source_label": "#bug-report", "text": "Confidence scores look too high on items that are clearly miscategorized."},
        {"id": "s014", "date": "2026-05-20T10:10:00Z", "source": "slack", "source_label": "#bug-report", "text": "Drive reconnect button does nothing when the token expires."},
        {"id": "s015", "date": "2026-05-19T14:40:00Z", "source": "slack", "source_label": "#feedback", "text": "Page transitions feel laggy on the analytics tab specifically."},
    ]


def drive_samples() -> list[RawItem]:
    return [
        {"id": "d001", "date": "2026-05-23T16:45:00Z", "source": "drive", "source_label": "user-interviews.docx", "text": "New users don't understand they need to connect a data source before anything works."},
        {"id": "d002", "date": "2026-05-24T10:30:00Z", "source": "drive", "source_label": "qbr-notes.txt", "text": "Performance got noticeably better after the last release, loads feel snappy now."},
        {"id": "d003", "date": "2026-05-24T08:35:00Z", "source": "drive", "source_label": "roadmap-asks.txt", "text": "Can the weekly brief be scheduled per team instead of one global time?"},
        {"id": "d004", "date": "2026-05-24T15:00:00Z", "source": "drive", "source_label": "qbr-notes.txt", "text": "Connecting Slack was three clicks like the docs promised, the team loved it."},
        {"id": "d005", "date": "2026-05-22T11:30:00Z", "source": "drive", "source_label": "user-interviews.docx", "text": "I wish I could export the brief as a PDF to share with execs."},
        {"id": "d006", "date": "2026-05-20T08:50:00Z", "source": "drive", "source_label": "roadmap-asks.txt", "text": "Need role-based access so analysts can't change team settings."},
        {"id": "d007", "date": "2026-05-19T16:05:00Z", "source": "drive", "source_label": "qbr-notes.txt", "text": "Would be great to compare two weeks of themes side by side."},
        {"id": "d008", "date": "2026-05-24T14:30:00Z", "source": "drive", "source_label": "misc-notes.txt", "text": "Just wanted to say the team has been super responsive on support tickets."},
    ]


def csv_sample_rows() -> list[RawItem]:
    return [
        # contains an email + account id (PII → redacted)
        {"id": "c001", "date": "2026-05-26T16:50:00Z", "source": "csv", "source_label": "support-export.csv", "text": "I was charged twice this month, contact me at angry.user@example.com about account 482913.", "rating": 1},
        {"id": "c002", "date": "2026-05-25T11:30:00Z", "source": "csv", "source_label": "support-export.csv", "text": "The pricing page doesn't explain what counts as an active workspace.", "rating": 2},
        {"id": "c003", "date": "2026-05-24T09:10:00Z", "source": "csv", "source_label": "support-export.csv", "text": "Downgrading my plan removed data I expected to keep, that was a nasty surprise.", "rating": 1},
        {"id": "c004", "date": "2026-05-26T19:10:00Z", "source": "csv", "source_label": "support-export.csv", "text": "Search results are slow when I have a lot of feedback loaded.", "rating": 2},
        {"id": "c005", "date": "2026-05-26T12:15:00Z", "source": "csv", "source_label": "support-export.csv", "text": "Google Drive sync only picked up some of my files, not the whole folder.", "rating": 2},
        {"id": "c006", "date": "2026-05-26T11:45:00Z", "source": "csv", "source_label": "support-export.csv", "text": "We really need Jira integration so themes can become tickets automatically.", "rating": 4},
        {"id": "c007", "date": "2026-05-26T18:20:00Z", "source": "csv", "source_label": "support-export.csv", "text": "Sentiment is sometimes flipped, a clearly angry message shows as positive.", "rating": 2},
        {"id": "c008", "date": "2026-05-25T10:45:00Z", "source": "csv", "source_label": "support-export.csv", "text": "Duplicate feedback items aren't always merged even when they're identical.", "rating": 2},
        {"id": "c009", "date": "2026-05-22T09:00:00Z", "source": "csv", "source_label": "support-export.csv", "text": "Loading the feedback list spins forever on slow connections.", "rating": 2},
        {"id": "c010", "date": "2026-05-21T15:00:00Z", "source": "csv", "source_label": "support-export.csv", "text": "Billing invoices don't show line items so I can't expense them.", "rating": 2},
        {"id": "c011", "date": "2026-05-26T15:15:00Z", "source": "csv", "source_label": "support-export.csv", "text": "The new color scheme is much easier on the eyes during long sessions.", "rating": 5},
        {"id": "c012", "date": "2026-05-20T11:25:00Z", "source": "csv", "source_label": "support-export.csv", "text": "Onboarding checklist would help, right now I'm guessing the next step.", "rating": 3},
        {"id": "c013", "date": "2026-05-18T09:15:00Z", "source": "csv", "source_label": "support-export.csv", "text": "Search doesn't find feedback when I use synonyms of the actual wording.", "rating": 2},
    ]


def all_samples() -> list[RawItem]:
    return [*slack_samples(), *drive_samples(), *csv_sample_rows()]
