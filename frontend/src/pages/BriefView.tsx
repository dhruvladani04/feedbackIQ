import { useEffect, useState } from "react";
import { Download, RefreshCw, Send, Clock, AlertTriangle, CheckCircle2 } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { BriefContent } from "@/components/BriefContent";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { Brief } from "@/lib/types";

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

export function BriefView() {
  const [brief, setBrief] = useState<Brief | null>(null);
  const [regenerating, setRegenerating] = useState(false);
  const [regenError, setRegenError] = useState<string | null>(null);
  const [regenDone, setRegenDone] = useState(false);

  useEffect(() => {
    api.getLatestBrief().then(setBrief);
  }, []);

  // FR-06: manual trigger. Starts the background pipeline job, then polls until
  // it finishes (the full Slack→Gemini run takes ~1 min), so the UI shows real
  // progress instead of a frozen button.
  const regenerate = async () => {
    setRegenerating(true);
    setRegenError(null);
    setRegenDone(false);
    try {
      await api.startRegeneration();
      let ran = false;
      for (let i = 0; i < 90; i++) {
        await sleep(2000);
        const s = await api.regenStatus();
        if (!s.running) {
          if (s.error) setRegenError(s.error);
          ran = true;
          break;
        }
      }
      if (!ran) setRegenError("Still running after 3 minutes — check the server logs.");
      const fresh = await api.getLatestBrief();
      setBrief(fresh);
      if (ran && !regenError) setRegenDone(true);
    } catch (e) {
      setRegenError(e instanceof Error ? e.message : "Regeneration failed.");
    } finally {
      setRegenerating(false);
    }
  };

  if (!brief) {
    return <div className="h-64 animate-pulse rounded-lg bg-muted" />;
  }

  return (
    <div className="space-y-5">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Weekly Feedback Brief</h1>
          <p className="mt-0.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-muted-foreground">
            <span>Week of {formatDate(brief.weekOf)}</span>
            <span>· {brief.workspace}</span>
            <span className="inline-flex items-center gap-1">
              <Clock className="h-3.5 w-3.5" /> generated {formatDate(brief.generatedAt)} in{" "}
              {brief.generationSeconds}s
            </span>
            {brief.deliveredToSlack && (
              <Badge variant="success" className="gap-1">
                <Send className="h-3 w-3" /> Delivered to Slack
              </Badge>
            )}
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={regenerate} disabled={regenerating}>
            <RefreshCw className={regenerating ? "h-4 w-4 animate-spin" : "h-4 w-4"} />
            {regenerating ? "Synthesizing…" : "Regenerate"}
          </Button>
          {/* FR-06: export as Markdown. POC: button is wired to a no-op toast-free handler. */}
          <Button variant="outline" size="sm" onClick={() => exportMarkdown()}>
            <Download className="h-4 w-4" /> Export
          </Button>
        </div>
      </header>

      {regenerating && (
        <div className="flex items-center gap-2 rounded-md border border-primary/20 bg-primary/5 px-3 py-2 text-sm text-foreground">
          <RefreshCw className="h-4 w-4 animate-spin text-primary" />
          Synthesizing from your connected sources — re-fetching feedback, classifying,
          deduplicating, and writing the brief. This runs the full pipeline and can take up
          to a minute.
        </div>
      )}
      {!regenerating && regenDone && (
        <div className="flex items-center gap-2 rounded-md border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-700">
          <CheckCircle2 className="h-4 w-4" />
          Brief regenerated — {brief.itemsProcessed} items, generated {formatDate(brief.generatedAt)}.
        </div>
      )}
      {!regenerating && regenError && (
        <div className="flex items-center gap-2 rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-700">
          <AlertTriangle className="h-4 w-4" />
          {regenError}
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Brief — {brief.itemsProcessed} items synthesized</CardTitle>
        </CardHeader>
        <CardContent>
          <BriefContent brief={brief} />
        </CardContent>
      </Card>
    </div>
  );
}

// POC: export is a stub — real version downloads the Markdown-rendered brief.
function exportMarkdown() {
  // POC: no-op stub — replace before prod (FR-06 "export as Markdown").
}
