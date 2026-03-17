# Narrative Sync Pipeline

Standalone filesystem-based pipeline for debugging and tuning the core narrative-sync algorithm.

## Phase 1: Audio Extraction + ASR (Narration Only)

This phase focuses on extracting audio from video files and transcribing narration using ASR.

## Quick Start

```bash
# Install the package
pip install -e .

# Install with dev dependencies
pip install -e ".[dev]"

# Run the CLI
narrative-sync --help
```

## Development

```bash
# Run tests
pytest

# Run linting
ruff check .
ruff format .

# Run type checking
mypy pipeline
```
