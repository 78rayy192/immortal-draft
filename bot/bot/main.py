#bot/main.py
"""Immortal Draft · Discord-бот (Backend #3).

Запуск:  python -m bot.main
"""
import asyncio
import logging
import time

import discord
from discord import app_commands
from discord.ext import tasks

from bot.api_client import APIClient
from bot.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("bot")


class ImmortalBot(discord.Client):
    def __init__(self) -> None:
        # Нужны intents для slash-команд и подсчёта гильдий
        intents = discord.Intents.default()
        intents.guilds = True
        super().__init__(intents=intents)

        self.tree = app_commands.CommandTree(self)
        self.api = APIClient()
        self._started_at: float = time.time()

    # ---------- жизненный цикл ----------
    async def setup_hook(self) -> None:
        self._register_commands()
        # синхронизация slash-команд с Discord
        try:
            synced = await self.tree.sync()
            log.info("Синхронизировано slash-команд: %d", len(synced))
        except discord.HTTPException as exc:
            log.error("Не удалось синхронизировать команды: %s", exc)

        self.heartbeat_loop.start()

    async def on_ready(self) -> None:
        log.info("Logged in as %s (id=%s)", self.user, self.user.id)
        log.info("Гильдий: %d", len(self.guilds))

    async def close(self) -> None:
        self.heartbeat_loop.cancel()
        await super().close()

    # ---------- slash-команды ----------
    def _register_commands(self) -> None:
        @self.tree.command(name="ping", description="Проверка отклика бота")
        async def ping(interaction: discord.Interaction) -> None:
            latency_ms = self.latency * 1000
            await interaction.response.send_message(
                f"🏓 Pong! `{latency_ms:.0f} ms`"
            )

        @self.tree.command(name="status", description="Статус бота и API")
        async def status(interaction: discord.Interaction) -> None:
            uptime = int(time.time() - self._started_at)
            embed = discord.Embed(
                title="Immortal Draft · статус",
                color=discord.Color.green(),
            )
            embed.add_field(name="Bot", value="🟢 online", inline=True)
            embed.add_field(name="Guilds", value=str(len(self.guilds)), inline=True)
            embed.add_field(name="Latency", value=f"{self.latency * 1000:.0f} ms", inline=True)
            embed.add_field(name="Uptime", value=f"{uptime} s", inline=True)
            embed.add_field(
                name="API",
                value=f"`{self.api.base_url}`",
                inline=False,
            )
            await interaction.response.send_message(embed=embed)

    # ---------- heartbeat ----------
    @tasks.loop(seconds=settings.HEARTBEAT_INTERVAL_SEC)
    async def heartbeat_loop(self) -> None:
        await self.api.send_heartbeat(
            guild_count=len(self.guilds),
            latency_ms=self.latency * 1000,
        )

    @heartbeat_loop.before_loop
    async def _before_heartbeat(self) -> None:
        await self.wait_until_ready()


def main() -> None:
    settings.validate()
    bot = ImmortalBot()
    try:
        bot.run(settings.DISCORD_TOKEN, log_handler=None)
    except discord.LoginFailure:
        log.error("Неверный DISCORD_TOKEN. Проверь локальный .env.")
        raise


if __name__ == "__main__":
    main()