### BUG-002 · GET /api/guilds возвращает 404

**Критичность:** средний  
**Где:** API · `GET /api/guilds` · ветка `feat/daniil-api`  
**Дата:** 01.10.2026

### Шаги

1. Запустить API на `127.0.0.1:8000`.
2. Вызвать `http://127.0.0.1:8000/api/guilds`

### Ожидание

HTTP 200 и список серверов (или demo guild).

### Факт

HTTP **404 Not Found**. Селектор сервера на дашборде не может получить данные из API.

### Скрин / лог

`GET /api/guilds` → 404.  
`GET /api/health` → 200 `{"ok": true}`.

### Окружение

- OS: Windows 11
- API: uvicorn локально
- Ветка: `feat/daniil-api`

### Примечание

Зона Германа (SQL / seed Demo Guild). Фронт селектор уже готов.

---

### Статус (неделя 3)

**Закрыт.** `GET /api/guilds` реализован в `api/routes.py` и `api/crud.py`, возвращает серверы с `bot_present = true` (в локальном режиме — включая Demo Guild). Проверено тестами `test_settings_and_audit` и `test_heartbeat_and_guilds`.
