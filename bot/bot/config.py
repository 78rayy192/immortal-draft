#bot/config.py

"""Загрузка переменных окружения для бота."""
import os
from pathlib import Path

from dotenv import load_dotenv

# .env лежит в корне проекта (рядом с README)
ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


class Settings:
    DISCORD_TOKEN: str = os.getenv("DISCORD_TOKEN", "")
    DISCORD_CLIENT_ID: str = os.getenv("DISCORD_CLIENT_ID", "")
    API_BASE_URL: str = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
    HEARTBEAT_INTERVAL_SEC: int = int(os.getenv("HEARTBEAT_INTERVAL_SEC", "20"))

    @classmethod
    def validate(cls) -> None:
        if not cls.DISCORD_TOKEN:
            raise RuntimeError(
                "DISCORD_TOKEN пуст. Возьми токен у тимлида (Влад / 78rayy192) "
                "и положи в локальный .env. Токен НЕ коммитить."
            )


settings = Settings()