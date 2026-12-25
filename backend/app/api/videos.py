import asyncio
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import current_user, optional_user
from app.database.connection import get_db
from app.database.models import UrlDownloadRecord, User
from app.engines.url_engine import URLValidationError, validate_and_classify
from app.schemas.video import DownloadIn, HistoryIn, URLIn
from app.services.url_downloader import (
    DownloaderError,
    cleanup_file,
    download_video,
    get_video_metadata,
)

router = APIRouter(prefix="/videos", tags=["videos"])


def _save_record(db: Session, user: User, url: str, format_id: str, filename: str = "",
                 title: str = "", platform: str = "", status: str = "COMPLETED", error: str | None = None):
    record = UrlDownloadRecord(
        user_id=user.id,
        url=url[:2048],
        platform=platform or "unknown",
        title=(title or "")[:300],
        format_id=format_id,
        filename=(filename or "")[:320],
        status=status,
        error_message=(error or "")[:500] or None,
    )
    db.add(record)
    db.commit()
    return record


@router.post("/validate")
def validate_url(data: URLIn):
    try:
        return validate_and_classify(data.url)
    except URLValidationError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post("/metadata")
async def metadata(data: URLIn):
    try:
        return await asyncio.to_thread(get_video_metadata, data.url)
    except URLValidationError as exc:
        raise HTTPException(422, str(exc)) from exc
    except DownloaderError as exc:
        raise HTTPException(exc.status_code, str(exc)) from exc


@router.post("/download")
async def download_post(data: DownloadIn, background_tasks: BackgroundTasks,
                        user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    try:
        result = await asyncio.to_thread(download_video, data.url, data.format_id)
    except URLValidationError as exc:
        raise HTTPException(422, str(exc)) from exc
    except DownloaderError as exc:
        if user:
            _save_record(db, user, data.url, data.format_id, status="FAILED", error=str(exc))
        raise HTTPException(exc.status_code, str(exc)) from exc
    if user:
        platform = validate_and_classify(data.url)["platform"]
        _save_record(db, user, data.url, data.format_id, filename=result.filename,
                     title=Path(result.filename).stem.replace("_", " "), platform=platform)
    directory = Path(result.path).parent
    background_tasks.add_task(cleanup_file, result.path, directory)
    return FileResponse(
        result.path,
        filename=result.filename,
        media_type=result.media_type,
        headers={"X-Content-Type-Options": "nosniff", "X-Download-Filename": result.filename},
    )


@router.get("/download")
async def download_get(background_tasks: BackgroundTasks,
                       url: str = Query(..., min_length=8, max_length=2048),
                       format_id: str = Query("best", max_length=32),
                       user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    """Direct browser download (no sign-in required). Records history when signed in."""
    return await download_post(DownloadIn(url=url, format_id=format_id), background_tasks, user, db)


@router.get("/history")
def list_history(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = (db.query(UrlDownloadRecord)
            .filter(UrlDownloadRecord.user_id == user.id)
            .order_by(UrlDownloadRecord.created_at.desc())
            .limit(100).all())
    return {"items": [
        {
            "id": r.id, "url": r.url, "platform": r.platform, "title": r.title,
            "format_id": r.format_id, "filename": r.filename, "status": r.status,
            "error_message": r.error_message,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]}


@router.post("/history", status_code=201)
def add_history(data: HistoryIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Record a browser-initiated download for a signed-in user."""
    try:
        validated = validate_and_classify(data.url)
    except URLValidationError as exc:
        raise HTTPException(422, str(exc)) from exc
    record = _save_record(db, user, validated["normalized_url"], data.format_id,
                          filename=data.filename, title=data.title, platform=validated["platform"])
    return {"id": record.id, "status": record.status}


@router.delete("/history/{record_id}")
def delete_history(record_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    record = (db.query(UrlDownloadRecord)
              .filter(UrlDownloadRecord.id == record_id, UrlDownloadRecord.user_id == user.id)
              .first())
    if not record:
        raise HTTPException(404, "Record not found.")
    db.delete(record)
    db.commit()
    return {"success": True}
