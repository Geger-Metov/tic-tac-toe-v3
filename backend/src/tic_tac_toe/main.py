from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from redis.asyncio import Redis

from tic_tac_toe.di.container import Container
from tic_tac_toe.infrastructure.database.config import get_database_url
from tic_tac_toe.infrastructure.database.session import create_engine, create_sessionmaker
from tic_tac_toe.web.route.auth_route import router as auth_router
from tic_tac_toe.web.route.game_route import router as game_router
from tic_tac_toe.web.route.leaderboard_route import router as leaderboard_router
from tic_tac_toe.web.route.user_route import router as user_router

# The DB schema is owned by Alembic (docker-entrypoint.sh runs "alembic upgrade head"),
# so there is deliberately no Base.metadata.create_all() here.


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    yield
    # On shutdown, release Redis and PostgreSQL connections.
    await app.state.container.close()
    await app.state.engine.dispose()


def create_app(redis_client: Redis | None = None) -> FastAPI:
    """`redis_client` lets tests inject a fake; otherwise it is built from REDIS_URL."""
    app = FastAPI(
        title="Tic-Tac-Toe API",
        description="REST API for tic-tac-toe with a minimax computer opponent.",
        version="0.5.0",
        docs_url="/docs",  # Swagger UI
        redoc_url="/redoc",  # ReDoc
        lifespan=lifespan,
    )
    # Engine and sessionmaker live on the app (not at module level): get_db_session
    # reads them from app.state and lifespan disposes them. Connections open lazily.
    engine = create_engine(get_database_url())
    app.state.engine = engine
    app.state.sessionmaker = create_sessionmaker(engine)
    container = Container(redis_client=redis_client)
    app.state.container = container
    app.include_router(auth_router)
    app.include_router(game_router)
    app.include_router(user_router)
    app.include_router(leaderboard_router)
    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("tic_tac_toe.main:app", host="127.0.0.1", port=8000, reload=True)
