# Danill API

Базовый backend на FastAPI для взаимодействия сайта и бота.

В проекте реализованы:
- FastAPI backend
- `GET /api/health` для проверки API
- CORS для frontend (`localhost:5173`, `127.0.0.1:5173`)
- отдельные `config.py` и `routers.py`
- `.env.example` для конфигурации

## Запуск

```bash
python -m venv .venv
pip install -r api/requirements.txt
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload

