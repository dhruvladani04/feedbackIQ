import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Bar,
  BarChart,
  Cell,
  ResponsiveContainer,
  Tooltip,
  Treemap,
  XAxis,
  YAxis,
} from "recharts";
import { BarChart3, LayoutGrid } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs } from "@/components/ui/tabs";
import { THEME_COLOR } from "@/lib/display";
import type { FeedbackItem, Theme } from "@/lib/types";
import { THEMES } from "@/lib/types";

type View = "bar" | "treemap";

export function ThemeBreakdown({ items }: { items: FeedbackItem[] }) {
  const [view, setView] = useState<View>("bar");
  const navigate = useNavigate();

  const data = useMemo(() => {
    const counts = new Map<Theme, number>();
    for (const t of THEMES) counts.set(t, 0);
    for (const it of items) counts.set(it.primaryTheme, (counts.get(it.primaryTheme) ?? 0) + 1);
    return THEMES.map((t) => ({ theme: t, count: counts.get(t) ?? 0, fill: THEME_COLOR[t] }))
      .filter((d) => d.count > 0)
      .sort((a, b) => b.count - a.count);
  }, [items]);

  // AC-6: clicking a theme drills into its underlying items.
  const drill = (theme: Theme) => navigate(`/feedback?theme=${encodeURIComponent(theme)}`);

  return (
    <Card>
      <CardHeader className="flex-row items-center justify-between space-y-0">
        <CardTitle>Theme breakdown</CardTitle>
        <Tabs<View>
          value={view}
          onValueChange={setView}
          options={[
            { value: "bar", label: <><BarChart3 className="h-3.5 w-3.5" /> Bars</> },
            { value: "treemap", label: <><LayoutGrid className="h-3.5 w-3.5" /> Treemap</> },
          ]}
        />
      </CardHeader>
      <CardContent>
        <div className="h-[300px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            {view === "bar" ? (
              <BarChart data={data} layout="vertical" margin={{ left: 24, right: 16 }}>
                <XAxis type="number" allowDecimals={false} stroke="#94a3b8" fontSize={12} />
                <YAxis
                  type="category"
                  dataKey="theme"
                  width={110}
                  stroke="#64748b"
                  fontSize={12}
                />
                <Tooltip
                  cursor={{ fill: "rgba(148,163,184,0.12)" }}
                  contentStyle={{ borderRadius: 8, fontSize: 13, border: "1px solid #e2e8f0" }}
                />
                <Bar dataKey="count" radius={[0, 4, 4, 0]} cursor="pointer">
                  {data.map((d) => (
                    <Cell key={d.theme} fill={d.fill} onClick={() => drill(d.theme)} />
                  ))}
                </Bar>
              </BarChart>
            ) : (
              <Treemap
                data={data.map((d) => ({ name: d.theme, size: d.count, fill: d.fill }))}
                dataKey="size"
                stroke="#fff"
                content={<TreemapCell onClick={drill} />}
              />
            )}
          </ResponsiveContainer>
        </div>
        <p className="mt-3 text-xs text-muted-foreground">
          Click any theme to see its underlying feedback items.
        </p>
      </CardContent>
    </Card>
  );
}

// Custom treemap cell so we can color + make tiles clickable for drill-down.
interface TreemapCellProps {
  x?: number;
  y?: number;
  width?: number;
  height?: number;
  name?: string;
  fill?: string;
  onClick: (theme: Theme) => void;
}

function TreemapCell({ x = 0, y = 0, width = 0, height = 0, name, fill, onClick }: TreemapCellProps) {
  if (!name) return null;
  return (
    <g style={{ cursor: "pointer" }} onClick={() => onClick(name as Theme)}>
      <rect x={x} y={y} width={width} height={height} fill={fill} stroke="#fff" />
      {width > 60 && height > 24 && (
        <text x={x + 6} y={y + 18} fill="#fff" fontSize={12} fontWeight={600}>
          {name}
        </text>
      )}
    </g>
  );
}
