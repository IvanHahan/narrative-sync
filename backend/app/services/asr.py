from __future__ import annotations

import logging
import uuid
from pathlib import Path
from typing import TYPE_CHECKING

from app.core.config import settings
from app.models.narration_segment import NarrationSegment

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


async def transcribe_media(
    media_file_id: uuid.UUID,
    file_path: str | Path,
    db: AsyncSession,
) -> list[NarrationSegment]:
    """
    Transcribe a media file using OpenAI Whisper API and create NarrationSegment records.

    Args:
        media_file_id: UUID of the media file being transcribed
        file_path: Path to the audio/video file to transcribe
        db: Async database session for persisting segments

    Returns:
        List of created NarrationSegment records

    Raises:
        Exception: If transcription fails or API returns an error
    """
    from openai import AsyncOpenAI

    file_path = Path(file_path)
    logger.info("Starting transcription for media file %s: %s", media_file_id, file_path.name)

    # Initialize OpenAI client inside the function to avoid module-level issues
    client = AsyncOpenAI(api_key=settings.openai_api_key)

    try:
        with open(file_path, "rb") as audio_file:
            transcript = await client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                response_format="verbose_json",
                timestamp_granularities=["word", "segment"],
            )
    except Exception as exc:
        logger.error(
            "Whisper API transcription failed for %s: %s",
            media_file_id,
            exc,
            exc_info=True,
        )
        raise

    if not transcript.segments:
        logger.warning("No speech segments detected in %s", file_path.name)
        return []

    # Create NarrationSegment records from transcription segments
    segments: list[NarrationSegment] = []

    for segment in transcript.segments:
        # Build word timestamps for this segment
        word_timestamps: list[dict] | None = None
        if hasattr(segment, "words") and segment.words:
            word_timestamps = [
                {
                    "word": word.word,
                    "start": word.start,
                    "end": word.end,
                }
                for word in segment.words
            ]

        narration_segment = NarrationSegment(
            media_file_id=media_file_id,
            start_time=segment.start,
            end_time=segment.end,
            text=segment.text.strip(),
            word_timestamps=word_timestamps,
        )
        db.add(narration_segment)
        segments.append(narration_segment)

    await db.flush()  # Get IDs assigned without committing
    logger.info(
        "Created %d narration segments for media file %s",
        len(segments),
        media_file_id,
    )

    return segments
