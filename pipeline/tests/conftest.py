"""Pytest fixtures for pipeline tests."""

from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest


class MockWord:
    """Mock word object for Whisper API response."""

    def __init__(
        self,
        word: str = "hello",
        start: float = 0.0,
        end: float = 0.5,
    ) -> None:
        self.word = word
        self.start = start
        self.end = end


class MockSegment:
    """Mock segment object for Whisper API response."""

    def __init__(
        self,
        segment_id: int = 0,
        start: float = 0.0,
        end: float = 2.0,
        text: str = "hello world",
        words: list[MockWord] | None = None,
    ) -> None:
        self.id = segment_id
        self.start = start
        self.end = end
        self.text = text
        self.words = words or [MockWord()]


class MockTranscriptResponse:
    """Mock transcript response from OpenAI Whisper API."""

    def __init__(
        self,
        text: str = "hello world",
        segments: list[MockSegment] | None = None,
        language: str = "en",
        words: list[MockWord] | None = None,
    ) -> None:
        self.text = text
        self.segments = segments or [MockSegment()]
        self.language = language
        self.words = words or [MockWord()]


@pytest.fixture
def temp_output_dir(tmp_path: Path) -> Path:
    """Create a temporary output directory for test artifacts.

    Args:
        tmp_path: Pytest's built-in temporary path fixture.

    Returns:
        Path to a temporary directory for test outputs.
    """
    return tmp_path / "output"


@pytest.fixture
def sample_video_path(tmp_path: Path) -> Path:
    """Create a path for a sample video file.

    Note: This returns a path to a non-existent file for mocking purposes.
    For actual FFmpeg tests, create a real file.

    Args:
        tmp_path: Pytest's built-in temporary path fixture.

    Returns:
        Path to a sample video file location.
    """
    return tmp_path / "sample_video.mp4"


@pytest.fixture
def sample_audio_path(tmp_path: Path) -> Path:
    """Create a path for a sample audio file.

    Note: This returns a path to a non-existent file for mocking purposes.

    Args:
        tmp_path: Pytest's built-in temporary path fixture.

    Returns:
        Path to a sample audio file location.
    """
    return tmp_path / "sample_audio.wav"


@pytest.fixture
def mock_openai_client() -> MagicMock:
    """Create a mock OpenAI client for testing ASR without API calls.

    Returns:
        A mocked OpenAI client with configured audio.transcriptions.create
        method that returns a mock transcript response.
    """
    client = MagicMock()

    # Configure the mock to return a mock transcript response
    mock_response = MockTranscriptResponse()
    client.audio.transcriptions.create.return_value = mock_response

    return client


@pytest.fixture
def mock_openai_client_empty() -> MagicMock:
    """Create a mock OpenAI client that returns empty transcript.

    Returns:
        A mocked OpenAI client that returns a response with no segments.
    """
    client = MagicMock()

    # Configure the mock to return an empty transcript response
    mock_response = MockTranscriptResponse(
        text="",
        segments=[],
        words=[],
    )
    client.audio.transcriptions.create.return_value = mock_response

    return client


@pytest.fixture
def mock_ffmpeg_probe_with_audio() -> Any:
    """Mock ffprobe result for a video with audio stream.

    Returns:
        Mock probe data with audio stream information.
    """
    return {
        "streams": [
            {
                "codec_type": "video",
                "codec_name": "h264",
            },
            {
                "codec_type": "audio",
                "codec_name": "aac",
            },
        ]
    }


@pytest.fixture
def mock_ffmpeg_probe_no_audio() -> Any:
    """Mock ffprobe result for a video without audio stream.

    Returns:
        Mock probe data with only video stream information.
    """
    return {
        "streams": [
            {
                "codec_type": "video",
                "codec_name": "h264",
            },
        ]
    }
