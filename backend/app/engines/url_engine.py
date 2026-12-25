from urllib.parse import urlparse, parse_qs
from ipaddress import ip_address
import re

YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}
FACEBOOK_HOSTS = {"facebook.com", "www.facebook.com", "m.facebook.com", "fb.watch", "web.facebook.com"}

class URLValidationError(ValueError): pass

def validate_and_classify(raw: str) -> dict:
    raw = (raw or "").strip()
    if not raw: raise URLValidationError("URL is required.")
    if len(raw) > 2048: raise URLValidationError("URL is too long.")
    if any(ord(c) < 32 for c in raw): raise URLValidationError("URL contains invalid control characters.")
    try: parsed = urlparse(raw)
    except Exception: raise URLValidationError("Invalid URL syntax.")
    if parsed.scheme.lower() != "https": raise URLValidationError("Only HTTPS URLs are accepted.")
    if not parsed.hostname: raise URLValidationError("A valid hostname is required.")
    if parsed.username or parsed.password: raise URLValidationError("URLs containing embedded credentials are not accepted.")
    host = parsed.hostname.lower().rstrip(".")
    try:
        ip_address(host)
        raise URLValidationError("IP-address URLs are not supported.")
    except ValueError:
        pass
    if host not in YOUTUBE_HOSTS | FACEBOOK_HOSTS:
        raise URLValidationError("This domain is not supported. Use a recognized YouTube or Facebook URL.")
    if parsed.port not in (None, 443): raise URLValidationError("Non-standard ports are not accepted.")
    if parsed.fragment: 
        # Fragments are irrelevant to platform identity; drop them from normalized URL.
        pass
    platform = "youtube" if host in YOUTUBE_HOSTS else "facebook"
    path = parsed.path or "/"
    if platform == "youtube":
        valid = (host == "youtu.be" and len(path.strip("/")) >= 6) or (host.endswith("youtube.com") and (path == "/watch" and bool(parse_qs(parsed.query).get("v")) or path.startswith("/shorts/")))
        if not valid: raise URLValidationError("The URL is not a recognized YouTube video URL.")
        video_id = parse_qs(parsed.query).get("v", [""])[0] if path == "/watch" else path.strip("/").split("/")[-1]
    else:
        valid = (host == "fb.watch" and bool(path.strip("/"))) or (host.endswith("facebook.com") and (path.startswith("/watch") or path.startswith("/reel/") or path.startswith("/videos/") or "/videos/" in path))
        if not valid: raise URLValidationError("The URL is not a recognized Facebook video URL.")
        video_id = None
    normalized = parsed._replace(fragment="").geturl()
    return {"success": True, "platform": platform, "content_type": "video", "supported": True,
            "normalized_url": normalized, "video_id": video_id,
            "message": f"Recognized {platform.title()} video URL. Metadata availability and media access depend on official platform permissions."}
