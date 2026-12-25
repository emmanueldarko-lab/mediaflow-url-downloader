import subprocess
from pathlib import Path
from app.core.config import settings

VIDEO_FORMATS = {"mp4", "webm", "mov"}
AUDIO_FORMATS = {"mp3", "wav", "m4a"}
ALLOWED_INPUTS = {".mp4", ".webm", ".mov", ".mp3", ".wav", ".m4a"}

def process_media(source: str, destination: str, operation: str, output_format: str):
    src, dst = Path(source), Path(destination)
    if not src.exists() or src.suffix.lower() not in ALLOWED_INPUTS:
        raise ValueError("Unsupported or missing input media file.")
    if operation not in {"convert", "extract_audio"}: raise ValueError("Unsupported processing operation.")
    allowed = AUDIO_FORMATS if operation == "extract_audio" else VIDEO_FORMATS
    if output_format not in allowed: raise ValueError("Output format is incompatible with the selected operation.")
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(src)], capture_output=True, text=True, timeout=30)
    if probe.returncode != 0: raise ValueError("The uploaded file is not valid media or could not be inspected.")
    cmd = ["ffmpeg", "-y", "-i", str(src)]
    if operation == "extract_audio": cmd += ["-vn"]
    cmd += ["-c:a", "libmp3lame"] if output_format == "mp3" else []
    cmd += [str(dst)]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
    if result.returncode != 0 or not dst.exists() or dst.stat().st_size == 0:
        raise RuntimeError("FFmpeg could not produce a valid output file.")
    return dst.stat().st_size
