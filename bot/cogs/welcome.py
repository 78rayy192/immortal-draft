"""Приветствие нового участника."""
from __future__ import annotations

import logging

import discord
from discord.ext import commands

from bot import api_client

logger = logging.getLogger(__name__)


class Welcome(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        settings = await api_client.get_settings(str(member.guild.id))
        if settings is None:
            logger.warning("Настройки %s не получены, приветствие пропущено", member.guild.id)
            return
        if not settings.get("welcome_enabled"):
            return
        channel_id = settings.get("welcome_channel_id")
        if not channel_id:
            return
        channel = member.guild.get_channel(int(channel_id))
        if channel is None:
            logger.warning("Канал приветствия %s не найден", channel_id)
            return
        text = (settings.get("welcome_message") or "").replace("{user}", member.mention)
        if not text:
            return
        try:
            await channel.send(text[:2000])
        except discord.DiscordException as exc:
            logger.warning("Приветствие не отправлено: %s", exc)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Welcome(bot))