import pytest
from app.engines.url_engine import validate_and_classify, URLValidationError

@pytest.mark.parametrize("url,platform", [
    ("https://www.youtube.com/watch?v=abc123", "youtube"),
    ("https://youtu.be/abc123", "youtube"),
    ("https://www.youtube.com/shorts/abc123", "youtube"),
    ("https://www.facebook.com/watch/?v=123456", "facebook"),
    ("https://www.facebook.com/reel/123456", "facebook"),
    ("https://fb.watch/abc123/", "facebook"),
])
def test_supported_urls(url, platform):
    assert validate_and_classify(url)["platform"] == platform

@pytest.mark.parametrize("url", [
    "http://www.youtube.com/watch?v=abc123",
    "https://youtube.com.evil.test/watch?v=abc123",
    "https://example.com/video",
    "https://127.0.0.1/watch?v=x",
    "https://user:pass@youtube.com/watch?v=x",
    "https://youtube.com:8443/watch?v=x",
    "https://youtube.com/channel/abc",
])
def test_rejects_unsafe_or_unsupported_urls(url):
    with pytest.raises(URLValidationError): validate_and_classify(url)
