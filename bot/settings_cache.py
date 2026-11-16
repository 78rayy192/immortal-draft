"""Кэш настроек гильдий из API + деградация при недоступном API."""
import logging
import time
from typing import Any

from bot.api_client import APIClient
from bot.config import settings

log = logging.getLogger(__name__)

DEFAULT_SETTINGS: dict[str, Any] = {
    "moderation_enabled": False,
    "welcome_enabled": False,
    "welcome_message": "Добро пожаловать, {user}!",
    "welcome_channel_id": None,
}


class SettingsCache:
    def __init__(self, api: APIClient) -> None:
        self.api = api
        self._data: dict[int, dict[str, Any]] = {}
        self._last_fetch: dict[int, float] = {}
        self._api_down: bool = False

    @property
    def api_down(self) -> bool:
        return self._api_down

    async def get(self, guild_id: int) -> dict[str, Any]:
        now = time.time()
        last = self._last_fetch.get(guild_id, 0)
        if guild_id in self._data and now - last < settings.SETTINGS_REFRESH_SEC:
            return self._data[guild_id]

        remote = await self.api.fetch_settings(guild_id)
        if remote is None:
            if not self._api_down:
                log.warning("API недоступен, использую дефолтные настройки")
            self._api_down = True
            self._data.setdefault(guild_id, dict(DEFAULT_SETTINGS))
            return self._data[guild_id]

        self._api_down = False
        merged = {**DEFAULT_SETTINGS, **remote}
        self._data[guild_id] = merged
        self._last_fetch[guild_id] = now
        return merged

    def invalidate(self, guild_id: int | None = None) -> None:
        if guild_id is None:
            self._data.clear()
            self._last_fetch.clear()
        else:
            self._data.pop(guild_id, None)
            self._last_fetch.pop(guild_id, None)