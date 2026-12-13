# Danill API

FastAPI backend для сайта и Discord-бота.

## Реализовано

- `GET /api/health` — проверка доступности API.
- `GET /api/guilds/{guild_id}/settings` — настройки гильдии; если записи нет, возвращаются значения по умолчанию.
- `PUT /api/guilds/{guild_id}/settings` — сохранение настроек и запись каждого изменённого поля в аудит (`settings.updated`).
- `GET /api/guilds/{guild_id}/audit?limit=20&offset=0&action=warning.created` — журнал с пагинацией и необязательным фильтром, новые записи сверху.
- Все будущие маршруты в `/api/internal/*` подключаются через `internal_router` и автоматически требуют `X-Internal-Key`.
- Публичного `/api/heartbeat` нет.
- Swagger: `/docs`.

API использует одну базу SQLite через SQLAlchemy (`api/crud.py`). По умолчанию это `immortal.db`; путь задаётся через `DATABASE_URL`. При первом запуске на пустой базе с `APP_ENV=dev` создаются Demo Guild и примеры данных. Старый `data.sqlite3` больше не открывается; его данные автоматически не переносятся.

## Запуск

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
# source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env
# Укажи собственный INTERNAL_API_KEY в .env
uvicorn api.main:app --reload
```

Swagger: http://127.0.0.1:8000/docs

## Примеры curl

Проверка API:

```bash
curl http://127.0.0.1:8000/api/health
```

Получить настройки (первый запрос вернёт defaults):

```bash
curl http://127.0.0.1:8000/api/guilds/demo-guild-1/settings
```

Сохранить настройки:

```bash
curl -X PUT http://127.0.0.1:8000/api/guilds/demo-guild-1/settings \
  -H "Content-Type: application/json" \
  -d '{
    "moderation_enabled": false,
    "welcome_enabled": true,
    "welcome_channel_id": "123456789012345678",
    "welcome_message": "Добро пожаловать на сервер, {user}!",
    "log_channel_id": null
  }'
```

Получить последние 20 записей аудита:

```bash
curl "http://127.0.0.1:8000/api/guilds/demo-guild-1/audit?limit=20"
```

Проверка защищённого internal-маршрута (после добавления такого маршрута в `internal_router`):

```bash
curl http://127.0.0.1:8000/api/internal/example \
  -H "X-Internal-Key: replace-with-a-long-random-secret"
```

Без ключа или с неверным ключом ответ будет `401`.

## Валидация и аудит

`welcome_message` должен содержать от 1 до 500 символов. Нарушение ограничения возвращает `422`.

При изменении настроек создаётся отдельная запись `settings.updated` для каждого изменённого поля, например:

```json
{
  "id": 1,
  "action": "settings.updated",
  "details": "welcome_enabled: false → true",
  "actor": "dashboard",
  "created_at": "2026-11-09T10:00:00Z"
}
```

`crud.create_warning(...)` записывает предупреждение и событие `warning.created` в одной транзакции.
