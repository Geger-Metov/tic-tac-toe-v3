import os

from tic_tac_toe.infrastructure.env import load_env

load_env()


def get_login_max_attempts() -> int:
    """Failed login attempts allowed within the window."""
    return int(os.getenv("LOGIN_MAX_ATTEMPTS", "5"))


def get_login_window_seconds() -> int:
    """Length of the failed-attempt window, which is also the lockout duration, in seconds."""
    return int(os.getenv("LOGIN_ATTEMPT_WINDOW_SECONDS", "60"))
