import os

from tic_tac_toe.infrastructure.env import load_env

load_env()


def get_database_url() -> str:
    """
    Return the PostgreSQL connection string.

    DATABASE_URL (set by compose in Docker) wins; otherwise the URL is built from the
    POSTGRES_* variables, defaulting to localhost.
    """
    url = os.getenv("DATABASE_URL")
    if url:
        return url

    user = os.getenv("POSTGRES_USER", "user")
    password = os.getenv("POSTGRES_PASSWORD", "user")
    db = os.getenv("POSTGRES_DB", "ttt_db")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")

    return f"postgresql+asyncpg://{user}:{password}@{host}:{port}/{db}"
