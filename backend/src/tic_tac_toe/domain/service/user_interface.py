from abc import ABC, abstractmethod
from uuid import UUID

from tic_tac_toe.domain.model.user import User


class IUserService(ABC):
    @abstractmethod
    async def register(self, login: str, password: str) -> User:
        """Create a user. Raise UserAlreadyExistsError if the login is taken."""

    @abstractmethod
    async def get_by_login(self, login: str) -> User | None:
        pass

    @abstractmethod
    async def get_by_id(self, id: UUID) -> User | None:
        pass

    @abstractmethod
    async def verify_password(self, user: User | None, password: str) -> bool:
        """Verify the password hash (no DB access; computed in a worker thread).
        user=None means the login does not exist: the check still runs (against a dummy
        hash) and returns False, so timing does not reveal whether the login exists."""
