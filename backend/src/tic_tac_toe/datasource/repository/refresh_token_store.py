from datetime import timedelta
from uuid import UUID

from redis.asyncio import Redis


class RefreshTokenStore:
    """
    Redis registry of issued, not-yet-used refresh tokens.

    Each token is stored as "refresh_token:<jti>" -> user UUID with a TTL equal to the
    token lifetime, which gives:
      * single use: claim() is GETDEL, an atomic read-and-delete, so two concurrent
        requests with the same token cannot both succeed;
      * cleanup: Redis expires old keys itself;
      * unknown, already used and expired tokens all look the same (no key).
    If Redis loses its data, all issued refresh tokens become invalid and users must log
    in again; acceptable here, and compose enables AOF persistence.
    """

    _PREFIX = "refresh_token:"

    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def register(self, jti: UUID, user_id: UUID, ttl: timedelta) -> None:
        # max(..., 1): Redis rejects SET ... EX 0.
        await self._redis.set(self._key(jti), str(user_id), ex=max(int(ttl.total_seconds()), 1))

    async def claim(self, jti: UUID) -> UUID | None:
        """Return the owner's UUID and mark the token used; None if unknown, used or expired."""
        value = await self._redis.getdel(self._key(jti))
        if value is None:
            return None
        if isinstance(value, bytes):
            value = value.decode()
        return UUID(value)

    def _key(self, jti: UUID) -> str:
        return f"{self._PREFIX}{jti}"
