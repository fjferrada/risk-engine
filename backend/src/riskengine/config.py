"""Application configuration loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the RiskEngine backend."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # PostgreSQL
    postgres_user: str = "riskengine"
    postgres_password: str = "riskengine"
    postgres_db: str = "riskengine"
    postgres_host: str = "postgres"
    postgres_port: int = 5432

    # App
    log_level: str = "INFO"
    backend_cors_origins: Annotated[list[str], NoDecode] = Field(default_factory=lambda: ["*"])
    ingestor_url: str = "http://ingestor:8001"
    # Path prefix the API is mounted under behind the reverse proxy (e.g. "/api").
    # Leave empty for direct local access. Ensures OpenAPI/Swagger URLs are correct.
    api_root_path: str = ""

    # Analytics defaults
    trading_days_per_year: int = 252
    risk_free_rate: float = 0.0

    @field_validator("backend_cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def database_url(self) -> str:
        """Async SQLAlchemy connection URL (asyncpg driver)."""
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
