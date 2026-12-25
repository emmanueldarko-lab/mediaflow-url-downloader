from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import yt_dlp
from fastapi.testclient import TestClient

from app.main import app
from app.services.url_downloader import (
    DownloadResult,
    DownloaderError,
    cleanup_file,
    download_video,
    get_video_metadata,
)

client = TestClient(app)
YOUTUBE_URL = "https://www.youtube.com/watch?v=abc12345678"
FACEBOOK_URL = "https://www.facebook.com/watch/?v=123456789"


def _sample_info():
    return {
        "id": "abc12345678",
        "title": "Example / Demo Video!",
        "uploader": "Creator Name",
        "duration": 120,
        "thumbnail": "https://example.com/thumb.jpg",
        "formats": [
            {"format_id": "137", "height": 1080, "vcodec": "avc1", "acodec": "none"},
            {"format_id": "136", "height": 720, "vcodec": "avc1", "acodec": "none"},
            {"format_id": "134", "height": 480, "vcodec": "avc1", "acodec": "none"},
            {"format_id": "140", "height": None, "vcodec": "none", "acodec": "mp4a"},
        ],
    }


def _mock_youtube_dl(extract_info):
    ydl = MagicMock()
    ydl.__enter__.return_value = ydl
    ydl.extract_info.side_effect = extract_info
    return ydl


def test_metadata_endpoint_returns_video_details_and_presets():
    ydl = _mock_youtube_dl(lambda url, download: _sample_info())
    with patch("app.services.url_downloader.yt_dlp.YoutubeDL", return_value=ydl):
        r = client.post("/api/videos/metadata", json={"url": YOUTUBE_URL})
    assert r.status_code == 200
    body = r.json()
    assert body["available"] is True
    assert body["platform"] == "youtube"
    assert body["title"] == "Example / Demo Video!"
    assert body["creator"] == "Creator Name"
    ids = {fmt["id"] for fmt in body["formats"]}
    assert {"best", "1080p", "720p", "480p", "audio_mp3"} <= ids
    assert "360p" not in ids


def test_metadata_endpoint_accepts_facebook_url():
    ydl = _mock_youtube_dl(lambda url, download: _sample_info())
    with patch("app.services.url_downloader.yt_dlp.YoutubeDL", return_value=ydl):
        r = client.post("/api/videos/metadata", json={"url": FACEBOOK_URL})
    assert r.status_code == 200
    assert r.json()["platform"] == "facebook"


def test_metadata_endpoint_rejects_unsupported_url_without_network():
    with patch("app.services.url_downloader.yt_dlp.YoutubeDL") as mocked:
        r = client.post("/api/videos/metadata", json={"url": "https://example.com/video"})
    assert r.status_code == 422
    mocked.assert_not_called()


def test_metadata_endpoint_maps_extractor_error():
    ydl = _mock_youtube_dl(lambda url, download: (_ for _ in ()).throw(yt_dlp.utils.DownloadError("ERROR: Unsupported URL")))
    with patch("app.services.url_downloader.yt_dlp.YoutubeDL", return_value=ydl):
        r = client.post("/api/videos/metadata", json={"url": YOUTUBE_URL})
    assert r.status_code == 400
    assert "downloadable" in r.json()["detail"].lower()


def test_download_endpoint_rejects_unknown_quality():
    r = client.post("/api/videos/download", json={"url": YOUTUBE_URL, "format_id": "format[evil]"})
    assert r.status_code == 400


def test_download_endpoint_streams_file_and_cleans_up(tmp_path):
    target = tmp_path / "job.mp4"
    target.write_bytes(b"fake-mp4-content")

    def fake_download(url, format_id="best"):
        return DownloadResult(path=target, filename="Example_Demo_Video.mp4", media_type="video/mp4", size=len(b"fake-mp4-content"))

    with patch("app.api.videos.download_video", side_effect=fake_download):
        r = client.post("/api/videos/download", json={"url": YOUTUBE_URL, "format_id": "720p"})
    assert r.status_code == 200
    assert r.content == b"fake-mp4-content"
    assert "Example_Demo_Video.mp4" in r.headers["content-disposition"]
    assert not target.exists()


