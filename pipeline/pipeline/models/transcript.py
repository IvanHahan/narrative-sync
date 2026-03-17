"""Transcript data models."""

from pydantic import BaseModel, Field


class WordTimestamp(BaseModel):
    """A single word with its timestamp."""

    word: str = Field(..., description="The word text")
    start: float = Field(..., description="Start time in seconds")
    end: float = Field(..., description="End time in seconds")


class TranscriptSegment(BaseModel):
    """A single segment of a transcript."""

    id: str = Field(..., description="Unique segment identifier")
    start_time: float = Field(..., description="Start time in seconds")
    end_time: float = Field(..., description="End time in seconds")
    text: str = Field(..., description="Transcribed text")
    word_timestamps: list[WordTimestamp] = Field(
        default_factory=list, description="List of words with timestamps"
    )


class Transcript(BaseModel):
    """Complete transcript with segments."""

    source_id: str = Field(..., description="Unique identifier for the source")
    source_path: str = Field(..., description="Path to the original source file")
    audio_path: str = Field(..., description="Path to the audio file")
    duration_seconds: float = Field(..., description="Total duration in seconds")
    language: str = Field(..., description="Detected language code")
    segments: list[TranscriptSegment] = Field(
        default_factory=list, description="List of transcript segments"
    )
    metadata: dict = Field(default_factory=dict, description="Additional metadata")

    @property
    def full_text(self) -> str:
        """Get the full concatenated text from all segments."""
        return " ".join(segment.text.strip() for segment in self.segments if segment.text.strip())
