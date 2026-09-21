# Danill API

Базовый backend на FastAPI для взаимодействия сайта и бота.

В проекте реализованы:
- FastAPI backend
- `GET /api/health` для проверки API
- CORS для frontend (`localhost:5173`, `127.0.0.1:5173`)
- отдельные `config.py` и `routes.py`
- `.env.example` для конфигурации

## Запуск

```bash
git clone <repository-url>
cd danill-api

python -m venv .venv