import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"

load_dotenv(ENV_FILE, override=True)


class Settings:
    APP_NAME = "Pitch X-Ray"
    APP_VERSION = "1.0.0"

    # Sportmonks
    SPORTMONKS_API_TOKEN = os.getenv("SPORTMONKS_API_TOKEN", "")
    SPORTMONKS_BASE_URL = os.getenv(
        "SPORTMONKS_BASE_URL",
        "https://cricket.sportmonks.com/api/v2.0"
    )
    SPORTMONKS_POLL_INTERVAL = int(
        os.getenv("SPORTMONKS_POLL_INTERVAL", "20")
    )

    # Gemini
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    GEMINI_TIMEOUT = int(os.getenv("GEMINI_TIMEOUT", "25"))

    # MySQL
    MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "pitch_xray")
    MYSQL_USER = os.getenv("MYSQL_USER", "")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_SSL_CA = os.getenv("MYSQL_SSL_CA", "")

    # Redis / Memurai
    REDIS_HOST = os.getenv("REDIS_HOST", "127.0.0.1")
    REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB = int(os.getenv("REDIS_DB", "0"))
    REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", "")

    API_TIMEOUT = 20.0


settings = Settings()