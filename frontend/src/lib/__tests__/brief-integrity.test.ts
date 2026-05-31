import { describe, it, expect } from "vitest";
import { BRIEF, FEEDBACK } from "../mockData";
import { isQuoteVerified } from "../verifyQuote";
import { THEMES } from "../types";

// AC-4 (anti-hallucination) — the brief's central trust guarantee:
// every quote shown to a PM must exist verbatim in the source feedback.
// This guards it at the data layer for the POC; the backend's verification
// pass (difflib >= 0.95) is the authoritative production enforcement.
describe("AC-4: brief quotes are grounded in source feedback", () => {
  const allQuotes = BRIEF.themes.flatMap((t) => t.quotes);

  it("has at least one quote to check", () => {
    expect(allQuotes.length).toBeGreaterThan(0);
  });

  it("every brief quote exists verbatim in a source item", () => {
    const sourceTexts = new Set(FEEDBACK.map((f) => f.text));
    for (const q of allQuotes) {
      expect(
        sourceTexts.has(q.text),
        `Quote not found verbatim in source: "${q.text}"`
      ).toBe(true);
    }
  });

  it("every brief quote passes the verification helper", () => {
    for (const q of allQuotes) {
      expect(isQuoteVerified(q.text), `Unverified quote: "${q.text}"`).toBe(true);
    }
  });

  it("each quote's itemId resolves to a real feedback item", () => {
    const ids = new Set(FEEDBACK.map((f) => f.id));
    for (const q of allQuotes) {
      expect(ids.has(q.itemId), `Dangling itemId: ${q.itemId}`).toBe(true);
    }
  });

  it("a fabricated quote is correctly rejected", () => {
    expect(isQuoteVerified("This sentence does not appear in any feedback item at all.")).toBe(false);
  });
});

// FR-04: classification must use the fixed 8-category taxonomy (resolved conflict #1).
describe("FR-04: items use the fixed 8-category taxonomy", () => {
  it("every item's primaryTheme is a valid taxonomy member", () => {
    const valid = new Set<string>(THEMES);
    for (const f of FEEDBACK) {
      expect(valid.has(f.primaryTheme), `Invalid theme on ${f.id}: ${f.primaryTheme}`).toBe(true);
    }
  });

  it("clears the >=30-item threshold for brief generation (OQ-04)", () => {
    expect(FEEDBACK.length).toBeGreaterThanOrEqual(30);
  });
});
