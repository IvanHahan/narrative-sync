"""JSON/NPZ serialization utilities."""

import json
from pathlib import Path
from typing import Any

import numpy as np
from pydantic import BaseModel


def save_json(data: dict[str, Any] | BaseModel, path: Path) -> None:
    """Save data to a JSON file.

    Args:
        data: Data to serialize (dict or Pydantic model).
        path: Output file path.
    """
    if isinstance(data, BaseModel):
        data = data.model_dump()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_json(path: Path) -> dict[str, Any]:
    """Load data from a JSON file.

    Args:
        path: Input file path.

    Returns:
        Deserialized data.
    """
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_npz(data: dict[str, np.ndarray], path: Path) -> None:
    """Save numpy arrays to an NPZ file.

    Args:
        data: Dictionary of arrays to save.
        path: Output file path.
    """
    np.savez_compressed(path, **data)


def load_npz(path: Path) -> dict[str, np.ndarray]:
    """Load numpy arrays from an NPZ file.

    Args:
        path: Input file path.

    Returns:
        Dictionary of loaded arrays.
    """
    data = np.load(path)
    return {key: data[key] for key in data.files}
