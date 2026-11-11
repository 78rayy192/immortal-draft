import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from api.config import DATABASE_PATH

DEFAULT_SETTINGS = {
    "moderation_enabled": False,
    "welcome_enabled": False,
    "welcome_channel_id": None,
    "welcome_message": "Добро пожаловать на сервер, {user}!",
    "log_channel_id": None,
}


def _now() -> str:
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0).isoformat()


@contextmanager
def connection():
    db_path = Path(DATABASE_PATH)
    if str(db_path) != ":memory:":
        db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS guild_settings (
                guild_id TEXT PRIMARY KEY,
                moderation_enabled INTEGER NOT NULL DEFAULT 0,
                welcome_enabled INTEGER NOT NULL DEFAULT 0,
                welcome_channel_id TEXT NULL,
                welcome_message TEXT NOT NULL DEFAULT 'Добро пожаловать на сервер, {user}!',
                log_channel_id TEXT NULL,
                updated_at TEXT NULL
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id TEXT NOT NULL,
                action TEXT NOT NULL,
                details TEXT NOT NULL,
                actor TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_audit_guild_created
            ON audit_logs(guild_id, id DESC);
        """)


def get_settings(guild_id: str) -> dict[str, Any]:
    with connection() as conn:
        row = conn.execute(
            "SELECT * FROM guild_settings WHERE guild_id = ?", (guild_id,)
        ).fetchone()
    if row is None:
        return {"guild_id": guild_id, **DEFAULT_SETTINGS, "updated_at": None}
    result = dict(row)
    result["moderation_enabled"] = bool(result["moderation_enabled"])
    result["welcome_enabled"] = bool(result["welcome_enabled"])
    return result


def save_settings(guild_id: str, values: dict[str, Any]) -> dict[str, Any]:
    old = get_settings(guild_id)
    changed = [
        (key, old[key], values[key])
        for key in DEFAULT_SETTINGS
        if old[key] != values[key]
    ]
    updated_at = _now()
    with connection() as conn:
        conn.execute("""
            INSERT INTO guild_settings (
                guild_id, moderation_enabled, welcome_enabled,
                welcome_channel_id, welcome_message, log_channel_id, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(guild_id) DO UPDATE SET
                moderation_enabled=excluded.moderation_enabled,
                welcome_enabled=excluded.welcome_enabled,
                welcome_channel_id=excluded.welcome_channel_id,
                welcome_message=excluded.welcome_message,
                log_channel_id=excluded.log_channel_id,
                updated_at=excluded.updated_at
        """, (
            guild_id,
            int(values["moderation_enabled"]),
            int(values["welcome_enabled"]),
            values["welcome_channel_id"],
            values["welcome_message"],
            values["log_channel_id"],
            updated_at,
        ))
        for key, before, after in changed:
            conn.execute("""
                INSERT INTO audit_logs (guild_id, action, details, actor, created_at)
                VALUES (?, 'settings.updated', ?, 'dashboard', ?)
            """, (guild_id, f"{key}: {before!r} → {after!r}", updated_at))
    return {"guild_id": guild_id, **values, "updated_at": updated_at}


def add_audit_entry(
    guild_id: str, action: str, details: str, actor: str = "system"
) -> dict[str, Any]:
    """Shared audit writer; use action='warning.created' for warning events."""
    created_at = _now()
    with connection() as conn:
        cursor = conn.execute("""
            INSERT INTO audit_logs (guild_id, action, details, actor, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (guild_id, action, details, actor, created_at))
        entry_id = cursor.lastrowid
    return {
        "id": entry_id,
        "action": action,
        "details": details,
        "actor": actor,
        "created_at": created_at,
    }


def get_audit(guild_id: str, limit: int = 20) -> list[dict[str, Any]]:
    with connection() as conn:
        rows = conn.execute("""
            SELECT id, action, details, actor, created_at
            FROM audit_logs
            WHERE guild_id = ?
            ORDER BY id DESC
            LIMIT ?
        """, (guild_id, limit)).fetchall()
    return [dict(row) for row in rows]
