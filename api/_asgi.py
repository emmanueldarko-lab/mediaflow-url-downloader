"""Minimal ASGI helpers for Vercel Python functions (no framework dependency)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs

from _core import DownloaderError, URLValidationError

CORS_HEADERS = [
    (b"access-control-allow-origin", b"*"),
    (b"access-control-allow-methods", b"GET, POST, OPTIONS"),
    (b"access-control-allow-headers", b"Content-Type, Authorization"),
    (b"access-control-expose-headers", b"Content-Disposition, X-Download-Filename"),
]


async def read_body(receive) -> bytes:
    chunks = []
    while True:
        message = await receive()
        if message["type"] == "http.request":
            chunks.append(message.get("body", b""))
            if not message.get("more_body", False):
                break
        elif message["type"] == "http.disconnect":
            break
    return b"".join(chunks)


async def read_json(receive) -> dict[str, Any]:
    raw = await read_body(receive)
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except (ValueError, UnicodeDecodeError):
        return {}


def query_params(scope) -> dict[str, str]:
    parsed = parse_qs(scope.get("query_string", b"").decode("utf-8", "replace"))
    return {k: v[0] for k, v in parsed.items() if v}


async def send_json(send, status: int, payload: dict[str, Any]) -> None:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    await send({
        "type": "http.response.start",
        "status": status,
        "headers": [(b"content-type", b"application/json; charset=utf-8"),
                    (b"content-length", str(len(body)).encode()),
                    (b"cache-control", b"no-store")] + CORS_HEADERS,
    })
    await send({"type": "http.response.body", "body": body})


async def send_options(send) -> None:
    await send({"type": "http.response.start", "status": 204, "headers": CORS_HEADERS})
    await send({"type": "http.response.body", "body": b""})


async def send_error(send, exc: Exception) -> None:
    if isinstance(exc, URLValidationError):
        await send_json(send, 422, {"detail": str(exc)})
    elif isinstance(exc, DownloaderError):
        await send_json(send, exc.status_code, {"detail": str(exc)})
    else:
        await send_json(send, 502, {"detail": f"Could not process this video: {exc}"})


async def stream_file(send, path: Path, filename: str, media_type: str) -> None:
    size = path.stat().st_size
    safe_name = filename.replace('"', "_")
    await send({
        "type": "http.response.start",
        "status": 200,
        "headers": [
            (b"content-type", media_type.encode()),
            (b"content-length", str(size).encode()),
            (b"content-disposition", f'attachment; filename="{safe_name}"'.encode("utf-8")),
            (b"x-download-filename", safe_name.encode("utf-8")),
            (b"x-content-type-options", b"nosniff"),
            (b"cache-control", b"no-store"),
        ] + CORS_HEADERS,
    })
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            await send({"type": "http.response.body", "body": chunk, "more_body": True})
    await send({"type": "http.response.body", "body": b"", "more_body": False})
