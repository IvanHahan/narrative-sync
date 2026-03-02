from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class MediaFileResponse(BaseModel):
    id: uuid.UUID
    filename: str
    file_type: str
    duration: float | None
    status: str
    error_msg: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class MediaUploadResponse(BaseModel):
    media_file_id: uuid.UUID
    status: str


class MediaStatusResponse(BaseModel):
    media_file_id: uuid.UUID
    status: str
    error_msg: str | None

    model_config = {"from_attributes": True}
