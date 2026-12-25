import asyncio
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse

from app.engines.url_engine import URLValidationError, validate_and_classify
from app.schemas.video import DownloadIn, URLIn
from app.services.url_downloader import (
    DownloaderError,
    cleanup_file,
    download_video,
    get_video_metadata,
)

router = APIRouter(prefix="/videos", tags=["videos"])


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
async def download(data: DownloadIn, background_tasks: BackgroundTasks):
    try:
        result = await asyncio.to_thread(download_video, data.url, data.format_id)
    except URLValidationError as exc:
        raise HTTPException(422, str(exc)) from exc
    except DownloaderError as exc:
        raise HTTPException(exc.status_code, str(exc)) from exc
    directory = Path(result.path).parent
    background_tasks.add_task(cleanup_file, result.path, directory)
    return FileResponse(
        result.path,
        filename=result.filename,
        media_type=result.media_type,
        headers={"X-Content-Type-Options": "nosniff"},
    )
