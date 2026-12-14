"""Единая точка HTTP-запросов бота к API. Все запросы с X-Internal-Key."""
from __future__ import annotations

import logging
from typing import Any

import httpx

from bot import config

logger = logging.getLogger(__name__)

_HEADERS = {"X-Internal-Key": config.INTERNAL_API_KEY or ""}


async def _request(method: str, path: str, json: Any | None = None) -> Any | None:
    url = f"{config.API_BASE_URL.rstrip('/')}{path}"
    try:
        async with httpx.AsyncClient(timeout=config.HTTP_TIMEOUT_SEC) as client:
            resp = await client.request(method, url, json=json, headers=_HEADERS)
    except httpx.HTTPError as exc:
        logger.warning("API недоступен: %s %s — %s", method, path, exc)
        return None

    if resp.status_code == 401:
        logger.warning(
            "API вернул 401 на %s %s. Проверь INTERNAL_API_KEY.", method, path
        )
        return None
    if resp.status_code >= 400:
        logger.warning(
            "API вернул %s на %s %s: %s",
            resp.status_code, method, path, resp.text[:300],
        )
        return None
    if resp.status_code == 204 or not resp.content:
        return {}
    try:
        return resp.json()
    except ValueError:
        logger.warning("API вернул не-JSON на %s %s", method, path)
        return None


# --- heartbeat / status ---

async def health() -> bool:
    data = await _request("GET", "/api/health")
    return bool(data and data.get("ok"))


async def send_heartbeat(status: str, guild_count: int, latency_ms: float | None) -> bool:
    return await _request(
        "POST",
        "/api/internal/heartbeat",
        {"status": status, "guild_count": guild_count, "latency_ms": latency_ms},
    ) is not None


# --- guilds / settings ---

async def sync_guilds(guilds: list[dict]) -> bool:
    return await _request("POST", "/api/internal/guilds/sync", {"guilds": guilds}) is not None


async def get_settings(guild_id: str) -> dict | None:
    return await _request("GET", f"/api/internal/guilds/{guild_id}/settings")


async def get_warnings(guild_id: str, user_id: str) -> list | None:
    return await _request(
        "GET", f"/api/internal/guilds/{guild_id}/warnings?user_id={user_id}"
    )

# --- warnings / events ---

async def create_warning(payload: dict) -> dict | None:
    return await _request("POST", "/api/internal/warnings", payload)


async def create_event(payload: dict) -> bool:
    return await _request("POST", "/api/internal/events", payload) is not None


# --- members ---

async def sync_members(guild_id: str, members: list[dict]) -> bool:
    return await _request(
        "POST", "/api/internal/members/sync", {"guild_id": guild_id, "members": members}
    ) is not None


async def member_join(payload: dict) -> bool:
    return await _request("POST", "/api/internal/members/join", payload) is not None


async def member_leave(guild_id: str, user_id: str) -> bool:
    return await _request(
        "POST", "/api/internal/members/leave", {"guild_id": guild_id, "user_id": user_id}
    ) is not None


# --- tickets ---

async def create_ticket(payload: dict) -> dict | None:
    return await _request("POST", "/api/internal/tickets", payload)


async def close_ticket_internal(ticket_id: int, guild_id: str, closed_by: str) -> dict | None:
    return await _request(
        "POST",
        f"/api/internal/tickets/{ticket_id}/close",
        {"guild_id": guild_id, "closed_by": closed_by},
    )


async def pending_tickets() -> list | None:
    return await _request("GET", "/api/internal/tickets/pending")


async def ack_ticket(ticket_id: int, guild_id: str) -> bool:
    return await _request(
        "POST", f"/api/internal/tickets/{ticket_id}/acked", {"guild_id": guild_id}
    ) is not None
