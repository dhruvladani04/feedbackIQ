import { useState } from "react";
import { ChevronDown, ChevronUp, Send, Calendar } from "lucide-react";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { BriefContent } from "./BriefContent";
import { formatDate } from "@/lib/utils";
import type { Brief } from "@/lib/types";

// POC-UI: weekly brief shown as an expandable card at the top of the dashboard,
// not a separate page — see ui-decisions.md (Brief delivery card in dashboard).
export function BriefCard({ brief }: { brief: Brief }) {
  const [open, setOpen] = useState(false);

  return (
    <Card className="border-primary/20">
      <CardHeader className="space-y-0 pb-4">
        <div className="flex flex-wrap items-center gap-3">
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-lg font-semibold">Weekly Feedback Brief</h2>
              {brief.deliveredToSlack && (
                <Badge variant="success" className="gap-1">
                  <Send className="h-3 w-3" /> Delivered to Slack
                </Badge>
              )}
            </div>
            <p className="mt-0.5 flex items-center gap-1.5 text-sm text-muted-foreground">
              <Calendar className="h-3.5 w-3.5" />
              Week of {formatDate(brief.weekOf)} · {brief.itemsProcessed} items
            </p>
          </div>
          <Button
            variant="outline"
            size="sm"
            className="ml-auto"
            onClick={() => setOpen((o) => !o)}
            aria-expanded={open}
          >
            {open ? (
              <>
                Collapse <ChevronUp className="h-4 w-4" />
              </>
            ) : (
              <>
                Expand brief <ChevronDown className="h-4 w-4" />
              </>
            )}
          </Button>
        </div>

        {!open && (
          <p className="pt-3 text-sm leading-relaxed text-foreground line-clamp-2">
            {brief.executiveSummary}
          </p>
        )}
      </CardHeader>

      {open && (
        <CardContent>
          <BriefContent brief={brief} />
        </CardContent>
      )}
    </Card>
  );
}
