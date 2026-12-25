from pathlib import Path
from app.core.config import settings
def ensure_storage():
    root = Path(settings.storage_dir); root.mkdir(parents=True, exist_ok=True)
    return root
# R2/S3-compatible storage is intentionally not wired to public delivery yet.
# Configure a private bucket and signed URL implementation before production.
