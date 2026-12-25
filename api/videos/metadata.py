"""Vercel Python function: POST /api/videos/metadata"""

from __future__ import annotations

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from _asgi import read_json, send_error, send_json, send_options
from _core import get_video_metadata


async def app(scope, receive, send):
    if scope["type"] != "http":
        return
    if scope["method"] == "OPTIONS":
        await send_options(send)
        return
    if scope["method"] != "POST":
        await send_json(send, 405, {"detail": "Method not allowed."})
        return
    try:
        data = await read_json(receive)
        url = str(data.get("url") or "").strip()
        result = await asyncio.to_thread(get_video_metadata, url)
        await send_json(send, 200, result)
    except Exception as exc:
        await send_error(send, exc)
