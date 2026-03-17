from __future__ import annotations

import uuid
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy import select

from app.models.narration_segment import NarrationSegment
from app.services.asr import transcribe_media


@pytest.mark.asyncio
async def test_transcribe_media_success(db_session, tmp_path: Path) -> None:
    """Successful transcription creates NarrationSegment records."""
    # Create a dummy audio file
    audio_file = tmp_path / "test_audio.mp3"
    audio_file.write_bytes(b"fake audio content")

    media_file_id = uuid.uuid4()

    # Mock the OpenAI API response
    mock_segment = MagicMock()
    mock_segment.start = 0.0
    mock_segment.end = 5.5
    mock_segment.text = "Hello world, this is a test."
    mock_segment.words = []

    mock_transcript = MagicMock()
    mock_transcript.segments = [mock_segment]

    # Mock AsyncOpenAI client
    mock_client = MagicMock()
    mock_client.audio.transcriptions.create = AsyncMock(return_value=mock_transcript)

    with patch("app.services.asr.AsyncOpenAI", return_value=mock_client):
        segments = await transcribe_media(media_file_id, audio_file, db_session)

    # Assert segments were created
    assert len(segments) == 1
    assert segments[0].media_file_id == media_file_id
    assert segments[0].start_time == 0.0
    assert segments[0].end_time == 5.5
    assert segments[0].text == "Hello world, this is a test."
    assert segments[0].word_timestamps is None

    # Verify segment is in database
    result = await db_session.execute(
        select(NarrationSegment).where(NarrationSegment.media_file_id == media_file_id)
    )
    db_segments = result.scalars().all()
    assert len(db_segments) == 1
    assert db_segments[0].text == "Hello world, this is a test."


@pytest.mark.asyncio
async def test_transcribe_media_with_word_timestamps(db_session, tmp_path: Path) -> None:
    """Transcription with word timestamps stores them in word_timestamps field."""
    # Create a dummy audio file
    audio_file = tmp_path / "test_audio.mp3"
    audio_file.write_bytes(b"fake audio content")

    media_file_id = uuid.uuid4()

    # Mock word objects
    mock_word1 = MagicMock()
    mock_word1.word = "Hello"
    mock_word1.start = 0.0
    mock_word1.end = 0.5

    mock_word2 = MagicMock()
    mock_word2.word = "world"
    mock_word2.start = 0.6
    mock_word2.end = 1.0

    # Mock segment with words
    mock_segment = MagicMock()
    mock_segment.start = 0.0
    mock_segment.end = 1.0
    mock_segment.text = "Hello world"
    mock_segment.words = [mock_word1, mock_word2]

    mock_transcript = MagicMock()
    mock_transcript.segments = [mock_segment]

    # Mock AsyncOpenAI client
    mock_client = MagicMock()
    mock_client.audio.transcriptions.create = AsyncMock(return_value=mock_transcript)

    with patch("app.services.asr.AsyncOpenAI", return_value=mock_client):
        segments = await transcribe_media(media_file_id, audio_file, db_session)

    # Assert segments were created with word timestamps
    assert len(segments) == 1
    assert segments[0].text == "Hello world"
    assert segments[0].word_timestamps is not None
    assert len(segments[0].word_timestamps) == 2
    assert segments[0].word_timestamps[0] == {
        "word": "Hello",
        "start": 0.0,
        "end": 0.5,
    }
    assert segments[0].word_timestamps[1] == {
        "word": "world",
        "start": 0.6,
        "end": 1.0,
    }


@pytest.mark.asyncio
async def test_transcribe_media_api_error(db_session, tmp_path: Path) -> None:
    """API failure raises exception and does not create segments."""
    # Create a dummy audio file
    audio_file = tmp_path / "test_audio.mp3"
    audio_file.write_bytes(b"fake audio content")

    media_file_id = uuid.uuid4()

    # Mock AsyncOpenAI client to raise an error
    mock_client = MagicMock()
    mock_client.audio.transcriptions.create = AsyncMock(
        side_effect=Exception("API rate limit exceeded")
    )

    with patch("app.services.asr.AsyncOpenAI", return_value=mock_client):
        with pytest.raises(Exception, match="API rate limit exceeded"):
            await transcribe_media(media_file_id, audio_file, db_session)

    # Verify no segments were created in database
    result = await db_session.execute(
        select(NarrationSegment).where(NarrationSegment.media_file_id == media_file_id)
    )
    db_segments = result.scalars().all()
    assert len(db_segments) == 0


@pytest.mark.asyncio
async def test_transcribe_media_empty_segments(db_session, tmp_path: Path) -> None:
    """Empty segments (no speech detected) returns empty list."""
    # Create a dummy audio file
    audio_file = tmp_path / "test_audio.mp3"
    audio_file.write_bytes(b"fake audio content")

    media_file_id = uuid.uuid4()

    # Mock transcript with no segments
    mock_transcript = MagicMock()
    mock_transcript.segments = []

    # Mock AsyncOpenAI client
    mock_client = MagicMock()
    mock_client.audio.transcriptions.create = AsyncMock(return_value=mock_transcript)

    with patch("app.services.asr.AsyncOpenAI", return_value=mock_client):
        segments = await transcribe_media(media_file_id, audio_file, db_session)

    # Assert empty list is returned
    assert segments == []

    # Verify no segments in database
    result = await db_session.execute(
        select(NarrationSegment).where(NarrationSegment.media_file_id == media_file_id)
    )
    db_segments = result.scalars().all()
    assert len(db_segments) == 0


@pytest.mark.asyncio
async def test_transcribe_media_multiple_segments(db_session, tmp_path: Path) -> None:
    """Multiple segments are all created correctly."""
    # Create a dummy audio file
    audio_file = tmp_path / "test_audio.mp3"
    audio_file.write_bytes(b"fake audio content")

    media_file_id = uuid.uuid4()

    # Mock multiple segments
    mock_segment1 = MagicMock()
    mock_segment1.start = 0.0
    mock_segment1.end = 3.0
    mock_segment1.text = "First segment."
    mock_segment1.words = None

    mock_segment2 = MagicMock()
    mock_segment2.start = 3.5
    mock_segment2.end = 6.0
    mock_segment2.text = "Second segment."
    mock_segment2.words = []

    mock_transcript = MagicMock()
    mock_transcript.segments = [mock_segment1, mock_segment2]

    # Mock AsyncOpenAI client
    mock_client = MagicMock()
    mock_client.audio.transcriptions.create = AsyncMock(return_value=mock_transcript)

    with patch("app.services.asr.AsyncOpenAI", return_value=mock_client):
        segments = await transcribe_media(media_file_id, audio_file, db_session)

    # Assert all segments were created
    assert len(segments) == 2
    assert segments[0].text == "First segment."
    assert segments[0].start_time == 0.0
    assert segments[0].end_time == 3.0
    assert segments[1].text == "Second segment."
    assert segments[1].start_time == 3.5
    assert segments[1].end_time == 6.0

    # Verify segments are in database
    result = await db_session.execute(
        select(NarrationSegment)
        .where(NarrationSegment.media_file_id == media_file_id)
        .order_by(NarrationSegment.start_time)
    )
    db_segments = result.scalars().all()
    assert len(db_segments) == 2
    assert db_segments[0].text == "First segment."
    assert db_segments[1].text == "Second segment."
