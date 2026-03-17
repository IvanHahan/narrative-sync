"""Tests for Phase 1 transcription stage orchestration."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from pipeline.models.transcript import Transcript, TranscriptSegment, WordTimestamp
from pipeline.stages.s1_transcribe import TranscribeStage


class TestTranscribeStage:
    """Tests for TranscribeStage orchestration."""

    def test_transcribe_stage_idempotent_skip(
        self,
        tmp_path: Path,
    ) -> None:
        """Test that stage skips processing when output already exists.

        Verifies that the TranscribeStage correctly skips processing when
        transcript.json already exists and force=False.
        """
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        video_path = tmp_path / "video.mp4"
        video_path.write_bytes(b"dummy")

        # Create existing transcript
        existing_transcript = Transcript(
            source_id="video",
            source_path=str(video_path),
            audio_path=str(output_dir / "audio.wav"),
            duration_seconds=10.0,
            language="en",
            segments=[
                TranscriptSegment(
                    id="0",
                    start_time=0.0,
                    end_time=10.0,
                    text="existing transcript",
                    word_timestamps=[],
                )
            ],
        )
        transcript_path = output_dir / "transcript.json"
        transcript_path.write_text(existing_transcript.model_dump_json())

        # Create stage with force=False (default)
        stage = TranscribeStage(output_dir=output_dir, force=False)

        # Run should skip processing and return existing transcript
        result = stage.run(video_path)

        # Verify existing transcript was loaded
        assert isinstance(result, Transcript)
        assert result.source_id == "video"
        assert len(result.segments) == 1
        assert result.segments[0].text == "existing transcript"

    def test_transcribe_stage_force(
        self,
        tmp_path: Path,
    ) -> None:
        """Test that stage re-processes when force=True.

        Verifies that the TranscribeStage reprocesses the video when
        force=True, even if transcript.json already exists.
        """
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        video_path = tmp_path / "video.mp4"
        video_path.write_bytes(b"dummy")

        # Create existing transcript
        existing_transcript = Transcript(
            source_id="video",
            source_path=str(video_path),
            audio_path=str(output_dir / "audio.wav"),
            duration_seconds=5.0,
            language="en",
            segments=[
                TranscriptSegment(
                    id="0",
                    start_time=0.0,
                    end_time=5.0,
                    text="old transcript",
                    word_timestamps=[],
                )
            ],
        )
        transcript_path = output_dir / "transcript.json"
        transcript_path.write_text(existing_transcript.model_dump_json())

        # Create stage with force=True
        stage = TranscribeStage(output_dir=output_dir, force=True)

        # Mock extract_audio and transcribe_audio
        mock_audio_path = output_dir / "audio.wav"
        mock_audio_path.write_bytes(b"audio")

        mock_transcript = Transcript(
            source_id="video",
            source_path=str(video_path),
            audio_path=str(mock_audio_path),
            duration_seconds=8.0,
            language="en",
            segments=[
                TranscriptSegment(
                    id="0",
                    start_time=0.0,
                    end_time=8.0,
                    text="new transcript after reprocessing",
                    word_timestamps=[
                        WordTimestamp(word="new", start=0.0, end=0.5),
                    ],
                )
            ],
        )

        with patch("pipeline.stages.s1_transcribe.extract_audio") as mock_extract:
            mock_extract.return_value = mock_audio_path

            with patch("pipeline.stages.s1_transcribe.transcribe_audio") as mock_transcribe:
                mock_transcribe.return_value = mock_transcript

                # Run with force=True should reprocess
                result = stage.run(video_path)

        # Verify new transcript was produced
        assert isinstance(result, Transcript)
        assert result.segments[0].text == "new transcript after reprocessing"

        # Verify extract_audio and transcribe_audio were called
        mock_extract.assert_called_once()
        mock_transcribe.assert_called_once()

    def test_transcribe_stage_success(
        self,
        tmp_path: Path,
    ) -> None:
        """Test full successful stage run.

        Verifies that TranscribeStage correctly orchestrates the complete
        Phase 1 workflow: audio extraction, transcription, and saving.
        """
        output_dir = tmp_path / "output"
        video_path = tmp_path / "test_video.mp4"
        video_path.write_bytes(b"dummy video")

        audio_path = output_dir / "audio.wav"

        mock_transcript = Transcript(
            source_id="test_video",
            source_path=str(video_path),
            audio_path=str(audio_path),
            duration_seconds=15.5,
            language="en",
            segments=[
                TranscriptSegment(
                    id="0",
                    start_time=0.0,
                    end_time=8.0,
                    text="first segment",
                    word_timestamps=[
                        WordTimestamp(word="first", start=0.0, end=0.5),
                        WordTimestamp(word="segment", start=0.6, end=1.2),
                    ],
                ),
                TranscriptSegment(
                    id="1",
                    start_time=8.5,
                    end_time=15.5,
                    text="second segment",
                    word_timestamps=[
                        WordTimestamp(word="second", start=8.5, end=9.0),
                    ],
                ),
            ],
        )

        stage = TranscribeStage(output_dir=output_dir)

        with patch("pipeline.stages.s1_transcribe.extract_audio") as mock_extract:
            mock_extract.return_value = audio_path

            with patch("pipeline.stages.s1_transcribe.transcribe_audio") as mock_transcribe:
                mock_transcribe.return_value = mock_transcript

                result = stage.run(video_path)

        # Verify the result
        assert isinstance(result, Transcript)
        assert result.source_id == "test_video"
        assert result.source_path == str(video_path)
        assert result.duration_seconds == 15.5
        assert result.language == "en"
        assert len(result.segments) == 2
        assert result.segments[0].text == "first segment"
        assert result.segments[1].text == "second segment"

        # Verify audio extraction was called correctly
        mock_extract.assert_called_once_with(
            video_path=video_path,
            output_path=audio_path,
            sample_rate=16000,
        )

        # Verify transcription was called correctly
        mock_transcribe.assert_called_once_with(
            audio_path=audio_path,
            client=None,  # No API key provided in this test
            source_id="test_video",
            source_path=str(video_path),
        )

        # Verify transcript was saved
        transcript_path = output_dir / "transcript.json"
        assert transcript_path.exists()

        # Verify saved transcript content
        saved_data = json.loads(transcript_path.read_text())
        assert saved_data["source_id"] == "test_video"
        assert saved_data["language"] == "en"
        assert len(saved_data["segments"]) == 2

    def test_transcribe_stage_video_not_found(
        self,
        tmp_path: Path,
    ) -> None:
        """Test error handling for missing video file.

        Verifies that TranscribeStage raises FileNotFoundError when
        the input video file does not exist.
        """
        output_dir = tmp_path / "output"
        non_existent_video = tmp_path / "non_existent.mp4"

        stage = TranscribeStage(output_dir=output_dir)

        with pytest.raises(FileNotFoundError, match="Video file not found"):
            stage.run(non_existent_video)

    def test_transcribe_stage_output_dir_created(
        self,
        tmp_path: Path,
    ) -> None:
        """Test that output directory is created if it doesn't exist.

        Verifies that TranscribeStage creates the output directory
        automatically when processing starts.
        """
        output_dir = tmp_path / "nested" / "output" / "dir"
        video_path = tmp_path / "video.mp4"
        video_path.write_bytes(b"dummy")

        mock_transcript = Transcript(
            source_id="video",
            source_path=str(video_path),
            audio_path=str(output_dir / "audio.wav"),
            duration_seconds=5.0,
            language="en",
            segments=[],
        )

        stage = TranscribeStage(output_dir=output_dir)

        with patch("pipeline.stages.s1_transcribe.extract_audio") as mock_extract:
            mock_extract.return_value = output_dir / "audio.wav"

            with patch("pipeline.stages.s1_transcribe.transcribe_audio") as mock_transcribe:
                mock_transcribe.return_value = mock_transcript

                stage.run(video_path)

        # Verify output directory was created
        assert output_dir.exists()
        assert output_dir.is_dir()

    def test_transcribe_stage_execute_interface(
        self,
        tmp_path: Path,
    ) -> None:
        """Test execute method for PipelineStage interface compliance.

        Verifies that the execute method properly implements the
        PipelineStage interface and returns transcript data as dict.
        """
        output_dir = tmp_path / "output"
        video_path = tmp_path / "video.mp4"
        video_path.write_bytes(b"dummy")

        mock_transcript = Transcript(
            source_id="video",
            source_path=str(video_path),
            audio_path=str(output_dir / "audio.wav"),
            duration_seconds=3.0,
            language="en",
            segments=[
                TranscriptSegment(
                    id="0",
                    start_time=0.0,
                    end_time=3.0,
                    text="test",
                    word_timestamps=[],
                )
            ],
        )

        stage = TranscribeStage(output_dir=output_dir)

        with patch("pipeline.stages.s1_transcribe.extract_audio") as mock_extract:
            mock_extract.return_value = output_dir / "audio.wav"

            with patch("pipeline.stages.s1_transcribe.transcribe_audio") as mock_transcribe:
                mock_transcribe.return_value = mock_transcript

                # Call execute method
                result = stage.execute(video_path, output_dir)

        # Verify result is a dictionary
        assert isinstance(result, dict)
        assert result["source_id"] == "video"
        assert result["language"] == "en"
        assert len(result["segments"]) == 1

    def test_transcribe_stage_with_api_key(
        self,
        tmp_path: Path,
    ) -> None:
        """Test stage initialization with explicit API key.

        Verifies that TranscribeStage correctly uses a provided API key
        to create an OpenAI client.
        """
        output_dir = tmp_path / "output"
        video_path = tmp_path / "video.mp4"
        video_path.write_bytes(b"dummy")

        mock_transcript = Transcript(
            source_id="video",
            source_path=str(video_path),
            audio_path=str(output_dir / "audio.wav"),
            duration_seconds=5.0,
            language="en",
            segments=[],
        )

        # Create stage with explicit API key
        stage = TranscribeStage(
            output_dir=output_dir,
            api_key="test-api-key-123",
        )

        # Verify client was created
        assert stage.client is not None

        with patch("pipeline.stages.s1_transcribe.extract_audio") as mock_extract:
            mock_extract.return_value = output_dir / "audio.wav"

            with patch("pipeline.stages.s1_transcribe.transcribe_audio") as mock_transcribe:
                mock_transcribe.return_value = mock_transcript

                stage.run(video_path)

            # Verify transcribe_audio was called with the client
            call_kwargs = mock_transcribe.call_args.kwargs
            assert call_kwargs["client"] is not None

    def test_can_skip_method(self, tmp_path: Path) -> None:
        """Test can_skip method directly.

        Verifies the can_skip method logic for different scenarios.
        """
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        video_path = tmp_path / "video.mp4"

        # Test with force=True - should never skip
        stage_force = TranscribeStage(output_dir=output_dir, force=True)
        assert stage_force.can_skip(video_path) is False

        # Test with no existing transcript - should not skip
        stage_no_force = TranscribeStage(output_dir=output_dir, force=False)
        assert stage_no_force.can_skip(video_path) is False

        # Test with existing transcript - should skip
        transcript_path = output_dir / "transcript.json"
        transcript_path.write_text("{}")
        assert stage_no_force.can_skip(video_path) is True

    def test_audio_path_updated_in_transcript(
        self,
        tmp_path: Path,
    ) -> None:
        """Test that transcript audio_path is updated to extracted audio path.

        Verifies that after transcription, the audio_path in the transcript
        is updated to point to the extracted audio file.
        """
        output_dir = tmp_path / "output"
        video_path = tmp_path / "video.mp4"
        video_path.write_bytes(b"dummy")

        audio_path = output_dir / "audio.wav"

        # Mock transcript with different audio_path
        mock_transcript = Transcript(
            source_id="video",
            source_path=str(video_path),
            audio_path="/original/path/audio.wav",  # Different path
            duration_seconds=5.0,
            language="en",
            segments=[],
        )

        stage = TranscribeStage(output_dir=output_dir)

        with patch("pipeline.stages.s1_transcribe.extract_audio") as mock_extract:
            mock_extract.return_value = audio_path

            with patch("pipeline.stages.s1_transcribe.transcribe_audio") as mock_transcribe:
                mock_transcribe.return_value = mock_transcript

                result = stage.run(video_path)

        # Verify audio_path was updated to extracted audio path
        assert result.audio_path == str(audio_path)
