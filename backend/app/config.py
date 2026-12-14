import os

from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


class Settings:

    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")

    DB_PORT = int(os.getenv("DB_PORT", "5432"))

    DB_NAME = os.getenv("DB_NAME", "industrial_iot")

    DB_USER = os.getenv("DB_USER", "iot_app")

    DB_PASSWORD = os.environ["DB_PASSWORD"]

    DB_LOG_INTERVAL = float(
        os.getenv("DB_LOG_INTERVAL", "5")
    )


settings = Settings()