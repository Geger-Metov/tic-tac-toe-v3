from abc import ABC, abstractmethod
from datetime import timedelta
from uuid import UUID

from tic_tac_toe.domain.model.board import Board
from tic_tac_toe.domain.model.game import Game
from tic_tac_toe.domain.model.player_rating import PlayerRating


class IGameService(ABC):
    """
    Game operations used by the web layer. The whole sequence of a move (turn check,
    validation, applying it, the computer's reply) is internal to make_move(), not
    orchestrated by routes.
    """

    @abstractmethod
    async def create_game(self, creator_id: UUID, vs_computer: bool) -> Game:
        pass

    @abstractmethod
    async def get_game_by_id(self, id: UUID, user_id: UUID) -> Game:
        """
        Raise GameNotFoundError if there is no such game, and NotParticipantError if
        user_id is not a participant, unless the game is still waiting for a player
        (visible to everyone so a would-be joiner can preview it).
        """

    @abstractmethod
    async def get_available_games(self) -> list[Game]:
        """Games waiting for a second human player (never games against the computer)."""

    @abstractmethod
    async def get_finished_games_by_user(self, user_id: UUID) -> list[Game]:
        """Finished (won or drawn) games where the user was X or O."""

    @abstractmethod
    async def get_top_players(self, n: int) -> list[PlayerRating]:
        """Top N players by win ratio, best first. n < 1 gives an empty list."""

    @abstractmethod
    async def delete_abandoned_games(self, max_age: timedelta) -> int:
        """Delete games waiting for a second player longer than max_age; return the count."""

    @abstractmethod
    async def join_game(self, game_id: UUID, user_id: UUID) -> Game:
        """Raise GameNotFoundError / GameNotJoinableError."""

    @abstractmethod
    async def make_move(self, game_id: UUID, user_id: UUID, new_board: Board) -> Game:
        """
        Raise GameNotFoundError / NotParticipantError / InvalidTurnError /
        InvalidMoveError. If the turn passes to the computer, it moves within this same
        call, so the client gets the final result in one request.
        """
