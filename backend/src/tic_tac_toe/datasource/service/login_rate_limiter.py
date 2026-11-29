from redis.asyncio import Redis

from tic_tac_toe.domain.exception.auth_exceptions import TooManyLoginAttemptsError


class LoginRateLimiter:
    """
    Brute-force protection for /auth/login: at most max_attempts login attempts per
    login within a fixed window of window_seconds; after that the login is blocked until
    the window ends, even with the correct password. A successful login resets the counter.

    State is the Redis key "login_failures:<login>", whose TTL (set on the first attempt)
    is the window.

    Why the attempt is counted BEFORE the password check: with "read counter -> check
    password -> increment on failure", 100 concurrent requests would all read 0, all pass
    the limit check and all get a password check, defeating the limit. begin_attempt()
    instead does an atomic INCR first and decides from the returned number, so at most
    max_attempts requests per window reach the password check however many arrive at once.

    Deliberate properties:
      * Blocked attempts still increment the counter but do not extend the window.
      * Unknown logins are counted too; otherwise blocking (or not) would reveal
        whether a user exists.
      * Limits are per login, not per IP, because client IPs are unreliable behind a
        reverse proxy. Trade-off: an attacker can lock a victim's login for one window.
    """

    _PREFIX = "login_failures:"

    def __init__(self, redis: Redis, max_attempts: int, window_seconds: int) -> None:
        self._redis = redis
        self._max_attempts = max_attempts
        self._window_seconds = window_seconds

    async def begin_attempt(self, login: str) -> None:
        """
        Count a login attempt and raise TooManyLoginAttemptsError if it exceeds the limit.
        Call BEFORE the password check, once per attempt.
        """
        key = self._key(login)
        attempts = await self._redis.incr(key)

        # Set the TTL whenever it is missing (ttl < 0). INCR and EXPIRE are separate commands;
        # if the process died between them the key would never expire and the block
        # would be permanent. Checking on every attempt self-heals that.
        ttl = await self._redis.ttl(key)
        if ttl < 0:
            await self._redis.expire(key, self._window_seconds)
            ttl = self._window_seconds

        if attempts > self._max_attempts:
            raise TooManyLoginAttemptsError(retry_after_seconds=max(ttl, 1))

    async def reset(self, login: str) -> None:
        """Clear the counter (after a successful login)."""
        await self._redis.delete(self._key(login))

    def _key(self, login: str) -> str:
        return f"{self._PREFIX}{login}"
