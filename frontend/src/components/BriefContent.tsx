import { Link } from "react-router-dom";
import { CheckCircle2, AlertTriangle } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { THEME_COLOR, TREND_LABEL, TREND_SYMBOL } from "@/lib/display";
import { isQuoteVerified } from "@/lib/verifyQuote";
import { formatDate } from "@/lib/utils";
import type { Brief, BriefTheme } from "@/lib/types";

// Renders the Feedback Brief in the template format
// (inputs/templates/feedback-brief-template.md): exec summary, top themes with
// trend arrow + verbatim quotes + pattern + neutral implication, sources, notes.
export function BriefContent({ brief }: { brief: Brief }) {
  return (
    <div className="space-y-6">
      {/* Executive summary */}
      <section>
        <h3 className="mb-1.5 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
          Executive summary
        </h3>
        <p className="text-sm leading-relaxed text-foreground">{brief.executiveSummary}</p>
      </section>

      {/* Top themes */}
      <section className="space-y-4">
        <h3 className="text-sm font-semibold uppercase tracking-wide text-muted-foreground">
          Top themes
        </h3>
        {brief.themes.map((t) => (
          <ThemeBlock key={t.theme} t={t} />
        ))}
      </section>

      {/* Sources */}
      <section>
        <h3 className="mb-2 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
          Sources
        </h3>
        <div className="flex flex-wrap gap-2 text-sm">
          <Badge variant="secondary">Slack · {brief.sourceCounts.slack}</Badge>
          <Badge variant="secondary">CSV · {brief.sourceCounts.csv}</Badge>
          <Badge variant="secondary">Drive · {brief.sourceCounts.drive}</Badge>
          <Badge variant="outline">{brief.itemsProcessed} items processed</Badge>
        </div>
      </section>

      {/* Notes */}
      <section className="rounded-md bg-muted/50 p-3 text-xs text-muted-foreground">
        <span className="font-medium text-foreground">Notes:</span>{" "}
        {Math.round(brief.pctHighConfidence * 100)}% of items classified at ≥0.8 confidence.
        Generated in {brief.generationSeconds}s.{" "}
        <Link to="/feedback" className="text-primary underline-offset-2 hover:underline">
          View all items →
        </Link>
      </section>
    </div>
  );
}

function ThemeBlock({ t }: { t: BriefTheme }) {
  return (
    <div className="rounded-lg border p-4">
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <span
          className="h-2.5 w-2.5 rounded-full"
          style={{ backgroundColor: THEME_COLOR[t.theme] }}
        />
        <Link
          to={`/feedback?theme=${encodeURIComponent(t.theme)}`}
          className="font-semibold hover:underline"
        >
          {t.theme}
        </Link>
        <Badge variant="outline">{t.itemCount} items</Badge>
        <Badge variant="default">Priority {t.priorityScore}/10</Badge>
        <span
          className="ml-auto text-sm font-medium"
          title={`${TREND_LABEL[t.trend]} (${t.trendPctChange > 0 ? "+" : ""}${t.trendPctChange}% vs last week)`}
        >
          {TREND_SYMBOL[t.trend]} {TREND_LABEL[t.trend]}
        </span>
      </div>

      <p className="mb-3 text-sm leading-relaxed text-foreground">{t.pattern}</p>

      <ul className="mb-3 space-y-2">
        {t.quotes.map((q) => {
          const verified = isQuoteVerified(q.text);
          return (
            <li key={q.itemId} className="border-l-2 border-muted pl-3 text-sm">
              <span className="italic text-foreground">&ldquo;{q.text}&rdquo;</span>
              <span className="ml-2 whitespace-nowrap text-xs text-muted-foreground">
                — {q.sourceLabel}, {formatDate(q.date)}
              </span>
              {/* AC-4: visible anti-hallucination signal */}
              {verified ? (
                <span
                  className="ml-1 inline-flex items-center gap-0.5 text-xs text-emerald-600"
                  title="Quote verified verbatim against source feedback"
                >
                  <CheckCircle2 className="h-3 w-3" /> verified
                </span>
              ) : (
                <span
                  className="ml-1 inline-flex items-center gap-0.5 text-xs text-amber-600"
                  title="Quote could not be matched to source — flagged for review"
                >
                  <AlertTriangle className="h-3 w-3" /> unverified
                </span>
              )}
            </li>
          );
        })}
      </ul>

      {/* Neutral, data-grounded implication (resolved conflict #4) */}
      <p className="text-sm text-muted-foreground">
        <span className="font-medium text-foreground">Implication:</span> {t.implication}
      </p>
    </div>
  );
}
