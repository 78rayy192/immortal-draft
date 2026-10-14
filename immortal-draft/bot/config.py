#bot/config.py

"""Загрузка переменных окружения для бота."""
import os
from pathlib import Path

from dotenv import load_dotenv

# bot/config.py → bot/ → корень immortal-draft/
ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT / ".env"

if not ENV_PATH.exists():
    raise RuntimeError(
        f"Не найден {ENV_PATH}. Скопируй .env.example в .env в корне "
        f"репозитория (рядом с README.md) и заполни DISCORD_TOKEN."
    )

load_dotenv(ENV_PATH)


class Settings:
    DISCORD_TOKEN: str = os.getenv("DISCORD_TOKEN", "")
    DISCORD_CLIENT_ID: str = os.getenv("DISCORD_CLIENT_ID", "")
    API_BASE_URL: str = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
    HEARTBEAT_INTERVAL_SEC: int = int(os.getenv("HEARTBEAT_INTERVAL_SEC", "20"))

    @classmethod
    def validate(cls) -> None:
        if not cls.DISCORD_TOKEN:
            raise RuntimeError(
                "DISCORD_TOKEN пуст. Возьми токен у тимлида "
                "(Влад / 78rayy192) и положи в локальный .env."
            )


settings = Settings()