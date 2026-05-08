"""
Endpoint 3 – /api/rois/{session_id}

REST endpoint to query stored ROI detections for a given session.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.roi import ROIListResponse, ROIRead
from app.services import roi_service

router = APIRouter()


@router.get(
    "/rois/{session_id}",
    response_model=ROIListResponse,
    summary="Get all ROI detections for a session",
)
async def list_rois(
    session_id: str,
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(500, ge=1, le=1000, description="Max records to return"),
    db: AsyncSession = Depends(get_db),
) -> ROIListResponse:
    total, rois = await roi_service.get_rois_for_session(db, session_id, skip, limit)
    return ROIListResponse(
        session_id=session_id,
        total=total,
        rois=[ROIRead.model_validate(r) for r in rois],
    )


@router.get(
    "/rois/{session_id}/latest",
    response_model=ROIRead | None,
    summary="Get the most recent ROI detection for a session",
)
async def latest_roi(
    session_id: str,
    db: AsyncSession = Depends(get_db),
) -> ROIRead | None:
    roi = await roi_service.get_latest_roi(db, session_id)
    if roi is None:
        return None
    return ROIRead.model_validate(roi)
