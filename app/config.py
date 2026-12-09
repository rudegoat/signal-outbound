import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"
EVAL_DIR = ROOT / "eval"
FIXTURES_DIR = ROOT / "fixtures"
OUT_DIR = Path(os.getenv("OUT_DIR", ROOT / "out"))

def _flag(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in {"1", "true", "yes"}


def _int_env(name: str, default: int, *, low: int, high: int) -> int:
    """Parse an int env var and clamp it. A bad or huge value cannot raise the ceiling."""
    raw = os.getenv(name, "").strip()
    if not raw:
        value = default
    else:
        try:
            value = int(raw)
        except ValueError:
            value = default
    return max(low, min(value, high))


MOCK = _flag("MOCK")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
MODEL = os.getenv("MODEL", "claude-haiku-4-5-20251001")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")
HTTP_TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "30"))
# Swagger, ReDoc, and openapi.json stay off unless this is set (the deployed demo leaves it unset).
ENABLE_DOCS = _flag("ENABLE_DOCS")
# CRM, Slack, and email stay off unless the owner opts in. This repo has no such client.
ENABLE_WRITES = _flag("ENABLE_WRITES")
# Live runs: per IP per hour, and a daily cap shared by every visitor.
DEMO_RATE_PER_HOUR = _int_env("DEMO_RATE_PER_HOUR", 5, low=1, high=100)
DEMO_DAILY_CAP = _int_env("DEMO_DAILY_CAP", 40, low=1, high=1000)
# Completion size. Env may lower it; it cannot go above 1024.
MAX_OUTPUT_TOKENS = _int_env("MAX_OUTPUT_TOKENS", 800, low=64, high=1024)
MAX_REQUEST_BYTES = _int_env("MAX_REQUEST_BYTES", 16384, low=1024, high=65536)
UPSTASH_REDIS_REST_URL = os.getenv("UPSTASH_REDIS_REST_URL", "").strip()
UPSTASH_REDIS_REST_TOKEN = os.getenv("UPSTASH_REDIS_REST_TOKEN", "").strip()
