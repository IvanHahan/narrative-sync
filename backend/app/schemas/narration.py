from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class NarrationSegmentResponse(BaseModel):
    id: uuid.UUID
    media_file_id: uuid.UUID
    start_time: float
    end_time: float
    text: str
    word_timestamps: list[dict] | None
    created_at: datetime

    model_config = {"from_attributes": True}


class NarrationSegmentUpdate(BaseModel):
    text: str | None = None


class PaginatedNarrationSegmentsResponse(BaseModel):
    items: list[NarrationSegmentResponse]
    total: int
    page: int
    page_size: int
