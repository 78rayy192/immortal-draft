# Immortal Draft Bot — приглашение на сервер

1. Токен и CLIENT_ID получить у тимлида (Влад / 78rayy192) лично, не в общий чат.
2. Положить в **корневой** `.env` (рядом с `README.md`):
   DISCORD_TOKEN=...
   DISCORD_CLIENT_ID=...
   API_BASE_URL=http://127.0.0.1:8000
   HEARTBEAT_INTERVAL_SEC=20
3. Убедиться, что `.env` в `.gitignore`.
4. Запуск **из корня репозитория**:

```bash
python -m bot.main
```

5. Приглашение на сервер:

```
https://discord.com/oauth2/authorize?client_id=<CLIENT_ID>&permissions=93271&scope=bot%20applications.commands
```

6. В Discord Developer Portal включить Server Members Intent.
7. Проверить: `/ping`, `/status`, `/warn`, `/warnings`.