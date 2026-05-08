"""
Face detection service.

Uses the `face_recognition` library (dlib under the hood) for detection.
Bounding-box drawing is done with Pillow — OpenCV is NOT used anywhere.
"""
from __future__ import annotations

import io
import logging
from dataclasses import dataclass

import face_recognition
import numpy as np
from PIL import Image, ImageDraw

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Colour and line thickness for the ROI rectangle
_BOX_COLOUR = (0, 255, 80)   # bright green  (R, G, B)
_BOX_WIDTH = 3                # pixels


@dataclass(frozen=True, slots=True)
class BoundingBox:
    """Axis-aligned minimal bounding box in pixel coordinates."""
    x: int       # left edge
    y: int       # top  edge
    width: int
    height: int
    confidence: float | None = None


def _pil_to_rgb_array(image: Image.Image) -> np.ndarray:
    """Convert a PIL image to an RGB uint8 numpy array expected by face_recognition."""
    return np.asarray(image.convert("RGB"))


def detect_faces(frame: Image.Image) -> list[BoundingBox]:
    """
    Run face detection on a single PIL Image frame.

    Returns a list of BoundingBox objects (one per face).
    face_recognition returns locations as (top, right, bottom, left).
    """
    rgb = _pil_to_rgb_array(frame)
    locations = face_recognition.face_locations(
        rgb,
        number_of_times_to_upsample=settings.detection_upsample,
        model=settings.face_detection_model,
    )

    boxes: list[BoundingBox] = []
    for top, right, bottom, left in locations:
        boxes.append(
            BoundingBox(
                x=left,
                y=top,
                width=right - left,
                height=bottom - top,
            )
        )
    return boxes


def draw_roi(frame: Image.Image, box: BoundingBox) -> Image.Image:
    """
    Draw an axis-aligned bounding-box rectangle on the frame using Pillow.

    Returns a NEW image (the original is not mutated).
    OpenCV is NOT used.
    """
    annotated = frame.copy()
    draw = ImageDraw.Draw(annotated)

    x0, y0 = box.x, box.y
    x1, y1 = box.x + box.width, box.y + box.height

    draw.rectangle(
        [(x0, y0), (x1, y1)],
        outline=_BOX_COLOUR,
        width=_BOX_WIDTH,
    )
    return annotated


def frame_to_jpeg(frame: Image.Image, quality: int = 80) -> bytes:
    """Encode a PIL Image to JPEG bytes."""
    buf = io.BytesIO()
    frame.save(buf, format="JPEG", quality=quality)
    return buf.getvalue()


def jpeg_to_frame(data: bytes) -> Image.Image:
    """Decode JPEG bytes to a PIL Image."""
    return Image.open(io.BytesIO(data))


def resize_if_needed(frame: Image.Image, max_dim: int) -> Image.Image:
    """Proportionally resize a frame if either dimension exceeds *max_dim*."""
    w, h = frame.size
    if max(w, h) <= max_dim:
        return frame
    scale = max_dim / max(w, h)
    new_size = (int(w * scale), int(h * scale))
    return frame.resize(new_size, Image.LANCZOS)
