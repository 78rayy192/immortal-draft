import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from bot.cogs.tickets import CloseButton
from bot.main import COGS, ImmortalBot


def test_commands_are_registered_without_discord():
    async def load():
        async with ImmortalBot() as bot:
            for name in COGS:
                await bot.load_extension(name)
            names = {cmd.qualified_name for cmd in bot.tree.walk_commands()}
            assert {"ping", "status", "warn", "warnings", "kick", "ban", "unban", "clear", "ticket panel"} <= names
            for name in COGS:
                await bot.unload_extension(name)

    asyncio.run(load())


def test_close_button_only_allows_author_or_moderator():
    async def click():
        tickets = SimpleNamespace(close_ticket=AsyncMock())
        view = CloseButton(tickets, 123, "45", "7")
        assert view.close.custom_id == "ticket:close:123"
        interaction = SimpleNamespace(
            user=SimpleNamespace(id=8), permissions=SimpleNamespace(manage_messages=False),
            response=SimpleNamespace(send_message=AsyncMock()),
        )
        await view.close.callback(interaction)
        tickets.close_ticket.assert_not_awaited()
        interaction.user.id = 7
        await view.close.callback(interaction)
        tickets.close_ticket.assert_awaited_once_with(interaction, 123, "45")
        interaction.user.id = 9
        interaction.permissions.manage_messages = True
        await view.close.callback(interaction)
        assert tickets.close_ticket.await_count == 2

    asyncio.run(click())
