// Domain types — mirror the backend pipeline contract so the real API can drop in
// behind the same shapes. Source: extracted-requirements.md FR-04/05/06, brief template.

// FR-04: fixed 8-category taxonomy (hardcoded enum for POC — resolved conflict #1)
export const THEMES = [
  "Onboarding",
  "Performance",
  "UI/UX",
  "Feature Request",
  "Billing",
  "Integration",
  "Bug Report",
  "Other",
] as const;
export type Theme = (typeof THEMES)[number];

export type Sentiment = -1 | 0 | 1; // FR-04 sentiment
export type SourceKind = "csv" | "slack" | "drive";

export interface FeedbackItem {
  id: string;
  date: string; // ISO
  source: SourceKind;
  sourceLabel: string; // e.g. "#feedback", "support-export.csv"
  text: string;
  rating?: number; // optional (FR-01)
  // FR-04 classification output
  primaryTheme: Theme;
  secondaryThemes: Theme[];
  sentiment: Sentiment;
  productArea: string;
  confidence: number; // 0..1
  clusterId?: string; // FR-05 dedup cluster membership
}

// FR-05: semantic dedup cluster
export interface Cluster {
  id: string;
  theme: Theme;
  count: number;
  representativeItemId: string;
}

// FR-06 / template: one theme block in the brief
export type Trend = "up" | "down" | "flat" | "new"; // ↑ ↓ → ✦ (resolved conflict #7, 4-state)

export interface BriefTheme {
  theme: Theme;
  itemCount: number;
  priorityScore: number; // 1..10
  trend: Trend;
  trendPctChange: number; // vs last week
  quotes: { text: string; sourceLabel: string; date: string; itemId: string }[];
  pattern: string; // 2-3 sentence pattern description
  implication: string; // neutral, data-grounded implication (resolved conflict #4)
}

export interface Brief {
  id: string;
  weekOf: string; // ISO date of Monday
  workspace: string;
  itemsProcessed: number;
  sourceCounts: Record<SourceKind, number>;
  executiveSummary: string;
  themes: BriefTheme[];
  pctHighConfidence: number; // % classified >= 0.8
  generatedAt: string; // ISO
  generationSeconds: number; // display only
  deliveredToSlack: boolean;
}

// Connection status for ingestion sources (FR-02/03, NFR-R-02)
export type ConnectionState = "connected" | "reconnect" | "error" | "disconnected";
export interface SourceConnection {
  kind: SourceKind;
  label: string;
  state: ConnectionState;
  detail: string;
}
