"""Pipeline configuration management."""

from pydantic import BaseModel, Field


class PipelineConfig(BaseModel):
    """Configuration for the narrative-sync pipeline."""

    output_dir: str = Field(default="./output", description="Output directory for results")
    audio_sample_rate: int = Field(default=16000, description="Audio sample rate for ASR")
    audio_channels: int = Field(
        default=1, description="Number of audio channels (1=mono, 2=stereo)"
    )


class ASRConfig(BaseModel):
    """Configuration for ASR transcription."""

    model: str = Field(default="whisper-1", description="ASR model to use")
    language: str | None = Field(default=None, description="Language code (auto-detect if None)")
    narration_only: bool = Field(default=True, description="Extract only narration audio")
