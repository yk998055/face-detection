"""
Tests for Pydantic schemas — no DB required.
"""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas.roi import ROICreate, ROIListResponse, ROIRead
from datetime import datetime, timezone


class TestROICreate:
    def test_valid_schema(self):
        roi = ROICreate(
            session_id="sess-abc",
            frame_number=0,
            x=10,
            y=20,
            width=100,
            height=80,
        )
        assert roi.session_id == "sess-abc"
        assert roi.confidence is None

    def test_confidence_range_valid(self):
        roi = ROICreate(
            session_id="s", frame_number=1, x=0, y=0, width=1, height=1, confidence=0.5
        )
        assert roi.confidence == pytest.approx(0.5)

    def test_confidence_out_of_range(self):
        with pytest.raises(ValidationError):
            ROICreate(session_id="s", frame_number=1, x=0, y=0, width=1, height=1, confidence=1.5)

    def test_negative_x_allowed(self):
        """x/y can be 0 but not negative."""
        with pytest.raises(ValidationError):
            ROICreate(session_id="s", frame_number=0, x=-1, y=0, width=10, height=10)

    def test_zero_width_rejected(self):
        with pytest.raises(ValidationError):
            ROICreate(session_id="s", frame_number=0, x=0, y=0, width=0, height=10)

    def test_negative_frame_rejected(self):
        with pytest.raises(ValidationError):
            ROICreate(session_id="s", frame_number=-1, x=0, y=0, width=10, height=10)


class TestROIRead:
    def test_from_dict(self):
        data = {
            "id": 1,
            "session_id": "abc",
            "frame_number": 5,
            "timestamp": datetime.now(timezone.utc),
            "x": 10,
            "y": 20,
            "width": 50,
            "height": 40,
            "confidence": None,
        }
        read = ROIRead(**data)
        assert read.id == 1
        assert read.frame_number == 5


class TestROIListResponse:
    def test_empty(self):
        resp = ROIListResponse(session_id="s", total=0, rois=[])
        assert resp.total == 0
        assert resp.rois == []
