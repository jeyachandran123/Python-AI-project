from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Ollama
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"

    # Database
    # "sqlite" (default — uses the bundled sample DB, no setup required)
    # or "mssql" (production — requires DB_SERVER/DB_NAME/DB_USER/DB_PASSWORD)
    db_type: str = "sqlite"
    sqlite_path: str = "sample_db/sample.db"

    # MSSQL (only used when db_type="mssql")
    db_server: str = ""
    db_name: str = ""
    db_user: str = ""
    # SecretStr keeps the password out of logs, tracebacks, and repr()
    # output. Use .get_secret_value() to access the raw string. In
    # production this value should be injected via your secret store
    # (see app/secrets.py) rather than committed to .env.
    db_password: SecretStr = SecretStr("")

    # App
    app_port: int = 8000
    # "0.0.0.0" lets the ASP.NET host and Swagger UI reach this service.
    # In production, either override APP_HOST=127.0.0.1 in .env (if a
    # reverse proxy runs on the same machine) or restrict at the firewall.
    # Confirmed false positive: this is a configurable default, not a
    # hardcoded production value. Override with APP_HOST env var.
    app_host: str = (
        "0.0.0.0"  # nosec B104  # noqa: S104 - intentional, override via APP_HOST
    )
    debug: bool = True

    # API versioning — endpoints are registered both under /api/v1/...
    # (for new clients) and unprefixed (for existing local integrations).
    api_version: str = "v1"

    # Security
    # API key required on all /pos and /erp endpoints (versioned and
    # unversioned) via the "X-API-Key" header. SecretStr keeps this out
    # of logs/repr(). Use .get_secret_value() to compare against the
    # incoming header. Generate a strong random value for production
    # (see app/secrets.py for where this would come from in a vault
    # deployment).
    api_key: SecretStr = SecretStr("change-me-dev-key")
    auth_enabled: bool = True

    # Comma-separated list of allowed CORS origins, e.g.
    # "http://localhost:5000,https://erp.mycompany.local"
    # If empty and debug=True, falls back to "*" for local development.
    cors_origins: str = ""

    # Logging
    log_level: str = "INFO"
    log_file: str = "logs/app.log"

    # Observability
    # Exposes Prometheus-format metrics at GET /metrics (and
    # /api/v1/metrics). Disable in environments without a Prometheus
    # scraper to avoid unnecessary instrumentation overhead.
    metrics_enabled: bool = True


settings = Settings()
