import asyncio

from app.integrations.base import PlatformIntegration
from app.services.url_downloader import DownloaderError, get_video_metadata


class FacebookIntegration(PlatformIntegration):
    platform = "facebook"

    async def get_metadata(self, url: str) -> dict:
        try:
            return await asyncio.to_thread(get_video_metadata, url)
        except DownloaderError as exc:
            return {"available": False, "platform": self.platform, "reason": str(exc)}

    async def check_authorization(self, operation: str, user_id: str) -> dict:
        return {"authorized": True, "scope": "public_or_authorized_media_only"}
