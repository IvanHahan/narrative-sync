"""Audio extraction from video files using FFmpeg."""

import logging
from pathlib import Path

import ffmpeg

logger = logging.getLogger(__name__)


def extract_audio(
    video_path: str | Path,
    output_path: str | Path,
    sample_rate: int = 16000,
    bitrate: str = "64k",
) -> Path:
    """Extract audio from a video file to compressed MP3 format.

    Converts video audio to 16kHz mono MP3 format with 64kbps bitrate,
    which is optimal for Whisper ASR transcription while staying under
    the 25MB file size limit.

    Args:
        video_path: Path to the input video file.
        output_path: Path for the output audio file (should end in .wav).
        sample_rate: Target sample rate in Hz (default: 16000 for Whisper).

    Returns:
        Path to the extracted audio file.

    Raises:
        FileNotFoundError: If the input video file does not exist.
        ValueError: If the video has no audio stream.
        RuntimeError: If FFmpeg execution fails.
    """
    video_path = Path(video_path)
    output_path = Path(output_path)

    # Validate input file exists
    if not video_path.exists():
        raise FileNotFoundError(f"Input video file not found: {video_path}")

    # Check if video has audio stream before extraction
    if not has_audio_stream(video_path):
        raise ValueError(f"Video file has no audio stream: {video_path}")

    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    logger.info(
        "Extracting audio from '%s' to '%s' (%dHz mono MP3, %s bitrate)",
        video_path,
        output_path,
        sample_rate,
        bitrate,
    )

    try:
        # Build FFmpeg command:
        # -vn: disable video
        # -ar: audio sample rate
        # -ac: audio channels (1 = mono)
        # -c:a libmp3lame: MP3 codec
        # -b:a 64k: 64kbps bitrate (small enough for Whisper 25MB limit)
        (
            ffmpeg
            .input(str(video_path))
            .output(
                str(output_path),
                vn=None,  # No video
                ar=sample_rate,  # Sample rate
                ac=1,  # Mono
                acodec="libmp3lame",  # MP3 codec
                audio_bitrate=bitrate,  # Bitrate
            )
            .run(quiet=True, overwrite_output=True)
        )
    except ffmpeg.Error as e:
        stderr = e.stderr.decode("utf-8") if e.stderr else "Unknown error"
        logger.error("FFmpeg failed: %s", stderr)
        raise RuntimeError(f"FFmpeg audio extraction failed: {stderr}") from e

    output_size_mb = output_path.stat().st_size / (1024 * 1024)
    logger.info(
        "Audio extracted successfully to '%s' (%.1f MB)", output_path, output_size_mb
    )
    return output_path


def has_audio_stream(video_path: str | Path) -> bool:
    """Check if a video file contains an audio stream.

    Uses ffprobe to detect audio streams in the video container.

    Args:
        video_path: Path to the video file to check.

    Returns:
        True if the video has at least one audio stream, False otherwise.

    Raises:
        FileNotFoundError: If the video file does not exist.
        RuntimeError: If ffprobe execution fails.
    """
    video_path = Path(video_path)

    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    try:
        probe = ffmpeg.probe(str(video_path))
    except ffmpeg.Error as e:
        stderr = e.stderr.decode("utf-8") if e.stderr else "Unknown error"
        logger.error("ffprobe failed for '%s': %s", video_path, stderr)
        raise RuntimeError(f"ffprobe failed: {stderr}") from e

    # Check for audio streams in the probe result
    streams = probe.get("streams", [])
    has_audio = any(stream.get("codec_type") == "audio" for stream in streams)

    logger.debug(
        "Video '%s' audio stream check: %s",
        video_path,
        "found" if has_audio else "not found",
    )

    return has_audio
