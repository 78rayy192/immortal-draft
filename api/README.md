# API Immortal Draft

Запуск из корня описан в [README](../README.md). При работающем API схемы запросов и ответов доступны в [Swagger](http://127.0.0.1:8000/docs).

## Доступ

В локальном режиме нужны `APP_ENV=dev` и пустой `DISCORD_CLIENT_SECRET`. При заданном секрете требуется сессия Discord. Для входа задайте ID и секрет приложения, зарегистрируйте точный `DISCORD_REDIRECT_URI` в настройках OAuth2. Открывайте сайт по адресу с тем же именем хоста, что и у callback. В примере это 127.0.0.1. Клиент использует прокси Vite по пути `/api`.

- Открытые запросы — `GET /api/health`, `GET /api/status`, `GET /api/auth/config`.
- Discord — `GET /api/auth/discord/login`, `GET /api/auth/discord/callback`, `GET /api/me`, `POST /api/auth/logout`.
- Дашборд — `GET /api/guilds`. Для `/api/guilds/{guild_id}` доступны `GET` и `PUT /settings`, `GET /audit`, `GET /warnings`, `GET /members`, `GET /tickets` и `POST /tickets/{ticket_id}/close`. Параметры списков — limit, offset и фильтры action, user_id, q или status соответственно.
- Бот использует `/api/internal` с заголовком `X-Internal-Key`. Чтение через GET — `/guilds/{guild_id}/settings`, `/guilds/{guild_id}/warnings?user_id=…`, `/tickets/pending`. Запись через POST — `/heartbeat`, `/guilds/sync`, `/warnings`, `/events`, `/members/sync`, `/members/join`, `/members/leave`, `/tickets`, `/tickets/{ticket_id}/close`, `/tickets/{ticket_id}/acked`.

## Проверка

В последней команде переменная INTERNAL_API_KEY в оболочке должна совпадать с ключом API. Без ключа проверка внутреннего запроса возвращает 401.

```bash
url=http://127.0.0.1:8000/api
curl "$url/health"
curl "$url/guilds/demo-guild-1/settings"
curl -X PUT "$url/guilds/demo-guild-1/settings" -H "Content-Type: application/json" \
  -d '{"moderation_enabled":true,"welcome_enabled":false,"welcome_message":"Привет, {user}!"}'
curl "$url/guilds/demo-guild-1/audit?limit=5"
curl -i "$url/internal/tickets/pending"
curl -i "$url/internal/tickets/pending" -H "X-Internal-Key: $INTERNAL_API_KEY"
```

База SQLAlchemy задаётся через DATABASE_URL. В dev на пустой базе создаются Demo Guild и примеры. Данные прежней data.sqlite3 автоматически не переносятся.
