from __future__ import annotations

import logging
import uuid
from pathlib import Path

from sqlalchemy import select

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.models.media_file import MediaFile
from app.models.shot import Shot
from app.services.shot_detection import detect_shots
from app.services.thumbnail import extract_shot_thumbnail

logger = logging.getLogger(__name__)


async def ingest_footage(media_file_id: str) -> None:
    """
    Full ingestion pipeline for a footage media file:
    1. Detect shots with PySceneDetect
    2. Extract thumbnails with FFmpeg
    3. Write shot records to the database
    """
    media_uuid = uuid.UUID(media_file_id)

    async with AsyncSessionLocal() as db:
        try:
            # Load the media file record
            result = await db.execute(
                select(MediaFile).where(MediaFile.id == media_uuid)
            )
            media_file = result.scalar_one_or_none()
            if media_file is None:
                logger.error("Media file not found: %s", media_file_id)
                return

            media_file.status = "processing"
            await db.commit()

            video_path = Path(media_file.file_path)
            thumbnails_dir = settings.upload_dir_abs / media_file_id / "thumbnails"
            thumbnails_dir.mkdir(parents=True, exist_ok=True)

            # Step 1: Shot detection
            logger.info("Running shot detection on %s", video_path.name)
            detected_shots = detect_shots(video_path)

            # Step 2: Persist shots + extract thumbnails
            shot_records: list[Shot] = []
            for ds in detected_shots:
                shot = Shot(
                    media_file_id=media_uuid,
                    start_time=ds.start_time,
                    end_time=ds.end_time,
                )
                db.add(shot)
                await db.flush()  # get shot.id before thumbnail extraction

                # Step 3: Thumbnail
                try:
                    thumb_path = extract_shot_thumbnail(
                        video_path=video_path,
                        thumbnails_dir=thumbnails_dir,
                        shot_id=str(shot.id),
                        start_time=ds.start_time,
                        end_time=ds.end_time,
                    )
                    shot.thumbnail_path = str(thumb_path)
                except Exception as thumb_exc:
                    logger.warning(
                        "Thumbnail extraction failed for shot %s: %s",
                        shot.id,
                        thumb_exc,
                    )
                    # Non-fatal — continue without thumbnail

                shot_records.append(shot)

            media_file.status = "processed"
            await db.commit()
            logger.info(
                "Ingestion complete for %s: %d shots", media_file_id, len(shot_records)
            )

        except Exception as exc:
            logger.error(
                "Ingestion failed for %s: %s", media_file_id, exc, exc_info=True
            )
            try:
                media_file.status = "failed"
                media_file.error_msg = str(exc)[:2000]
                await db.commit()
            except Exception:
                pass
            raise


async def ingest_narration(media_file_id: str) -> None:
    """
    Full ingestion pipeline for a narration media file:
    1. Transcribe the audio using ASR (OpenAI Whisper)
    2. Create NarrationSegment records in the database
    """
    from app.services.asr import transcribe_media

    media_uuid = uuid.UUID(media_file_id)

    async with AsyncSessionLocal() as db:
        try:
            # Load the media file record
            result = await db.execute(
                select(MediaFile).where(MediaFile.id == media_uuid)
            )
            media_file = result.scalar_one_or_none()
            if media_file is None:
                logger.error("Media file not found: %s", media_file_id)
                return

            media_file.status = "processing"
            await db.commit()

            # Run transcription - transcribe_media handles DB operations internally
            logger.info("Starting transcription for narration file %s", media_file_id)
            await transcribe_media(
                media_file_id=media_uuid,
                file_path=media_file.file_path,
                db=db,
            )

            media_file.status = "processed"
            await db.commit()
            logger.info("Narration ingestion complete for %s", media_file_id)

        except Exception as exc:
            logger.error(
                "Narration ingestion failed for %s: %s", media_file_id, exc, exc_info=True
            )
            try:
                media_file.status = "failed"
                media_file.error_msg = str(exc)[:2000]
                await db.commit()
            except Exception:
                pass
            raise
