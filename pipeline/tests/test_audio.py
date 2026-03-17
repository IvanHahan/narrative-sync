"""Tests for audio extraction module."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from pipeline.core.audio import extract_audio, has_audio_stream


class TestExtractAudio:
    """Tests for extract_audio function."""

    def test_extract_audio_success(
        self,
        tmp_path: Path,
        sample_video_path: Path,
    ) -> None:
        """Test successful audio extraction from video file.

        Verifies that extract_audio properly calls FFmpeg with correct parameters
        and returns the output path on success.
        """
        # Create a dummy video file
        sample_video_path.write_bytes(b"dummy video content")

        output_path = tmp_path / "output.wav"

        with patch("pipeline.core.audio.has_audio_stream", return_value=True):
            with patch("ffmpeg.input") as mock_input:
                mock_output = MagicMock()
                mock_input.return_value.output.return_value = mock_output
                mock_output.run = MagicMock()

                result = extract_audio(sample_video_path, output_path)

                # Verify the output path is returned
                assert result == output_path

                # Verify FFmpeg was called with correct parameters
                mock_input.assert_called_once_with(str(sample_video_path))
                mock_input.return_value.output.assert_called_once_with(
                    str(output_path),
                    vn=None,
                    ar=16000,
                    ac=1,
                    c_a="pcm_s16le",
                )
                mock_output.run.assert_called_once_with(quiet=True, overwrite_output=True)

    def test_extract_audio_file_not_found(self, tmp_path: Path) -> None:
        """Test error handling for missing input video file.

        Verifies that extract_audio raises FileNotFoundError when
        the input video file does not exist.
        """
        non_existent_video = tmp_path / "non_existent.mp4"
        output_path = tmp_path / "output.wav"

        with pytest.raises(FileNotFoundError, match="Input video file not found"):
            extract_audio(non_existent_video, output_path)

    def test_extract_audio_no_audio_stream(
        self,
        tmp_path: Path,
        sample_video_path: Path,
    ) -> None:
        """Test error handling for video without audio stream.

        Verifies that extract_audio raises ValueError when the input
        video file has no audio stream.
        """
        # Create a dummy video file
        sample_video_path.write_bytes(b"dummy video content")

        output_path = tmp_path / "output.wav"

        with patch("pipeline.core.audio.has_audio_stream", return_value=False):
            with pytest.raises(ValueError, match="Video file has no audio stream"):
                extract_audio(sample_video_path, output_path)

    def test_extract_audio_ffmpeg_error(
        self,
        tmp_path: Path,
        sample_video_path: Path,
    ) -> None:
        """Test error handling when FFmpeg execution fails.

        Verifies that extract_audio raises RuntimeError when FFmpeg
        fails to extract audio.
        """
        # Create a dummy video file
        sample_video_path.write_bytes(b"dummy video content")

        output_path = tmp_path / "output.wav"

        with patch("pipeline.core.audio.has_audio_stream", return_value=True):
            with patch("ffmpeg.input") as mock_input:
                mock_output = MagicMock()
                mock_input.return_value.output.return_value = mock_output

                # Create a mock FFmpeg error
                mock_error = Exception("FFmpeg error")
                mock_error.stderr = b"Encoding failed"
                mock_output.run.side_effect = mock_error

                with pytest.raises(RuntimeError, match="FFmpeg audio extraction failed"):
                    extract_audio(sample_video_path, output_path)

    def test_extract_audio_custom_sample_rate(
        self,
        tmp_path: Path,
        sample_video_path: Path,
    ) -> None:
        """Test audio extraction with custom sample rate.

        Verifies that extract_audio uses the specified sample rate
        when calling FFmpeg.
        """
        # Create a dummy video file
        sample_video_path.write_bytes(b"dummy video content")

        output_path = tmp_path / "output.wav"
        custom_sample_rate = 44100

        with patch("pipeline.core.audio.has_audio_stream", return_value=True):
            with patch("ffmpeg.input") as mock_input:
                mock_output = MagicMock()
                mock_input.return_value.output.return_value = mock_output
                mock_output.run = MagicMock()

                extract_audio(sample_video_path, output_path, sample_rate=custom_sample_rate)

                # Verify FFmpeg was called with custom sample rate
                mock_input.return_value.output.assert_called_once_with(
                    str(output_path),
                    vn=None,
                    ar=custom_sample_rate,
                    ac=1,
                    c_a="pcm_s16le",
                )


class TestHasAudioStream:
    """Tests for has_audio_stream function."""

    def test_has_audio_stream_true(
        self,
        tmp_path: Path,
        mock_ffmpeg_probe_with_audio: dict,
    ) -> None:
        """Test detection of video with audio stream.

        Verifies that has_audio_stream returns True when the video
        contains an audio stream.
        """
        video_path = tmp_path / "video_with_audio.mp4"
        video_path.write_bytes(b"dummy")

        with patch("ffmpeg.probe", return_value=mock_ffmpeg_probe_with_audio):
            result = has_audio_stream(video_path)
            assert result is True

    def test_has_audio_stream_false(
        self,
        tmp_path: Path,
        mock_ffmpeg_probe_no_audio: dict,
    ) -> None:
        """Test detection of video without audio stream.

        Verifies that has_audio_stream returns False when the video
        has no audio stream.
        """
        video_path = tmp_path / "video_no_audio.mp4"
        video_path.write_bytes(b"dummy")

        with patch("ffmpeg.probe", return_value=mock_ffmpeg_probe_no_audio):
            result = has_audio_stream(video_path)
            assert result is False

    def test_has_audio_stream_file_not_found(self, tmp_path: Path) -> None:
        """Test error handling for missing video file.

        Verifies that has_audio_stream raises FileNotFoundError when
        the video file does not exist.
        """
        non_existent_video = tmp_path / "non_existent.mp4"

        with pytest.raises(FileNotFoundError, match="Video file not found"):
            has_audio_stream(non_existent_video)

    def test_has_audio_stream_ffprobe_error(self, tmp_path: Path) -> None:
        """Test error handling when ffprobe fails.

        Verifies that has_audio_stream raises RuntimeError when ffprobe
        execution fails.
        """
        video_path = tmp_path / "video.mp4"
        video_path.write_bytes(b"dummy")

        with patch("ffmpeg.probe") as mock_probe:
            mock_error = Exception("ffprobe error")
            mock_error.stderr = b"Probe failed"
            mock_probe.side_effect = mock_error

            with pytest.raises(RuntimeError, match="ffprobe failed"):
                has_audio_stream(video_path)

    def test_has_audio_stream_empty_streams(self, tmp_path: Path) -> None:
        """Test handling of video with empty streams list.

        Verifies that has_audio_stream returns False when the video
        has an empty streams list.
        """
        video_path = tmp_path / "video.mp4"
        video_path.write_bytes(b"dummy")

        with patch("ffmpeg.probe", return_value={"streams": []}):
            result = has_audio_stream(video_path)
            assert result is False
