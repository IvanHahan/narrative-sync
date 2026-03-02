from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class ShotResponse(BaseModel):
    id: uuid.UUID
    media_file_id: uuid.UUID
    start_time: float
    end_time: float
    thumbnail_path: str | None
    scene_description: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ShotUpdate(BaseModel):
    scene_description: str | None = None


class PaginatedShotsResponse(BaseModel):
    items: list[ShotResponse]
    total: int
    page: int
    page_size: int
