"""Test setup — point storage at throwaway dirs BEFORE app config is imported,
so tests never touch real data."""
from __future__ import annotations

import os
import shutil

os.environ["DATABASE_URL"] = "sqlite:///./data/test.db"
os.environ["CHROMA_DIR"] = "./data/test_chroma"
# Force fully-offline, hermetic tests regardless of what's in .env (env vars take
# precedence over .env in pydantic-settings). Without this, a real token in .env
# would make the suite hit live Gemini/Slack.
os.environ["GEMINI_API_KEY"] = ""
os.environ["SLACK_BOT_TOKEN"] = ""
os.environ["SLACK_TEAM_ID"] = ""
os.environ["GDRIVE_CREDENTIALS_PATH"] = ""

# Clean slate each session so persisted state (and embedding dimension) can't
# leak between runs.
for _path in ("./data/test_chroma", "./data/test.db"):
    shutil.rmtree(_path, ignore_errors=True)
    if os.path.isfile(_path):
        os.remove(_path)
