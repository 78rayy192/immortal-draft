# Immortal Draft · Discord-бот

1. Установите зависимости из корня проекта через `python -m pip install -r bot/requirements.txt`.
2. В корневом `.env` задайте `DISCORD_TOKEN`, `INTERNAL_API_KEY` и `API_BASE_URL`. Для бота и API нужен один и тот же внутренний ключ. Храните секреты вне Git.
3. В Discord Developer Portal включите **Server Members Intent**. Message Content не нужен.
4. Запустите API и затем `python -m bot.main` из корня.

Ссылка для приглашения после подстановки ID приложения

```text
https://discord.com/oauth2/authorize?client_id=<CLIENT_ID>&permissions=93271&scope=bot%20applications.commands
```

Команды

- `/ping` и `/status` показывают задержку, состояние бота и API.
- `/warn`, `/warnings` и `/clear` требуют Manage Messages.
- `/kick` требует Kick Members, `/ban` и `/unban` требуют Ban Members.
- `/ticket panel` требует Manage Server. Кнопка открывает форму создания приватного канала. Закрыть тикет можно из Discord или дашборда.

Настройте модули, категорию тикетов и каналы журнала и приветствий в дашборде.
