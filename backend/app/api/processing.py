import uuid
from pathlib import Path
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session
from app.api.deps import current_user
from app.core.config import settings
from app.database.connection import get_db
from app.database.models import ProcessingJob, User
from app.workers.processing_worker import process_job

router = APIRouter(prefix="/processing", tags=["processing"])
ALLOWED_EXTENSIONS = {".mp4", ".webm", ".mov", ".mp3", ".wav", ".m4a"}

@router.post("/jobs", status_code=202)
async def create_job(file: UploadFile = File(...), output_format: str = Form(...), operation: str = Form("convert"),
                     user: User = Depends(current_user), db: Session = Depends(get_db)):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS: raise HTTPException(415, "Unsupported media extension.")
    if operation not in {"convert", "extract_audio"}: raise HTTPException(422, "Unsupported operation.")
    allowed = {"mp3", "wav", "m4a"} if operation == "extract_audio" else {"mp4", "webm", "mov"}
    if output_format not in allowed: raise HTTPException(422, "Output format is incompatible with the selected operation.")
    job_id = str(uuid.uuid4())
    base = Path(settings.storage_dir) / "uploads"; base.mkdir(parents=True, exist_ok=True)
    safe_name = f"{job_id}{ext}"; target = base / safe_name
    total = 0
    max_bytes = settings.max_upload_mb * 1024 * 1024
    try:
        with target.open("wb") as out:
            while chunk := await file.read(1024 * 1024):
                total += len(chunk)
                if total > max_bytes: raise HTTPException(413, f"Maximum upload size is {settings.max_upload_mb} MB.")
                out.write(chunk)
    except Exception:
        target.unlink(missing_ok=True)
        raise
    finally: await file.close()
    job = ProcessingJob(id=job_id, user_id=user.id, original_filename=(file.filename or "upload")[:255],
                        input_path=str(target), operation=operation, output_format=output_format, status="QUEUED", file_size=total)
    db.add(job); db.commit(); db.refresh(job)
    try: process_job.delay(job.id)
    except Exception as exc:
        job.status = "FAILED"; job.error_message = "Background queue is unavailable. Start Redis and a Celery worker."; db.commit()
        raise HTTPException(503, job.error_message) from exc
    return {"id": job.id, "status": job.status, "message": "Processing job queued."}

@router.get("/jobs")
def list_jobs(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(ProcessingJob).filter(ProcessingJob.user_id == user.id).order_by(ProcessingJob.created_at.desc()).limit(100).all()
    return {"items": [{"id":j.id,"original_filename":j.original_filename,"operation":j.operation,"output_format":j.output_format,
        "status":j.status,"progress":j.progress,"file_size":j.file_size,"error_message":j.error_message,"created_at":j.created_at} for j in rows]}

@router.get("/jobs/{job_id}")
def get_job(job_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    j = db.query(ProcessingJob).filter(ProcessingJob.id == job_id, ProcessingJob.user_id == user.id).first()
    if not j: raise HTTPException(404, "Job not found.")
    return {"id":j.id,"status":j.status,"progress":j.progress,"error_message":j.error_message,"output_format":j.output_format}

@router.post("/jobs/{job_id}/cancel")
def cancel_job(job_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    j = db.query(ProcessingJob).filter(ProcessingJob.id == job_id, ProcessingJob.user_id == user.id).first()
    if not j: raise HTTPException(404, "Job not found.")
    if j.status not in {"PENDING","QUEUED"}: raise HTTPException(409, "This job can no longer be cancelled.")
    j.status = "FAILED"; j.error_message = "Cancelled by user."; db.commit()
    return {"success": True}
