"""HTTP-клиент к FastAPI. Внутренние роуты требуют X-Internal-Key."""
import logging
from typing import Any

import httpx

from bot.config import settings

log = logging.getLogger(__name__)


class APIClient:
    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = (base_url or settings.API_BASE_URL).rstrip("/")
        self._headers = {"X-Internal-Key": settings.INTERNAL_API_KEY}

    async def _request(self, method: str, path: str, **kwargs) -> dict | None:
        """Возвращает JSON или None при ошибке (включая 401)."""
        url = f"{self.base_url}{path}"
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.request(
                    method, url, headers=self._headers, **kwargs
                )
                if resp.status_code == 401:
                    log.error(
                        "401 на %s %s — проверь INTERNAL_API_KEY в .env",
                        method, path,
                    )
                    return None
                resp.raise_for_status()
                return resp.json() if resp.content else {}
        except httpx.HTTPError as exc:
            log.warning("API %s %s FAIL: %s", method, path, exc)
            return None

    # ---------- heartbeat ----------
    async def send_heartbeat(self, *, guild_count: int, latency_ms: float) -> bool:
        ok = await self._request(
            "POST", "/api/internal/heartbeat",
            json={
                "status": "online",
                "guild_count": guild_count,
                "latency_ms": round(latency_ms, 2),
            },
        ) is not None
        if ok:
            log.info("Heartbeat OK")
        return ok

    # ---------- гильдии ----------
    async def sync_guilds(self, guilds: list[dict[str, Any]]) -> bool:
        ok = await self._request(
            "POST", "/api/internal/guilds/sync",
            json={"guilds": guilds},
        ) is not None
        if ok:
            log.info("sync_guilds OK (%d)", len(guilds))
        return ok

    # ---------- warn-ы в API ----------
    async def create_warning(
        self,
        *,
        guild_id: int,
        user_id: int,
        user_name: str,
        moderator_id: int,
        reason: str,
    ) -> dict | None:
        """POST /api/internal/warnings → {"id": N, "total": M}"""
        return await self._request(
            "POST", "/api/internal/warnings",
            json={
                "guild_id": str(guild_id),
                "user_id": str(user_id),
                "user_name": user_name,
                "moderator_id": str(moderator_id),
                "reason": reason,
            },
        )

    async def list_warnings(self, guild_id: int, user_id: int) -> list[dict] | None:
        """GET /api/guilds/{guild_id}/warnings?user_id=456"""
        result = await self._request(
            "GET",
            f"/api/guilds/{guild_id}/warnings?user_id={user_id}",
        )
        if result is None:
            return None
        # ожидаем либо {"items": [...]}, либо просто список
        if isinstance(result, list):
            return result
        return result.get("items", [])

    # ---------- настройки гильдии ----------
    async def fetch_settings(self, guild_id: int) -> dict[str, Any] | None:
        """GET /api/guilds/{guild_id}/settings — тот же роут, что у сайта."""
        return await self._request("GET", f"/api/guilds/{guild_id}/settings")