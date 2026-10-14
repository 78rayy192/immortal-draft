"""Immortal Draft · Discord-бот · ветка feat/vladc-warn-welcome.

Запуск: python -m bot.main  (из корня репозитория)
"""
import logging
import time

import discord
from discord import app_commands
from discord.ext import tasks

from bot import storage
from bot.api_client import APIClient
from bot.config import settings
from bot.settings_cache import SettingsCache

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("bot")

API_DOWN_HINT = "API недоступен, попробуй позже"


class ImmortalBot(discord.Client):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.guilds = True
        intents.members = True  # Server Members Intent в Developer Portal
        super().__init__(intents=intents)

        self.tree = app_commands.CommandTree(self)
        self.api = APIClient()
        self.cache = SettingsCache(self.api)
        self._started_at = time.time()

    # ---------- жизненный цикл ----------
    async def setup_hook(self) -> None:
        self._register_commands()
        try:
            synced = await self.tree.sync()
            log.info("Синхронизировано slash-команд: %d", len(synced))
        except discord.HTTPException as exc:
            log.error("sync команд упал: %s", exc)
        self.heartbeat_loop.start()

    async def on_ready(self) -> None:
        log.info("Logged in as %s (id=%s)", self.user, self.user.id)
        await self._sync_guilds()

    async def close(self) -> None:
        self.heartbeat_loop.cancel()
        await super().close()

    # ---------- синхронизация гильдий (только add/update) ----------
    async def _sync_guilds(self) -> None:
        guilds = [
            {"id": str(g.id), "name": g.name, "member_count": g.member_count}
            for g in self.guilds
        ]
        await self.api.sync_guilds(guilds)

    async def on_guild_join(self, guild: discord.Guild) -> None:
        log.info("Добавлен на сервер: %s (%s)", guild.name, guild.id)
        await self._sync_guilds()

    async def on_guild_remove(self, guild: discord.Guild) -> None:
        # синк только добавляет/обновляет — просто инвалидируем кэш
        log.info("Удалён с сервера: %s (%s)", guild.name, guild.id)
        self.cache.invalidate(guild.id)

    # ---------- приветствие ----------
    async def on_member_join(self, member: discord.Member) -> None:
        s = await self.cache.get(member.guild.id)
        if not s.get("welcome_enabled"):
            return
        channel_id = s.get("welcome_channel_id")
        if not channel_id:
            return
        channel = member.guild.get_channel(int(channel_id))
        if not isinstance(channel, discord.TextChannel):
            return
        text = (s.get("welcome_message") or "Добро пожаловать, {user}!").format(
            user=member.mention
        )
        try:
            await channel.send(text)
        except discord.Forbidden:
            log.warning("Нет прав писать в #%s", channel.name)

    # ---------- slash-команды ----------
    def _register_commands(self) -> None:

        @self.tree.command(name="ping", description="Проверка отклика бота")
        async def ping(interaction: discord.Interaction) -> None:
            await interaction.response.send_message(
                f"🏓 Pong! `{self.latency * 1000:.0f} ms`"
            )

        @self.tree.command(name="status", description="Статус бота и API")
        async def status(interaction: discord.Interaction) -> None:
            api_state = "🔴 недоступен" if self.cache.api_down else "🟢 online"
            embed = discord.Embed(title="Immortal Draft · статус",
                                  color=discord.Color.green())
            embed.add_field(name="Bot", value="🟢 online", inline=True)
            embed.add_field(name="Guilds", value=str(len(self.guilds)), inline=True)
            embed.add_field(name="API", value=api_state, inline=True)
            embed.add_field(name="Uptime",
                            value=f"{int(time.time() - self._started_at)} s",
                            inline=True)
            await interaction.response.send_message(embed=embed)

        # --- /warn ---
        @self.tree.command(name="warn", description="Выдать предупреждение")
        @app_commands.describe(member="Кого предупредить", reason="Причина")
        @app_commands.default_permissions(manage_messages=True)
        async def warn(
            interaction: discord.Interaction,
            member: discord.Member,
            reason: str,
        ) -> None:
            s = await self.cache.get(interaction.guild_id)
            if not s.get("moderation_enabled"):
                await interaction.response.send_message(
                    "Модуль модерации выключен", ephemeral=True
                )
                return
            if member.bot:
                await interaction.response.send_message(
                    "Ботам предупреждения не выдаём.", ephemeral=True
                )
                return

            # 1) пробуем API (источник истины)
            remote = await self.api.create_warning(
                guild_id=interaction.guild_id,
                user_id=member.id,
                user_name=member.display_name,
                moderator_id=interaction.user.id,
                reason=reason,
            )

            if remote is not None:
                warn_id = remote.get("id", "?")
                total = remote.get("total", "?")
            else:
                # 2) fallback — локальный JSON
                total = storage.add_warning(
                    guild_id=interaction.guild_id,
                    user_id=member.id,
                    moderator_id=interaction.user.id,
                    reason=reason,
                )
                warn_id = total  # локальный id = порядковый
                log.warning("warn сохранён локально (API недоступен)")

            await interaction.response.send_message(
                f"Выдано предупреждение №{warn_id} для {member.mention}.\n"
                f"Причина: {reason}\nВсего: {total}"
            )
            try:
                await member.send(
                    f"⚠️ Ты получил предупреждение на **{interaction.guild.name}**.\n"
                    f"Причина: {reason}"
                )
            except discord.Forbidden:
                pass

        # --- /warnings ---
        @self.tree.command(name="warnings",
                           description="Последние 10 предупреждений пользователя")
        @app_commands.describe(member="Чей список посмотреть")
        async def warnings(
            interaction: discord.Interaction,
            member: discord.Member,
        ) -> None:
            # 1) пробуем API
            items = await self.api.list_warnings(interaction.guild_id, member.id)
            if items is None:
                log.warning("API недоступен, читаю warn-ы локально")
                items = storage.list_warnings(
                    interaction.guild_id, member.id, limit=10
                )
            items = items[-10:]

            if not items:
                await interaction.response.send_message(
                    f"У {member.mention} нет предупреждений.", ephemeral=True
                )
                return

            lines = [
                f"`{i}.` <@{w.get('moderator_id')}> — {w.get('reason')}"
                for i, w in enumerate(items, start=1)
            ]
            embed = discord.Embed(
                title=f"Предупреждения · {member.display_name}",
                description="\n".join(lines),
                color=discord.Color.gold(),
            )
            embed.set_footer(text=f"Показаны последние {len(items)}")
            await interaction.response.send_message(embed=embed, ephemeral=True)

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
        log.error("Неверный DISCORD_TOKEN. Проверь .env.")
        raise


if __name__ == "__main__":
    m