import os
from dotenv import load_dotenv

load_dotenv()

APP_ENV = os.getenv("APP_ENV", "dev")
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://127.0.0.1:5173,http://localhost:5173",
    ).split(",")
    if origin.strip()
]

# Set a long random value in .env. Empty key intentionally denies all
# requests to /api/internal/* instead of silently disabling authentication.
INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY", "").strip()
BOT_OFFLINE_AFTER_SEC = int(os.getenv("BOT_OFFLINE_AFTER_SEC", "60"))
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./immortal.db")

DISCORD_CLIENT_ID = os.getenv("DISCORD_CLIENT_ID", "").strip()
DISCORD_CLIENT_SECRET = os.getenv("DISCORD_CLIENT_SECRET", "").strip()
DISCORD_REDIRECT_URI = os.getenv(
    "DISCORD_REDIRECT_URI", "http://127.0.0.1:8000/api/auth/discord/callback"
)
DASHBOARD_URL = os.getenv("DASHBOARD_URL", "http://127.0.0.1:5173/dashboard")
