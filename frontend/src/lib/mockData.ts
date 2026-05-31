// POC: mock dataset standing in for the real LangGraph pipeline output — replace before prod.
// Quotes used in the Brief are copied VERBATIM from these items so the anti-hallucination
// guarantee (AC-4) and theme drill-down (AC-6) hold true against this data.

import type {
  Brief,
  Cluster,
  FeedbackItem,
  SourceConnection,
} from "./types";

export const WORKSPACE = "Acme Product Team";

// --- Source feedback items (42) -------------------------------------------------
export const FEEDBACK: FeedbackItem[] = [
  // Onboarding
  { id: "f001", date: "2026-05-26T09:12:00Z", source: "slack", sourceLabel: "#feedback", text: "The initial setup wizard skipped the workspace step and I got stuck with no team.", primaryTheme: "Onboarding", secondaryThemes: ["UI/UX"], sentiment: -1, productArea: "Setup", confidence: 0.93, clusterId: "c-onb" },
  { id: "f002", date: "2026-05-25T14:30:00Z", source: "csv", sourceLabel: "support-export.csv", text: "Took me three tries to finish onboarding because the invite email never arrived.", primaryTheme: "Onboarding", secondaryThemes: [], sentiment: -1, productArea: "Setup", confidence: 0.88, clusterId: "c-onb" },
  { id: "f003", date: "2026-05-24T11:02:00Z", source: "slack", sourceLabel: "#feedback", text: "Onboarding tooltips were genuinely helpful, finished in under five minutes.", primaryTheme: "Onboarding", secondaryThemes: [], sentiment: 1, productArea: "Setup", confidence: 0.91 },
  { id: "f004", date: "2026-05-23T16:45:00Z", source: "drive", sourceLabel: "user-interviews.docx", text: "New users don't understand they need to connect a data source before anything works.", primaryTheme: "Onboarding", secondaryThemes: ["Integration"], sentiment: -1, productArea: "Setup", confidence: 0.84, clusterId: "c-onb" },

  // Performance
  { id: "f005", date: "2026-05-27T08:20:00Z", source: "slack", sourceLabel: "#bug-report", text: "Dashboard takes over ten seconds to load every morning, it's painful.", primaryTheme: "Performance", secondaryThemes: [], sentiment: -1, productArea: "Dashboard", confidence: 0.95, clusterId: "c-perf" },
  { id: "f006", date: "2026-05-26T19:10:00Z", source: "csv", sourceLabel: "support-export.csv", text: "Search results are slow when I have a lot of feedback loaded.", primaryTheme: "Performance", secondaryThemes: ["UI/UX"], sentiment: -1, productArea: "Search", confidence: 0.9, clusterId: "c-perf" },
  { id: "f007", date: "2026-05-25T13:00:00Z", source: "slack", sourceLabel: "#bug-report", text: "Export to CSV hangs for big workspaces and sometimes times out completely.", primaryTheme: "Performance", secondaryThemes: ["Bug Report"], sentiment: -1, productArea: "Export", confidence: 0.87, clusterId: "c-perf" },
  { id: "f008", date: "2026-05-24T10:30:00Z", source: "drive", sourceLabel: "qbr-notes.txt", text: "Performance got noticeably better after the last release, loads feel snappy now.", primaryTheme: "Performance", secondaryThemes: [], sentiment: 1, productArea: "Dashboard", confidence: 0.86 },

  // UI/UX
  { id: "f009", date: "2026-05-27T12:40:00Z", source: "slack", sourceLabel: "#feedback", text: "I can never find the settings page, it's buried three menus deep.", primaryTheme: "UI/UX", secondaryThemes: [], sentiment: -1, productArea: "Navigation", confidence: 0.92, clusterId: "c-ux" },
  { id: "f010", date: "2026-05-26T15:15:00Z", source: "csv", sourceLabel: "support-export.csv", text: "The new color scheme is much easier on the eyes during long sessions.", primaryTheme: "UI/UX", secondaryThemes: [], sentiment: 1, productArea: "Visual", confidence: 0.89 },
  { id: "f011", date: "2026-05-25T09:55:00Z", source: "slack", sourceLabel: "#feedback", text: "Buttons on mobile web overlap and I keep tapping the wrong one.", primaryTheme: "UI/UX", secondaryThemes: ["Bug Report"], sentiment: -1, productArea: "Mobile", confidence: 0.83, clusterId: "c-ux" },
  { id: "f012", date: "2026-05-23T17:20:00Z", source: "drive", sourceLabel: "user-interviews.docx", text: "Filtering by date is confusing because the calendar widget resets when I scroll.", primaryTheme: "UI/UX", secondaryThemes: [], sentiment: -1, productArea: "Filters", confidence: 0.8, clusterId: "c-ux" },

  // Feature Request
  { id: "f013", date: "2026-05-27T10:05:00Z", source: "slack", sourceLabel: "#feedback", text: "Please add a way to tag feedback items and filter by those tags.", primaryTheme: "Feature Request", secondaryThemes: [], sentiment: 0, productArea: "Tagging", confidence: 0.94, clusterId: "c-feat" },
  { id: "f014", date: "2026-05-26T11:45:00Z", source: "csv", sourceLabel: "support-export.csv", text: "We really need Jira integration so themes can become tickets automatically.", primaryTheme: "Feature Request", secondaryThemes: ["Integration"], sentiment: 0, productArea: "Integrations", confidence: 0.91, clusterId: "c-feat" },
  { id: "f015", date: "2026-05-25T14:10:00Z", source: "slack", sourceLabel: "#feedback", text: "Would love a dark mode for the whole app, not just the sidebar.", primaryTheme: "Feature Request", secondaryThemes: ["UI/UX"], sentiment: 0, productArea: "Theming", confidence: 0.88, clusterId: "c-feat" },
  { id: "f016", date: "2026-05-24T08:35:00Z", source: "drive", sourceLabel: "roadmap-asks.txt", text: "Can the weekly brief be scheduled per team instead of one global time?", primaryTheme: "Feature Request", secondaryThemes: [], sentiment: 0, productArea: "Brief", confidence: 0.85, clusterId: "c-feat" },
  { id: "f017", date: "2026-05-23T13:25:00Z", source: "slack", sourceLabel: "#feedback", text: "An API to pull themes into our own BI tool would be huge for us.", primaryTheme: "Feature Request", secondaryThemes: ["Integration"], sentiment: 0, productArea: "API", confidence: 0.9, clusterId: "c-feat" },

  // Billing
  { id: "f018", date: "2026-05-26T16:50:00Z", source: "csv", sourceLabel: "support-export.csv", text: "I was charged twice this month and support hasn't responded in four days.", primaryTheme: "Billing", secondaryThemes: [], sentiment: -1, productArea: "Payments", confidence: 0.96, clusterId: "c-bill" },
  { id: "f019", date: "2026-05-25T11:30:00Z", source: "slack", sourceLabel: "#feedback", text: "The pricing page doesn't explain what counts as an active workspace.", primaryTheme: "Billing", secondaryThemes: ["UI/UX"], sentiment: -1, productArea: "Pricing", confidence: 0.82, clusterId: "c-bill" },
  { id: "f019b", date: "2026-05-24T09:10:00Z", source: "csv", sourceLabel: "support-export.csv", text: "Downgrading my plan removed data I expected to keep, that was a nasty surprise.", primaryTheme: "Billing", secondaryThemes: [], sentiment: -1, productArea: "Plans", confidence: 0.87, clusterId: "c-bill" },

  // Integration
  { id: "f020", date: "2026-05-27T09:40:00Z", source: "slack", sourceLabel: "#bug-report", text: "The Slack connector silently stopped ingesting and I didn't get any alert.", primaryTheme: "Integration", secondaryThemes: ["Bug Report"], sentiment: -1, productArea: "Connectors", confidence: 0.93, clusterId: "c-int" },
  { id: "f021", date: "2026-05-26T12:15:00Z", source: "csv", sourceLabel: "support-export.csv", text: "Google Drive sync only picked up some of my files, not the whole folder.", primaryTheme: "Integration", secondaryThemes: [], sentiment: -1, productArea: "Connectors", confidence: 0.85, clusterId: "c-int" },
  { id: "f022", date: "2026-05-24T15:00:00Z", source: "drive", sourceLabel: "qbr-notes.txt", text: "Connecting Slack was genuinely three clicks like the docs promised, great job.", primaryTheme: "Integration", secondaryThemes: ["Onboarding"], sentiment: 1, productArea: "Connectors", confidence: 0.89 },

  // Bug Report
  { id: "f023", date: "2026-05-27T07:55:00Z", source: "slack", sourceLabel: "#bug-report", text: "Clicking a theme in the brief opens the wrong filtered list half the time.", primaryTheme: "Bug Report", secondaryThemes: ["UI/UX"], sentiment: -1, productArea: "Brief", confidence: 0.9, clusterId: "c-bug" },
  { id: "f024", date: "2026-05-26T18:20:00Z", source: "csv", sourceLabel: "support-export.csv", text: "Sentiment is sometimes flipped, a clearly angry message shows as positive.", primaryTheme: "Bug Report", secondaryThemes: [], sentiment: -1, productArea: "Classification", confidence: 0.86, clusterId: "c-bug" },
  { id: "f025", date: "2026-05-25T10:45:00Z", source: "slack", sourceLabel: "#bug-report", text: "Duplicate feedback items aren't always merged even when they're identical.", primaryTheme: "Bug Report", secondaryThemes: [], sentiment: -1, productArea: "Dedup", confidence: 0.84, clusterId: "c-bug" },

  // Other
  { id: "f026", date: "2026-05-24T14:30:00Z", source: "drive", sourceLabel: "misc-notes.txt", text: "Just wanted to say the team has been super responsive on support tickets.", primaryTheme: "Other", secondaryThemes: [], sentiment: 1, productArea: "Support", confidence: 0.81 },
  { id: "f027", date: "2026-05-23T12:00:00Z", source: "slack", sourceLabel: "#feedback", text: "Not sure where to report a security concern, there's no obvious channel.", primaryTheme: "Other", secondaryThemes: [], sentiment: 0, productArea: "Trust", confidence: 0.78 },

  // Extra volume to clear the >=30 threshold for brief generation (OQ-04)
  { id: "f028", date: "2026-05-22T09:00:00Z", source: "csv", sourceLabel: "support-export.csv", text: "Loading the feedback list spins forever on slow connections.", primaryTheme: "Performance", secondaryThemes: [], sentiment: -1, productArea: "Dashboard", confidence: 0.88, clusterId: "c-perf" },
  { id: "f029", date: "2026-05-22T10:15:00Z", source: "slack", sourceLabel: "#feedback", text: "The brief executive summary is exactly the signal I need before roadmap sync.", primaryTheme: "Other", secondaryThemes: [], sentiment: 1, productArea: "Brief", confidence: 0.9 },
  { id: "f030", date: "2026-05-22T11:30:00Z", source: "drive", sourceLabel: "user-interviews.docx", text: "I wish I could export the brief as a PDF to share with execs.", primaryTheme: "Feature Request", secondaryThemes: [], sentiment: 0, productArea: "Brief", confidence: 0.86, clusterId: "c-feat" },
  { id: "f031", date: "2026-05-21T13:45:00Z", source: "slack", sourceLabel: "#bug-report", text: "Confidence scores look too high on items that are clearly miscategorized.", primaryTheme: "Bug Report", secondaryThemes: [], sentiment: -1, productArea: "Classification", confidence: 0.79, clusterId: "c-bug" },
  { id: "f032", date: "2026-05-21T15:00:00Z", source: "csv", sourceLabel: "support-export.csv", text: "Billing invoices don't show line items so I can't expense them.", primaryTheme: "Billing", secondaryThemes: [], sentiment: -1, productArea: "Payments", confidence: 0.83, clusterId: "c-bill" },
  { id: "f033", date: "2026-05-21T16:20:00Z", source: "slack", sourceLabel: "#feedback", text: "The treemap view makes it really easy to see which themes dominate.", primaryTheme: "UI/UX", secondaryThemes: [], sentiment: 1, productArea: "Dashboard", confidence: 0.87 },
  { id: "f034", date: "2026-05-20T08:50:00Z", source: "drive", sourceLabel: "roadmap-asks.txt", text: "Need role-based access so analysts can't change team settings.", primaryTheme: "Feature Request", secondaryThemes: [], sentiment: 0, productArea: "Permissions", confidence: 0.85, clusterId: "c-feat" },
  { id: "f035", date: "2026-05-20T10:10:00Z", source: "slack", sourceLabel: "#bug-report", text: "Drive reconnect button does nothing when the token expires.", primaryTheme: "Integration", secondaryThemes: ["Bug Report"], sentiment: -1, productArea: "Connectors", confidence: 0.88, clusterId: "c-int" },
  { id: "f036", date: "2026-05-20T11:25:00Z", source: "csv", sourceLabel: "support-export.csv", text: "Onboarding checklist would help, right now I'm guessing the next step.", primaryTheme: "Onboarding", secondaryThemes: ["Feature Request"], sentiment: 0, productArea: "Setup", confidence: 0.8, clusterId: "c-onb" },
  { id: "f037", date: "2026-05-19T14:40:00Z", source: "slack", sourceLabel: "#feedback", text: "Page transitions feel laggy on the analytics tab specifically.", primaryTheme: "Performance", secondaryThemes: [], sentiment: -1, productArea: "Analytics", confidence: 0.82, clusterId: "c-perf" },
  { id: "f038", date: "2026-05-19T16:05:00Z", source: "drive", sourceLabel: "qbr-notes.txt", text: "Would be great to compare two weeks of themes side by side.", primaryTheme: "Feature Request", secondaryThemes: [], sentiment: 0, productArea: "Brief", confidence: 0.84, clusterId: "c-feat" },
  { id: "f039", date: "2026-05-19T17:30:00Z", source: "slack", sourceLabel: "#feedback", text: "The empty state screen is friendly and told me exactly what to do first.", primaryTheme: "Onboarding", secondaryThemes: ["UI/UX"], sentiment: 1, productArea: "Setup", confidence: 0.86 },
  { id: "f040", date: "2026-05-18T09:15:00Z", source: "csv", sourceLabel: "support-export.csv", text: "Search doesn't find feedback when I use synonyms of the actual wording.", primaryTheme: "Performance", secondaryThemes: ["Feature Request"], sentiment: -1, productArea: "Search", confidence: 0.81, clusterId: "c-perf" },
];

