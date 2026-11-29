from celery import Celery

from tic_tac_toe.infrastructure.tasks.celery_config import (
    get_broker_url,
    get_cleanup_interval_seconds,
)
from tic_tac_toe.infrastructure.tasks.names import CLEANUP_ABANDONED_GAMES

celery_app = Celery(
    "tic_tac_toe",
    broker=get_broker_url(),
    # Task modules are imported by the worker at startup, not here, to avoid a
    # circular import between cleanup_tasks and celery_app.
    include=["tic_tac_toe.infrastructure.tasks.cleanup_tasks"],
)

celery_app.conf.update(
    # JSON, not pickle: unpickling queue messages would let anyone with broker access run code.
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # Task results are never read, so no result backend is configured.
    task_ignore_result=True,
    # Ack after the task runs so it is requeued if the worker dies mid-task. The cost is
    # possible double execution, so tasks must be idempotent (deleting twice is a no-op).
    task_acks_late=True,
    # Prefetch one task at a time; with acks_late a long task would otherwise hold
    # reserved messages.
    worker_prefetch_multiplier=1,
    # Keep retrying the broker connection at startup (in Docker RabbitMQ may start later).
    broker_connection_retry_on_startup=True,
    beat_schedule={
        "cleanup-abandoned-games": {
            "task": CLEANUP_ABANDONED_GAMES,
            "schedule": get_cleanup_interval_seconds(),
        },
    },
)
