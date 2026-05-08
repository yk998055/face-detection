from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class ROIBase(BaseModel):
    session_id: str = Field(..., max_length=64, description="Streaming session identifier")
    frame_number: int = Field(..., ge=0, description="Frame index within the session")
    x: int = Field(..., ge=0, description="Left edge of bounding box (px)")
    y: int = Field(..., ge=0, description="Top edge of bounding box (px)")
    width: int = Field(..., gt=0, description="Bounding box width (px)")
    height: int = Field(..., gt=0, description="Bounding box height (px)")
    confidence: float | None = Field(None, ge=0.0, le=1.0)


class ROICreate(ROIBase):
    pass


class ROIRead(ROIBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    timestamp: datetime


class ROIListResponse(BaseModel):
    session_id: str
    total: int
    rois: list[ROIRead]


class HealthResponse(BaseModel):
    status: str
    version: str
    database: str
