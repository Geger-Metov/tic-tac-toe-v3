# Celery task names live here so the schedule (celery_app) and the task (cleanup_tasks)
# share one constant.
CLEANUP_ABANDONED_GAMES = "games.cleanup_abandoned"
