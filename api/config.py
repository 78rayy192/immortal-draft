import os

from dotenv import load_dotenv

load_dotenv()

CORS_ORIGINS = [
    "http://127.0.0.1:5173",
    "http://localhost:5173",
]

APP_ENV = os.getenv("APP_ENV", "dev")
API_HOST = os.getenv("API_HOST", "127.0.0.1")
API_PORT = int(os.getenv("API_PORT", "8000"))
