"""Alembic environment script.

Loads the database URL from application settings and uses the SQLAlchemy
``Base`` metadata for autogeneration. No business tables are defined yet
in this milestone.
"""

import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.config.settings import get_settings
from app.utils.database import Base, _normalize_db_url

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Inject runtime DB URL from programmatic caller or settings (preferring unpooled URL for DDL/migrations).
settings = get_settings()
caller_url = config.attributes.get("sqlalchemy_url") or config.get_main_option("sqlalchemy.url")
migration_url = (
    str(caller_url).strip()
    if caller_url
    else (os.getenv("DATABASE_URL_UNPOOLED", "").strip() or settings.database_url)
)
normalized_url = _normalize_db_url(migration_url)
config.set_main_option("sqlalchemy.url", normalized_url.replace("%", "%%"))

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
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
    """Run migrations in 'online' mode."""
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
