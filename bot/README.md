# Immortal Draft — бот

## Запуск из корня репозитория

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r bot/requirements.txt
cp .env.example .env             # токен и ключ — у тимлида
python -m bot.main