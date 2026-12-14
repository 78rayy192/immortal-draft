"""Точка входа. Только поднимает клиента, вешает cogs и heartbeat."""
from __future__ import annotations

import math
import logging

import discord
from discord.ext import commands, tasks

from bot import api_client, config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("bot")

COGS = (
    "bot.cogs.sync",
    "bot.cogs.moderation",
    "bot.cogs.welcome",
    "bot.cogs.tickets",
)


class ImmortalBot(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.guilds = True
        intents.members = True
        intents.message_content = False
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self) -> None:
        for cog in COGS:
            await self.load_extension(cog)
            logger.info("Загружен cog: %s", cog)
        await self.tree.sync()
        self.heartbeat_loop.start()

    async def on_ready(self) -> None:
        logger.info("Logged in as %s (id=%s)", self.user, self.user.id)

    @tasks.loop(seconds=config.HEARTBEAT_INTERVAL_SEC)
    async def heartbeat_loop(self) -> None:
        latency_ms = None
        if self.latency is not None and math.isfinite(self.latency):
            latency_ms = round(self.latency * 1000, 1)
        ok = await api_client.send_heartbeat(
            status="online",
            guild_count=len(self.guilds),
            latency_ms=latency_ms,
        )
        if not ok:
            logger.warning("Heartbeat не доставлен")

    @heartbeat_loop.before_loop
    async def _before_heartbeat(self) -> None:
        await self.wait_until_ready()


def main() -> None:
    if not config.DISCORD_TOKEN or not config.INTERNAL_API_KEY:
        raise RuntimeError("Укажи DISCORD_TOKEN и INTERNAL_API_KEY в корневом .env")
    bot = ImmortalBot()
    try:
        bot.run(config.DISCORD_TOKEN)
    except KeyboardInterrupt:
        logger.info("Остановка по Ctrl+C")


if __name__ == "__main__":
    main()
