import { NavLink } from "react-router-dom";
import { useEffect, useState } from "react";
import {
  LayoutDashboard,
  ListChecks,
  FileText,
  Settings,
  Sparkles,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { api } from "@/lib/api";
import type { ConnectionState, SourceConnection } from "@/lib/types";

const NAV = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/feedback", label: "Feedback", icon: ListChecks, end: false },
  { to: "/brief", label: "Weekly Brief", icon: FileText, end: false },
  { to: "/settings", label: "Settings", icon: Settings, end: false },
];

// POC-UI: connection status dot (green/yellow/red) — see ui-decisions.md (Connection status indicator)
const DOT: Record<ConnectionState, string> = {
  connected: "bg-emerald-400",
  reconnect: "bg-amber-400",
  error: "bg-red-400",
  disconnected: "bg-slate-500",
};
const DOT_LABEL: Record<ConnectionState, string> = {
  connected: "Connected",
  reconnect: "Reconnect needed",
  error: "Error",
  disconnected: "Disconnected",
};

export function Sidebar() {
  const [connections, setConnections] = useState<SourceConnection[]>([]);

  useEffect(() => {
    api.getConnections().then(setConnections);
  }, []);

  return (
    // POC-UI: dark sidebar + light content — see ui-decisions.md (Overall visual language)
    <aside className="flex h-screen w-60 flex-col bg-sidebar text-sidebar-foreground">
      <div className="flex items-center gap-2 px-5 py-5">
        <div className="flex h-8 w-8 items-center justify-center rounded-md bg-primary">
          <Sparkles className="h-4 w-4 text-primary-foreground" />
        </div>
        <span className="text-base font-semibold">FeedbackIQ</span>
      </div>

      <nav className="flex-1 space-y-1 px-3 py-2">
        {NAV.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                isActive
                  ? "bg-sidebar-accent text-white"
                  : "text-sidebar-muted hover:bg-sidebar-accent/60 hover:text-white"
              )
            }
          >
            <Icon className="h-4 w-4" />
            {label}
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-white/10 px-4 py-4">
        <p className="mb-2 text-xs font-medium uppercase tracking-wide text-sidebar-muted">
          Sources
        </p>
        <ul className="space-y-2">
          {connections.map((c) => (
            <li key={c.kind} className="flex items-center gap-2 text-sm">
              <span
                className={cn("h-2 w-2 shrink-0 rounded-full", DOT[c.state])}
                title={DOT_LABEL[c.state]}
                aria-label={`${c.label}: ${DOT_LABEL[c.state]}`}
              />
              <span className="text-sidebar-foreground">{c.label}</span>
            </li>
          ))}
        </ul>
      </div>
    </aside>
  );
}
