from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.api.deps import admin_user
from app.database.connection import get_db
from app.database.models import User, ProcessingJob
router = APIRouter(prefix="/admin", tags=["admin"])
@router.get("/dashboard")
def dashboard(_admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    jobs = db.query(ProcessingJob)
    return {"total_users": db.query(User).count(), "total_jobs": jobs.count(),
            "successful_jobs": jobs.filter(ProcessingJob.status=="COMPLETED").count(),
            "failed_jobs": jobs.filter(ProcessingJob.status=="FAILED").count(),
            "active_jobs": jobs.filter(ProcessingJob.status.in_(["PENDING","QUEUED","PROCESSING"])).count()}
@router.get("/users")
def users(_admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    return [{"id":u.id,"username":u.username,"email":u.email,"is_active":u.is_active,"role":u.role} for u in db.query(User).limit(200).all()]
@router.get("/jobs")
def jobs(_admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    return [{"id":j.id,"user_id":j.user_id,"status":j.status,"created_at":j.created_at} for j in db.query(ProcessingJob).order_by(ProcessingJob.created_at.desc()).limit(200).all()]
@router.get("/system-health")
def health(_admin: User = Depends(admin_user)):
    return {"api": "ok", "queue": "configured", "storage": "local-development"}
