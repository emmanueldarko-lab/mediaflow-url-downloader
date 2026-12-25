from pydantic import BaseModel, Field


class URLIn(BaseModel):
    url: str = Field(min_length=8, max_length=2048)


class DownloadIn(URLIn):
    format_id: str = Field(default="best", max_length=32)


class HistoryIn(DownloadIn):
    title: str = Field(default="", max_length=300)
    filename: str = Field(default="", max_length=320)
