"""
Configuration module — loads environment variables and validates them.
"""

import os
import sys
from dotenv import load_dotenv

# Load .env file from project root
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))


def _require(var_name: str) -> str:
    """Get a required environment variable or exit with an error."""
    value = os.getenv(var_name)
    if not value:
        print(f"❌ Missing required environment variable: {var_name}")
        print(f"   Copy .env.example to .env and fill in your values.")
        sys.exit(1)
    return value


# ── Slack credentials ──────────────────────────────────────────────
SLACK_BOT_TOKEN = _require("SLACK_BOT_TOKEN")
SLACK_SIGNING_SECRET = _require("SLACK_SIGNING_SECRET")
SLACK_APP_TOKEN = _require("SLACK_APP_TOKEN")

# ── Database ───────────────────────────────────────────────────────
DATABASE_URL = _require("DATABASE_URL")

# ── OpenRouter (OpenAI-compatible) ─────────────────────────────
OPENROUTER_API_KEY = _require("OPENROUTER_API_KEY")
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# ── App settings ───────────────────────────────────────────────────
MAX_DISPLAY_ROWS = 10          # Max rows to show in Slack reply
CACHE_TTL_SECONDS = 300                                    # 5 minute cache TTL
LLM_MODEL = "arcee-ai/trinity-large-preview:free"           # Free model via OpenRouter
