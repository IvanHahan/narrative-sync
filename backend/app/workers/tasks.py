from __future__ import annotations

import asyncio
import logging
import uuid

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.media_file import MediaFile

logger = logging.getLogger(__name__)


def run_ingestion_pipeline(media_file_id: str) -> None:
    """
    Entry point called by FastAPI BackgroundTasks.
    Runs the async ingestion pipeline synchronously in a new event loop.
    Routes to the appropriate handler based on file_type.
    """

    async def _route_and_process() -> None:
        from app.services.ingestion import ingest_footage, ingest_narration

        media_uuid = uuid.UUID(media_file_id)

        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(MediaFile).where(MediaFile.id == media_uuid)
            )
            media_file = result.scalar_one_or_none()

            if media_file is None:
                logger.error("Media file not found: %s", media_file_id)
                return

            file_type = media_file.file_type

        # Route to appropriate handler based on file_type
        if file_type == "footage":
            await ingest_footage(media_file_id)
        elif file_type in ("narration", "audio"):
            await ingest_narration(media_file_id)
        elif file_type == "image":
            # Images don't require processing - mark as processed immediately
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(MediaFile).where(MediaFile.id == media_uuid)
                )
                media_file = result.scalar_one_or_none()
                if media_file:
                    media_file.status = "processed"
                    await db.commit()
                    logger.info("Image file %s marked as processed", media_file_id)
        else:
            logger.warning("Unknown file_type '%s' for media file %s", file_type, media_file_id)

    try:
        asyncio.run(_route_and_process())
    except Exception:
        # Errors are already logged and persisted inside the ingestion functions
        pass
