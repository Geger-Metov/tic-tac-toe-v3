import asyncio
import sys
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

# Locate the tic_tac_toe package and put its parent directory on sys.path. A static
# prepend_sys_path in alembic.ini cannot cover both layouts:
#   - locally:   <project_root>/src/tic_tac_toe
#   - in Docker: /app/tic_tac_toe (copied flat, see the Dockerfile)
# alembic.ini and migrations/ sit in the project root in both cases, so search from there.
_project_root = Path(__file__).resolve().parent.parent
for _candidate in (_project_root / "src", _project_root):
    if (_candidate / "tic_tac_toe").is_dir():
        sys.path.insert(0, str(_candidate))
        break
else:
    raise RuntimeError(
        "Could not find the tic_tac_toe package in <project_root>/src or <project_root>"
    )

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
from tic_tac_toe.infrastructure.database.base import Base
from tic_tac_toe.infrastructure.database.config import get_database_url

# The model imports are required: they register the tables in Base.metadata, which is
# what autogenerate (and `alembic check`) compares against.
from tic_tac_toe.infrastructure.persistence.model.game_model import GameModel  # noqa: F401
from tic_tac_toe.infrastructure.persistence.model.user_model import UserModel  # noqa: F401

target_metadata = Base.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    # alembic.ini deliberately has no "sqlalchemy.url"; take the URL from the same
    # function the app uses.
    url = get_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    configuration = config.get_section(config.config_ini_section, {})
    # Single source of truth for the DB URL, shared with the app (DATABASE_URL).
    configuration["sqlalchemy.url"] = get_database_url()

    connectable = async_engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""

    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
