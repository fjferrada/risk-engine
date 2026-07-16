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

    # LLM agent ("AI Risk Analyst")
    # Provider selects which OpenAI-compatible endpoint to talk to.
    llm_provider: str = "ollama"  # "ollama" | "openai"
    llm_model: str = "llama3.1"
    llm_temperature: float = 0.2
    # Ollama exposes an OpenAI-compatible API under /v1.
    ollama_base_url: str = "http://localhost:11434/v1"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    # Upper bound on tool-call rounds per chat turn (guards against loops).
    agent_max_tool_calls: int = 4

    @property
    def llm_base_url(self) -> str:
        """Resolve the OpenAI-compatible base URL for the active provider."""
        if self.llm_provider.lower() == "openai":
            return self.openai_base_url
        return self.ollama_base_url

    @property
    def llm_api_key(self) -> str:
        """API key for the active provider (Ollama ignores it, but one is required)."""
        if self.llm_provider.lower() == "openai":
            return self.openai_api_key
        return self.openai_api_key or "ollama"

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
