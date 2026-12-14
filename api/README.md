# Immortal Draft API

Сервер запускается из корня репозитория. [Swagger](http://127.0.0.1:8000/docs) показывает все 28 операций, входные параметры, схемы ответов и коды перенаправлений. Для запросов бота в Swagger выберите **Authorize → InternalKey** и введите значение `INTERNAL_API_KEY` без префикса.

## Запуск

В активированном окружении Python 3.12 выполните следующие команды. Если `.env` ещё нет, скопируйте [.env.example](../.env.example) в корень под именем `.env`.

```bash
python -m pip install -r api/requirements.txt
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

Сайт и бот используют одну базу SQLAlchemy из `DATABASE_URL`. По умолчанию это `immortal.db`. В режиме разработки при первом старте на пустой базе создаются Demo Guild и примеры данных. Записи из старой `data.sqlite3` автоматически не переносятся.

| Режим | Условия доступа |
|---|---|
| Публичный | Статус API и бота, конфигурация входа доступны всегда. |
| Локальный | Только при `APP_ENV=dev` и пустом `DISCORD_CLIENT_SECRET` дашборд открывается без сессии. Серверы с `bot_present=false` скрыты. |
| Вход через Discord | Нужна cookie `id_session`. Видны серверы, на которых присутствует бот и пользователь имеет Manage Server. Чужой сервер даёт 404. |
| Бот | Для каждого пути под `/api/internal` нужен заголовок `X-Internal-Key`. Пустой ключ в окружении закрывает доступ. Cookie пользователя не требуется. |

## Проверка с curl на отдельной базе

Используйте Bash и curl с поддержкой `--json`. Запускайте блоки по порядку в одной оболочке из корня проекта. Порт 18000 нужен только для этого примера. Тестовые запросы меняют данные, а синхронизация заменяет список серверов и участников. Для примеров создаётся временная база. Не направляйте эти команды на рабочую базу.

```bash
demo=$(mktemp -d)
url=http://127.0.0.1:18000/api
key=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')
APP_ENV=dev DISCORD_CLIENT_SECRET='' INTERNAL_API_KEY="$key" \
  DATABASE_URL="sqlite:///$demo/check.db" \
  python -m uvicorn api.main:app --host 127.0.0.1 --port 18000 --no-access-log &
api_pid=$!
curl -fsS --retry 8 --retry-connrefused --retry-delay 1 "$url/health"
curl -fsS "$url/status"
curl -fsS "$url/auth/config"
```

`GET /api/health` возвращает `{"ok":true}`. До первого heartbeat `GET /api/status` возвращает `online=false`. Для локального режима `GET /api/auth/config` возвращает `{"required":false,"login_url":null}`.

### Ключ и синхронизация

Первые два запроса показывают ошибку `401 {"detail":"Invalid or missing X-Internal-Key"}`. Функция `bot` передаёт ключ из тестового окружения. С правильным ключом heartbeat возвращает 200. Публичный `POST /api/heartbeat` отсутствует.

```bash
internal="$url/internal"
curl -si --json '{}' "$internal/heartbeat"
curl -si -H 'X-Internal-Key: wrong' --json '{}' "$internal/heartbeat"
curl_internal() {
  curl -fsS -H "X-Internal-Key: $key" "$@"
}
curl_internal --json '{"status":"online","guild_count":1,"latency_ms":85.3}' "$internal/heartbeat"
curl_internal --json '{"guilds":[{"id":"123","name":"Test Guild","member_count":2}]}' "$internal/guilds/sync"
curl -fsS "$url/guilds"
```

`POST /api/internal/guilds/sync` принимает все серверы бота за один запрос. Серверы, которых больше нет в списке, исчезают из `GET /api/guilds`. Demo Guild в локальном режиме сохраняется. `POST /api/internal/heartbeat` обновляет время последнего сигнала. По умолчанию через 60 секунд без сигнала статус меняется на offline.

### Настройки и журнал

`GET` и `PUT /api/guilds/{guild_id}/settings` читают и сохраняют настройки. Сообщение содержит от 1 до 500 символов. ID канала или категории содержит от 17 до 20 цифр. Пустая строка и `null` очищают ID. Ошибочные данные дают 422. Бот читает те же значения через `GET /api/internal/guilds/{guild_id}/settings`.

```bash
guild="$url/guilds/123"
curl -fsS "$guild/settings"
curl -fsS -X PUT "$guild/settings" --json '{
  "moderation_enabled":true, "welcome_enabled":true,
  "welcome_channel_id":"12345678901234567", "welcome_message":"Привет, {user}!",
  "log_channel_id":null, "tickets_enabled":true, "ticket_category_id":null
}'
curl_internal "$internal/guilds/123/settings"
curl -fsS "$guild/audit?limit=5&offset=0&action=settings.updated"
```

В `GET /api/guilds/{guild_id}/audit` появляется запись на каждое изменённое поле. Фильтр `action` необязателен. Неизвестный тип возвращает пустую страницу. Журнал, предупреждения, участники и тикеты возвращают `items`, `total`, `limit` и `offset`. Размер страницы по умолчанию 20, допустимый диапазон 1–100. Смещение начинается с нуля. Даты возвращаются в UTC с суффиксом `Z`.

### Участники, предупреждения и события

`POST /api/internal/members/sync` заменяет список участников, `POST /api/internal/members/join` добавляет или обновляет участника, `POST /api/internal/members/leave` удаляет его из списка. Повторный выход допустим.

```bash
curl_internal --json '{"guild_id":"123","members":[{"user_id":"42","user_name":"Алекс","joined_at":null}]}' "$internal/members/sync"
curl_internal --json '{"guild_id":"123","user_id":"43","user_name":"Саша","joined_at":"2026-11-16T12:00:00Z"}' "$internal/members/join"
curl_internal --json '{"guild_id":"123","user_id":"42","user_name":"Алекс","moderator_id":"7","reason":"Спам"}' "$internal/warnings"
curl_internal "$internal/guilds/123/warnings?user_id=42"
curl_internal --json '{"guild_id":"123","action":"kick","user_id":"43","user_name":"Саша","moderator_id":"7","details":"Спам"}' "$internal/events"
curl_internal --json '{"guild_id":"123","user_id":"43"}' "$internal/members/leave"
curl -fsS --get --data-urlencode 'q=алекс' "$guild/members"
curl -fsS "$guild/warnings?user_id=42&limit=20&offset=0"
```

- `POST /api/internal/warnings` принимает причину длиной 1–300 символов и возвращает `id` и `total`. `GET /api/internal/guilds/{guild_id}/warnings` возвращает последние 10 предупреждений указанного участника.
- `POST /api/internal/events` записывает действие в журнал. Допустимы `kick`, `ban`, `unban`, `cleared`.
- `GET /api/guilds/{guild_id}/members` ищет по части имени через `q` без учёта регистра. `GET /api/guilds/{guild_id}/warnings` фильтрует по точному `user_id`. Без фильтра возвращается список всего сервера.

### Тикеты

`POST /api/internal/tickets` создаёт тикет с темой длиной 1–100 символов. `GET /api/guilds/{guild_id}/tickets` поддерживает `status=open`, `status=closed` и выбор всех статусов без фильтра.

```bash
ticket=$(curl_internal --json '{"guild_id":"123","user_id":"42","user_name":"Алекс","subject":"Вопрос","channel_id":"12345678901234567"}' "$internal/tickets" |
  python -c 'import json,sys; print(json.load(sys.stdin)["id"])')
