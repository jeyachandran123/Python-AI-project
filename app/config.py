from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Ollama
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"

    # MSSQL
    db_server: str = "localhost"
    db_name: str = "your_database"
    db_user: str = "sa"
    db_password: str = "your_password"

    # App
    app_port: int = 8000
    app_host: str = "0.0.0.0"
    debug: bool = True

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
