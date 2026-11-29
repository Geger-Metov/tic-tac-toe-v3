from redis.asyncio import Redis

from tic_tac_toe.infrastructure.cache.redis_config import get_redis_url


def create_redis_client() -> Redis:
    """
    One client (and connection pool) for the whole app; connects lazily on the first
    command. decode_responses=True makes commands return str, which the stores rely on.
    """
    return Redis.from_url(get_redis_url(), decode_responses=True)