curl -fsS "$guild/tickets?status=open"
curl -fsS -X POST "$guild/tickets/$ticket/close"
curl_internal --json '{"guild_id":"123","closed_by":"7"}' "$internal/tickets/$ticket/close"
curl_internal "$internal/tickets/pending"
curl_internal --json '{"guild_id":"123"}' "$internal/tickets/$ticket/acked"
curl_internal "$internal/tickets/pending"
kill "$api_pid"
```

`POST /api/guilds/{guild_id}/tickets/{ticket_id}/close` закрывает тикет с сайта. `POST /api/internal/tickets/{ticket_id}/close` делает это от лица пользователя Discord. Повторное закрытие возвращает тот же объект без второй записи журнала. `GET /api/internal/tickets/pending` выдаёт до 50 закрытых тикетов с каналами. В реальном сценарии бот отправляет `POST /api/internal/tickets/{ticket_id}/acked` только после удаления канала или подтверждения, что канал уже отсутствует. В примере второй вызов pending возвращает `[]`.

## Вход через Discord

В настройках приложения Discord зарегистрируйте адрес `http://127.0.0.1:8000/api/auth/discord/callback`. Заполните в корневом `.env` переменные `DISCORD_CLIENT_ID`, `DISCORD_CLIENT_SECRET` и `DISCORD_REDIRECT_URI`, затем перезапустите API на порту 8000. Откройте [дашборд](http://127.0.0.1:5173/dashboard) через тот же хост 127.0.0.1. Для прокси Vite оставьте `VITE_API_URL` пустым. [Документация Discord OAuth2](https://docs.discord.com/developers/topics/oauth2).

1. `GET /api/auth/discord/login` возвращает 307 в Discord со scope `identify guilds` и cookie `id_state` на пять минут.
2. Браузер вызывает `GET /api/auth/discord/callback`. При правильном state и успешном обмене кода сервер устанавливает `id_session` с HttpOnly и SameSite=Lax на семь дней и отвечает 303 на дашборд. При отмене входа вернётся 400, при ошибке Discord — 502.
3. `GET /api/me` возвращает ID, имя и аватар. `POST /api/auth/logout` удаляет сессию из базы и cookie. Секрет приложения и токен Discord остаются на сервере.

Следующие команды проверяют перенаправление и отказы без сессии. Для успешного входа используйте браузер. Не подставляйте в команды действующий код входа или cookie.

```bash
url=http://127.0.0.1:8000/api
curl -s -o /dev/null -w '%{http_code}\n' "$url/auth/discord/login"
curl -si "$url/auth/discord/callback?state=invalid"
curl -si "$url/me"
curl -si -X POST "$url/auth/logout"
curl -si "$url/guilds"
curl -si "$url/health"
```

Ожидаемые статусы по порядку — 307, 400, 401, 401, 401, 200. В режиме разработки без настроенного OAuth первые два запроса вернут 503. Проверить успешный вход без реального аккаунта Discord можно через тесты с подставными ответами провайдера.

```bash
python -m pip install -r requirements-dev.txt
pytest -q tests/test_api.py
```
