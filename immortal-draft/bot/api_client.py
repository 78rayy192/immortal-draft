#bot/api_client.py
"""HTTP-клиент к FastAPI для heartbeat."""
import logging

import httpx

from bot.config import settings

log = logging.getLogger(__name__)


class APIClient:
    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = (base_url or settings.API_BASE_URL).rstrip("/")

    async def send_heartbeat(self, *, guild_count: int, latency_ms: float) -> bool:
        """Отправить heartbeat в API. Возвращает True при успехе."""
        payload = {
            "status": "online",
            "guild_count": guild_count,
            "latency_ms": round(latency_ms, 2),
        }
        url = f"{self.base_url}/api/heartbeat"
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                log.info("Heartbeat OK → %s", url)
                return True
        except httpx.HTTPError as exc:
            log.warning("Heartbeat FAIL → %s: %s", url, exc)
            return False