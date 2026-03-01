from celery import Celery

from app.settings import settings

celery_app = Celery(
    "realtime_chat_lab",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

@celery_app.task(name="app.tasks.ping")
def ping_task() -> str:
    return "pong"
