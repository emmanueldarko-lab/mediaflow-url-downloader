from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.api.deps import current_user
from app.database.connection import get_db
from app.database.models import ProcessingJob, User
router = APIRouter(prefix="/downloads", tags=["downloads"])
@router.get("/jobs/{job_id}")
def download_job(job_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id, ProcessingJob.user_id == user.id).first()
    if not job: raise HTTPException(404, "File not found.")
    if job.status != "COMPLETED" or not job.output_path: raise HTTPException(409, "The processed file is not ready.")
    path = Path(job.output_path)
    if not path.is_file(): raise HTTPException(404, "The processed file has expired or is missing.")
    return {"download_url": f"/api/downloads/file/{job.id}"}
@router.get("/file/{job_id}")
def stream_file(job_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id, ProcessingJob.user_id == user.id).first()
    if not job or job.status != "COMPLETED" or not job.output_path: raise HTTPException(404, "File not found.")
    path = Path(job.output_path)
    if not path.is_file(): raise HTTPException(404, "File not found.")
    return FileResponse(path, filename=f"processed-{job.id}.{job.output_format}", media_type="application/octet-stream")
