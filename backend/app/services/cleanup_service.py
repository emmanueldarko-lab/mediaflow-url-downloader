from pathlib import Path
from datetime import datetime, timezone
from app.core.config import settings
def remove_orphan_uploads(older_than_seconds: int = 86400):
    # Operational cleanup hook. Production should compare files against DB records
    # and use a scheduled task with an explicit retention policy.
    cutoff = datetime.now(timezone.utc).timestamp() - older_than_seconds
    removed = 0
    for folder in ("uploads",):
        path = Path(settings.storage_dir) / folder
        if path.exists():
            for item in path.iterdir():
                if item.is_file() and item.stat().st_mtime < cutoff:
                    item.unlink(missing_ok=True); removed += 1
    return removed
