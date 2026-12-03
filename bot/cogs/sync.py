"""Синхронизация гильдий и участников с API."""
from __future__ import annotations

import logging

import discord
from discord.ext import commands

from bot import api_client

logger = logging.getLogger(__name__)


class Sync(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        await self._sync_guilds()
        for guild in self.bot.guilds:
            await self._sync_members(guild)

    @commands.Cog.listener()
    async def on_guild_join(self, guild: discord.Guild) -> None:
        await self._sync_guilds()
        await self._sync_members(guild)

    @commands.Cog.listener()
    async def on_guild_remove(self, guild: discord.Guild) -> None:
        await self._sync_guilds()

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        await api_client.member_join(
            {
                "guild_id": str(member.guild.id),
                "user_id": str(member.id),
                "user_name": str(member),
                "joined_at": member.joined_at.isoformat() if member.joined_at else None,
            }
        )

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member) -> None:
        await api_client.member_leave(str(member.guild.id), str(member.id))

    async def _sync_guilds(self) -> None:
        payload = [
            {
                "id": str(g.id),
                "name": g.name,
                "member_count": g.member_count or 0,
            }
            for g in self.bot.guilds
        ]
        ok = await api_client.sync_guilds(payload)
        if not ok:
            logger.warning("sync гильдий не доставлен")

    async def _sync_members(self, guild: discord.Guild) -> None:
        members = [
            {
                "user_id": str(m.id),
                "user_name": str(m),
                "joined_at": m.joined_at.isoformat() if m.joined_at else None,
            }
            for m in guild.members
        ]
        ok = await api_client.sync_members(str(guild.id), members)
        if not ok:
            logger.warning("sync участников %s не доставлен", guild.id)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Sync(bot))