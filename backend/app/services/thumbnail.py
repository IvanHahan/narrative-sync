from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def extract_thumbnail(
    video_path: Path,
    output_path: Path,
    timestamp: float,
) -> Path:
    """
    Extract a single keyframe from a video at the given timestamp (seconds).

    Saves as JPEG to output_path. Returns output_path.
    Raises on failure.
    """
    import ffmpeg

    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        (
            ffmpeg.input(str(video_path), ss=timestamp)
            .output(str(output_path), vframes=1, format="image2", vcodec="mjpeg")
            .overwrite_output()
            .run(quiet=True)
        )
    except ffmpeg.Error as exc:
        logger.error(
            "Thumbnail extraction failed for %s at t=%.2fs: %s",
            video_path.name,
            timestamp,
            exc.stderr.decode("utf-8", errors="replace") if exc.stderr else str(exc),
        )
        raise

    if not output_path.exists() or output_path.stat().st_size == 0:
        raise RuntimeError(
            f"FFmpeg produced no output for {video_path} at t={timestamp:.2f}"
        )

    # Validate the image is readable
    from PIL import Image

    with Image.open(output_path) as img:
        img.verify()

    logger.debug("Thumbnail saved: %s (t=%.2fs)", output_path, timestamp)
    return output_path


def extract_shot_thumbnail(
    video_path: Path,
    thumbnails_dir: Path,
    shot_id: str,
    start_time: float,
    end_time: float,
) -> Path:
    """Extract a thumbnail at the midpoint of a shot."""
    midpoint = (start_time + end_time) / 2.0
    output_path = thumbnails_dir / f"{shot_id}.jpg"
    return extract_thumbnail(video_path, output_path, midpoint)