def test_download_endpoint_maps_downloader_error():
    with patch("app.api.videos.download_video", side_effect=DownloaderError("Video unavailable, private, or restricted", 404)):
        r = client.post("/api/videos/download", json={"url": YOUTUBE_URL})
    assert r.status_code == 404


def test_service_download_resolves_filepath(tmp_path):
    out = tmp_path / "abc.mp4"
    out.write_bytes(b"video-bytes")

    def fake_extract(url, download):
        assert download is True
        return {"title": "My Clip", "requested_downloads": [{"filepath": str(out)}]}

    ydl = _mock_youtube_dl(fake_extract)
    with patch("app.services.url_downloader.yt_dlp.YoutubeDL", return_value=ydl):
        result = download_video(YOUTUBE_URL, "best", dest_dir=tmp_path)
    assert result.path == out
    assert result.filename == "My_Clip.mp4"
    assert result.media_type == "video/mp4"
    assert result.size == len(b"video-bytes")
    cleanup_file(result.path, tmp_path)
    assert not out.exists()


def test_get_video_metadata_direct_call():
    ydl = _mock_youtube_dl(lambda url, download: _sample_info())
    with patch("app.services.url_downloader.yt_dlp.YoutubeDL", return_value=ydl):
        info = get_video_metadata(YOUTUBE_URL)
    assert info["video_id"] == "abc12345678"
    assert info["duration"] == 120


def _register_and_token():
    email = "history-user@example.com"
    r = client.post("/api/auth/register", json={"email": email, "password": "longpassword123", "username": "hist"})
    if r.status_code == 409:
        r = client.post("/api/auth/login", json={"email": email, "password": "longpassword123"})
    assert r.status_code in (200, 201)
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_get_download_works_without_auth(tmp_path):
    target = tmp_path / "anon.mp4"
    target.write_bytes(b"anonymous-video")

    def fake_download(url, format_id="best"):
        return DownloadResult(path=target, filename="Anon_Video.mp4", media_type="video/mp4", size=15)

    with patch("app.api.videos.download_video", side_effect=fake_download):
        r = client.get("/api/videos/download", params={"url": YOUTUBE_URL, "format_id": "720p"})
    assert r.status_code == 200
    assert r.content == b"anonymous-video"
    assert "Anon_Video.mp4" in r.headers["content-disposition"]


def test_signed_in_download_saves_history(tmp_path):
    headers = _register_and_token()
    target = tmp_path / "signed.mp4"
    target.write_bytes(b"signed-video")

    def fake_download(url, format_id="best"):
        return DownloadResult(path=target, filename="Signed_Video.mp4", media_type="video/mp4", size=12)

    with patch("app.api.videos.download_video", side_effect=fake_download):
        r = client.post("/api/videos/download", json={"url": YOUTUBE_URL, "format_id": "best"}, headers=headers)
    assert r.status_code == 200
    history = client.get("/api/videos/history", headers=headers).json()["items"]
    assert any(item["filename"] == "Signed_Video.mp4" and item["platform"] == "youtube" for item in history)
    assert client.get("/api/videos/history").status_code == 401


def test_history_add_and_delete():
    headers = _register_and_token()
    created = client.post("/api/videos/history", json={"url": FACEBOOK_URL, "format_id": "best", "title": "My Clip"}, headers=headers)
    assert created.status_code == 201
    record_id = created.json()["id"]
    items = client.get("/api/videos/history", headers=headers).json()["items"]
    assert any(item["id"] == record_id and item["title"] == "My Clip" for item in items)
    assert client.delete(f"/api/videos/history/{record_id}", headers=headers).status_code == 200
    assert not any(item["id"] == record_id for item in client.get("/api/videos/history", headers=headers).json()["items"])


def test_legacy_download_path_redirects():
    r = client.get("/api/download", params={"url": YOUTUBE_URL, "format_id": "best"}, follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"].startswith("/api/videos/download?")
