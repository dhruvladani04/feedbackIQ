import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Upload, Plug, Inbox } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { buttonVariants } from "@/components/ui/button";
import { BriefCard } from "@/components/BriefCard";
import { ThemeBreakdown } from "@/components/ThemeBreakdown";
import { api } from "@/lib/api";
import type { Brief, FeedbackItem } from "@/lib/types";

export function Dashboard() {
  const [items, setItems] = useState<FeedbackItem[] | null>(null);
  const [brief, setBrief] = useState<Brief | null>(null);

  useEffect(() => {
    api.getFeedback().then(setItems);
    api.getLatestBrief().then(setBrief);
  }, []);

  if (items === null) return <PageSkeleton />;

  // POC-UI: empty state with two CTAs — see ui-decisions.md (Empty state)
  if (items.length === 0) return <EmptyState />;

  const negative = items.filter((i) => i.sentiment === -1).length;
  const stats = [
    { label: "Items this week", value: items.length },
    { label: "Active themes", value: new Set(items.map((i) => i.primaryTheme)).size },
    { label: "Negative sentiment", value: `${Math.round((negative / items.length) * 100)}%` },
    { label: "Sources connected", value: 3 },
  ];

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight">Dashboard</h1>
        <p className="text-sm text-muted-foreground">
          Your synthesized product feedback at a glance.
        </p>
      </header>

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {stats.map((s) => (
          <Card key={s.label}>
            <CardContent className="p-4">
              <p className="text-2xl font-bold">{s.value}</p>
              <p className="text-xs text-muted-foreground">{s.label}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      {brief && <BriefCard brief={brief} />}

      <ThemeBreakdown items={items} />
    </div>
  );
}

function EmptyState() {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center text-center">
      <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-muted">
        <Inbox className="h-8 w-8 text-muted-foreground" />
      </div>
      <h2 className="text-xl font-semibold">No feedback yet</h2>
      <p className="mt-1 max-w-sm text-sm text-muted-foreground">
        Connect a source or upload a CSV to start synthesizing product feedback.
      </p>
      <div className="mt-6 flex gap-3">
        <Link to="/settings" className={buttonVariants()}>
          <Upload className="h-4 w-4" /> Upload CSV
        </Link>
        <Link to="/settings" className={buttonVariants({ variant: "outline" })}>
          <Plug className="h-4 w-4" /> Connect Slack
        </Link>
      </div>
    </div>
  );
}

function PageSkeleton() {
  return (
    <div className="space-y-6">
      <div className="h-8 w-48 animate-pulse rounded bg-muted" />
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="h-20 animate-pulse rounded-lg bg-muted" />
        ))}
      </div>
      <div className="h-40 animate-pulse rounded-lg bg-muted" />
    </div>
  );
}
