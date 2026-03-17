"""CLI entry point for the narrative-sync pipeline.

This module provides command-line interface for the pipeline,
specifically the Phase 1 `transcribe-narration` command and batch processing.
"""

import json
import logging
import os
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.logging import RichHandler

from pipeline import __version__
from pipeline.io.serialization import load_json
from pipeline.stages.s1_transcribe import TranscribeStage

# Rich console for pretty output
console = Console()

# Create the Typer app
app = typer.Typer(
    name="narrative-sync",
    help="Narrative Sync Pipeline - Audio extraction and ASR transcription",
    no_args_is_help=True,
    rich_markup_mode="rich",
)

# Manifest type for batch processing
VideoManifest = dict[str, list[dict[str, str]]]


def setup_logging(verbose: bool = False) -> None:
    """Configure logging with optional verbose mode.

    Args:
        verbose: If True, enable debug logging. Otherwise use info level.
    """
    # Check for verbose environment variable
    verbose_env = os.environ.get("PIPELINE_VERBOSE", "").lower() in ("1", "true", "yes")
    verbose = verbose or verbose_env

    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(console=console, rich_tracebacks=True)],
    )


def get_api_key(api_key: str | None = None) -> str | None:
    """Get OpenAI API key from argument or environment variable.

    Args:
        api_key: Optional API key from command argument.

    Returns:
        API key if available, None otherwise.
    """
    return api_key or os.environ.get("OPENAI_API_KEY")


def validate_manifest(manifest: VideoManifest) -> list[dict[str, str]]:
    """Validate the batch manifest file format.

    Args:
        manifest: Parsed manifest dictionary.

    Returns:
        List of video entries with 'path' and 'id' keys.

    Raises:
        typer.BadParameter: If manifest format is invalid.
    """
    if "videos" not in manifest:
        raise typer.BadParameter("Manifest must contain 'videos' array")

    videos = manifest["videos"]
    if not isinstance(videos, list):
        raise typer.BadParameter("Manifest 'videos' must be an array")

    if not videos:
        raise typer.BadParameter("Manifest 'videos' array is empty")

    for i, video in enumerate(videos):
        if not isinstance(video, dict):
            raise typer.BadParameter(f"Video entry {i} must be an object")
        if "path" not in video:
            raise typer.BadParameter(f"Video entry {i} missing required 'path' field")
        if "id" not in video:
            raise typer.BadParameter(f"Video entry {i} missing required 'id' field")

    return videos


@app.command(name="transcribe-narration")
def transcribe_narration(
    input_path: Annotated[
        Path,
        typer.Option(
            "--input",
            "-i",
            help="Path to narration video file",
            exists=True,
            file_okay=True,
            dir_okay=False,
            readable=True,
        ),
    ],
    output_dir: Annotated[
        Path,
        typer.Option(
            "--output",
            "-o",
            help="Output directory for results",
            file_okay=False,
            dir_okay=True,
            writable=True,
        ),
    ],
    force: Annotated[
        bool,
        typer.Option(
            "--force",
            "-f",
            help="Force re-processing even if output exists",
        ),
    ] = False,
    api_key: Annotated[
        str | None,
        typer.Option(
            "--api-key",
            help="OpenAI API key (env var OPENAI_API_KEY preferred)",
            envvar="OPENAI_API_KEY",
        ),
    ] = None,
    verbose: Annotated[
        bool,
        typer.Option(
            "--verbose",
            "-v",
            help="Enable verbose logging",
        ),
    ] = False,
) -> None:
    """Transcribe a single narration video.

    Extracts audio and transcribes narration from a video file using OpenAI Whisper.
    Results are saved to the specified output directory as audio.wav and transcript.json.
    """
    setup_logging(verbose)
    logger = logging.getLogger(__name__)

    # Validate API key
    key = get_api_key(api_key)
    if not key:
        console.print(
            "[red]Error: OpenAI API key required. Set OPENAI_API_KEY environment variable "
            "or use --api-key option.[/red]"
        )
        raise typer.Exit(code=1)

    # Log the operation
    logger.info("Processing video: %s", input_path)
    logger.info("Output directory: %s", output_dir)
    if force:
        logger.info("Force mode enabled - will overwrite existing output")

    try:
        # Create and run the transcription stage
        stage = TranscribeStage(
            output_dir=output_dir,
            force=force,
            api_key=key,
        )

        transcript = stage.run(input_path)

        # Report success
        console.print(f"[green]✓[/green] Transcription complete: {transcript.source_id}")
        console.print(f"  - Duration: {transcript.duration_seconds:.2f}s")
        console.print(f"  - Segments: {len(transcript.segments)}")
        console.print(f"  - Language: {transcript.language}")
        console.print(f"  - Output: {output_dir}/transcript.json")

    except FileNotFoundError as e:
        logger.error("File not found: %s", e)
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(code=2)
    except ValueError as e:
        logger.error("Invalid input: %s", e)
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(code=3)
    except RuntimeError as e:
        logger.error("Processing failed: %s", e)
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(code=4)
    except Exception as e:
        logger.exception("Unexpected error during transcription")
        console.print(f"[red]Unexpected error: {e}[/red]")
        raise typer.Exit(code=5)


