from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class BoardResponse(BaseModel):
    grid: list[list[int]]


class GameStateResponse(BaseModel):
    status: str  # "WAITING_FOR_PLAYER" | "PLAYER_TURN" | "DRAW" | "WIN"
    # Whose turn (PLAYER_TURN) or the winner (WIN); absent for WAITING_FOR_PLAYER/DRAW.
    # The nil UUID means the computer (domain.model.game.COMPUTER_ID); clients can use
    # vs_computer below instead of depending on it.
    player_id: UUID | None = None


class GameResponse(BaseModel):
    id: UUID
    board: BoardResponse
    player_x_id: UUID
    player_o_id: UUID | None
    vs_computer: bool
    state: GameStateResponse
    created_at: datetime


class LeaderboardEntryResponse(BaseModel):
    user_id: UUID
    login: str
    win_ratio: float  # share of wins among finished games, 0.0..1.0


class SignUpResponse(BaseModel):
    success: bool
    id: UUID


class JwtResponse(BaseModel):
    type: str = "Bearer"
    accessToken: str
    refreshToken: str


class UserResponse(BaseModel):
    id: UUID
    login: str
