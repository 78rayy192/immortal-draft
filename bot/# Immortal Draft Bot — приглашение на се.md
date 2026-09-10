# Immortal Draft Bot — приглашение на сервер

1. Токен и CLIENT_ID получить у тимлида (Влад / 78rayy192) лично, не в общий чат.
2. Положить в корневой `.env`:
   DISCORD_TOKEN=...
   DISCORD_CLIENT_ID=...
   API_BASE_URL=http://127.0.0.1:8000
   HEARTBEAT_INTERVAL_SEC=20
3. Убедиться, что `.env` в `.gitignore`.
4. Запуск: `python -m bot.main`
5. Приглашение на сервер (OAuth2 URL):
   https://discord.com/oauth2/authorize?client_id=<CLIENT_ID>&scope=bot%20applications.commands&permissions=2147485696
   — заменить `<CLIENT_ID>` на свой из `.env`.
6. Проверить в Discord: `/ping`, `/status`.