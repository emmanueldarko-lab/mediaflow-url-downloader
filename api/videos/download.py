"""Vercel Python function: GET/POST /api/videos/download (streamed response)."""

from __future__ import annotations

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from _asgi import query_params, read_json, send_error, send_json, send_options, stream_file
from _core import cleanup_file, download_video


async def app(scope, receive, send):
    if scope["type"] != "http":
        return
    if scope["method"] == "OPTIONS":
        await send_options(send)
        return
    try:
        if scope["method"] == "GET":
            params = query_params(scope)
            url = str(params.get("url") or "").strip()
            format_id = str(params.get("format_id") or "best")
        elif scope["method"] == "POST":
            data = await read_json(receive)
            url = str(data.get("url") or "").strip()
            format_id = str(data.get("format_id") or "best")
        else:
            await send_json(send, 405, {"detail": "Method not allowed."})
            return
        result = await asyncio.to_thread(download_video, url, format_id)
        try:
            await stream_file(send, result.path, result.filename, result.media_type)
        finally:
            await asyncio.to_thread(cleanup_file, result.path)
    except Exception as exc:
        await send_error(send, exc)
