"""Phase 1: Audio extraction and ASR transcription stage.

This module orchestrates the complete Phase 1 pipeline:
1. Extract audio from narration videos (16kHz mono MP3)
2. Transcribe audio using OpenAI Whisper API
3. Save transcript with segments and timestamps

The stage is idempotent - it will skip processing if output already exists
unless force=True is specified.
"""

import logging
from pathlib import Path
from typing import Any

from openai import OpenAI

from pipeline.core.asr import transcribe_audio
from pipeline.core.audio import extract_audio
from pipeline.io.serialization import save_json
from pipeline.models.transcript import Transcript
from pipeline.stages.base import PipelineStage

logger = logging.getLogger(__name__)


class TranscribeStage(PipelineStage):
    """Pipeline stage for extracting audio and transcribing video to text.

    This stage handles the complete Phase 1 workflow:
    - Extracts 16kHz mono MP3 audio from video files
    - Transcribes audio using OpenAI Whisper API
    - Saves extracted audio and transcript to output directory

    The stage is idempotent - it will skip processing if transcript.json
    already exists in the output directory unless force=True.

    Attributes:
        output_dir: Directory where audio and transcript will be saved.
        force: If True, reprocess even if output already exists.
        client: OpenAI client for ASR transcription.
    """

    def __init__(
        self,
        output_dir: Path,
        force: bool = False,
        api_key: str | None = None,
    ) -> None:
        """Initialize the transcription stage.

        Args:
            output_dir: Directory where audio.mp3 and transcript.json will be saved.
            force: If True, reprocess even if transcript.json already exists.
            api_key: OpenAI API key. If not provided, uses OPENAI_API_KEY env var.
        """
        config = {
            "output_dir": str(output_dir),
            "force": force,
        }
        super().__init__(name="transcribe", config=config)

        self.output_dir = Path(output_dir)
        self.force = force
        self.client = OpenAI(api_key=api_key) if api_key else None

    def can_skip(self, video_path: Path) -> bool:
        """Check if the video has already been processed.

        Determines if transcription can be skipped by checking if
        transcript.json exists in the output directory.

        Args:
            video_path: Path to the input video file.

        Returns:
            True if transcript.json exists and force=False, False otherwise.
        """
        if self.force:
            logger.debug("Force=True, skipping skip check for '%s'", video_path)
            return False

        transcript_path = self.output_dir / "transcript.json"
        if transcript_path.exists():
            logger.info(
                "Transcript already exists at '%s', skipping processing",
                transcript_path,
            )
            return True

        return False

    def run(self, video_path: Path) -> Transcript:
        """Execute audio extraction and transcription for a video.

        This is the main entry point for processing a video file.
        It checks for existing output, extracts audio, transcribes it,
        and saves the results.

        Args:
            video_path: Path to the input video file.

        Returns:
            Transcript object containing the transcription results.

        Raises:
            FileNotFoundError: If the video file does not exist.
            ValueError: If the video has no audio stream.
            RuntimeError: If FFmpeg audio extraction fails.
            AuthenticationError: If OpenAI API key is invalid or missing.
            RateLimitError: If OpenAI API rate limit is exceeded.
        """
        video_path = Path(video_path)

        # Validate input
        if not video_path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")

        logger.info("Starting transcription stage for '%s'", video_path)

        # Check if we can skip processing
        if self.can_skip(video_path):
            logger.info("Loading existing transcript for '%s'", video_path)
            transcript_path = self.output_dir / "transcript.json"
            return Transcript.model_validate_json(transcript_path.read_text())

        # Ensure output directory exists
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Define output paths
        audio_path = self.output_dir / "audio.mp3"
        transcript_path = self.output_dir / "transcript.json"

        # Derive source_id from video filename (without extension)
        source_id = video_path.stem

        # Step 1: Extract audio
        logger.info("Extracting audio from '%s'", video_path)
        extract_audio(
            video_path=video_path,
            output_path=audio_path,
            sample_rate=16000,
        )

        # Step 2: Transcribe audio
        logger.info("Transcribing audio from '%s'", audio_path)
        transcript = transcribe_audio(
            audio_path=audio_path,
            client=self.client,
            source_id=source_id,
            source_path=str(video_path),
        )

        # Update audio_path to be the extracted audio file path
        transcript.audio_path = str(audio_path)

        # Step 3: Save transcript
        logger.info("Saving transcript to '%s'", transcript_path)
        save_json(transcript, transcript_path)

        logger.info(
            "Transcription stage completed for '%s': %d segments, %.2fs",
            video_path,
            len(transcript.segments),
            transcript.duration_seconds,
        )

        return transcript

    def execute(self, input_path: Path, output_path: Path) -> dict[str, Any]:
        """Execute the pipeline stage (base class interface).

        This method implements the PipelineStage interface. It delegates
        to run() and returns the transcript as a dictionary.

        Args:
            input_path: Path to the input video file.
            output_path: Path for the output directory (should match output_dir).

        Returns:
            Dictionary with transcript data.

        Note:
            The output_path parameter is accepted for interface compliance
            but the actual output location is determined by self.output_dir.
        """
        transcript = self.run(input_path)
        return transcript.model_dump()
