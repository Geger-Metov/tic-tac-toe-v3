import asyncio
from uuid import UUID, uuid4

from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError
from pwdlib.hashers.argon2 import Argon2Hasher
from sqlalchemy.exc import IntegrityError

from tic_tac_toe.datasource.repository.user_repository import UserRepo
from tic_tac_toe.domain.exception.auth_exceptions import UserAlreadyExistsError
from tic_tac_toe.domain.model.user import User
from tic_tac_toe.domain.service.user_interface import IUserService

# argon2id (via pwdlib) with OWASP's minimum recommended parameters (19 MiB, 2 passes,
# 1 thread). The library defaults (PasswordHash.recommended(): 64 MiB, 4 threads) are
# heavier and exhaust a container's memory under concurrent logins.
# Unlike bcrypt, argon2 has no 72-byte password limit.
_hasher = PasswordHash((Argon2Hasher(time_cost=2, memory_cost=19456, parallelism=1),))

# Dummy hash: when the login does not exist the password is still verified against it,
# so response time does not reveal whether the user exists.
_DUMMY_HASH = _hasher.hash("dummy-password-for-timing-equalization")


class UserService(IUserService):
    def __init__(self, repo: UserRepo) -> None:
        self._repo = repo

    async def register(self, login: str, password: str) -> User:
        existing = await self._repo.find_by_login(login)
        if existing is not None:
            raise UserAlreadyExistsError(login)

        # Hashing is CPU-heavy and synchronous: run it in a thread to keep the event loop free.
        password_hash = await asyncio.to_thread(_hasher.hash, password)

        user = User(id=uuid4(), login=login, password_hash=password_hash)
        try:
            await self._repo.save(user)
        except IntegrityError as e:
            # Race: a concurrent registration of the same login passed the check above;
            # the unique index rejects it.
            raise UserAlreadyExistsError(login) from e
        return user

    async def get_by_login(self, login: str) -> User | None:
        return await self._repo.find_by_login(login)

    async def get_by_id(self, id: UUID) -> User | None:
        return await self._repo.find_by_id(id)

    async def verify_password(self, user: User | None, password: str) -> bool:
        """user=None is checked against the dummy hash and always returns False, so timing
        does not depend on whether the login exists."""
        hash_to_check = user.password_hash if user is not None else _DUMMY_HASH
        try:
            # pwdlib argument order: password first, then hash.
            ok = await asyncio.to_thread(_hasher.verify, password, hash_to_check)
        except UnknownHashError:
            return False
        return ok and user is not None
