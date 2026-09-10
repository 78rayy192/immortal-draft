# Почему после clone пусто и как получить файлы (pull)

Репозиторий: https://github.com/78rayy192/immortal-draft

## Почему файлов «не было»

Скорее всего ты склонировал репо **раньше**, когда в `main` ещё не было папки `web/` (лендинг и дашборд попали туда позже через merge).

Clone скачивает **снимок на момент команды**. Новые файлы сами не появятся — их нужно **подтянуть** командой `git pull`.

Ещё частые причины:
- смотришь не ту папку на диске;
- открыл старую копию проекта, а не ту, куда делал `git clone`;
- не на ветке `main`.

## Как пульнуть файлы (сделай так)

Открой **PowerShell** или **Git Bash** и зайди в папку репозитория:

```powershell
cd путь\к\immortal-draft
```

Проверь, что ты в git-репо:

```powershell
git status
```

Дальше:

```powershell
git checkout main
git pull origin main
```

После этого должна появиться папка `web/` и остальные новые файлы.

Проверка:

```powershell
dir
dir web
```

Должно быть примерно: `README.md`, `SETUP.md`, `TZ1week.pdf`, папка `web`.

## Если всё ещё пусто / ошибки

### 1) «not a git repository»
Ты не в папке клона. Найди папку `immortal-draft` и зайди в неё через `cd`.

### 2) Вообще не клонировал или потерял папку
Сделай заново:

```powershell
cd %USERPROFILE%\Desktop
git clone https://github.com/78rayy192/immortal-draft.git
cd immortal-draft
```

### 3) Хочешь увидеть файлы на сайте GitHub
Открой репо → ветка **main** (слева сверху).  
Там уже должны быть `web/` и остальные файлы.

## Коротко

| Что сделал | Что нужно |
|------------|-----------|
| Clone давно | `git checkout main` → `git pull origin main` |
| Папки нет / всё сломалось | заново `git clone ...` |
| Не понимаешь, где файлы | смотри ветку **main** на GitHub |

После `pull` можно запускать сайт:

```powershell
cd web
npm install
npm run dev
```

Откроется: http://127.0.0.1:5173