@app.command(name="transcribe-narration-batch")
def transcribe_narration_batch(
    manifest: Annotated[
        Path,
        typer.Option(
            "--manifest",
            help="JSON file with list of videos to process",
            exists=True,
            file_okay=True,
            dir_okay=False,
            readable=True,
        ),
    ],
    output_dir: Annotated[
        Path,
        typer.Option(
            "--output",
            "-o",
            help="Base output directory for all results",
            file_okay=False,
            dir_okay=True,
            writable=True,
        ),
    ],
    force: Annotated[
        bool,
        typer.Option(
            "--force",
            "-f",
            help="Force re-processing even if output exists",
        ),
    ] = False,
    api_key: Annotated[
        str | None,
        typer.Option(
            "--api-key",
            help="OpenAI API key (env var OPENAI_API_KEY preferred)",
            envvar="OPENAI_API_KEY",
        ),
    ] = None,
    verbose: Annotated[
        bool,
        typer.Option(
            "--verbose",
            "-v",
            help="Enable verbose logging",
        ),
    ] = False,
) -> None:
    """Process multiple narration videos from a manifest file.

    The manifest file should be a JSON file with the following format:

    \b
    {
      "videos": [
        {"path": "/path/to/narration1.mp4", "id": "narration_001"},
        {"path": "/path/to/narration2.mp4", "id": "narration_002"}
      ]
    }

    Each video will be processed and its output saved to a subdirectory
    named after the video id within the specified output directory.
    """
    setup_logging(verbose)
    logger = logging.getLogger(__name__)

    # Validate API key
    key = get_api_key(api_key)
    if not key:
        console.print(
            "[red]Error: OpenAI API key required. Set OPENAI_API_KEY environment variable "
            "or use --api-key option.[/red]"
        )
        raise typer.Exit(code=1)

    # Load and validate manifest
    try:
        manifest_data = load_json(manifest)
        videos = validate_manifest(manifest_data)
    except json.JSONDecodeError as e:
        console.print(f"[red]Error: Invalid JSON in manifest file: {e}[/red]")
        raise typer.Exit(code=2)
    except typer.BadParameter as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(code=2)
    except Exception as e:
        console.print(f"[red]Error loading manifest: {e}[/red]")
        raise typer.Exit(code=2)

    logger.info("Batch processing %d videos from manifest: %s", len(videos), manifest)
    logger.info("Base output directory: %s", output_dir)

    # Track results
    success_count = 0
    skip_count = 0
    error_count = 0
    errors: list[tuple[str, str]] = []

    # Process each video
    with console.status("[bold green]Processing videos...") as status:
        for video in videos:
            video_path = Path(video["path"])
            video_id = video["id"]
            video_output_dir = output_dir / video_id

            status.update(f"[bold green]Processing {video_id}...")
            logger.info("Processing video '%s' from '%s'", video_id, video_path)

            # Check if file exists
            if not video_path.exists():
                logger.error("Video file not found: %s", video_path)
                error_count += 1
                errors.append((video_id, f"File not found: {video_path}"))
                continue

            try:
                # Create stage and check if we can skip
                stage = TranscribeStage(
                    output_dir=video_output_dir,
                    force=force,
                    api_key=key,
                )

                if not force and stage.can_skip(video_path):
                    logger.info("Skipping '%s' - output already exists", video_id)
                    skip_count += 1
                    continue

                # Run transcription
                transcript = stage.run(video_path)
                logger.info(
                    "Completed '%s': %d segments, %.2fs",
                    video_id,
                    len(transcript.segments),
                    transcript.duration_seconds,
                )
                success_count += 1

            except Exception as e:
                logger.exception("Failed to process '%s'", video_id)
                error_count += 1
                errors.append((video_id, str(e)))

    # Print summary
    console.print()
    console.print("[bold]Batch Processing Summary[/bold]")
    console.print(f"  [green]✓ Success:[/green] {success_count}")
    if skip_count:
        console.print(f"  [yellow]⊘ Skipped:[/yellow] {skip_count} (already exists)")
    if error_count:
        console.print(f"  [red]✗ Failed:[/red] {error_count}")
        console.print()
        console.print("[red]Errors:[/red]")
        for vid, err in errors:
            console.print(f"  - [red]{vid}:[/red] {err}")

    # Exit with appropriate code
    if error_count > 0:
        raise typer.Exit(code=6)
    if success_count == 0 and skip_count == 0:
        raise typer.Exit(code=7)


def version_callback(value: bool) -> None:
    """Print version and exit."""
    if value:
        console.print(f"Narrative Sync Pipeline [bold]v{__version__}[/bold]")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        bool | None,
        typer.Option(
            "--version",
            "-V",
            help="Show version and exit",
            callback=version_callback,
            is_eager=True,
        ),
    ] = None,
) -> None:
    """Narrative Sync Pipeline - Audio extraction and ASR transcription.

    This CLI provides commands for processing narration videos, extracting audio,
    and transcribing speech to text using OpenAI's Whisper API.

    Use [bold]transcribe-narration[/bold] to process a single video, or
    [bold]transcribe-narration-batch[/bold] to process multiple videos from a manifest file.
    """
    pass


def cli_main() -> None:
    """Entry point for the CLI (for console scripts)."""
    app()


if __name__ == "__main__":
    cli_main()
