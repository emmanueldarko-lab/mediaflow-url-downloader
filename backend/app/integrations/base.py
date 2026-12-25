from abc import ABC, abstractmethod
class PlatformIntegration(ABC):
    platform: str
    @abstractmethod
    async def get_metadata(self, url: str) -> dict: ...
    @abstractmethod
    async def check_authorization(self, operation: str, user_id: str) -> dict: ...
