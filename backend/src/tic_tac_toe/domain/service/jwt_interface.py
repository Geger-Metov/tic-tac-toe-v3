from abc import ABC, abstractmethod
from uuid import UUID

from tic_tac_toe.domain.model.user import User


class IJwtProvider(ABC):
    """
    Pure JWT encode/decode wrapper (PyJWT). It is stateless and touches no storage;
    tracking whether a refresh token was already used is AuthService's job.
    """

    @abstractmethod
    def generate_access_token(self, user: User) -> str:
        pass

    @abstractmethod
    def generate_refresh_token(self, user: User) -> str:
        pass

    @abstractmethod
    def validate_access_token(self, token: str) -> bool:
        pass

    @abstractmethod
    def validate_refresh_token(self, token: str) -> bool:
        pass

    @abstractmethod
    def get_user_id(self, token: str) -> UUID:
        """Raise InvalidTokenError if the token is unreadable. Used for both token kinds;
        the type must be checked separately with validate_*_token."""

    @abstractmethod
    def get_jti(self, token: str) -> str:
        """
        Unique id of this token (the "jti" claim). AuthService needs it to track whether
        a specific refresh token was already used; without it single-use cannot be
        enforced server-side, since a JWT is stateless.
        """
