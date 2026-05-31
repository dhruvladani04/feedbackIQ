"""FastAPI entrypoint. `uvicorn app.main:app --reload`."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.services.brief import ensure_seeded


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Seed the dashboard on first boot so the UI isn't empty (POC convenience).
    ensure_seeded()
    yield


app = FastAPI(title="FeedbackIQ API", version="0.1.0", lifespan=lifespan)

# CORS for the Vite dev server. Allow any localhost/127.0.0.1 port — Vite bumps to
# 5174+ when 5173 is taken, and a fixed origin list silently blocks those tabs
# (requests still 200 in server logs, but the browser rejects the response).
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
