"""Ingestor configuration."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    postgres_user: str = "riskengine"
    postgres_password: str = "riskengine"
    postgres_db: str = "riskengine"
    postgres_host: str = "postgres"
    postgres_port: int = 5432

    log_level: str = "INFO"
    ingest_schedule_hour: int = 6
    ingest_history_days: int = 1825

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
