from datetime import datetime, timezone
from sqlalchemy import Integer, Float, String, DateTime, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.db.session import Base


class ROI(Base):
    """
    Stores one bounding-box detection per video frame.

    Columns
    -------
    id           – surrogate PK
    session_id   – groups frames belonging to the same streaming session
    frame_number – monotonically increasing frame counter within a session
    timestamp    – UTC wall-clock time the frame was processed
    x            – left edge of the bounding box (pixels)
    y            – top edge of the bounding box (pixels)
    width        – bounding-box width  (pixels)
    height       – bounding-box height (pixels)
    confidence   – detection confidence in [0, 1]; NULL when model has none
    """

    __tablename__ = "rois"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    frame_number: Mapped[int] = mapped_column(Integer, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    # Bounding-box in pixel coordinates (top-left origin)
    x: Mapped[int] = mapped_column(Integer, nullable=False)
    y: Mapped[int] = mapped_column(Integer, nullable=False)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)

    # Optional detection metadata
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Composite index for fast per-session frame lookups
    __table_args__ = (
        Index("ix_rois_session_frame", "session_id", "frame_number"),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<ROI id={self.id} session={self.session_id!r} "
            f"frame={self.frame_number} box=({self.x},{self.y},{self.width},{self.height})>"
        )
