"""Application configuration loaded from environment variables."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Global application settings loaded from .env / environment."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # ── LLM API keys ──────────────────────────────────────────────
    deepseek_api_key: str = ""
    openai_api_key: str = ""
    gemini_api_key: str = ""

    # ── Database ──────────────────────────────────────────────────
    database_url: str = "postgresql+asyncpg://app:dev_password@localhost:5432/stellar_narrative"
    chroma_host: str = "localhost"
    chroma_port: int = 8000

    # ── Logging ───────────────────────────────────────────────────
    log_level: str = "INFO"

    # ── Default provider ──────────────────────────────────────────
    default_llm_provider: str = "deepseek"

    # ── i18n ──────────────────────────────────────────────────────
    default_language: str = "zh-CN"


settings = Settings()
