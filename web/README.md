# Frontend — Immortal Draft

Сайт на **React + Vite + TypeScript**.

Сейчас в этой ветке сделан **дашборд** (Влад): статусы API/бота и выбор сервера.

## Запуск

```bash
cd web
npm install
npm run dev
```

Открой: http://127.0.0.1:5173

## Что смотреть

- `/` и `/dashboard` — дашборд
- Статус API: `GET /api/health`
- Статус бота: `GET /api/status`
- Список серверов: `GET /api/guilds`

API должен быть на `http://127.0.0.1:8000`.  
Если API выключен, на дашборде будет сообщение **«API недоступен»**.

## Структура

```
web/src/
  api/client.ts              — запросы к API
  components/dashboard/      — сайдбар, статусы, селектор сервера
  pages/DashboardPage.tsx    — страница дашборда
```

## Команды

| Команда | Что делает |
|---------|------------|
| `npm run dev` | локальный сервер |
| `npm run build` | сборка |
| `npm run preview` | посмотреть сборку |
