from datetime import datetime
from enum import Enum
from uuid import UUID, uuid4

from sqlalchemy import DateTime, Index, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.dialects.postgresql.json import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from tic_tac_toe.infrastructure.database.base import Base


class GameStatus(str, Enum):
    """DB-level mirror of domain.model.game_state.GameState (a persistence concern)."""

    WAITING_FOR_PLAYER = "WAITING_FOR_PLAYER"
    PLAYER_TURN = "PLAYER_TURN"
    DRAW = "DRAW"
    WIN = "WIN"


class GameModel(Base):
    __tablename__ = "games"
    __table_args__ = (
        Index("ix_games_status", "status"),
        Index("ix_games_player_x_id", "player_x_id"),
        Index("ix_games_player_o_id", "player_o_id"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    # The board is always read and written whole, so JSON beats a separate cells table.
    board: Mapped[list[list[int]]] = mapped_column(JSONB)

    player_x_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True))
    # NULL: waiting for a second player; COMPUTER_ID (nil UUID): playing the computer;
    # otherwise the joined player's id. See domain.model.game.
    player_o_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True))

    status: Mapped[GameStatus] = mapped_column(SAEnum(GameStatus, name="game_status"))
    # Player tied to the status: whose turn for PLAYER_TURN, the winner for WIN, NULL
    # otherwise. The mapper splits the domain GameState into (status, status_player_id).
    status_player_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True))

    # server_default is for the migration: a NOT NULL column can only be added to a
    # table with existing rows if it has a default (the app always sets it explicitly).
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
