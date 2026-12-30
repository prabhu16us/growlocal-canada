from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "growlocal",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="America/Toronto",
    enable_utc=True,
)


@celery_app.task(name="growlocal.health_ping")
def health_ping() -> str:
    return "pong"
