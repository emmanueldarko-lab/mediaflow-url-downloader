from sqlalchemy.orm import Session
from app.database.models import ProcessingJob
def get_user_jobs(db: Session, user_id: str, limit: int = 100):
    return db.query(ProcessingJob).filter(ProcessingJob.user_id == user_id).order_by(ProcessingJob.created_at.desc()).limit(limit).all()
