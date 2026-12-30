from functools import lru_cache
from typing import Literal

from openai.types.shared import ReasoningEffort
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")
    app_name: str = "HabitKit API"
    # Not a plain str: a typo such as "prod" must fail at startup, not open the dev routes.
    environment: Literal["development", "production"] = "development"
    debug: bool = True
    cors_origins: list[str] = ["http://localhost:3000"]
    database_url: str
    db_echo: bool = False
    llm_base_url: str = "http://localhost:11434/v1"
    llm_model: str = "qwen3:8b"
    llm_api_key: str = "ollama"
    llm_timeout: float = Field(default=30.0, gt=0)  # one attempt
    llm_total_timeout: float = Field(default=45.0, gt=0, le=45)  # all attempts
    llm_max_retries: int = Field(default=2, ge=0)
    openai_api_key: str = ""
    llm_reasoning_effort: ReasoningEffort = "none"
    embedding_model: str = "text-embedding-3-large"
    moderation_model: str = "omni-moderation-latest"
    quota_secret: str = Field(min_length=32)
    quota_install_daily: int = 5
    quota_ip_daily: int = 100
    quota_global_daily: int = 2000
    # Set only behind a proxy that always overwrites this header.
    client_ip_header: str | None = None

    @field_validator("database_url")
    @classmethod
    def use_psycopg(cls, value: str) -> str:
        """Hosting providers give postgresql://, SQLAlchemy needs the driver name."""
        return value.replace("postgresql://", "postgresql+psycopg://", 1)

@lru_cache
def get_settings() -> Settings:
    return Settings()  # pyright: ignore[reportCallIssue]  (read from env)
