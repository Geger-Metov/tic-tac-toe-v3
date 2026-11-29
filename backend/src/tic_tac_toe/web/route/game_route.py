from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from tic_tac_toe.domain.exception.game_exceptions import (
    GameNotFoundError,
    GameNotJoinableError,
    InvalidMoveError,
    InvalidTurnError,
    NotParticipantError,
)
from tic_tac_toe.web.mapper.domain_web_mapper import GameWebMapper
from tic_tac_toe.web.model.request_model import CreateGameRequest, MoveRequest
from tic_tac_toe.web.model.response_model import GameResponse
from tic_tac_toe.web.route.deps import CurrentUserId, GameServiceDep, get_current_user_id

router = APIRouter(
    prefix="/game",
    tags=["game"],
    dependencies=[Depends(get_current_user_id)],  # every game endpoint requires authentication
)


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_game(
    request_data: CreateGameRequest,
    service: GameServiceDep,
    user_id: CurrentUserId,
) -> GameResponse:
    """Create a game against another player (waits for them to join) or against the computer."""
    game = await service.create_game(creator_id=user_id, vs_computer=request_data.vs_computer)
    return GameWebMapper.domain_to_response(game)


# Must be declared BEFORE "/{game_id}", otherwise "available" is parsed as a UUID and
# the request fails with 422.
@router.get("/available")
async def list_available_games(
    service: GameServiceDep,
    # The list is not user-specific, but authentication is still required (router-level dependency).
) -> list[GameResponse]:
    """Games waiting for a second human player to join."""
    games = await service.get_available_games()
    return [GameWebMapper.domain_to_response(g) for g in games]


# Like "/available", must be declared before "/{game_id}".
@router.get("/history")
async def list_finished_games(
    service: GameServiceDep,
    user_id: CurrentUserId,
) -> list[GameResponse]:
    """Finished games of the current user, taken from the access token (not a query
    parameter), so nobody else's history can be requested."""
    games = await service.get_finished_games_by_user(user_id)
    return [GameWebMapper.domain_to_response(g) for g in games]


@router.get("/{game_id}")
async def get_game(
    game_id: UUID,
    service: GameServiceDep,
    user_id: CurrentUserId,
) -> GameResponse:
    try:
        game = await service.get_game_by_id(game_id, user_id)
    except GameNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Game not found")
    except NotParticipantError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a participant of this game",
        )
    return GameWebMapper.domain_to_response(game)


@router.post("/{game_id}/join")
async def join_game(
    game_id: UUID,
    service: GameServiceDep,
    user_id: CurrentUserId,
) -> GameResponse:
    try:
        game = await service.join_game(game_id, user_id)
    except GameNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Game not found")
    except GameNotJoinableError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    return GameWebMapper.domain_to_response(game)


@router.patch("/{game_id}")
async def make_move(
    game_id: UUID,
    request_data: MoveRequest,
    service: GameServiceDep,
    user_id: CurrentUserId,
) -> GameResponse:

    new_board = GameWebMapper.board_request_to_domain(request_data.board)

    try:
        game = await service.make_move(game_id, user_id, new_board)
    except GameNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Game not found")
    except NotParticipantError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a participant of this game",
        )
    except InvalidTurnError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="It's not your turn, the game hasn't started, or it's already finished",
        )
    except InvalidMoveError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid move: change exactly one empty cell to your own symbol",
        )
    return GameWebMapper.domain_to_response(game)
