# Immortal Draft API (Даниил)

Каркас FastAPI для сайта и бота.

- `GET /api/health` → `{"ok": true}`
- CORS для `http://127.0.0.1:5173` и `http://localhost:5173`
- настройки из `.env`

## Установка

Из корня репозитория:

```bash
python -m venv .venv
```

Windows:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r api/requirements.txt
```

Скопируй `.env.example` → `.env` (секреты не коммитить).

## Запуск

Из корня репозитория:

```bash
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

Проверка: http://127.0.0.1:8000/api/health
