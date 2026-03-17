"""Tests for ASR transcription module."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from openai import APIError, AuthenticationError, RateLimitError

from pipeline.core.asr import _convert_segments, transcribe_audio
from pipeline.models.transcript import Transcript, TranscriptSegment, WordTimestamp


class TestTranscribeAudio:
    """Tests for transcribe_audio function."""

    def test_transcribe_audio_success(
        self,
        tmp_path: Path,
        mock_openai_client: MagicMock,
    ) -> None:
        """Test successful audio transcription with mock client.

        Verifies that transcribe_audio properly calls the OpenAI API and
        returns a correctly structured Transcript object.
        """
        audio_path = tmp_path / "audio.wav"
        audio_path.write_bytes(b"dummy audio content")

        result = transcribe_audio(
            audio_path=audio_path,
            client=mock_openai_client,
            source_id="test_video",
            source_path="/path/to/test_video.mp4",
        )

        # Verify result is a Transcript object
        assert isinstance(result, Transcript)
        assert result.source_id == "test_video"
        assert result.source_path == "/path/to/test_video.mp4"
        assert result.audio_path == str(audio_path)
        assert result.language == "en"
        assert len(result.segments) == 1
        assert result.segments[0].text == "hello world"

        # Verify the OpenAI API was called correctly
        mock_openai_client.audio.transcriptions.create.assert_called_once()
        call_args = mock_openai_client.audio.transcriptions.create.call_args
        assert call_args.kwargs["model"] == "whisper-1"
        assert call_args.kwargs["response_format"] == "verbose_json"
        assert call_args.kwargs["timestamp_granularities"] == ["word", "segment"]

    def test_transcribe_audio_file_not_found(self, tmp_path: Path) -> None:
        """Test error handling for missing audio file.

        Verifies that transcribe_audio raises FileNotFoundError when
        the audio file does not exist.
        """
        non_existent_audio = tmp_path / "non_existent.wav"

        with pytest.raises(FileNotFoundError, match="Audio file not found"):
            transcribe_audio(non_existent_audio)

    def test_transcribe_audio_path_is_directory(self, tmp_path: Path) -> None:
        """Test error handling when path is a directory.

        Verifies that transcribe_audio raises FileNotFoundError when
        the audio path is a directory instead of a file.
        """
        audio_dir = tmp_path / "audio_dir"
        audio_dir.mkdir()

        with pytest.raises(FileNotFoundError, match="Path is not a file"):
            transcribe_audio(audio_dir)

    def test_transcribe_audio_empty_transcript(
        self,
        tmp_path: Path,
        mock_openai_client_empty: MagicMock,
    ) -> None:
        """Test handling of empty transcript response.

        Verifies that transcribe_audio raises ValueError when the API
        returns an empty transcript (no speech detected).
        """
        audio_path = tmp_path / "audio.wav"
        audio_path.write_bytes(b"dummy audio content")

        with pytest.raises(ValueError, match="No speech detected"):
            transcribe_audio(
                audio_path=audio_path,
                client=mock_openai_client_empty,
            )

    def test_transcribe_audio_authentication_error(self, tmp_path: Path) -> None:
        """Test handling of OpenAI authentication error.

        Verifies that transcribe_audio properly raises AuthenticationError
        when the API key is invalid or missing.
        """
        audio_path = tmp_path / "audio.wav"
        audio_path.write_bytes(b"dummy audio content")

        mock_client = MagicMock()
        mock_client.audio.transcriptions.create.side_effect = AuthenticationError(
            "Invalid API key",
            response=None,
            body=None,
        )

        with pytest.raises(AuthenticationError, match="Invalid API key"):
            transcribe_audio(audio_path, client=mock_client)

    def test_transcribe_audio_rate_limit_error(self, tmp_path: Path) -> None:
        """Test handling of OpenAI rate limit error.

        Verifies that transcribe_audio properly raises RateLimitError
        when the API rate limit is exceeded.
        """
        audio_path = tmp_path / "audio.wav"
        audio_path.write_bytes(b"dummy audio content")

        mock_client = MagicMock()
        mock_client.audio.transcriptions.create.side_effect = RateLimitError(
            "Rate limit exceeded",
            response=None,
            body=None,
        )

        with pytest.raises(RateLimitError, match="Rate limit exceeded"):
            transcribe_audio(audio_path, client=mock_client)

    def test_transcribe_audio_api_error(self, tmp_path: Path) -> None:
        """Test handling of generic OpenAI API error.

        Verifies that transcribe_audio properly raises APIError for
        other OpenAI API errors.
        """
        audio_path = tmp_path / "audio.wav"
        audio_path.write_bytes(b"dummy audio content")

        mock_client = MagicMock()
        mock_client.audio.transcriptions.create.side_effect = APIError(
            "Internal server error",
            response=None,
            body=None,
        )

        with pytest.raises(APIError, match="Internal server error"):
            transcribe_audio(audio_path, client=mock_client)

    def test_transcribe_audio_default_source_values(
        self,
        tmp_path: Path,
        mock_openai_client: MagicMock,
    ) -> None:
        """Test default values for source_id and source_path.

        Verifies that transcribe_audio uses sensible defaults for
        source_id (file stem) and source_path (audio_path) when not provided.
        """
        audio_path = tmp_path / "my_audio_file.wav"
        audio_path.write_bytes(b"dummy audio content")

        result = transcribe_audio(
            audio_path=audio_path,
            client=mock_openai_client,
        )

        # Verify defaults were applied
        assert result.source_id == "my_audio_file"
        assert result.source_path == str(audio_path)

    @patch("pipeline.core.asr.OpenAI")
    @patch.dict("os.environ", {"OPENAI_API_KEY": "test-api-key"})
    def test_transcribe_audio_creates_client_from_env(
        self,
        mock_openai_class: MagicMock,
        tmp_path: Path,
    ) -> None:
        """Test creation of OpenAI client from environment variable.

        Verifies that transcribe_audio creates an OpenAI client using
        the OPENAI_API_KEY environment variable when no client is provided.
        """
        audio_path = tmp_path / "audio.wav"
        audio_path.write_bytes(b"dummy audio content")

        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client

        # Create mock response
        mock_response = MagicMock()
        mock_response.text = "hello world"
        mock_response.segments = [MagicMock(id=0, start=0.0, end=2.0, text="hello world")]
        mock_response.language = "en"
        mock_client.audio.transcriptions.create.return_value = mock_response

        transcribe_audio(audio_path)

        # Verify client was created with the API key
        mock_openai_class.assert_called_once_with(api_key="test-api-key")

    @patch.dict("os.environ", {}, clear=True)
    def test_transcribe_audio_missing_api_key(self, tmp_path: Path) -> None:
        """Test error handling for missing API key.

        Verifies that transcribe_audio raises AuthenticationError when
        no client is provided and OPENAI_API_KEY is not set.
        """
        audio_path = tmp_path / "audio.wav"
        audio_path.write_bytes(b"dummy audio content")

        with pytest.raises(AuthenticationError, match="OPENAI_API_KEY"):
            transcribe_audio(audio_path)


class TestConvertSegments:
    """Tests for _convert_segments helper function."""

    def test_convert_segments_with_words(self) -> None:
        """Test conversion of segments with word timestamps.

        Verifies that _convert_segments correctly maps Whisper API response
        segments to TranscriptSegment objects with word timestamps.
        """
        # Create mock response with segments and words
        mock_word = MagicMock()
        mock_word.word = "hello"
        mock_word.start = 0.0
        mock_word.end = 0.5

        mock_segment = MagicMock()
        mock_segment.start = 0.0
        mock_segment.end = 2.0
        mock_segment.text = "hello"

        mock_response = MagicMock()
        mock_response.segments = [mock_segment]
        mock_response.words = [mock_word]

        result = _convert_segments(mock_response)

        # Verify conversion
        assert len(result) == 1
        assert isinstance(result[0], TranscriptSegment)
        assert result[0].id == "0"
        assert result[0].start_time == 0.0
        assert result[0].end_time == 2.0
        assert result[0].text == "hello"
        assert len(result[0].word_timestamps) == 1
        assert isinstance(result[0].word_timestamps[0], WordTimestamp)
        assert result[0].word_timestamps[0].word == "hello"
        assert result[0].word_timestamps[0].start == 0.0
        assert result[0].word_timestamps[0].end == 0.5

    def test_convert_segments_multiple_words(self) -> None:
        """Test conversion with multiple words per segment.

        Verifies that _convert_segments correctly groups words into
        their respective segments.
        """
        # Create mock response with multiple words
        mock_words = [
            MagicMock(word="hello", start=0.0, end=0.5),
            MagicMock(word="world", start=0.6, end=1.2),
        ]

        mock_segment = MagicMock()
        mock_segment.start = 0.0
        mock_segment.end = 2.0
        mock_segment.text = "hello world"

        mock_response = MagicMock()
        mock_response.segments = [mock_segment]
        mock_response.words = mock_words

        result = _convert_segments(mock_response)

        # Verify conversion
        assert len(result) == 1
        assert len(result[0].word_timestamps) == 2
        assert result[0].word_timestamps[0].word == "hello"
        assert result[0].word_timestamps[1].word == "world"

    def test_convert_segments_no_words(self) -> None:
        """Test conversion when no word timestamps available.

        Verifies that _convert_segments handles responses without
        word-level timestamps gracefully.
        """
        mock_segment = MagicMock()
        mock_segment.start = 0.0
        mock_segment.end = 2.0
        mock_segment.text = "hello world"

        mock_response = MagicMock()
        mock_response.segments = [mock_segment]
        mock_response.words = []

        result = _convert_segments(mock_response)

        # Verify conversion - segment exists but no words
        assert len(result) == 1
        assert result[0].text == "hello world"
        assert len(result[0].word_timestamps) == 0

    def test_convert_segments_words_outside_segment(self) -> None:
        """Test handling of words outside segment boundaries.

        Verifies that _convert_segments correctly filters out words
        that fall outside segment time boundaries.
        """
        # Word is outside segment (starts after segment ends)
        mock_word = MagicMock()
        mock_word.word = "extra"
        mock_word.start = 5.0
        mock_word.end = 5.5

        mock_segment = MagicMock()
        mock_segment.start = 0.0
        mock_segment.end = 2.0
        mock_segment.text = "hello"

        mock_response = MagicMock()
        mock_response.segments = [mock_segment]
        mock_response.words = [mock_word]

        result = _convert_segments(mock_response)

        # Word should be filtered out
        assert len(result) == 1
        assert len(result[0].word_timestamps) == 0

    def test_convert_segments_words_without_timestamps(self) -> None:
        """Test handling of words with missing timestamps.

        Verifies that _convert_segments skips words that don't have
        start/end timestamps.
        """
        # Word without timestamps
        mock_word = MagicMock()
        mock_word.word = "incomplete"
        mock_word.start = None
        mock_word.end = None

        mock_segment = MagicMock()
        mock_segment.start = 0.0
        mock_segment.end = 2.0
        mock_segment.text = "hello"

        mock_response = MagicMock()
        mock_response.segments = [mock_segment]
        mock_response.words = [mock_word]

        result = _convert_segments(mock_response)

        # Word should be skipped
        assert len(result) == 1
        assert len(result[0].word_timestamps) == 0

    def test_convert_segments_empty_segments(self) -> None:
        """Test conversion with empty segments list.

        Verifies that _convert_segments returns an empty list when
        there are no segments in the response.
        """
        mock_response = MagicMock()
        mock_response.segments = []
        mock_response.words = []

        result = _convert_segments(mock_response)

        assert result == []
