import os
import sys
from collections.abc import AsyncGenerator
from pathlib import Path

# Make "import tic_tac_toe" work even if pythonpath from pyproject.toml was not
# applied (same approach as migrations/env.py).
_project_root = Path(__file__).resolve().parent.parent
_src = _project_root / "src"
if _src.is_dir() and str(_src) not in sys.path:
    sys.path.insert(0, str(_src))

# Allow "from fake_redis import FakeRedis" regardless of pytest's import mode.
_tests_dir = Path(__file__).resolve().parent
if str(_tests_dir) not in sys.path:
    sys.path.insert(0, str(_tests_dir))

# The Container needs a secret to build the app; any fixed value works for
# tests (a real one from .env takes precedence).
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-not-for-production")
# Login limits are forced (not setdefault): lockout tests assume exactly 5
# attempts regardless of the developer's .env.
os.environ["LOGIN_MAX_ATTEMPTS"] = "5"
os.environ["LOGIN_ATTEMPT_WINDOW_SECONDS"] = "60"

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from fake_redis import FakeRedis
from tic_tac_toe.infrastructure.database.config import get_database_url
from tic_tac_toe.infrastructure.database.session import get_db_session
from tic_tac_toe.main import create_app


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession]:
    """
    One test = one outer transaction that is rolled back at the end, so tests
    can run against the dev database without leaving data behind. The app's
    commit() only reaches a savepoint inside this never-committed transaction.

    NOTE: migrations must already be applied to the target database
    (uv run alembic upgrade head); tests do not create the schema.
    """
    engine = create_async_engine(get_database_url())
    connection = await engine.connect()
    transaction = await connection.begin()

    session_factory = async_sessionmaker(bind=connection, expire_on_commit=False)
    session = session_factory()

    try:
        yield session
    finally:
        await session.close()
        await transaction.rollback()
        await connection.close()
        await engine.dispose()


@pytest.fixture
def fake_redis() -> FakeRedis:
    """Fresh in-memory Redis per test: no state leaks between tests and no real Redis is needed."""
    return FakeRedis()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession, fake_redis: FakeRedis) -> AsyncGenerator[AsyncClient]:
    """
    httpx client without a network: ASGITransport calls the app in-process.
    get_db_session is overridden with the db_session fixture, so all requests
    share the same test transaction.
    """
    app = create_app(redis_client=fake_redis)

    async def override_get_db_session() -> AsyncGenerator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_db_session] = override_get_db_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
