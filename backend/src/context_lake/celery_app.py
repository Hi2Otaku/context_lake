"""Celery application instance for Context Lake background tasks."""

from celery import Celery

from context_lake.config import settings

celery_app = Celery("context_lake")
celery_app.config_from_object(
    {
        "broker_url": settings.redis_url,
        "result_backend": settings.redis_url,
        "task_serializer": "json",
        "result_serializer": "json",
        "accept_content": ["json"],
        "task_track_started": True,
        "task_acks_late": True,
        "worker_prefetch_multiplier": 1,
    }
)
celery_app.autodiscover_tasks(["context_lake.integrations"])
