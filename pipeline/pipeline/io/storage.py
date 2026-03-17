"""Filesystem storage utilities."""

from pathlib import Path


def ensure_dir(path: Path) -> Path:
    """Ensure a directory exists, creating it if necessary.

    Args:
        path: Directory path to ensure exists.

    Returns:
        The directory path.
    """
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_output_path(input_path: Path, output_dir: Path, suffix: str) -> Path:
    """Generate an output path based on input path.

    Args:
        input_path: Original input file path.
        output_dir: Target output directory.
        suffix: New file suffix.

    Returns:
        Path for the output file.
    """
    return output_dir / f"{input_path.stem}{suffix}"
