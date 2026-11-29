from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from tic_tac_toe.domain.model.board import Board
from tic_tac_toe.domain.model.game_state import GameState, PlayerTurn, WaitingForPlayer

# Cell values on the board: 0 = empty, 1 = X, -1 = O.
X_SYMBOL = 1
O_SYMBOL = -1

# Reserved id for the computer player: the nil UUID, which uuid4() never produces, so it
# cannot collide with a real user. This lets PlayerTurn/Win always hold a plain UUID
# without special-casing the computer.
COMPUTER_ID: UUID = UUID(int=0)


@dataclass
class Game:
    id: UUID
    board: Board
    player_x_id: UUID
    # None: waiting for a second human; COMPUTER_ID: playing the computer; otherwise the
    # joined human's id.
    player_o_id: UUID | None
    state: GameState
    # Creation time (UTC); immutable, so it must be copied whenever a Game is rebuilt
    # after a move or join (see game_service_impl.py).
    created_at: datetime

    @classmethod
    def create_new(cls, creator_id: UUID, vs_computer: bool) -> Game:
        """The creator always plays X. Against the computer it takes the O slot at once and
        the creator moves first; against a human the O slot stays empty until join_game()."""
        if vs_computer:
            return cls(
                id=uuid4(),
                board=Board.create_empty(),
                player_x_id=creator_id,
                player_o_id=COMPUTER_ID,
                state=PlayerTurn(creator_id),
                created_at=datetime.now(UTC),
            )
        return cls(
            id=uuid4(),
            board=Board.create_empty(),
            player_x_id=creator_id,
            player_o_id=None,
            state=WaitingForPlayer(),
            created_at=datetime.now(UTC),
        )

    @property
    def is_vs_computer(self) -> bool:
        return self.player_o_id == COMPUTER_ID

    def is_participant(self, user_id: UUID) -> bool:
        return user_id == self.player_x_id or user_id == self.player_o_id

    def symbol_for(self, user_id: UUID) -> int:
        """Raise ValueError if user_id is not in this game."""
        if user_id == self.player_x_id:
            return X_SYMBOL
        if user_id == self.player_o_id:
            return O_SYMBOL
        raise ValueError(f"User {user_id} is not a participant of game {self.id}")

    def opponent_of(self, user_id: UUID) -> UUID | None:
        if user_id == self.player_x_id:
            return self.player_o_id
        if user_id == self.player_o_id:
            return self.player_x_id
        return None
