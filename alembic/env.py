"""
Alembic environment configuration.

Derives the database URL from the app's own settings (app/config.py)
so migrations always target the same database the API is configured
to use — sqlite by default (sample_db/sample.db), or MSSQL when
DB_TYPE=mssql is set in .env.
"""

import sys
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import engine_from_config, pool
from sqlalchemy.engine import URL

from alembic import context

# Make the app package importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import settings  # noqa: E402

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)


def get_url() -> str:
    if settings.db_type == "mssql":
        url = URL.create(
            "mssql+pyodbc",
            username=settings.db_user,
            password=settings.db_password.get_secret_value(),
            host=settings.db_server,
            database=settings.db_name,
            query={
                "driver": settings.db_driver,
                "Encrypt": "yes" if settings.db_encrypt else "no",
                "TrustServerCertificate": (
                    "yes" if settings.db_trust_server_certificate else "no"
                ),
            },
        )
        # Alembic's ConfigParser treats percent signs as interpolation tokens.
        return url.render_as_string(hide_password=False).replace("%", "%%")
    # sqlite
    sqlite_path = settings.sqlite_path
    if not Path(sqlite_path).is_absolute():
        sqlite_path = str(Path(__file__).resolve().parent.parent / sqlite_path)
    return f"sqlite:///{sqlite_path}"


config.set_main_option("sqlalchemy.url", get_url())

target_metadata = None


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
