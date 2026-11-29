import os

from tic_tac_toe.infrastructure.env import load_env

load_env()


def get_redis_url() -> str:
    """REDIS_URL if set (compose), else built from REDIS_HOST/REDIS_PORT (localhost:6379)."""
    url = os.getenv("REDIS_URL")
    if url:
        return url

    host = os.getenv("REDIS_HOST", "localhost")
    port = os.getenv("REDIS_PORT", "6379")
    return f"redis://{host}:{port}/0"
