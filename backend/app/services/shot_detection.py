from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class DetectedShot:
    start_time: float  # seconds
    end_time: float  # seconds


def detect_shots(video_path: Path) -> list[DetectedShot]:
    """
    Run PySceneDetect on a video file and return a list of detected shots.

    Uses ContentDetector which handles both hard cuts and gradual transitions.
    Falls back to treating the whole file as a single shot if detection fails.
    """
    try:
        from scenedetect import SceneManager, open_video
        from scenedetect.detectors import ContentDetector

        video = open_video(str(video_path))
        scene_manager = SceneManager()
        scene_manager.add_detector(ContentDetector(threshold=27.0))
        scene_manager.detect_scenes(video, show_progress=False)
        scene_list = scene_manager.get_scene_list()

        if not scene_list:
            # No cuts detected — treat the entire clip as one shot
            duration = _get_duration(video_path)
            logger.info(
                "No scene cuts detected in %s; creating single shot", video_path.name
            )
            return [DetectedShot(start_time=0.0, end_time=duration)]

        shots = []
        for start_tc, end_tc in scene_list:
            shots.append(
                DetectedShot(
                    start_time=start_tc.get_seconds(),
                    end_time=end_tc.get_seconds(),
                )
            )

        logger.info("Detected %d shots in %s", len(shots), video_path.name)
        return shots

    except Exception as exc:
        logger.error("Shot detection failed for %s: %s", video_path, exc, exc_info=True)
        raise


def _get_duration(video_path: Path) -> float:
    """Get video duration in seconds via ffprobe."""
    import json
    import subprocess

    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "quiet",
            "-print_format",
            "json",
            "-show_format",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(result.stdout)
    return float(data["format"]["duration"])
