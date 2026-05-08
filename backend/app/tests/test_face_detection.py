"""
Tests for the face detection service layer.

These tests do NOT require a running database or a live video feed.
They test the pure-Python logic: decoding, resizing, bounding-box math,
Pillow-based ROI drawing, and JPEG round-trips.
"""
from __future__ import annotations

import io
import pytest
from PIL import Image, ImageDraw

from app.services.face_detection import (
    BoundingBox,
    draw_roi,
    frame_to_jpeg,
    jpeg_to_frame,
    resize_if_needed,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_rgb_image(width: int = 320, height: int = 240, colour: tuple = (100, 150, 200)) -> Image.Image:
    img = Image.new("RGB", (width, height), colour)
    return img


def _make_jpeg_bytes(width: int = 320, height: int = 240) -> bytes:
    img = _make_rgb_image(width, height)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# BoundingBox
# ---------------------------------------------------------------------------

class TestBoundingBox:
    def test_fields_accessible(self):
        box = BoundingBox(x=10, y=20, width=50, height=60)
        assert box.x == 10
        assert box.y == 20
        assert box.width == 50
        assert box.height == 60
        assert box.confidence is None

    def test_with_confidence(self):
        box = BoundingBox(x=0, y=0, width=100, height=100, confidence=0.95)
        assert box.confidence == pytest.approx(0.95)

    def test_immutable(self):
        box = BoundingBox(x=0, y=0, width=10, height=10)
        with pytest.raises(AttributeError):
            box.x = 99  # type: ignore[misc]


# ---------------------------------------------------------------------------
# JPEG encode / decode round-trip
# ---------------------------------------------------------------------------

class TestJpegRoundTrip:
    def test_jpeg_to_frame_returns_pil_image(self):
        raw = _make_jpeg_bytes()
        frame = jpeg_to_frame(raw)
        assert isinstance(frame, Image.Image)

    def test_frame_to_jpeg_returns_bytes(self):
        img = _make_rgb_image()
        out = frame_to_jpeg(img)
        assert isinstance(out, bytes)
        assert len(out) > 0

    def test_roundtrip_preserves_dimensions(self):
        img = _make_rgb_image(640, 480)
        out = frame_to_jpeg(img)
        recovered = jpeg_to_frame(out)
        assert recovered.size == (640, 480)

    def test_invalid_bytes_raises(self):
        with pytest.raises(Exception):
            jpeg_to_frame(b"not a jpeg")


# ---------------------------------------------------------------------------
# Resize
# ---------------------------------------------------------------------------

class TestResizeIfNeeded:
    def test_no_resize_when_within_limit(self):
        img = _make_rgb_image(320, 240)
        result = resize_if_needed(img, max_dim=1280)
        assert result.size == (320, 240)

    def test_resizes_landscape(self):
        img = _make_rgb_image(2560, 1440)
        result = resize_if_needed(img, max_dim=1280)
        w, h = result.size
        assert max(w, h) <= 1280

    def test_resizes_portrait(self):
        img = _make_rgb_image(480, 1920)
        result = resize_if_needed(img, max_dim=720)
        w, h = result.size
        assert max(w, h) <= 720

    def test_aspect_ratio_preserved(self):
        img = _make_rgb_image(800, 400)  # 2:1
        result = resize_if_needed(img, max_dim=400)
        w, h = result.size
        assert abs(w / h - 2.0) < 0.02

    def test_exact_limit_not_resized(self):
        img = _make_rgb_image(1280, 720)
        result = resize_if_needed(img, max_dim=1280)
        assert result.size == (1280, 720)


# ---------------------------------------------------------------------------
# draw_roi
# ---------------------------------------------------------------------------

class TestDrawRoi:
    def test_returns_new_image(self):
        img = _make_rgb_image()
        box = BoundingBox(x=10, y=10, width=100, height=80)
        result = draw_roi(img, box)
        assert result is not img

    def test_original_not_mutated(self):
        img = _make_rgb_image(320, 240, colour=(50, 50, 50))
        original_pixel = img.getpixel((10, 10))
        box = BoundingBox(x=10, y=10, width=100, height=80)
        draw_roi(img, box)
        assert img.getpixel((10, 10)) == original_pixel

    def test_output_same_dimensions(self):
        img = _make_rgb_image(640, 480)
        box = BoundingBox(x=50, y=50, width=200, height=150)
        result = draw_roi(img, box)
        assert result.size == (640, 480)

    def test_roi_pixels_differ_from_background(self):
        """The drawn rectangle should change at least some pixels on the border."""
        img = _make_rgb_image(320, 240, colour=(0, 0, 0))
        box = BoundingBox(x=50, y=50, width=100, height=80)
        result = draw_roi(img, box)
        # Top edge of box: y=50, x in [50, 150]
        border_pixel = result.getpixel((100, 50))
        bg_pixel = (0, 0, 0)
        assert border_pixel != bg_pixel, "ROI border should be visible"

    def test_box_at_origin(self):
        """Edge case: box starting at (0, 0)."""
        img = _make_rgb_image(320, 240, colour=(30, 30, 30))
        box = BoundingBox(x=0, y=0, width=50, height=50)
        result = draw_roi(img, box)
        assert result.size == (320, 240)
