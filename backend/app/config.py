import os

from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


class Settings:

    # ==========================================
    # DATABASE CONFIGURATION
    # ==========================================

    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")

    DB_PORT = int(os.getenv("DB_PORT", "5432"))

    DB_NAME = os.getenv("DB_NAME", "industrial_iot")

    DB_USER = os.getenv("DB_USER", "iot_app")

    DB_PASSWORD = os.environ["DB_PASSWORD"]

    DB_LOG_INTERVAL = float(
        os.getenv("DB_LOG_INTERVAL", "5")
    )


    # ==========================================
    # JWT CONFIGURATION
    # ==========================================

    JWT_SECRET_KEY = os.environ["JWT_SECRET_KEY"]

    JWT_ALGORITHM = os.getenv(
        "JWT_ALGORITHM", "HS256"
    )

    JWT_ISSUER = os.getenv(
        "JWT_ISSUER", "industrial-iot-platform"
    )

    JWT_AUDIENCE = os.getenv(
        "JWT_AUDIENCE", "industrial-iot-dashboard"
    )

    ACCESS_TOKEN_EXPIRE_MINUTES = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15")
    )

    REFRESH_TOKEN_EXPIRE_HOURS = int(
        os.getenv("REFRESH_TOKEN_EXPIRE_HOURS", "8")
    )


    # ==========================================
    # DATA ENCRYPTION
    # ==========================================

    DATA_ENCRYPTION_KEY = os.environ[
        "DATA_ENCRYPTION_KEY"
    ]


    # ==========================================
    # COOKIE CONFIGURATION
    # ==========================================

    COOKIE_SECURE = (
        os.getenv("COOKIE_SECURE", "true")
        .strip()
        .lower() == "true"
    )

    COOKIE_SAMESITE = os.getenv(
        "COOKIE_SAMESITE", "lax"
    )

    REFRESH_COOKIE_NAME = os.getenv(
        "REFRESH_COOKIE_NAME", "refresh_token"
    )


    # ==========================================
    # LOGIN SECURITY
    # ==========================================

    MAX_LOGIN_ATTEMPTS = int(
        os.getenv("MAX_LOGIN_ATTEMPTS", "5")
    )

    LOGIN_LOCK_MINUTES = int(
        os.getenv("LOGIN_LOCK_MINUTES", "15")
    )


    # ==========================================
    # CORS AND CSRF CONFIGURATION
    # ==========================================

    AUTH_ALLOWED_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "AUTH_ALLOWED_ORIGINS",
            (
                "http://localhost:5173,"
                "http://127.0.0.1:5173,"
                "http://127.0.0.1:8000,"
                "http://localhost:8000"
            )
        ).split(",")
        if origin.strip()
    ]


settings = Settings()