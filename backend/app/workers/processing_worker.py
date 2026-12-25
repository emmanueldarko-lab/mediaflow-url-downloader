from datetime import datetime, timezone
from pathlib import Path
from app.workers.celery_app import celery_app
from app.database.connection import SessionLocal
from app.database.models import ProcessingJob
from app.processors.ffmpeg import process_media
from app.core.config import settings

@celery_app.task(name="media.process_job", bind=True, max_retries=1)
def process_job(self, job_id: str):
    db = SessionLocal()
    try:
        job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
        if not job: return
        job.status = "PROCESSING"; job.progress = 20; db.commit()
        out_dir = Path(settings.storage_dir) / "outputs"; out_dir.mkdir(parents=True, exist_ok=True)
        destination = out_dir / f"{job.id}.{job.output_format}"
        size = process_media(job.input_path, str(destination), job.operation, job.output_format)
        job.output_path = str(destination); job.file_size = size; job.progress = 100
        job.status = "COMPLETED"; job.completed_at = datetime.now(timezone.utc); db.commit()
    except Exception as exc:
        db.rollback()
        job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
        if job:
            job.status = "FAILED"; job.error_message = str(exc)[:1000]; db.commit()
        raise
    finally: db.close()
