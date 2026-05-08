"""
Endpoint 2 – /api/stream/{session_id}

Two delivery options for the frontend:
  a) GET  /api/stream/{session_id}        → MJPEG (multipart/x-mixed-replace)
  b) WS   /api/stream/ws/{session_id}     → raw JPEG blobs over WebSocket
"""
from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse

from app.services import stream_registry

logger = logging.getLogger(__name__)
router = APIRouter()

BOUNDARY = b"frame"


async def _mjpeg_generator(session_id: str):
    """Async generator that yields MJPEG multipart chunks."""
    queue = stream_registry.subscribe(session_id)
    try:
        while True:
            frame: bytes | None = await asyncio.wait_for(queue.get(), timeout=30.0)
            if frame is None:
                break  # producer closed the stream
            yield (
                b"--" + BOUNDARY + b"\r\n"
                b"Content-Type: image/jpeg\r\n\r\n"
                + frame
                + b"\r\n"
            )
    except asyncio.TimeoutError:
        logger.warning("Stream timeout for session %s", session_id)
    finally:
        stream_registry.unsubscribe(session_id, queue)


@router.get("/stream/{session_id}", response_class=StreamingResponse)
async def mjpeg_stream(session_id: str) -> StreamingResponse:
    """
    Endpoint 2a – MJPEG stream of annotated frames.
    Compatible with <img src="..."> tags on the frontend.
    """
    return StreamingResponse(
        _mjpeg_generator(session_id),
        media_type=f"multipart/x-mixed-replace; boundary={BOUNDARY.decode()}",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.websocket("/stream/ws/{session_id}")
async def ws_stream(websocket: WebSocket, session_id: str) -> None:
    """
    Endpoint 2b – WebSocket stream of annotated frames (raw JPEG bytes).
    Used by the React frontend for lower latency.
    """
    await websocket.accept()
    queue = stream_registry.subscribe(session_id)
    logger.info("Stream WS consumer connected: session=%s", session_id)

    try:
        while True:
            frame: bytes | None = await asyncio.wait_for(queue.get(), timeout=30.0)
            if frame is None:
                break
            await websocket.send_bytes(frame)
    except asyncio.TimeoutError:
        logger.warning("Stream WS timeout for session %s", session_id)
    except WebSocketDisconnect:
        logger.info("Stream WS consumer disconnected: session=%s", session_id)
    finally:
        stream_registry.unsubscribe(session_id, queue)
