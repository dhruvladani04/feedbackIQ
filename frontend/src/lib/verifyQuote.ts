// AC-4 (anti-hallucination) — client-side mirror of the backend's quote verification.
// The backend's verification pass is authoritative (difflib ratio >= 0.95, see
// memory/decisions.md). This client check renders a visible "verified against source"
// trust signal in the brief so the guarantee is shown, not just asserted.
// POC: substring/normalized match — the real verification is the backend's job.

import { FEEDBACK } from "./mockData";

function normalize(s: string): string {
  return s.toLowerCase().replace(/\s+/g, " ").replace(/[“”"']/g, "").trim();
}

const SOURCE_TEXTS = FEEDBACK.map((f) => normalize(f.text));

export function isQuoteVerified(quote: string): boolean {
  const q = normalize(quote);
  return SOURCE_TEXTS.some((src) => src.includes(q) || q.includes(src));
}
