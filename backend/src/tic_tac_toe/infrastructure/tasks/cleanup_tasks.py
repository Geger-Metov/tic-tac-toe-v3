import asyncio
import logging
from datetime import timedelta

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from tic_tac_toe.datasource.repository.game_repository import GameRepo
from tic_tac_toe.datasource.service.game_service_impl import GameService
from tic_tac_toe.infrastructure.database.config import get_database_url
from tic_tac_toe.infrastructure.tasks.celery_app import celery_app
from tic_tac_toe.infrastructure.tasks.celery_config import get_abandoned_game_max_age
from tic_tac_toe.infrastructure.tasks.names import CLEANUP_ABANDONED_GAMES

logger = logging.getLogger(__name__)


async def _cleanup_abandoned_games(max_age: timedelta) -> int:
    # A fresh engine per run: asyncio.run() creates a new event loop each time and asyncpg
    # connections are bound to the loop that made them, so a shared pool would fail with
    # "attached to a different loop" from the second run. NullPool: no pooling needed.
    engine = create_async_engine(get_database_url(), poolclass=NullPool)
    try:
        session_factory = async_sessionmaker(engine, expire_on_commit=False)
        async with session_factory() as session:
            service = GameService(GameRepo(session))
            deleted = await service.delete_abandoned_games(max_age)
            await session.commit()
            return deleted
    finally:
        await engine.dispose()


@celery_app.task(  # type: ignore[untyped-decorator]
    name=CLEANUP_ABANDONED_GAMES,
    # Ride out transient failures (e.g. DB restarting) with backoff retries; safe
    # because the task is idempotent.
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=300,
    retry_kwargs={"max_retries": 3},
)
def cleanup_abandoned_games() -> int:
    """Delete games that waited for a second player longer than ABANDONED_GAME_MAX_AGE_HOURS."""
    deleted = asyncio.run(_cleanup_abandoned_games(get_abandoned_game_max_age()))
    logger.info("Removed %d abandoned waiting game(s)", deleted)
    return deleted
