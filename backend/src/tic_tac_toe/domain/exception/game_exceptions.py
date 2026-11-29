class GameNotFoundError(Exception):
    """No game with this id; the web layer maps it to 404."""


class NotParticipantError(Exception):
    """The user is neither X nor O in this game; the web layer maps it to 403."""


class InvalidTurnError(Exception):
    """Not this player's turn (or the game is finished or still waiting for a second
    player); the web layer maps it to 409."""


class InvalidMoveError(Exception):
    """The move breaks the rules (not exactly one cell, wrong symbol, etc.); the web layer
    maps it to 400."""


class GameNotJoinableError(Exception):
    """Cannot join: the game is full, is against the computer, or is the user's own; the
    web layer maps it to 409."""
