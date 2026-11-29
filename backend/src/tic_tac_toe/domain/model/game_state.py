from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class WaitingForPlayer:
    """Game created, second player not yet joined (never used for games against the computer)."""


@dataclass(frozen=True)
class PlayerTurn:
    """It is this player's turn (may be COMPUTER_ID, see domain.model.game)."""

    player_id: UUID


@dataclass(frozen=True)
class Draw:
    """The game ended in a draw."""


@dataclass(frozen=True)
class Win:
    """The game was won by this player (may be COMPUTER_ID)."""

    player_id: UUID


# Sum type: each state carries only the data it needs, instead of optional fields on Game
# that would allow meaningless combinations such as "DRAW with a player_id".
GameState = WaitingForPlayer | PlayerTurn | Draw | Win
