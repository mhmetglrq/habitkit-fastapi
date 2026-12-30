from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")
    app_name: str = "HabitKit API"
    environment: str = "development"
    debug: bool = True
    cors_origins: list[str] = ["http://localhost:3000"]
    database_url: str
    db_echo: bool = False
    llm_base_url: str = "http://localhost:11434/v1"
    llm_model: str = "qwen3:8b"
    llm_api_key: str = "ollama"
    llm_timeout: float = 120.0
    llm_max_retries: int = 2
    openai_api_key: str = ""
    llm_reasoning_effort: str = "none"
    embedding_model: str = "text-embedding-3-small"
    


@lru_cache
def get_settings() -> Settings:
    return Settings()
