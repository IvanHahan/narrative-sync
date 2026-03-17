"""Base class for pipeline stages."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class PipelineStage(ABC):
    """Base class for all pipeline stages."""

    def __init__(self, name: str, config: dict[str, Any] | None = None) -> None:
        """Initialize the pipeline stage.

        Args:
            name: Name of the stage.
            config: Optional configuration dictionary.
        """
        self.name = name
        self.config = config or {}

    @abstractmethod
    def execute(self, input_path: Path, output_path: Path) -> Any:
        """Execute the pipeline stage.

        Args:
            input_path: Path to the input data.
            output_path: Path for the output data.

        Returns:
            Result of the stage execution.
        """
        ...

    def validate(self) -> bool:
        """Validate stage configuration and inputs.

        Returns:
            True if validation passes, False otherwise.
        """
        return True
