import os
from datetime import timedelta

from tic_tac_toe.infrastructure.env import load_env

load_env()


def get_jwt_secret_key() -> str:
    """
    JWT signing secret. Deliberately has no default (unlike database/config.py): a
    guessable secret would let anyone forge tokens, so the app must fail at startup
    instead of silently running with an insecure one.
    """
    secret = os.getenv("JWT_SECRET_KEY")
    if not secret:
        raise RuntimeError(
            "JWT_SECRET_KEY is not set. Add it to your .env "
            "(see .env.example) — without it JWT signing is unsafe."
        )
    # The .env.example placeholder and short secrets make tokens forgeable: refuse to start.
    if secret.startswith("change-me") or len(secret.encode()) < 32:
        raise RuntimeError(
            "JWT_SECRET_KEY is a placeholder or shorter than 32 bytes. "
            "Generate one: openssl rand -hex 32"
        )
    return secret


def get_access_token_expires() -> timedelta:
    minutes = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
    return timedelta(minutes=minutes)


def get_refresh_token_expires() -> timedelta:
    days = int(os.getenv("JWT_REFRESH_TOKEN_EXPIRE_DAYS", "30"))
    return timedelta(days=days)
