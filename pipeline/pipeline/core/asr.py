"""ASR transcription using OpenAI Whisper."""

import logging
import os
from pathlib import Path

from openai import APIError, AuthenticationError, OpenAI, RateLimitError

from pipeline.models.transcript import Transcript, TranscriptSegment, WordTimestamp

logger = logging.getLogger(__name__)


def transcribe_audio(
    audio_path: str | Path,
    client: OpenAI | None = None,
    source_id: str | None = None,
    source_path: str | None = None,
) -> Transcript:
    """Transcribe audio file using OpenAI Whisper API.

    Args:
        audio_path: Path to the audio file to transcribe.
        client: Optional OpenAI client instance. If not provided, creates one
            from OPENAI_API_KEY environment variable.
        source_id: Optional unique identifier for the source. Defaults to audio file stem.
        source_path: Optional path to the original source file. Defaults to audio_path.

    Returns:
        Transcript object with segments and timestamps.

    Raises:
        FileNotFoundError: If the audio file does not exist.
        AuthenticationError: If the OpenAI API key is invalid or missing.
        RateLimitError: If the API rate limit is exceeded.
        APIError: For other OpenAI API errors.
        ValueError: If the transcript is empty or no speech is detected.
    """
    audio_path = Path(audio_path)

    # Validate audio file exists
    if not audio_path.exists():
        logger.error(f"Audio file not found: {audio_path}")
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    if not audio_path.is_file():
        logger.error(f"Path is not a file: {audio_path}")
        raise FileNotFoundError(f"Path is not a file: {audio_path}")

    # Create client if not provided
    if client is None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            logger.error("OPENAI_API_KEY environment variable not set")
            raise AuthenticationError(
                "OPENAI_API_KEY environment variable not set",
                response=None,
                body=None,
            )
        client = OpenAI(api_key=api_key)

    # Set defaults for optional parameters
    source_id = source_id or audio_path.stem
    source_path = source_path or str(audio_path)

    logger.info(f"Starting transcription for: {audio_path}")

    try:
        with open(audio_path, "rb") as audio_file:
            response = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                response_format="verbose_json",
                timestamp_granularities=["word", "segment"],
            )
    except AuthenticationError as e:
        logger.error(f"OpenAI authentication failed: {e}")
        raise
    except RateLimitError as e:
        logger.error(f"OpenAI rate limit exceeded: {e}")
        raise
    except APIError as e:
        logger.error(f"OpenAI API error: {e}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error during transcription: {e}")
        raise

    # Check for empty transcript
    if not response.segments:
        logger.warning(f"No speech detected in audio file: {audio_path}")
        raise ValueError(f"No speech detected in audio file: {audio_path}")

    # Convert Whisper response to our Transcript model
    segments = _convert_segments(response)

    # Calculate duration from the last segment's end time
    duration_seconds = segments[-1].end_time if segments else 0.0

    transcript = Transcript(
        source_id=source_id,
        source_path=source_path,
        audio_path=str(audio_path),
        duration_seconds=duration_seconds,
        language=response.language or "unknown",
        segments=segments,
        metadata={
            "model": "whisper-1",
            "task": getattr(response, "task", "transcribe"),
            "duration": getattr(response, "duration", None),
        },
    )

    logger.info(
        f"Transcription completed: {len(transcript.segments)} segments, "
        f"{transcript.duration_seconds:.2f}s, language: {transcript.language}"
    )

    return transcript


def _convert_segments(response) -> list[TranscriptSegment]:
    """Convert Whisper API response segments to TranscriptSegment models.

    Args:
        response: The verbose_json response from OpenAI Whisper API.

    Returns:
        List of TranscriptSegment objects with word timestamps.
    """
    segments: list[TranscriptSegment] = []

    # Get words list if available
    words = getattr(response, "words", []) or []
    word_index = 0

    for i, segment_data in enumerate(response.segments):
        segment_start = getattr(segment_data, "start", 0.0) or 0.0
        segment_end = getattr(segment_data, "end", 0.0) or 0.0
        segment_text = getattr(segment_data, "text", "").strip()

        # Collect word timestamps for this segment
        segment_words: list[WordTimestamp] = []

        # Words are ordered, so we collect words that fall within this segment
        while word_index < len(words):
            word_data = words[word_index]
            word_start = getattr(word_data, "start", None)
            word_end = getattr(word_data, "end", None)
            word_text = getattr(word_data, "word", "").strip()

            # If word has no timestamps, skip it
            if word_start is None or word_end is None:
                word_index += 1
                continue

            # Check if word belongs to this segment (within segment time bounds)
            # Use a small tolerance for floating point comparison
            if word_start >= segment_start - 0.001:
                if word_start < segment_end + 0.001:
                    segment_words.append(
                        WordTimestamp(
                            word=word_text,
                            start=float(word_start),
                            end=float(word_end),
                        )
                    )
                    word_index += 1
                else:
                    # Word is beyond this segment, stop collecting
                    break
            else:
                # Word is before this segment, skip it
                word_index += 1

        segments.append(
            TranscriptSegment(
                id=str(i),
                start_time=float(segment_start),
                end_time=float(segment_end),
                text=segment_text,
                word_timestamps=segment_words,
            )
        )

    return segments
