from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Literal["local", "test", "staging", "production"] = "local"
    log_level: str = "INFO"

    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"

    db_server: str | None = None
    db_name: str | None = None
    db_user: str | None = None
    db_password: SecretStr | None = None
    db_driver: str = "ODBC Driver 17 for SQL Server"

    app_port: int = 8000
    app_host: str = "0.0.0.0"
    debug: bool = True
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    api_key: SecretStr | None = None
    metrics_enabled: bool = True

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value):
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
