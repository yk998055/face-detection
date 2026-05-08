from __future__ import annotations

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.roi import ROI
from app.schemas.roi import ROICreate


async def create_roi(db: AsyncSession, data: ROICreate) -> ROI:
    """Persist a single ROI detection record."""
    roi = ROI(**data.model_dump())
    db.add(roi)
    await db.flush()   # get the generated id without committing
    await db.refresh(roi)
    return roi


async def get_rois_for_session(
    db: AsyncSession,
    session_id: str,
    skip: int = 0,
    limit: int = 500,
) -> tuple[int, list[ROI]]:
    """Return (total_count, page) of ROI records for a streaming session."""
    count_q = select(func.count()).where(ROI.session_id == session_id).select_from(ROI)
    total: int = (await db.execute(count_q)).scalar_one()

    rows_q = (
        select(ROI)
        .where(ROI.session_id == session_id)
        .order_by(ROI.frame_number)
        .offset(skip)
        .limit(limit)
    )
    rois = list((await db.execute(rows_q)).scalars().all())
    return total, rois


async def get_latest_roi(db: AsyncSession, session_id: str) -> ROI | None:
    """Return the most-recently inserted ROI for a session (useful for live polling)."""
    q = (
        select(ROI)
        .where(ROI.session_id == session_id)
        .order_by(ROI.frame_number.desc())
        .limit(1)
    )
    return (await db.execute(q)).scalar_one_or_none()
