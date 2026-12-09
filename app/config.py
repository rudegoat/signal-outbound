import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"
EVAL_DIR = ROOT / "eval"
FIXTURES_DIR = ROOT / "fixtures"
OUT_DIR = Path(os.getenv("OUT_DIR", ROOT / "out"))

MOCK = os.getenv("MOCK", "false").strip().lower() in {"1", "true", "yes"}
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
MODEL = os.getenv("MODEL", "claude-haiku-4-5-20251001")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")
HTTP_TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "30"))
# Swagger, ReDoc, and openapi.json stay off unless this is set (the deployed demo leaves it unset).
ENABLE_DOCS = os.getenv("ENABLE_DOCS", "").strip().lower() in {"1", "true", "yes"}
