# FeedbackIQ — Frontend

React + Vite + TypeScript + Tailwind dashboard for FeedbackIQ.

## Run

```bash
npm install
npm run dev        # http://localhost:5173
```

It talks to the backend API (default `http://localhost:8000`). If the backend
isn't running, it falls back to built-in sample data so the UI still renders.

## Commands

```bash
npm run build      # type-check + production build
npm run typecheck  # types only
npm test           # vitest
```

## Structure

- `src/pages/` — Dashboard, FeedbackList, BriefView, Settings
- `src/components/` — layout + feature components (`ui/` = base components)
- `src/lib/` — API client (`api.ts`), types, sample data, helpers

Set `VITE_API_URL` to point at a non-default backend URL.
