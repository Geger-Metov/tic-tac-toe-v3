import os
from datetime import timedelta
from urllib.parse import quote

from tic_tac_toe.infrastructure.env import load_env

load_env()


def get_broker_url() -> str:
    """
    RabbitMQ broker URL: CELERY_BROKER_URL if set (compose), else built from RABBITMQ_*.
    Credentials are percent-encoded so special characters do not break the URL.

    Defaults are ttt/ttt (matching compose.yaml) rather than guest/guest, because
    RabbitMQ only lets guest connect from localhost, not from another container.
    """
    url = os.getenv("CELERY_BROKER_URL")
    if url:
        return url

    user = quote(os.getenv("RABBITMQ_USER", "ttt"), safe="")
    password = quote(os.getenv("RABBITMQ_PASSWORD", "ttt"), safe="")
    host = os.getenv("RABBITMQ_HOST", "localhost")
    port = os.getenv("RABBITMQ_PORT", "5672")
    return f"amqp://{user}:{password}@{host}:{port}//"


def get_abandoned_game_max_age() -> timedelta:
    """A waiting game that nobody joins within this time is considered abandoned."""
    return timedelta(hours=float(os.getenv("ABANDONED_GAME_MAX_AGE_HOURS", "24")))


def get_cleanup_interval_seconds() -> float:
    """How often beat runs the cleanup."""
    return float(os.getenv("CLEANUP_INTERVAL_MINUTES", "60")) * 60
