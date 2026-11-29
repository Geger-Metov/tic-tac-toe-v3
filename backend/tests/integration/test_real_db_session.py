"""
App WITHOUT the get_db_session override: checks that the session is really
created from app.state and that commit happens BEFORE the response is sent.

Other integration tests override get_db_session with a shared test
transaction, so the real dependency (engine, session factory, commit) is never
exercised. Data is really committed here, so the test deletes its own user.
"""

from collections.abc import AsyncGenerator
from uuid import uuid4

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete

from fake_redis import FakeRedis
from tic_tac_toe.infrastructure.persistence.model.user_model import UserModel
from tic_tac_toe.main import create_app


@pytest_asyncio.fixture
async def real_app(fake_redis: FakeRedis):
    app = create_app(redis_client=fake_redis)
    try:
        yield app
    finally:
        # ASGITransport does not run lifespan, so dispose the engine ourselves.
        await app.state.engine.dispose()


@pytest_asyncio.fixture
async def real_client(real_app) -> AsyncGenerator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=real_app), base_url="http://test") as ac:
        yield ac


async def test_app_owns_engine_and_sessionmaker(real_app):
    assert real_app.state.engine is not None
    assert real_app.state.sessionmaker is not None


async def test_unknown_login_goes_through_real_session(real_client):
    # The request really hits the DB (login lookup) and gets 401, not 500.
    response = await real_client.post(
        "/auth/login", json={"login": f"nobody-{uuid4().hex}", "password": "whatever1"}
    )

    assert response.status_code == 401


async def test_signup_is_committed_before_response(real_app, real_client):
    login = f"real-session-{uuid4().hex[:12]}"
    try:
        signup = await real_client.post(
            "/auth/signup", json={"login": login, "password": "secret123"}
        )
        assert signup.status_code == 201

        # Login uses a new session: the user is visible only if signup
        # committed before the response (DbSession is scope="function").
        auth = await real_client.post("/auth/login", json={"login": login, "password": "secret123"})
        assert auth.status_code == 200
    finally:
        async with real_app.state.sessionmaker() as session:
            await session.execute(delete(UserModel).where(UserModel.login == login))
            await session.commit()
