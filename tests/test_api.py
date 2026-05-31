"""API smoke tests via FastAPI TestClient — confirms the contract the frontend
consumes. Startup seeds the pipeline, so endpoints return real synthesized data."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:  # triggers lifespan → ensure_seeded()
        yield c


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_feedback_endpoint_returns_camelcase_items(client):
    r = client.get("/api/feedback")
    assert r.status_code == 200
    items = r.json()
    assert len(items) >= 30
    sample = items[0]
    # camelCase keys matching frontend/src/lib/types.ts
    for key in ("primaryTheme", "secondaryThemes", "sourceLabel", "productArea"):
        assert key in sample


def test_brief_latest_shape(client):
    r = client.get("/api/brief/latest")
    assert r.status_code == 200
    brief = r.json()
    assert "executiveSummary" in brief and "themes" in brief
    assert brief["itemsProcessed"] >= 30
    assert 0 < len(brief["themes"]) <= 5


def test_feedback_theme_filter(client):
    r = client.get("/api/feedback", params={"theme": "Performance"})
    assert r.status_code == 200
    for it in r.json():
        assert it["primaryTheme"] == "Performance" or "Performance" in it["secondaryThemes"]


def test_search_returns_results(client):
    r = client.get("/api/search", params={"q": "dashboard slow load"})
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_connections_endpoint(client):
    r = client.get("/api/connections")
    kinds = {c["kind"] for c in r.json()}
    assert {"slack", "drive", "csv"}.issubset(kinds)


def test_regenerate_is_async_and_completes(client):
    import time

    r = client.post("/api/brief/generate")
    assert r.status_code == 200
    assert "running" in r.json()

    # Poll the background job to completion (offline pipeline is fast).
    status = {"running": True}
    for _ in range(40):
        status = client.get("/api/brief/status").json()
        if not status["running"]:
            break
        time.sleep(0.5)
    assert status["running"] is False
    assert status["error"] is None


def test_csv_upload_validates_and_accepts(client):
    good = b"date,source,text,rating\n2026-05-26,csv,The export keeps timing out badly,2\n"
    r = client.post("/api/upload", files={"file": ("t.csv", good, "text/csv")})
    assert r.status_code == 200
    assert r.json()["accepted"] == 1

    bad = b"foo,bar\n1,2\n"
    r2 = client.post("/api/upload", files={"file": ("bad.csv", bad, "text/csv")})
    assert r2.status_code == 400
