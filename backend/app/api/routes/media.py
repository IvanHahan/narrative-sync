from __future__ import annotations

import uuid
from pathlib import Path

import aiofiles
from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile

from app.api.deps import DBSession
from app.core.config import settings
from app.models.media_file import MediaFile
from app.schemas.media import MediaStatusResponse, MediaUploadResponse
from app.workers.tasks import run_ingestion_pipeline

router = APIRouter(prefix="/api/media", tags=["media"])

ALLOWED_CONTENT_TYPES = {
    "video/mp4",
    "video/quicktime",
    "video/x-msvideo",
    "video/x-matroska",
    "audio/mpeg",
    "audio/wav",
    "image/jpeg",
    "image/png",
}


@router.post("/upload", response_model=MediaUploadResponse, status_code=201)
async def upload_media(
    file: UploadFile,
    file_type: str,
    background_tasks: BackgroundTasks,
    db: DBSession,
) -> MediaUploadResponse:
    """Upload a narration or footage media file and enqueue background processing."""
    if file_type not in ("narration", "footage", "image", "audio"):
        raise HTTPException(status_code=422, detail=f"Invalid file_type: {file_type!r}")

    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported content type: {file.content_type}",
        )

    media_id = uuid.uuid4()
    media_dir = settings.upload_dir_abs / str(media_id)
    media_dir.mkdir(parents=True, exist_ok=True)

    suffix = Path(file.filename or "upload").suffix or ".mp4"
    dest_path = media_dir / f"original{suffix}"

    async with aiofiles.open(dest_path, "wb") as f:
        while chunk := await file.read(1024 * 1024):  # 1 MB chunks
            await f.write(chunk)

    media_file = MediaFile(
        id=media_id,
        filename=file.filename or f"upload{suffix}",
        file_path=str(dest_path),
        file_type=file_type,
        status="pending",
    )
    db.add(media_file)
    await db.commit()

    background_tasks.add_task(run_ingestion_pipeline, str(media_id))

    return MediaUploadResponse(media_file_id=media_id, status="pending")


@router.get("/{media_id}/status", response_model=MediaStatusResponse)
async def get_media_status(media_id: uuid.UUID, db: DBSession) -> MediaStatusResponse:
    """Poll the processing status of an uploaded media file."""
    from sqlalchemy import select

    result = await db.execute(select(MediaFile).where(MediaFile.id == media_id))
    media_file = result.scalar_one_or_none()
    if media_file is None:
        raise HTTPException(status_code=404, detail="Media file not found")
    return MediaStatusResponse(
        media_file_id=media_file.id,
        status=media_file.status,
        error_msg=media_file.error_msg,
    )
