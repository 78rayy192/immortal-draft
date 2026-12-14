"""Модерация: /warn, /warnings, /kick, /ban, /unban, /clear + лог-канал."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

import discord
from discord import app_commands
from discord.ext import commands

from bot import api_client

logger = logging.getLogger(__name__)

MODULE_OFF = "Модуль модерации выключен"
NO_RIGHTS = "Недостаточно прав"
API_DOWN = "API недоступен, попробуй позже"


class Moderation(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # ---------- helpers ----------

    async def _settings(self, guild_id: str) -> dict | None:
        return await api_client.get_settings(guild_id)

    async def _log_action(
        self,
        guild: discord.Guild,
        settings: dict,
        action: str,
        who: str,
        target: str,
        reason: str | None,
    ) -> None:
        channel_id = settings.get("log_channel_id")
        if not channel_id:
            return
        channel = guild.get_channel(int(channel_id))
        if channel is None:
            logger.warning("Канал логов %s не найден", channel_id)
            return
        embed = discord.Embed(
            title=action,
            color=discord.Color.red(),
            timestamp=datetime.now(timezone.utc),
        )
        embed.add_field(name="Кто", value=who, inline=True)
        embed.add_field(name="Кого", value=target, inline=True)
        if reason:
            embed.add_field(name="Причина", value=reason[:300], inline=False)
        try:
            await channel.send(embed=embed)
        except discord.DiscordException as exc:
            logger.warning("Не удалось отправить в лог-канал: %s", exc)

    async def _gate(self, interaction: discord.Interaction, perm: str) -> dict | None:
        """Проверка модуля и права. Возвращает настройки или None (уже ответили)."""
        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild
        if guild is None:
            await interaction.followup.send("Только на сервере", ephemeral=True)
            return None
        settings = await self._settings(str(guild.id))
        if settings is None:
            await interaction.followup.send(API_DOWN, ephemeral=True)
            return None
        if not settings.get("moderation_enabled"):
            await interaction.followup.send(MODULE_OFF, ephemeral=True)
            return None
        perms = interaction.permissions
        if not getattr(perms, perm, False):
            await interaction.followup.send(NO_RIGHTS, ephemeral=True)
            return None
        return settings

    @staticmethod
    def _reason_ok(reason: str) -> bool:
        return 1 <= len(reason) <= 300

    # ---------- /warn ----------

    @app_commands.command(name="warn", description="Выдать предупреждение")
    @app_commands.describe(user="Кому", reason="Причина (1–300)")
    async def warn(
        self, interaction: discord.Interaction, user: discord.Member, reason: str
    ) -> None:
        settings = await self._gate(interaction, "manage_messages")
        if settings is None:
            return
        if not self._reason_ok(reason):
            await interaction.followup.send("Причина 1–300 символов", ephemeral=True)
            return
        if user.bot:
            await interaction.followup.send("Ботам предупреждения не выдаём.", ephemeral=True)
            return
        result = await api_client.create_warning(
            {
                "guild_id": str(interaction.guild.id),
                "user_id": str(user.id),
                "user_name": str(user),
                "moderator_id": str(interaction.user.id),
                "reason": reason,
            }
        )
        if result is None:
            await interaction.followup.send(API_DOWN, ephemeral=True)
            return
        await interaction.followup.send(
            f"Выдано предупреждение №{result.get('total')}", ephemeral=True
        )
        await self._log_action(
            interaction.guild, settings, "warn", str(interaction.user), str(user), reason
        )

    # ---------- /warnings ----------

    @app_commands.command(name="warnings", description="Последние предупреждения")
    @app_commands.describe(user="Чьи")
    async def warnings(
        self, interaction: discord.Interaction, user: discord.Member
    ) -> None:
        settings = await self._gate(interaction, "manage_messages")
        if settings is None:
            return
        items = await api_client.get_warnings(str(interaction.guild.id), str(user.id))
        if items is None:
            await interaction.followup.send(API_DOWN, ephemeral=True)
            return
        if not items:
            await interaction.followup.send("Предупреждений нет", ephemeral=True)
            return
        embed = discord.Embed(title=f"Предупреждения {user}", color=discord.Color.orange())
        for w in items[:10]:
            embed.add_field(
                name=f"#{w['id']} · {w.get('created_at', '')}",
                value=f"<@{w['moderator_id']}>: {w['reason']}"[:1024],
                inline=False,
            )
        await interaction.followup.send(embed=embed, ephemeral=True)

    # ---------- /kick ----------

    @app_commands.command(name="kick", description="Кикнуть участника")
    @app_commands.describe(user="Кого", reason="Причина (1–300)")
    async def kick(
        self, interaction: discord.Interaction, user: discord.Member, reason: str
    ) -> None:
        settings = await self._gate(interaction, "kick_members")
        if settings is None:
            return
        if not self._reason_ok(reason):
            await interaction.followup.send("Причина 1–300 символов", ephemeral=True)
            return
        if user.id in (interaction.user.id, self.bot.user.id):
            await interaction.followup.send("Нельзя кикнуть себя или бота", ephemeral=True)
            return
        if user == interaction.guild.owner or (
            interaction.user != interaction.guild.owner and user.top_role >= interaction.user.top_role
        ):
            await interaction.followup.send(NO_RIGHTS, ephemeral=True)
            return
        try:
            await user.kick(reason=reason)
        except discord.DiscordException as exc:
            await interaction.followup.send(f"Не удалось: {exc}", ephemeral=True)
            return
        ok = await api_client.create_event(
            {
                "guild_id": str(interaction.guild.id),
                "action": "kick",
                "user_id": str(user.id),
                "user_name": str(user),
                "moderator_id": str(interaction.user.id),
                "details": reason,
            }
        )
        if not ok:
            await interaction.followup.send(API_DOWN, ephemeral=True)
            return
        await interaction.followup.send(f"Кикнут {user}", ephemeral=True)
        await self._log_action(
            interaction.guild, settings, "kick", str(interaction.user), str(user), reason
        )

    # ---------- /ban ----------

    @app_commands.command(name="ban", description="Забанить участника")
    @app_commands.describe(user="Кого", reason="Причина (1–300)")
    async def ban(
        self, interaction: discord.Interaction, user: discord.Member, reason: str
    ) -> None:
        settings = await self._gate(interaction, "ban_members")
        if settings is None:
            return
        if not self._reason_ok(reason):
            await interaction.followup.send("Причина 1–300 символов", ephemeral=True)
            return
        if user.id in (interaction.user.id, self.bot.user.id):
            await interaction.followup.send("Нельзя забанить себя или бота", ephemeral=True)
            return
        if user == interaction.guild.owner or (
            interaction.user != interaction.guild.owner and user.top_role >= interaction.user.top_role
        ):
            await interaction.followup.send(NO_RIGHTS, ephemeral=True)
            return
        try:
            await user.ban(reason=reason, delete_message_days=0)
        except discord.DiscordException as exc:
            await interaction.followup.send(f"Не удалось: {exc}", ephemeral=True)
            return
        ok = await api_client.create_event(
            {
                "guild_id": str(interaction.guild.id),
                "action": "ban",
                "user_id": str(user.id),
                "user_name": str(user),
                "moderator_id": str(interaction.user.id),
                "details": reason,
            }
        )
        if not ok:
            await interaction.followup.send(API_DOWN, ephemeral=True)
            return
        await interaction.followup.send(f"Забанен {user}", ephemeral=True)
        await self._log_action(
            interaction.guild, settings, "ban", str(interaction.user), str(user), reason
        )

    # ---------- /unban ----------

    @app_commands.command(name="unban", description="Разбанить по id")
    @app_commands.describe(user_id="id пользователя", reason="Причина (1–300)")
    async def unban(
        self, interaction: discord.Interaction, user_id: str, reason: str
    ) -> None:
        settings = await self._gate(interaction, "ban_members")
        if settings is None:
            return
        if not self._reason_ok(reason):
            await interaction.followup.send("Причина 1–300 символов", ephemeral=True)
            return
        try:
            uid = int(user_id)
            ban_entry = await interaction.guild.fetch_ban(discord.Object(id=uid))
            await interaction.guild.unban(ban_entry.user, reason=reason)
        except (ValueError, discord.NotFound, discord.DiscordException) as exc:
            await interaction.followup.send(f"Не удалось: {exc}", ephemeral=True)
            return
        ok = await api_client.create_event(
            {
                "guild_id": str(interaction.guild.id),
                "action": "unban",
                "user_id": str(uid),
                "user_name": str(ban_entry.user),
                "moderator_id": str(interaction.user.id),
                "details": reason,
            }
        )
        if not ok:
            await interaction.followup.send(API_DOWN, ephemeral=True)
            return
        await interaction.followup.send(f"Разбанен {ban_entry.user}", ephemeral=True)
        await self._log_action(
            interaction.guild, settings, "unban", str(interaction.user), str(ban_entry.user), reason
        )

    # ---------- /clear ----------

    @app_commands.command(name="clear", description="Удалить последние сообщения")
    @app_commands.describe(count="1–100")
    async def clear(self, interaction: discord.Interaction, count: int) -> None:
        settings = await self._gate(interaction, "manage_messages")
        if settings is None:
            return
        if not 1 <= count <= 100:
            await interaction.followup.send("count 1–100", ephemeral=True)
            return
        try:
            deleted = await interaction.channel.purge(limit=count)
        except discord.DiscordException as exc:
            await interaction.followup.send(f"Не удалось: {exc}", ephemeral=True)
            return
        ok = await api_client.create_event(
            {
                "guild_id": str(interaction.guild.id),
                "action": "cleared",
                "user_id": str(interaction.user.id),
                "user_name": str(interaction.user),
                "moderator_id": str(interaction.user.id),
                "details": str(len(deleted)),
            }
        )
        if not ok:
            await interaction.followup.send(API_DOWN, ephemeral=True)
            return
        await interaction.followup.send(f"Удалено {len(deleted)}", ephemeral=True)
        await self._log_action(
            interaction.guild,
            settings,
            "clear",
            str(interaction.user),
            interaction.channel.mention,
            str(len(deleted)),
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Moderation(bot))
