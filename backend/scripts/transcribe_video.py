#!/usr/bin/env python3
"""
Standalone script to transcribe a video/audio file using OpenAI Whisper API.

Usage:
    cd backend
    uv run python scripts/transcribe_video.py <video_path> [options]

Examples:
    # Basic transcription (outputs JSON to stdout)
    uv run python scripts/transcribe_video.py /path/to/video.mp4

    # Save to file with SRT subtitle format
    uv run python scripts/transcribe_video.py /path/to/video.mp4 --format srt --output subtitles.srt

    # Include word-level timestamps
    uv run python scripts/transcribe_video.py /path/to/video.mp4 --word-timestamps

    # Specify OpenAI API key (or set OPENAI_API_KEY env var)
    uv run python scripts/transcribe_video.py /path/to/video.mp4 --api-key sk-xxx

Environment Variables:
    OPENAI_API_KEY: Your OpenAI API key (required if --api-key not provided)
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import sys
from pathlib import Path
from typing import Any

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)


def format_time(seconds: float) -> str:
    """Format seconds as SRT time format: HH:MM:SS,mmm"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def format_time_vtt(seconds: float) -> str:
    """Format seconds as WebVTT time format: HH:MM:SS.mmm"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"


def to_srt(segments: list[dict[str, Any]]) -> str:
    """Convert segments to SRT subtitle format."""
    lines = []
    for i, segment in enumerate(segments, 1):
        start = format_time(segment["start"])
        end = format_time(segment["end"])
        text = segment["text"].strip()
        lines.append(f"{i}")
        lines.append(f"{start} --> {end}")
        lines.append(text)
        lines.append("")
    return "\n".join(lines)


def to_vtt(segments: list[dict[str, Any]]) -> str:
    """Convert segments to WebVTT subtitle format."""
    lines = ["WEBVTT", ""]
    for i, segment in enumerate(segments, 1):
        start = format_time_vtt(segment["start"])
        end = format_time_vtt(segment["end"])
        text = segment["text"].strip()
        lines.append(f"{i}")
        lines.append(f"{start} --> {end}")
        lines.append(text)
        lines.append("")
    return "\n".join(lines)


def to_text(segments: list[dict[str, Any]]) -> str:
    """Convert segments to plain text format."""
    return "\n".join(segment["text"].strip() for segment in segments)


async def transcribe_file(
    file_path: Path,
    api_key: str,
    word_timestamps: bool = False,
) -> list[dict[str, Any]]:
    """
    Transcribe a video/audio file using OpenAI Whisper API.

    Args:
        file_path: Path to the audio/video file
        api_key: OpenAI API key
        word_timestamps: Whether to include word-level timestamps

    Returns:
        List of transcription segments with text and timestamps
    """
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=api_key)

    logger.info("Transcribing: %s", file_path)
    logger.info("Word timestamps: %s", word_timestamps)

    timestamp_granularities: list[str] = ["segment"]
    if word_timestamps:
        timestamp_granularities.append("word")

    with open(file_path, "rb") as audio_file:
        transcript = await client.audio.transcriptions.create(
            model="whisper-1",
            file=audio_file,
            response_format="verbose_json",
            timestamp_granularities=timestamp_granularities,  # type: ignore[arg-type]
        )

    if not transcript.segments:
        logger.warning("No speech detected in file")
        return []

    # Convert to serializable format
    segments: list[dict[str, Any]] = []
    for segment in transcript.segments:
        seg_data: dict[str, Any] = {
            "start": segment.start,
            "end": segment.end,
            "text": segment.text.strip(),
        }

        # Add word timestamps if available and requested
        if word_timestamps and hasattr(segment, "words") and segment.words:
            seg_data["words"] = [
                {
                    "word": word.word,
                    "start": word.start,
                    "end": word.end,
                }
                for word in segment.words
            ]

        segments.append(seg_data)

    logger.info("Transcription complete: %d segments", len(segments))
    return segments


async def main() -> int:
    parser = argparse.ArgumentParser(
        description="Transcribe a video/audio file using OpenAI Whisper API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s video.mp4                          # Output JSON to stdout
  %(prog)s video.mp4 -o result.json           # Save JSON to file
  %(prog)s video.mp4 -f srt -o subs.srt       # Save as SRT subtitles
  %(prog)s video.mp4 -f text -o transcript.txt # Save as plain text
  %(prog)s video.mp4 -w                       # Include word timestamps
        """,
    )

    parser.add_argument("video_path", type=Path, help="Path to video/audio file")
    parser.add_argument(
        "-o", "--output", type=Path, help="Output file (default: stdout)"
    )
    parser.add_argument(
        "-f",
        "--format",
        choices=["json", "srt", "vtt", "text"],
        default="json",
        help="Output format (default: json)",
    )
    parser.add_argument(
        "-w",
        "--word-timestamps",
        action="store_true",
        help="Include word-level timestamps (JSON format only)",
    )
    parser.add_argument(
        "--api-key",
        help="OpenAI API key (or set OPENAI_API_KEY env var)",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Enable verbose logging"
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Validate input file
    video_path = args.video_path
    if not video_path.exists():
        logger.error("File not found: %s", video_path)
        return 1

    if not video_path.is_file():
        logger.error("Not a file: %s", video_path)
        return 1

    # Get API key
    api_key = args.api_key or os.environ.get("OPENAI_API_KEY")
    if not api_key:
        logger.error(
            "OpenAI API key required. Provide via --api-key or OPENAI_API_KEY env var."
        )
        return 1

    # Run transcription
    try:
        segments = await transcribe_file(
            file_path=video_path,
            api_key=api_key,
            word_timestamps=args.word_timestamps,
        )
    except Exception as exc:
        logger.error("Transcription failed: %s", exc)
        return 1

    # Format output
    if args.format == "json":
        output = json.dumps(segments, indent=2, ensure_ascii=False)
    elif args.format == "srt":
        output = to_srt(segments)
    elif args.format == "vtt":
        output = to_vtt(segments)
    elif args.format == "text":
        output = to_text(segments)
    else:
        # Should not reach here due to argparse choices
        logger.error("Unknown format: %s", args.format)
        return 1

    # Write output
    if args.output:
        args.output.write_text(output, encoding="utf-8")
        logger.info("Output written to: %s", args.output)
    else:
        print(output)

    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
