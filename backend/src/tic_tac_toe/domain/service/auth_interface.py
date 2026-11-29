from abc import ABC, abstractmethod
from uuid import UUID

from tic_tac_toe.domain.model.user import User


class IAuthService(ABC):
    """
    Token pairs are returned as a plain (accessToken, refreshToken) tuple rather than the
    web model JwtResponse: the domain layer must not know about Pydantic/HTTP.
    """

    @abstractmethod
    async def register(self, login: str, password: str) -> User:
        """Raise UserAlreadyExistsError if the login is taken."""

    @abstractmethod
    async def authenticate(self, login: str, password: str) -> tuple[str, str]:
        """Raise InvalidCredentialsError for a wrong login/password and
        TooManyLoginAttemptsError if the login has used up its attempts."""

    @abstractmethod
    async def refresh_access_token(self, refresh_token: str) -> tuple[str, str]:
        """
        Raise InvalidTokenError if the refresh token is malformed, expired, of the wrong
        type or already used. Refresh tokens are single-use, so on success the token is
        consumed and a NEW pair is returned, not just a new access token.
        """

    @abstractmethod
    async def refresh_refresh_token(self, refresh_token: str) -> tuple[str, str]:
        """
        Same behavior as refresh_access_token: refresh tokens are single-use, so both
        methods consume the input token and return a full new pair. They are separate
        only because the API exposes two endpoints, not because behavior differs.
        """

    @abstractmethod
    async def get_user_id_from_access_token(self, access_token: str) -> UUID:
        """Raise InvalidTokenError if the access token is malformed, expired or wrongly typed."""
