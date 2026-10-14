# Гайд для команды — Git + репозиторий IMMORTAL DRAFT

Репозиторий: **https://github.com/78rayy192/immortal-draft** (закрытый)

Тебе должен прийти инвайт на GitHub. Прими его, иначе клонировать не получится.

---

## 1. Аккаунт GitHub

1. Зарегистрируйся: https://github.com/signup  
   (или зайди, если аккаунт уже есть)
2. Открой письмо/уведомление с приглашением в репо и нажми **Accept invitation**  
   Прямая ссылка на инвайты: https://github.com/notifications  
   Или: https://github.com/78rayy192/immortal-draft/invitations

---

## 2. Установка Git (Windows)

1. Скачай установщик: https://git-scm.com/download/win  
2. Запусти `.exe`, везде можно жать **Next** (настройки по умолчанию ок)
3. Открой **PowerShell** или **Git Bash** и проверь:

```powershell
git --version
```

Должно показать что-то вроде `git version 2.x.x`.

### Имя и почта (один раз)

Подставь свои данные (почта — та же, что на GitHub, или noreply с GitHub):

```powershell
git config --global user.name "Твоё Имя"
git config --global user.email "твоя@почта.com"
```

Почту noreply можно взять в GitHub → **Settings** → **Emails** → скопировать `...@users.noreply.github.com`.

---

## 3. Вход в GitHub из Git (чтобы пушить)

Самый простой способ — **GitHub CLI**:

1. Установи: https://cli.github.com/  
   Или в PowerShell:

```powershell
winget install --id GitHub.cli -e
```

2. Перезапусти терминал, затем:

```powershell
gh auth login
```

3. Выбери:
   - **GitHub.com**
   - **HTTPS**
   - **Login with a web browser**
4. Открой ссылку, введи код — готово.

Проверка:

```powershell
gh auth status
```

---

## 4. Скачать репозиторий (clone)

Выбери папку, куда класть проект (например Desktop), и выполни:

```powershell
cd $HOME\Desktop
git clone https://github.com/78rayy192/immortal-draft.git
cd immortal-draft
```

После этого у тебя локальная копия, уже связанная с remote `origin`.

Проверка связи:

```powershell
git remote -v
```

Должно быть:

```
origin  https://github.com/78rayy192/immortal-draft.git (fetch)
origin  https://github.com/78rayy192/immortal-draft.git (push)
```

---

## 5. Базовый рабочий цикл

### Получить чужие обновления

```powershell
git pull
```

### Сохранить свои изменения и отправить

```powershell
git status
git add .
git commit -m "Кратко: что сделал"
git push
```

Если `git push` просит логин — ещё раз прогони `gh auth login` (см. шаг 3).

---

## 6. Если что-то не работает

| Проблема | Что сделать |
|----------|-------------|
| `Repository not found` | Не принят инвайт или не тот аккаунт GitHub |
| `Authentication failed` | `gh auth login` заново |
| `git` не находится | Переустанови Git и **закрой/открой** терминал |
| Конфликт при `pull` | Напиши тимлиду, не ломай файлы сам наугад |

---

## Краткий чеклист

- [ ] Аккаунт GitHub
- [ ] Принят инвайт в `immortal-draft`
- [ ] Установлен Git (`git --version`)
- [ ] Настроены `user.name` и `user.email`
- [ ] `gh auth login` пройден
- [ ] Сделан `git clone` репозитория
- [ ] `git remote -v` показывает правильный `origin`
