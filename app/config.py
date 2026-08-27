"""Typed application configuration loaded from environment variables."""

from __future__ import annotations

from typing import Literal
from urllib.parse import urlparse

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Validated settings for development, testing, and production.

    ``APP_DEBUG`` is intentionally namespaced. Generic ``DEBUG`` variables are
    commonly set by shells and build tools and previously made this application
    fail during import when their value was not a valid boolean.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    environment: Literal["development", "testing", "production"] = Field(
        default="development", validation_alias="APP_ENV"
    )

    # Ollama
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    ollama_connect_timeout_seconds: float = Field(default=5.0, gt=0, le=60)
    ollama_generate_timeout_seconds: float = Field(default=120.0, gt=0, le=600)

    # Database
    db_type: Literal["sqlite", "mssql"] = "sqlite"
    sqlite_path: str = "sample_db/sample.db"
    db_server: str = ""
    db_name: str = ""
    db_user: str = ""
    db_password: SecretStr = SecretStr("")
    db_driver: str = "ODBC Driver 17 for SQL Server"
    db_connect_timeout_seconds: int = Field(default=10, ge=1, le=120)
    db_encrypt: bool = True
    db_trust_server_certificate: bool = False

    # App
    app_port: int = Field(default=8000, ge=1, le=65535)
    app_host: str = "0.0.0.0"  # nosec B104  # noqa: S104 - configurable bind
    debug: bool = Field(default=False, validation_alias="APP_DEBUG")
    api_version: str = Field(default="v1", pattern=r"^v[1-9][0-9]*$")

    # Security
    api_key: SecretStr = SecretStr("change-me-dev-key")
    auth_enabled: bool = True
    cors_origins: str = ""

    # Logging / observability
    log_level: Literal[
        "TRACE", "DEBUG", "INFO", "SUCCESS", "WARNING", "ERROR", "CRITICAL"
    ] = "INFO"
    log_file: str = "logs/app.log"
    metrics_enabled: bool = True

    @model_validator(mode="after")
    def validate_environment(self) -> Settings:
        parsed_ollama_url = urlparse(self.ollama_url)
        if (
            parsed_ollama_url.scheme not in {"http", "https"}
            or not parsed_ollama_url.netloc
        ):
            raise ValueError("OLLAMA_URL must be an absolute HTTP(S) URL")

        for origin in self.allowed_cors_origins:
            if origin == "*":
                continue
            parsed_origin = urlparse(origin)
            if (
                parsed_origin.scheme not in {"http", "https"}
                or not parsed_origin.netloc
            ):
                raise ValueError(
                    "CORS_ORIGINS entries must be absolute HTTP(S) origins"
                )

        if self.db_type == "mssql":
            missing = [
                name
                for name, value in {
                    "DB_SERVER": self.db_server,
                    "DB_NAME": self.db_name,
                    "DB_USER": self.db_user,
                    "DB_PASSWORD": self.db_password.get_secret_value(),
                }.items()
                if not value
            ]
            if missing:
                raise ValueError(
                    "MSSQL configuration is incomplete; missing " + ", ".join(missing)
                )

        if self.environment == "production":
            if self.debug:
                raise ValueError("APP_DEBUG must be false in production")
            if not self.auth_enabled:
                raise ValueError("AUTH_ENABLED must be true in production")
            api_key = self.api_key.get_secret_value()
            if api_key == "change-me-dev-key" or len(api_key) < 32:
                raise ValueError("API_KEY must be a strong value in production")
            origins = self.allowed_cors_origins
            if not origins or "*" in origins:
                raise ValueError("CORS_ORIGINS must be explicit in production")
            if self.db_type != "mssql":
                raise ValueError("DB_TYPE must be mssql in production")

        return self

    @property
    def allowed_cors_origins(self) -> list[str]:
        """Return normalized CORS origins for the active environment."""
        configured = [
            origin.strip() for origin in self.cors_origins.split(",") if origin.strip()
        ]
        if configured:
            return configured
        if self.environment in {"development", "testing"} and self.debug:
            return ["*"]
        return []


settings = Settings()
