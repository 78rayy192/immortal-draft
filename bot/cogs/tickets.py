"""Тикеты: панель, кнопка, modal, закрытие, pending-цикл."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

import discord
from discord import app_commands
from discord.ext import commands, tasks

from bot import api_client

logger = logging.getLogger(__name__)

MODULE_OFF = "Модуль тикетов выключен"
API_DOWN = "API недоступен, попробуй позже"
NO_RIGHTS = "Недостаточно прав"


class TicketModal(discord.ui.Modal, title="Открыть тикет"):
    subject = discord.ui.TextInput(
        label="Тема",
        min_length=1,
        max_length=100,
        required=True,
    )

    def __init__(self, cog: "Tickets", guild_id: str, user_id: str, user_name: str) -> None:
        super().__init__()
        self.cog = cog
        self.guild_id = guild_id
        self.user_id = user_id
        self.user_name = user_name

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.cog.create_ticket(
            interaction, self.guild_id, self.user_id, self.user_name, str(self.subject)
        )


class OpenButton(discord.ui.View):
    def __init__(self, cog: "Tickets") -> None:
        super().__init__(timeout=None)
        self.cog = cog

    @discord.ui.button(label="Открыть тикет", style=discord.ButtonStyle.primary, custom_id="ticket:open")
    async def open_ticket(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        await interaction.response.send_modal(
            TicketModal(
                self.cog,
                str(interaction.guild.id),
                str(interaction.user.id),
                str(interaction.user),
            )
        )


class CloseButton(discord.ui.View):
    def __init__(self, cog: "Tickets", ticket_id: int, guild_id: str) -> None:
        super().__init__(timeout=None)
        self.cog = cog
        self.ticket_id = ticket_id
        self.guild_id = guild_id

    @discord.ui.button(label="Закрыть", style=discord.ButtonStyle.danger, custom_id="ticket:close")
    async def close(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        await self.cog.close_ticket(interaction, self.ticket_id, self.guild_id)


class Tickets(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.pending_loop.start()

    def cog_unload(self) -> None:
        self.pending_loop.cancel()

    # ---------- /ticket panel ----------

    @app_commands.command(name="ticket", description="Панель тикетов")
    @app_commands.describe(sub="panel — прислать панель с кнопкой")
    async def ticket_cmd(self, interaction: discord.Interaction, sub: str) -> None:
        if sub != "panel":
            await interaction.response.send_message("Использование: /ticket panel", ephemeral=True)
            return
        if not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message(NO_RIGHTS, ephemeral=True)
            return
        settings = await api_client.get_settings(str(interaction.guild.id))
        if settings is None:
            await interaction.response.send_message(API_DOWN, ephemeral=True)
            return
        if not settings.get("tickets_enabled"):
            await interaction.response.send_message(MODULE_OFF, ephemeral=True)
            return
        await interaction.channel.send(
            "Нажми кнопку, чтобы открыть тикет.",
            view=OpenButton(self),
        )
        await interaction.response.send_message("Панель отправлена", ephemeral=True)

    # ---------- создание ----------

    async def create_ticket(
        self,
        interaction: discord.Interaction,
        guild_id: str,
        user_id: str,
        user_name: str,
        subject: str,
    ) -> None:
        guild = interaction.guild
        settings = await api_client.get_settings(guild_id)
        if settings is None:
            await interaction.response.send_message(API_DOWN, ephemeral=True)
            return
        if not settings.get("tickets_enabled"):
            await interaction.response.send_message(MODULE_OFF, ephemeral=True)
            return

        category = None
        category_id = settings.get("ticket_category_id")
        if category_id:
            category = guild.get_channel(int(category_id))
            if not isinstance(category, discord.CategoryChannel):
                category = None

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True),
            interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True),
        }
        for role in guild.roles:
            if role.permissions.manage_messages:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True)

        safe_name = "".join(c for c in user_name if c.isalnum() or c in "-_")[:20] or "user"
        try:
            channel = await guild.create_text_channel(
                name=f"ticket-{safe_name}",
                category=category,
                overwrites=overwrites,
            )
        except discord.DiscordException as exc:
            await interaction.response.send_message(f"Не удалось создать канал: {exc}", ephemeral=True)
            return

        created = await api_client.create_ticket(
            {
                "guild_id": guild_id,
                "user_id": user_id,
                "user_name": user_name,
                "subject": subject,
                "channel_id": str(channel.id),
            }
        )
        if created is None:
            try:
                await channel.delete(reason="API не создал тикет")
            except discord.DiscordException as exc:
                logger.warning("Не удалось удалить канал после сбоя API: %s", exc)
            await interaction.response.send_message("Тикет не создан: " + API_DOWN, ephemeral=True)
            return

        ticket_id = int(created["id"])
        await channel.send(
            f"Тема: {subject}\nАвтор: {interaction.user.mention}",
            view=CloseButton(self, ticket_id, guild_id),
        )
        await interaction.response.send_message(f"Тикет открыт: {channel.mention}", ephemeral=True)

    # ---------- закрытие из Discord ----------

    async def close_ticket(
        self, interaction: discord.Interaction, ticket_id: int, guild_id: str
    ) -> None:
        guild = interaction.guild
        is_author = interaction.channel.name.startswith("ticket-")
        can_manage = interaction.user.guild_permissions.manage_messages
        if not (is_author or can_manage):
            await interaction.response.send_message(NO_RIGHTS, ephemeral=True)
            return
        result = await api_client.close_ticket_internal(
            ticket_id, guild_id, closed_by=str(interaction.user.id)
        )
        if result is None:
            await interaction.response.send_message(API_DOWN, ephemeral=True)
            return
        settings = await api_client.get_settings(guild_id) or {}
        channel = interaction.channel
        try:
            await channel.delete(reason=f"Тикет закрыт {interaction.user}")
        except discord.DiscordException as exc:
            logger.warning("Не удалось удалить канал тикета: %s", exc)
        log_id = settings.get("log_channel_id")
        if log_id:
            log_channel = guild.get_channel(int(log_id))
            if log_channel:
                embed = discord.Embed(
                    title="ticket.closed",
                    color=discord.Color.dark_red(),
                    timestamp=datetime.now(timezone.utc),
                )
                embed.add_field(name="Кто", value=str(interaction.user), inline=True)
                embed.add_field(name="Тикет", value=str(ticket_id), inline=True)
                try:
                    await log_channel.send(embed=embed)
                except discord.DiscordException as exc:
                    logger.warning("Лог тикета не отправлен: %s", exc)

    # ---------- pending: закрытие с сайта ----------

    @tasks.loop(seconds=10)
    async def pending_loop(self) -> None:
        items = await api_client.pending_tickets()
        if not items:
            return
        for item in items[:50]:
            guild = self.bot.get_guild(int(item["guild_id"]))
            channel_id = item.get("channel_id")
            if guild and channel_id:
                channel = guild.get_channel(int(channel_id))
                if channel is not None:
                    try:
                        await channel.delete(reason="Тикет закрыт с сайта")
                    except discord.DiscordException as exc:
                        logger.warning("Не удалось удалить канал тикета %s: %s", item["id"], exc)
                        continue
            await api_client.ack_ticket(int(item["id"]), str(item["guild_id"]))

    @pending_loop.before_loop
    async def _before_pending(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Tickets(bot))