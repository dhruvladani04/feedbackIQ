import { Fragment, useState } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { THEME_COLOR, SENTIMENT_DISPLAY } from "@/lib/display";
import { formatDate } from "@/lib/utils";
import { cn } from "@/lib/utils";
import type { FeedbackItem } from "@/lib/types";

// POC-UI: table view (date · source · text · theme · sentiment · expand) —
// see ui-decisions.md (Feedback item list layout + Sentiment display + Confidence score).
export function FeedbackTable({ items }: { items: FeedbackItem[] }) {
  const [expanded, setExpanded] = useState<string | null>(null);

  if (items.length === 0) {
    return (
      <div className="rounded-lg border border-dashed p-8 text-center text-sm text-muted-foreground">
        No feedback items match.
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-lg border">
      <table className="w-full text-sm">
        <thead className="bg-muted/50 text-left text-xs uppercase tracking-wide text-muted-foreground">
          <tr>
            <th className="w-8 px-3 py-2" />
            <th className="px-3 py-2 font-medium">Date</th>
            <th className="px-3 py-2 font-medium">Source</th>
            <th className="px-3 py-2 font-medium">Feedback</th>
            <th className="px-3 py-2 font-medium">Theme</th>
            <th className="px-3 py-2 text-center font-medium">Sentiment</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item) => {
            const sent = SENTIMENT_DISPLAY[item.sentiment];
            const isOpen = expanded === item.id;
            return (
              <Fragment key={item.id}>
                <tr
                  className="cursor-pointer border-t transition-colors hover:bg-muted/40"
                  style={{ boxShadow: `inset 3px 0 0 ${sent.color}55` }}
                  onClick={() => setExpanded(isOpen ? null : item.id)}
                >
                  <td className="px-3 py-2.5 text-muted-foreground">
                    {isOpen ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
                  </td>
                  <td className="whitespace-nowrap px-3 py-2.5 text-muted-foreground">
                    {formatDate(item.date)}
                  </td>
                  <td className="whitespace-nowrap px-3 py-2.5">
                    <span className="text-xs text-muted-foreground">{item.sourceLabel}</span>
                  </td>
                  <td className="max-w-md px-3 py-2.5">
                    <span className="line-clamp-1">{item.text}</span>
                  </td>
                  <td className="px-3 py-2.5">
                    <Badge
                      style={{
                        backgroundColor: `${THEME_COLOR[item.primaryTheme]}1a`,
                        color: THEME_COLOR[item.primaryTheme],
                      }}
                    >
                      {item.primaryTheme}
                    </Badge>
                  </td>
                  <td className="px-3 py-2.5 text-center" title={sent.label}>
                    <span aria-label={sent.label}>{sent.icon}</span>
                  </td>
                </tr>
                {isOpen && (
                  <tr className="border-t bg-muted/20">
                    <td />
                    <td colSpan={5} className="px-3 py-3">
                      <ExpandedRow item={item} />
                    </td>
                  </tr>
                )}
              </Fragment>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function ExpandedRow({ item }: { item: FeedbackItem }) {
  const lowConfidence = item.confidence < 0.7;
  return (
    <div className="space-y-3">
      <p className="text-sm leading-relaxed text-foreground">{item.text}</p>
      <div className="flex flex-wrap gap-2 text-xs">
        <Badge variant="outline">Area: {item.productArea}</Badge>
        {item.secondaryThemes.map((t) => (
          <Badge key={t} variant="secondary">
            also: {t}
          </Badge>
        ))}
        {/* POC-UI: confidence shown only in expanded row — see ui-decisions.md (Confidence score display) */}
        <Badge variant={lowConfidence ? "warning" : "outline"} className={cn(lowConfidence && "gap-1")}>
          {Math.round(item.confidence * 100)}% confidence
          {lowConfidence && " · review"}
        </Badge>
        {item.clusterId && <Badge variant="secondary">clustered</Badge>}
        {item.rating != null && <Badge variant="outline">rating {item.rating}/5</Badge>}
      </div>
    </div>
  );
}
