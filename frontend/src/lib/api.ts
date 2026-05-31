// API client. Talks to the FastAPI backend (Phase 2). If the backend is
// unreachable, it transparently falls back to the in-memory mock so the UI still
// runs standalone (the original Phase-1 demo). The backend's JSON is already
// camelCase, matching these return types exactly.

import {
  BRIEF,
  CLUSTERS,
  CONNECTIONS,
  FEEDBACK,
} from "./mockData";
import type {
  Brief,
  Cluster,
  FeedbackItem,
  SourceConnection,
  Theme,
} from "./types";

const BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api";

// Per-call fallback (NO sticky flag): each read tries the backend and only that
// call degrades to mock if it fails. A temporary backend restart must not poison
// the whole session — the next call picks the backend back up automatically.
async function get<T>(path: string, fallback: () => T | Promise<T>): Promise<T> {
  try {
    const res = await fetch(`${BASE}${path}`);
    if (!res.ok) throw new Error(`${res.status}`);
    return (await res.json()) as T;
  } catch {
    if (typeof console !== "undefined") {
      console.warn(`[FeedbackIQ] backend unreachable at ${BASE}${path} — using mock data for this call`);
    }
    return fallback();
  }
}

export const api = {
  getFeedback(): Promise<FeedbackItem[]> {
    return get("/feedback", () => FEEDBACK);
  },

  getFeedbackByTheme(theme: Theme): Promise<FeedbackItem[]> {
    return get(`/feedback?theme=${encodeURIComponent(theme)}`, () =>
      FEEDBACK.filter((f) => f.primaryTheme === theme || f.secondaryThemes.includes(theme))
    );
  },

  getClusters(): Promise<Cluster[]> {
    return get("/clusters", () => CLUSTERS);
  },

  getLatestBrief(): Promise<Brief> {
    return get("/brief/latest", () => BRIEF);
  },

  getConnections(): Promise<SourceConnection[]> {
    return get("/connections", () => CONNECTIONS);
  },

  search(query: string): Promise<FeedbackItem[]> {
    const q = query.trim();
    if (!q) return Promise.resolve([]);
    return get(`/search?q=${encodeURIComponent(q)}`, () =>
      FEEDBACK.filter(
        (f) =>
          f.text.toLowerCase().includes(q.toLowerCase()) ||
          f.primaryTheme.toLowerCase().includes(q.toLowerCase()) ||
          f.productArea.toLowerCase().includes(q.toLowerCase())
      ).slice(0, 5)
    );
  },

  // FR-06 manual trigger — start a background regeneration (non-blocking).
  // Throws on failure (no silent mock) so the UI shows a real error if the
  // backend is down, instead of pretending it regenerated.
  async startRegeneration(): Promise<{ running: boolean }> {
    const res = await fetch(`${BASE}/brief/generate`, { method: "POST" }).catch(() => {
      throw new Error("Backend not reachable — is uvicorn running on :8000?");
    });
    if (!res.ok) throw new Error(`Regenerate failed (${res.status})`);
    return (await res.json()) as { running: boolean };
  },

  // Poll the background job's status. Keys are snake_case (raw status dict).
  async regenStatus(): Promise<{ running: boolean; error: string | null }> {
    const res = await fetch(`${BASE}/brief/status`).catch(() => {
      throw new Error("Backend not reachable while polling status.");
    });
    if (!res.ok) throw new Error(`Status check failed (${res.status})`);
    return (await res.json()) as { running: boolean; error: string | null };
  },

  // FR-01 CSV upload.
  async uploadCsv(file: File): Promise<{ accepted: number; fileName: string }> {
    const form = new FormData();
    form.append("file", file);
    const res = await fetch(`${BASE}/upload`, { method: "POST", body: form });
    if (!res.ok) {
      const detail = await res.json().catch(() => ({ detail: "Upload failed" }));
      throw new Error(detail.detail ?? "Upload failed");
    }
    return (await res.json()) as { accepted: number; fileName: string };
  },
};
