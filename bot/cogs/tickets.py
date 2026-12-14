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
    def __init__(self, cog: "Tickets", ticket_id: int, guild_id: str, author_id: str) -> None:
        super().__init__(timeout=None)
        self.cog = cog
        self.close.custom_id = f"ticket:close:{ticket_id}"
        self.author_id = author_id
        self.ticket_id = ticket_id
        self.guild_id = guild_id

    @discord.ui.button(label="Закрыть", style=discord.ButtonStyle.danger, custom_id="ticket:close")
    async def close(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        if str(interaction.user.id) != self.author_id and not interaction.permissions.manage_messages:
            await interaction.response.send_message(NO_RIGHTS, ephemeral=True)
            return
        await self.cog.close_ticket(interaction, self.ticket_id, self.guild_id)


class Tickets(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.panel_view = OpenButton(self)
        self.bot.add_view(self.panel_view)
        self.pending_loop.start()

    def cog_unload(self) -> None:
        self.pending_loop.cancel()
        self.panel_view.stop()

    # ---------- /ticket panel ----------

    ticket = app_commands.Group(name="ticket", description="Тикеты", guild_only=True)

    @ticket.command(name="panel", description="Отправить панель с кнопкой открытия тикета")
    async def ticket_cmd(self, interaction: discord.Interaction) -> None:
        if not interaction.guild or not interaction.permissions.manage_guild:
            await interaction.response.send_message(NO_RIGHTS, ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        settings = await api_client.get_settings(str(interaction.guild.id))
        if settings is None:
            await interaction.followup.send(API_DOWN, ephemeral=True)
            return
        if not settings.get("tickets_enabled"):
            await interaction.followup.send(MODULE_OFF, ephemeral=True)
            return
        await interaction.channel.send(
            "Нажми кнопку, чтобы открыть тикет.",
            view=OpenButton(self),
        )
        await interaction.followup.send("Панель отправлена", ephemeral=True)

    # ---------- создание ----------

    async def create_ticket(
        self,
        interaction: discord.Interaction,
        guild_id: str,
        user_id: str,
        user_name: str,
        subject: str,
    ) -> None:
        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild
        settings = await api_client.get_settings(guild_id)
        if settings is None:
            await interaction.followup.send(API_DOWN, ephemeral=True)
            return
        if not settings.get("tickets_enabled"):
            await interaction.followup.send(MODULE_OFF, ephemeral=True)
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
            await interaction.followup.send(f"Не удалось создать канал: {exc}", ephemeral=True)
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
            await interaction.followup.send("Тикет не создан: " + API_DOWN, ephemeral=True)
            return

        ticket_id = int(created["id"])
        await channel.send(
            f"Тема: {subject}\nАвтор: {interaction.user.mention}",
            view=CloseButton(self, ticket_id, guild_id, user_id),
            allowed_mentions=discord.AllowedMentions.none(),
        )
        await interaction.followup.send(f"Тикет открыт: {channel.mention}", ephemeral=True)

        await self.log_ticket(guild, settings, created, "ticket.opened", user_id)

    async def log_ticket(self, guild, settings, ticket, action, actor):
        log_id = settings.get("log_channel_id")
        channel = guild.get_channel(int(log_id)) if log_id else None
        if not isinstance(channel, discord.abc.Messageable):
            return
        embed = discord.Embed(title=action, color=discord.Color.dark_red(), timestamp=datetime.now(timezone.utc))
        embed.add_field(name="Кто", value=str(actor))
        embed.add_field(name="Автор", value=ticket["user_name"])
        embed.add_field(name="Тикет", value=f"#{ticket['id']} · {ticket['subject']}", inline=False)
        try:
            await channel.send(embed=embed)
        except discord.DiscordException as exc:
            logger.warning("Лог тикета не отправлен: %s", exc)

    # ---------- закрытие из Discord ----------

    async def close_ticket(
        self, interaction: discord.Interaction, ticket_id: int, guild_id: str
    ) -> None:
        guild = interaction.guild
        await interaction.response.defer(ephemeral=True, thinking=True)
        result = await api_client.close_ticket_internal(
            ticket_id, guild_id, closed_by=str(interaction.user.id)
        )
        if result is None:
            await interaction.followup.send(API_DOWN, ephemeral=True)
            return
        await interaction.followup.send("Тикет закрыт", ephemeral=True)
        await self.remove_channel(guild, result)

    async def remove_channel(self, guild: discord.Guild, ticket: dict) -> None:
        channel_id = ticket.get("channel_id")
        if not channel_id or not str(channel_id).isdigit():
            return
        try:
            channel = guild.get_channel(int(channel_id))
            if channel is None:
                channel = await guild.fetch_channel(int(channel_id))
            if not isinstance(channel, discord.TextChannel):
                logger.warning("Канал тикета %s имеет неверный тип", ticket["id"])
                return
            await channel.delete(reason=f"Закрыт тикет #{ticket['id']}")
        except discord.NotFound:
            pass
        except discord.DiscordException as exc:
            logger.warning("Не удалось удалить канал тикета %s: %s", ticket["id"], exc)
            return
        if await api_client.ack_ticket(int(ticket["id"]), str(guild.id)):
            settings = await api_client.get_settings(str(guild.id)) or {}
            await self.log_ticket(guild, settings, ticket, "ticket.closed", ticket["closed_by"])

    @tasks.loop(seconds=10)
    async def pending_loop(self) -> None:
        for ticket in (await api_client.pending_tickets() or [])[:50]:
            guild_id = str(ticket["guild_id"])
            guild = self.bot.get_guild(int(guild_id)) if guild_id.isdigit() else None
            if guild:
                await self.remove_channel(guild, ticket)

    @pending_loop.before_loop
    async def _before_pending(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Tickets(bot))
