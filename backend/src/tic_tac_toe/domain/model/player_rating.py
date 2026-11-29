from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class PlayerRating:
    """
    Leaderboard row: a player's totals over finished games.

    Stores counts rather than a ready ratio so the number is traceable; win_ratio is
    computed in one place (below).
    """

    user_id: UUID
    login: str
    wins: int
    losses: int
    draws: int

    @property
    def games(self) -> int:
        return self.wins + self.losses + self.draws

    @property
    def win_ratio(self) -> float:
        """
        Share of wins among finished games: wins / (wins + losses + draws).

        The requirement is a ratio of wins to losses and draws, i.e. r = wins / (losses +
        draws), but that is undefined (division by zero, no infinity in JSON) for a player
        with no losses or draws. p = r / (1 + r) is strictly increasing in r, so it ranks
        players exactly like r while always being finite and in [0, 1].

        NOTE: the ORDER BY in GameRepo.find_top_players repeats this formula (the DB must
        sort to pick the top N in one query), so change both together.
        """
        if self.games == 0:
            return 0.0
        return self.wins / self.games
