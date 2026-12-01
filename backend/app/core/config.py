
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

# Путь к директории backend/
BACKEND_DIR = Path(__file__).resolve().parents[2]

class Settings(BaseSettings):
    # Application
    APP_NAME: str = "Forma"
    DEBUG: bool = False
    TESTING: bool = False

    # PostgreSQL
    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 5434
    DB_USER: str = "forma"
    DB_PASS: str
    DB_NAME: str = "forma"

    # JWT
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Frontend
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://localhost:8089",
    ]

    @property
    def DATABASE_URL_asyncpg(self) -> str:
        return URL.create(
            drivername="postgresql+asyncpg",
            username=self.DB_USER,
            password=self.DB_PASS,
            host=self.DB_HOST,
            port=self.DB_PORT,
            database=self.DB_NAME,
        ).render_as_string(hide_password=False)

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

@lru_cache
def get_settings() -> Settings:
    return Settings()

settings = get_settings()