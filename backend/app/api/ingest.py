"""
Endpoint 1 – /api/ingest/{session_id}

Accepts video frames via WebSocket (raw JPEG blobs).
Speed fix: dlib face detection runs in a ThreadPoolExecutor so it never
blocks the asyncio event loop, and only runs every 3rd frame.
"""
from __future__ import annotations

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.roi import ROICreate
from app.services import face_detection as fd, roi_service, stream_registry
from app.core.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter()
settings = get_settings()

DETECT_EVERY_N = 3  # only run dlib every 3rd frame, reuse box in between
_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="face-det")


@router.websocket("/ingest/{session_id}")
async def ingest_stream(
    websocket: WebSocket,
    session_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    await websocket.accept()
    frame_number = 0
    last_box = None
    loop = asyncio.get_event_loop()
    logger.info("Ingest opened: session=%s", session_id)

    try:
        while True:
            raw_bytes: bytes = await websocket.receive_bytes()

            try:
                frame = fd.jpeg_to_frame(raw_bytes)
            except Exception as exc:
                logger.warning("Could not decode frame %d: %s", frame_number, exc)
                await websocket.send_json({"error": "invalid_frame", "frame": frame_number})
                continue

            frame = fd.resize_if_needed(frame, settings.max_frame_dimension)

            # Run detection every N frames in a thread (non-blocking)
            if frame_number % DETECT_EVERY_N == 0:
                boxes = await loop.run_in_executor(
                    _executor, fd.detect_faces, frame
                )
                if boxes:
                    last_box = boxes[0]
                    roi_in = ROICreate(
                        session_id=session_id,
                        frame_number=frame_number,
                        x=last_box.x,
                        y=last_box.y,
                        width=last_box.width,
                        height=last_box.height,
                        confidence=last_box.confidence,
                    )
                    await roi_service.create_roi(db, roi_in)
                    await db.commit()
                else:
                    last_box = None

            annotated = fd.draw_roi(frame, last_box) if last_box else frame
            out_bytes = fd.frame_to_jpeg(annotated, quality=settings.jpeg_quality)
            await stream_registry.publish(session_id, out_bytes)

            await websocket.send_json({
                "frame": frame_number,
                "face_detected": last_box is not None,
                "roi": (
                    {"x": last_box.x, "y": last_box.y,
                     "width": last_box.width, "height": last_box.height}
                    if last_box else None
                ),
            })
            frame_number += 1

    except WebSocketDisconnect:
        logger.info("Ingest closed: session=%s frames=%d", session_id, frame_number)
        await stream_registry.publish(session_id, None)
    except Exception as exc:
        logger.exception("Error in ingest session %s: %s", session_id, exc)
        await stream_registry.publish(session_id, None)
        raise
