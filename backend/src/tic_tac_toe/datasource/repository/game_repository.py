import typing
from datetime import datetime
from uuid import UUID

from sqlalchemy import Float, and_, cast, delete, desc, func, or_, select, union_all
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from tic_tac_toe.datasource.mapper.domain_data_mapper import to_data, to_domain
from tic_tac_toe.domain.model.game import Game as DomainGame
from tic_tac_toe.domain.model.player_rating import PlayerRating
from tic_tac_toe.infrastructure.persistence.model.game_model import (
    GameModel,
    GameStatus,
)
from tic_tac_toe.infrastructure.persistence.model.user_model import UserModel


class GameRepo:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, game: DomainGame) -> None:
        data_model = to_data(game)
        # merge decides insert vs update by primary key, so callers need not distinguish.
        await self._session.merge(data_model)

    async def find_by_id(self, uuid: UUID) -> DomainGame | None:
        data_model = await self._session.get(GameModel, uuid)
        if data_model is None:
            return None

        return to_domain(data_model)

    async def find_by_id_for_update(self, uuid: UUID) -> DomainGame | None:
        """
        Like find_by_id, but locks the row (SELECT ... FOR UPDATE) until the transaction
        ends. A concurrent request for the same game waits and then sees the updated
        state, so a double click or two simultaneous joins cannot cause a lost update.
        """
        stmt = select(GameModel).where(GameModel.id == uuid).with_for_update()
        result = await self._session.execute(stmt)
        data_model = result.scalar_one_or_none()
        return to_domain(data_model) if data_model is not None else None

    async def find_waiting_games(self) -> list[DomainGame]:
        stmt = select(GameModel).where(GameModel.status == GameStatus.WAITING_FOR_PLAYER)
        res = await self._session.execute(stmt)
        return [to_domain(model) for model in res.scalars().all()]

    async def find_finished_by_user(self, user_id: UUID) -> list[DomainGame]:
        """Finished (WIN or DRAW) games where the user is X or O, newest first."""
        stmt = (
            select(GameModel)
            .where(GameModel.status.in_([GameStatus.WIN, GameStatus.DRAW]))
            .where(or_(GameModel.player_x_id == user_id, GameModel.player_o_id == user_id))
            .order_by(GameModel.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return [to_domain(model) for model in result.scalars().all()]

    async def find_top_players(self, n: int) -> list[PlayerRating]:
        """
        Top N players by win ratio, computed in a single query:

          1. "participation": one row per player per finished game (as X UNION ALL as O).
          2. Group by user and count wins/losses/draws with count(*) FILTER (WHERE ...).
          3. Order by win ratio descending and limit to N.

        The INNER JOIN with users drops the computer (its nil UUID is not a user) and
        players with no finished games (their ratio is undefined).
        """
        finished = [GameStatus.WIN, GameStatus.DRAW]

        as_x = select(
            GameModel.player_x_id.label("user_id"),
            GameModel.status.label("status"),
            GameModel.status_player_id.label("winner_id"),
        ).where(GameModel.status.in_(finished))

        as_o = select(
            GameModel.player_o_id.label("user_id"),
            GameModel.status.label("status"),
            GameModel.status_player_id.label("winner_id"),
        ).where(GameModel.status.in_(finished), GameModel.player_o_id.is_not(None))

        participation = union_all(as_x, as_o).subquery("participation")
        p = participation.c

        wins = func.count().filter(and_(p.status == GameStatus.WIN, p.winner_id == p.user_id))
        losses = func.count().filter(and_(p.status == GameStatus.WIN, p.winner_id != p.user_id))
        draws = func.count().filter(p.status == GameStatus.DRAW)
        win_ratio = cast(wins, Float) / func.count()

        stmt = (
            select(
                UserModel.id,
                UserModel.login,
                wins.label("wins"),
                losses.label("losses"),
                draws.label("draws"),
            )
            .select_from(participation.join(UserModel, UserModel.id == p.user_id))
            .group_by(UserModel.id, UserModel.login)
            # Tie-break by wins, then login, so the order is deterministic.
            .order_by(desc(win_ratio), desc(wins), UserModel.login)
            .limit(n)
        )
        result = await self._session.execute(stmt)
        return [
            PlayerRating(user_id=user_id, login=login, wins=wins, losses=losses, draws=draws)
            for user_id, login, wins, losses, draws in result.all()
        ]

    async def delete_abandoned_waiting(self, created_before: datetime) -> int:
        """
        Delete waiting games created before created_before and return how many were
        removed. Games in progress or finished are kept: creation date alone does not
        show an in-progress game is abandoned, while a waiting game has had no activity.
        """
        result = await self._session.execute(
            delete(GameModel)
            .where(
                GameModel.status == GameStatus.WAITING_FOR_PLAYER,
                GameModel.created_at < created_before,
            )
            # The session is short-lived and does not read these objects afterwards.
            .execution_options(synchronize_session=False)
        )
        # DELETE returns a CursorResult, but execute() is typed more broadly.
        return int(typing.cast("CursorResult[typing.Any]", result).rowcount)
