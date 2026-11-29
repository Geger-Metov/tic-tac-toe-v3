from fastapi import APIRouter, Depends, Query

from tic_tac_toe.web.mapper.domain_web_mapper import GameWebMapper
from tic_tac_toe.web.model.response_model import LeaderboardEntryResponse
from tic_tac_toe.web.route.deps import GameServiceDep, get_current_user_id

# Authentication is applied to the whole router: the endpoint does not need the caller's
# id, and an unused function parameter would be easy to lose in an edit, whereas this
# protects every route added later.
router = APIRouter(
    prefix="/leaderboard",
    tags=["leaderboard"],
    dependencies=[Depends(get_current_user_id)],
)


@router.get("")
async def get_leaderboard(
    service: GameServiceDep,
    # The upper bound prevents a "give me everyone" request.
    n: int = Query(default=10, ge=1, le=100, description="How many top players to return"),
) -> list[LeaderboardEntryResponse]:
    """Top N players by win ratio among finished games, best first."""
    ratings = await service.get_top_players(n)
    return [GameWebMapper.rating_to_response(r) for r in ratings]
