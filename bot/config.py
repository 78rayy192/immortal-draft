"""Конфиг бота: читает .env из корня репозитория."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT / ".env"

if not ENV_PATH.exists():
    raise RuntimeError(
        f"Не найден {ENV_PATH}. Скопируй .env.example → .env в корне "
        f"репозитория и заполни DISCORD_TOKEN и INTERNAL_API_KEY."
    )

load_dotenv(ENV_PATH)


class Settings:
    DISCORD_TOKEN: str = os.getenv("DISCORD_TOKEN", "")
    DISCORD_CLIENT_ID: str = os.getenv("DISCORD_CLIENT_ID", "")
    API_BASE_URL: str = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")

    # Внутренний ключ (X-Internal-Key)
    INTERNAL_API_KEY: str = os.getenv("INTERNAL_API_KEY", "")

    HEARTBEAT_INTERVAL_SEC: int = int(os.getenv("HEARTBEAT_INTERVAL_SEC", "20"))
    SETTINGS_REFRESH_SEC: int = int(os.getenv("SETTINGS_REFRESH_SEC", "60"))
    BOT_OFFLINE_AFTER_SEC: int = int(os.getenv("BOT_OFFLINE_AFTER_SEC", "60"))

    @classmethod
    def validate(cls) -> None:
        if not cls.DISCORD_TOKEN:
            raise RuntimeError(
                "DISCORD_TOKEN пуст. Возьми токен у тимлида (Влад / 78rayy192)."
            )
        if not cls.INTERNAL_API_KEY:
            raise RuntimeError(
                "INTERNAL_API_KEY пуст — без него API вернёт 401 на внутренние роуты."
            )


settings = Settings()