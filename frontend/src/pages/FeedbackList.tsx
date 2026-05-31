import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Search, X } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { FeedbackTable } from "@/components/FeedbackTable";
import { THEME_COLOR } from "@/lib/display";
import { api } from "@/lib/api";
import { THEMES } from "@/lib/types";
import type { FeedbackItem, Theme } from "@/lib/types";

export function FeedbackList() {
  const [searchParams, setSearchParams] = useSearchParams();
  const themeParam = searchParams.get("theme") as Theme | null;

  const [all, setAll] = useState<FeedbackItem[]>([]);
  const [query, setQuery] = useState("");
  const [searchResults, setSearchResults] = useState<FeedbackItem[] | null>(null);

  useEffect(() => {
    api.getFeedback().then(setAll);
  }, []);

  // FR-08 semantic search (debounced).
  useEffect(() => {
    if (!query.trim()) {
      setSearchResults(null);
      return;
    }
    const handle = setTimeout(() => {
      api.search(query).then(setSearchResults);
    }, 250);
    return () => clearTimeout(handle);
  }, [query]);

  const setTheme = (t: Theme | null) => {
    const next = new URLSearchParams(searchParams);
    if (t) next.set("theme", t);
    else next.delete("theme");
    setSearchParams(next);
  };

  // AC-6: when arriving via theme drill-down, filter to that theme.
  const themeFiltered = useMemo(
    () =>
      themeParam
        ? all.filter((f) => f.primaryTheme === themeParam || f.secondaryThemes.includes(themeParam))
        : all,
    [all, themeParam]
  );

  const searching = searchResults !== null;
  const visible = searching ? searchResults : themeFiltered;

  return (
    <div className="space-y-5">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Feedback</h1>
          <p className="text-sm text-muted-foreground">
            {searching
              ? `${visible.length} result${visible.length === 1 ? "" : "s"} for “${query}”`
              : `${visible.length} item${visible.length === 1 ? "" : "s"}${themeParam ? ` in ${themeParam}` : ""}`}
          </p>
        </div>
        <div className="relative w-72">
          <Search className="pointer-events-none absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Semantic search…"
            className="pl-8"
            aria-label="Search feedback"
          />
        </div>
      </header>

      {/* Theme filter chips (also the drill-down target from the dashboard) */}
      {!searching && (
        <Card>
          <CardContent className="flex flex-wrap items-center gap-2 p-3">
            <button onClick={() => setTheme(null)} aria-pressed={!themeParam}>
              <Badge variant={!themeParam ? "default" : "outline"} className="cursor-pointer">
                All
              </Badge>
            </button>
            {THEMES.map((t) => (
              <button key={t} onClick={() => setTheme(t)} aria-pressed={themeParam === t}>
                <Badge
                  variant={themeParam === t ? "default" : "outline"}
                  className="cursor-pointer"
                  style={
                    themeParam === t
                      ? { backgroundColor: `${THEME_COLOR[t]}1a`, color: THEME_COLOR[t] }
                      : undefined
                  }
                >
                  {t}
                </Badge>
              </button>
            ))}
          </CardContent>
        </Card>
      )}

      {searching && (
        <button
          onClick={() => setQuery("")}
          className="inline-flex items-center gap-1 text-sm text-primary hover:underline"
        >
          <X className="h-3.5 w-3.5" /> Clear search
        </button>
      )}

      <FeedbackTable items={visible} />
    </div>
  );
}
