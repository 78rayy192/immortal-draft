### BUG-001 · GET /api/status возвращает 404

**Критичность:** блокер (для критерия «на дашборде виден статус бота» из живого API)  
**Где:** API · `GET /api/status` · ветка `feat/daniil-api`  
**Дата:** 01.10.2026

### Шаги

1. Запустить API: `python -m uvicorn api.main:app --host 127.0.0.1 --port 8000`
2. Открыть `http://127.0.0.1:8000/api/health` — убедиться, что API жив.
3. Открыть `http://127.0.0.1:8000/api/status`

### Ожидание

HTTP 200 и JSON со статусом бота (например `online` / `last_heartbeat`).

### Факт

HTTP **404 Not Found**. Эндпоинт не реализован в текущем каркасе API.

### Скрин / лог

Ответ сервера: `404`.  
При этом `/api/health` отвечает `{"ok": true}`.

### Окружение

- OS: Windows 11
- API: uvicorn `api.main:app` на `127.0.0.1:8000`
- Ветка кода API: `feat/daniil-api`

### Примечание

Ожидается от роли Backend #2 (Герман) + heartbeat от бота. Не регрессия фронта: UI дашборда уже умеет читать `/api/status`.

---

### Статус (неделя 3)

**Закрыт.** `GET /api/status` реализован в `api/routes.py` и `api/crud.py`, возвращает JSON статуса бота (`online`, `status`, `last_heartbeat`, `guild_count`, `latency_ms`). Проверено тестами `test_heartbeat_and_guilds` и `test_swagger_contract`.
