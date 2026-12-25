"""URL-only metadata and media retrieval for supported YouTube/Facebook links.

Uses yt-dlp for publicly available or authorized content. URLs are checked
against the HTTPS allowlist in url_engine before any network request is made.
No DRM, paywall, login, or anti-bot circumvention is performed.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yt_dlp

from app.core.config import settings
from app.engines.url_engine import URLValidationError, validate_and_classify

MAX_FILE_BYTES = max(1, settings.max_upload_mb) * 1024 * 1024

QUALITY_PRESETS: dict[str, dict[str, Any]] = {
    "best": {
        "label": "Best quality (MP4, H.264)",
        "kind": "video",
        "selector": "bestvideo[vcodec^=avc1][ext=mp4]+bestaudio[acodec^=mp4a][ext=m4a]/best[vcodec^=avc1][acodec^=mp4a][ext=mp4]/best[ext=mp4]/best",
        "ext": "mp4",
        "min_height": 0,
    },
    "1080p": {
        "label": "Video up to 1080p (MP4, H.264)",
        "kind": "video",
        "selector": "bestvideo[height<=1080][vcodec^=avc1][ext=mp4]+bestaudio[acodec^=mp4a][ext=m4a]/best[height<=1080][vcodec^=avc1][acodec^=mp4a][ext=mp4]/best[height<=1080][ext=mp4]/best[height<=1080]",
        "ext": "mp4",
        "min_height": 1080,
    },
    "720p": {
        "label": "Video up to 720p (MP4, H.264)",
        "kind": "video",
        "selector": "bestvideo[height<=720][vcodec^=avc1][ext=mp4]+bestaudio[acodec^=mp4a][ext=m4a]/best[height<=720][vcodec^=avc1][acodec^=mp4a][ext=mp4]/best[height<=720][ext=mp4]/best[height<=720]",
        "ext": "mp4",
        "min_height": 720,
    },
    "480p": {
        "label": "Video up to 480p (MP4, H.264)",
        "kind": "video",
        "selector": "bestvideo[height<=480][vcodec^=avc1][ext=mp4]+bestaudio[acodec^=mp4a][ext=m4a]/best[height<=480][vcodec^=avc1][acodec^=mp4a][ext=mp4]/best[height<=480][ext=mp4]/best[height<=480]",
        "ext": "mp4",
        "min_height": 480,
    },
    "360p": {
        "label": "Video up to 360p (MP4, H.264)",
        "kind": "video",
        "selector": "bestvideo[height<=360][vcodec^=avc1][ext=mp4]+bestaudio[acodec^=mp4a][ext=m4a]/best[height<=360][vcodec^=avc1][acodec^=mp4a][ext=mp4]/best[height<=360][ext=mp4]/best[height<=360]",
        "ext": "mp4",
        "min_height": 360,
    },
    "audio_mp3": {
        "label": "Audio only (MP3)",
        "kind": "audio",
        "selector": "bestaudio/best",
        "ext": "mp3",
        "min_height": 0,
    },
}


class DownloaderError(Exception):
    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


@dataclass
class DownloadResult:
    path: Path
    filename: str
    media_type: str
    size: int


class _SilentLogger:
    def debug(self, msg: str) -> None: pass
    def info(self, msg: str) -> None: pass
    def warning(self, msg: str) -> None: pass
    def error(self, msg: str) -> None: pass


def _base_options(**extra: Any) -> dict[str, Any]:
    opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "no_color": True,
        "logger": _SilentLogger(),
        "socket_timeout": 20,
        "retries": 2,
        "extractor_retries": 3,
        "max_filesize": MAX_FILE_BYTES,
        "extractor_args": {"youtube": {"player_client": ["android_vr", "web"]}},
    }
    opts.update(extra)
    return opts


def _friendly_error(exc: Exception) -> DownloaderError:
    detail = str(exc).strip().splitlines()[0][:300] if str(exc).strip() else "Unknown downloader error"
    lower = detail.lower()
    if "unsupported url" in lower or "no video formats found" in lower:
        return DownloaderError("This URL does not point to a downloadable public video.", 400)
    if "private video" in lower or "video unavailable" in lower or "not available" in lower:
        return DownloaderError("This video is unavailable, private, or restricted by the platform.", 404)
    if "sign in to confirm" in lower or "not a bot" in lower or "cookies" in lower:
        return DownloaderError("YouTube/Facebook is asking for a bot or sign-in check from this server's IP — this is NOT a MediaFlow account requirement. Retry or use a different network.", 503)
    if "file is larger than" in lower or "max filesize" in lower:
        return DownloaderError(f"Media exceeds the configured {settings.max_upload_mb} MB limit.", 413)
    return DownloaderError(f"Could not retrieve media from this URL: {detail}", 502)


def _available_presets(info: dict[str, Any]) -> list[dict[str, Any]]:
    formats = info.get("formats") or []
    heights = {
        int(f["height"])
        for f in formats
        if isinstance(f, dict) and f.get("height") and f.get("vcodec") != "none"
    }
    has_audio = any(isinstance(f, dict) and f.get("acodec") not in (None, "none") for f in formats)
    presets = [{"id": "best", **{k: v for k, v in QUALITY_PRESETS["best"].items() if k != "selector"}}]
    for key in ("1080p", "720p", "480p", "360p"):
        preset = QUALITY_PRESETS[key]
        cap = preset["min_height"]
        if any(cap - 180 <= h <= cap for h in heights):
            presets.append({"id": key, **{k: v for k, v in preset.items() if k != "selector"}})
    if has_audio or info.get("acodec") not in (None, "none"):
        presets.append({"id": "audio_mp3", **{k: v for k, v in QUALITY_PRESETS["audio_mp3"].items() if k != "selector"}})
    return presets


def get_video_metadata(url: str) -> dict[str, Any]:
    """Extract public video metadata and available quality presets."""
    validated = validate_and_classify(url)
    try:
        with yt_dlp.YoutubeDL(_base_options(skip_download=True)) as ydl:
            info = ydl.extract_info(validated["normalized_url"], download=False)
    except (yt_dlp.utils.DownloadError, yt_dlp.utils.ExtractorError) as exc:
        raise _friendly_error(exc) from exc
    except URLValidationError:
        raise
    except Exception as exc:
        raise _friendly_error(exc) from exc
    if not isinstance(info, dict) or not info.get("id"):
        raise DownloaderError("No video information was returned for this URL.", 404)
    return {
        "success": True,
        "available": True,
        "platform": validated["platform"],
        "normalized_url": validated["normalized_url"],
        "video_id": str(info.get("id"))[:128],
        "title": str(info.get("title") or "Untitled video")[:300],
        "thumbnail": info.get("thumbnail"),
        "creator": info.get("uploader") or info.get("channel"),
        "duration": info.get("duration"),
        "upload_date": info.get("upload_date"),
        "view_count": info.get("view_count"),
        "description": str(info.get("description") or "")[:500],
        "webpage_url": info.get("webpage_url") or validated["normalized_url"],
        "formats": _available_presets(info),
    }


def _safe_filename(title: str, ext: str) -> str:
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", title).strip("._")[:100] or "video"
    return f"{stem}.{ext}"


def download_video(url: str, format_id: str = "best", dest_dir: str | Path | None = None) -> DownloadResult:
    """Download a single public/authorized video or its audio track."""
    validated = validate_and_classify(url)
    preset_key = format_id or "best"
    if preset_key not in QUALITY_PRESETS:
        raise DownloaderError("Unsupported quality option.", 400)
    preset = QUALITY_PRESETS[preset_key]
    target_dir = Path(dest_dir or (Path(settings.storage_dir) / "url_downloads"))
    target_dir.mkdir(parents=True, exist_ok=True)
    job_id = uuid.uuid4().hex
    opts = _base_options(
        skip_download=False,
        format=preset["selector"],
        outtmpl=str(target_dir / f"{job_id}.%(ext)s"),
    )
    if preset["kind"] == "video":
        opts["merge_output_format"] = "mp4"
    if preset_key == "audio_mp3":
        opts["postprocessors"] = [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}
        ]
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(validated["normalized_url"], download=True)
    except (yt_dlp.utils.DownloadError, yt_dlp.utils.ExtractorError) as exc:
        raise _friendly_error(exc) from exc
    except URLValidationError:
        raise
    except Exception as exc:
        raise _friendly_error(exc) from exc

    candidates: list[Path] = []
    for item in (info or {}).get("requested_downloads") or []:
        path = item.get("filepath") if isinstance(item, dict) else None
        if path:
            candidates.append(Path(path))
    candidates.extend(sorted(target_dir.glob(f"{job_id}.*"), key=lambda p: p.stat().st_mtime, reverse=True))
    downloaded = next((p for p in candidates if p.is_file() and p.stat().st_size > 0), None)
    if downloaded is None:
        raise DownloaderError("The download completed but no media file was produced.", 502)
    title = str((info or {}).get("title") or "video")
    ext = downloaded.suffix.lstrip(".").lower() or preset["ext"]
    media_type = "audio/mpeg" if ext == "mp3" else ("video/mp4" if ext == "mp4" else "application/octet-stream")
    return DownloadResult(
        path=downloaded,
        filename=_safe_filename(title, ext),
        media_type=media_type,
        size=downloaded.stat().st_size,
    )


def cleanup_file(path: Path, directory: Path | None = None) -> None:
    """Remove a temporary download and its containing directory once empty."""
    try:
        path.unlink(missing_ok=True)
        if directory is not None:
            directory.rmdir()
    except OSError:
        pass
