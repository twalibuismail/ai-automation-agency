"""Application configuration.

Loaded from environment variables (and .env file via python-dotenv).
Fails fast at import time if required variables are missing.

Usage:
    from agency.config import settings
    print(settings.anthropic_api_key)
"""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from agency.models import DEFAULT_MODEL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── LLM ──────────────────────────────────────────────────────────────────
    anthropic_api_key: str = Field(description="Anthropic API key (required)")
    model: str = Field(default=DEFAULT_MODEL, description="Default Claude model to use")

    # ── Storage ───────────────────────────────────────────────────────────────
    db_path: str = Field(default="./data/agency.db", description="Path to SQLite database")
    chroma_path: str = Field(default="./data/chroma", description="ChromaDB persistence directory")

    # ── Agent behaviour ───────────────────────────────────────────────────────
    max_iterations: int = Field(default=10, description="Max tool-call rounds per agent run")
    log_level: str = Field(default="INFO", description="Log level: DEBUG|INFO|WARNING|ERROR")


# Module-level singleton — import this everywhere
settings = Settings()  # type: ignore[call-arg]
