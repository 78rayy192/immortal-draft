# Immortal Draft

Discord-бот, FastAPI и дашборд для управления серверами. В дашборде доступны настройки модулей, предупреждения, участники, журнал и тикеты.

## Запуск

Вариант для Linux и macOS, проверенный с Python 3.12. Из корня репозитория

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
test -f .env || cp .env.example .env
test -f web/.env.local || cp web/.env.example web/.env.local
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

В другом терминале

```bash
cd web
npm ci
npm run dev
```

Откройте [сайт](http://127.0.0.1:5173), [модули](http://127.0.0.1:5173/modules), [дашборд](http://127.0.0.1:5173/dashboard) или [Swagger](http://127.0.0.1:8000/docs). В dev с пустым DISCORD_CLIENT_SECRET доступен локальный режим. При создании пустой dev-базы автоматически добавляется Demo Guild с примерами. Для доступа через Discord следуйте [инструкции API](api/README.md).

## Подключение Discord

В корневом `.env` задайте DISCORD_TOKEN и общий INTERNAL_API_KEY для API и бота. Перезапустите API после изменения окружения. В `web/.env.local` задайте VITE_BOT_INVITE_URL по [инструкции бота](bot/README.md). VITE_API_URL оставьте пустым для прокси Vite. В отдельном терминале из корня выполните

```bash
source .venv/bin/activate
python -m bot.main
```

## Проверки

```bash
pytest
cd web
npm run build
npm run lint
```

Тесты используют временную БД и запускаются без подключения к Discord.

## ТЗ

[Неделя 1](TZ1week.pdf) · [Неделя 2](TZ2week.md) · [Неделя 3](TZ3week.md)
