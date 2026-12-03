"""Конфигурация бота. .env читается из корня репозитория."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT / ".env"

if ENV_PATH.exists():
    load_dotenv(ENV_PATH)


def _get(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name, default)
    if value is None:
        return None
    value = value.strip()
    return value or None


DISCORD_TOKEN = _get("DISCORD_TOKEN")
API_BASE_URL = _get("API_BASE_URL", "http://127.0.0.1:8000")
INTERNAL_API_KEY = _get("INTERNAL_API_KEY")
HEARTBEAT_INTERVAL_SEC = int(_get("HEARTBEAT_INTERVAL_SEC", "20") or 20)
HTTP_TIMEOUT_SEC = 5.0

if not DISCORD_TOKEN:
    raise RuntimeError(
        f"DISCORD_TOKEN=MTU0NDcxNTYzNzQ3NjA0MDg3OA.GkBsfF.84NVSo2Ar1CcpkPm3iC9e-sXRhko89OQNvwcUE)."
    )