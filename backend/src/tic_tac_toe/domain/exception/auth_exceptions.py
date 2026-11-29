"""
Domain exceptions carry no HTTP knowledge: the services are business logic and should
not know that a wrong password is a 401 or a taken login a 409, so they can be reused
outside HTTP (CLI, gRPC). The web layer does the mapping.
"""


class InvalidCredentialsError(Exception):
    """Wrong or missing login/password; the web layer maps it to 401."""


class UserAlreadyExistsError(Exception):
    """A user with this login already exists; the web layer maps it to 409."""

    def __init__(self, login: str):
        super().__init__(f"User with login '{login}' already exists")
        self.login = login


class InvalidTokenError(Exception):
    """Token is malformed, expired, of the wrong type or (refresh) already used; the web
    layer maps it to 401. One class for all cases on purpose: distinguishing the reasons
    would turn the 401 into an oracle for attackers."""


class TooManyLoginAttemptsError(Exception):
    """Too many failed login attempts; the web layer maps it to 429 with Retry-After."""

    def __init__(self, retry_after_seconds: int):
        super().__init__(f"Too many login attempts, retry in {retry_after_seconds}s")
        self.retry_after_seconds = retry_after_seconds
