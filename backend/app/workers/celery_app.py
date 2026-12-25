from celery import Celery
from app.core.config import settings
celery_app = Celery("media_processor", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.update(task_serializer="json", accept_content=["json"], result_serializer="json",
                       task_track_started=True, task_time_limit=3700, worker_prefetch_multiplier=1)
celery_app.autodiscover_tasks(["app.workers"])
