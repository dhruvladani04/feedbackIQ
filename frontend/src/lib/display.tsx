import type { Sentiment, Theme, Trend } from "./types";

// Stable color per theme for charts + badges. POC-UI: palette picked for contrast,
// not from a source — see ui-decisions.md (Theme breakdown chart).
export const THEME_COLOR: Record<Theme, string> = {
  Onboarding: "#6366f1",
  Performance: "#ef4444",
  "UI/UX": "#0ea5e9",
  "Feature Request": "#8b5cf6",
  Billing: "#f59e0b",
  Integration: "#10b981",
  "Bug Report": "#f43f5e",
  Other: "#94a3b8",
};

// Trend vocabulary — 4-state ↑ ↓ → ✦ (resolved conflict #7). PM-tunable threshold
// default ±20% lives on the backend; the symbol is chosen there and sent down.
export const TREND_SYMBOL: Record<Trend, string> = {
  up: "↑",
  down: "↓",
  flat: "→",
  new: "✦",
};

export const TREND_LABEL: Record<Trend, string> = {
  up: "Rising",
  down: "Falling",
  flat: "Steady",
  new: "New theme",
};

// POC-UI: sentiment uses geometric/emoji icon + color (two channels, colorblind-safe)
// — see ui-decisions.md (Sentiment display). Open question logged there re: emoji formality.
export const SENTIMENT_DISPLAY: Record<Sentiment, { icon: string; label: string; color: string }> = {
  [-1]: { icon: "😟", label: "Negative", color: "#ef4444" },
  [0]: { icon: "😐", label: "Neutral", color: "#94a3b8" },
  [1]: { icon: "🙂", label: "Positive", color: "#10b981" },
};
