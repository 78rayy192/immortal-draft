"""JSON-хранилище warn-ов. Fallback, если API недоступен."""
import json
import logging
from pathlib import Path
from threading import Lock
from typing import Any

log = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_DIR.mkdir(exist_ok=True)
WARN_FILE = DATA_DIR / "warnings.json"

_lock = Lock()


def _load() -> dict[str, Any]:
    if not WARN_FILE.exists():
        return {}
    try:
        with WARN_FILE.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError) as exc:
        log.error("warnings.json повреждён: %s", exc)
        return {}


def _save(data: dict[str, Any]) -> None:
    tmp = WARN_FILE.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    tmp.replace(WARN_FILE)


def add_warning(guild_id: int, user_id: int, moderator_id: int, reason: str) -> int:
    with _lock:
        data = _load()
        g = data.setdefault(str(guild_id), {})
        u = g.setdefault(str(user_id), [])
        u.append({"moderator_id": moderator_id, "reason": reason})
        _save(data)
        return len(u)


def list_warnings(guild_id: int, user_id: int, limit: int = 10) -> list[dict[str, Any]]:
    with _lock:
        items = _load().get(str(guild_id), {}).get(str(user_id), [])
        return items[-limit:]