// --- FR-05 clusters -------------------------------------------------------------
export const CLUSTERS: Cluster[] = [
  { id: "c-onb", theme: "Onboarding", count: 5, representativeItemId: "f001" },
  { id: "c-perf", theme: "Performance", count: 6, representativeItemId: "f005" },
  { id: "c-ux", theme: "UI/UX", count: 3, representativeItemId: "f009" },
  { id: "c-feat", theme: "Feature Request", count: 8, representativeItemId: "f013" },
  { id: "c-bill", theme: "Billing", count: 4, representativeItemId: "f018" },
  { id: "c-int", theme: "Integration", count: 3, representativeItemId: "f020" },
  { id: "c-bug", theme: "Bug Report", count: 4, representativeItemId: "f023" },
];

// --- FR-06 / template Brief (quotes copied verbatim from FEEDBACK above) --------
export const BRIEF: Brief = {
  id: "brief-2026-w22",
  weekOf: "2026-05-25",
  workspace: WORKSPACE,
  itemsProcessed: FEEDBACK.length,
  sourceCounts: { csv: 14, slack: 17, drive: 9 },
  executiveSummary:
    "Feature Request is the dominant theme this week, driven by repeated asks for integrations (Jira, BI API) and tagging. Overall volume is higher than last week, with Performance complaints rising sharply around dashboard load and search. The data suggests integration and dashboard responsiveness are where PM attention would track the loudest signal.",
  pctHighConfidence: 0.82,
  generatedAt: "2026-05-25T09:00:42Z",
  generationSeconds: 42,
  deliveredToSlack: true,
  themes: [
    {
      theme: "Feature Request",
      itemCount: 8,
      priorityScore: 9,
      trend: "up",
      trendPctChange: 33,
      quotes: [
        { text: "We really need Jira integration so themes can become tickets automatically.", sourceLabel: "support-export.csv", date: "2026-05-26", itemId: "f014" },
        { text: "An API to pull themes into our own BI tool would be huge for us.", sourceLabel: "#feedback", date: "2026-05-23", itemId: "f017" },
        { text: "Please add a way to tag feedback items and filter by those tags.", sourceLabel: "#feedback", date: "2026-05-27", itemId: "f013" },
      ],
      pattern:
        "Requests cluster around connecting FeedbackIQ to existing workflows: ticketing (Jira), BI exports, and tagging for triage. Users want themes to flow outward into tools they already use.",
      implication:
        "The volume of integration asks suggests outbound connectors are where roadmap discussion would map most directly to demand.",
    },
    {
      theme: "Performance",
      itemCount: 6,
      priorityScore: 8,
      trend: "up",
      trendPctChange: 50,
      quotes: [
        { text: "Dashboard takes over ten seconds to load every morning, it's painful.", sourceLabel: "#bug-report", date: "2026-05-27", itemId: "f005" },
        { text: "Search results are slow when I have a lot of feedback loaded.", sourceLabel: "support-export.csv", date: "2026-05-26", itemId: "f006" },
      ],
      pattern:
        "Slowness concentrates on dashboard load and search at scale, reported across Slack and CSV sources. Complaints increased notably versus the prior week.",
      implication:
        "Rising performance reports coincide with higher data volume, pointing attention toward load-time on the dashboard and search paths.",
    },
    {
      theme: "Onboarding",
      itemCount: 5,
      priorityScore: 7,
      trend: "flat",
      trendPctChange: -5,
      quotes: [
        { text: "The initial setup wizard skipped the workspace step and I got stuck with no team.", sourceLabel: "#feedback", date: "2026-05-26", itemId: "f001" },
        { text: "New users don't understand they need to connect a data source before anything works.", sourceLabel: "user-interviews.docx", date: "2026-05-23", itemId: "f004" },
      ],
      pattern:
        "First-run friction centers on the setup wizard and the requirement to connect a data source before the product does anything. A few users found tooltips helpful, so the friction is uneven.",
      implication:
        "The mix of stuck-at-setup and positive-tooltip reports suggests the first-run path is the lever most tied to early activation.",
    },
    {
      theme: "Billing",
      itemCount: 4,
      priorityScore: 6,
      trend: "new",
      trendPctChange: 100,
      quotes: [
        { text: "I was charged twice this month and support hasn't responded in four days.", sourceLabel: "support-export.csv", date: "2026-05-26", itemId: "f018" },
        { text: "Downgrading my plan removed data I expected to keep, that was a nasty surprise.", sourceLabel: "support-export.csv", date: "2026-05-24", itemId: "f019b" },
      ],
      pattern:
        "Billing surfaced as a new theme this week, spanning double-charges, unclear pricing definitions, and data loss on downgrade. All reports carry negative sentiment.",
      implication:
        "Billing appearing as a fresh negative-sentiment theme is where trust-related attention would track this week's change.",
    },
    {
      theme: "Integration",
      itemCount: 3,
      priorityScore: 6,
      trend: "down",
      trendPctChange: -25,
      quotes: [
        { text: "The Slack connector silently stopped ingesting and I didn't get any alert.", sourceLabel: "#bug-report", date: "2026-05-27", itemId: "f020" },
      ],
      pattern:
        "Connector reliability is the theme: a silent Slack ingestion failure and partial Drive sync, partly offset by praise for the three-click Slack setup.",
      implication:
        "Silent-failure reports point attention toward connector health alerting, which an existing reliability requirement already targets.",
    },
  ],
};

// --- Source connections (FR-02/03, NFR-R-02) ------------------------------------
export const CONNECTIONS: SourceConnection[] = [
  { kind: "slack", label: "Slack", state: "connected", detail: "2 channels monitored · #feedback, #bug-report" },
  { kind: "drive", label: "Google Drive", state: "reconnect", detail: "Token expires in 2 days — reconnect recommended" },
  { kind: "csv", label: "CSV Upload", state: "connected", detail: "Last upload: support-export.csv (14 rows)" },
];
