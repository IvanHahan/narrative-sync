from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class MediaFile(Base):
    __tablename__ = "media_files"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    filename: Mapped[str] = mapped_column(String(512), nullable=False)
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    file_type: Mapped[str] = mapped_column(
        Enum("narration", "footage", "image", "audio", name="media_file_type"),
        nullable=False,
    )
    duration: Mapped[float | None] = mapped_column(nullable=True)
    status: Mapped[str] = mapped_column(
        Enum("pending", "processing", "processed", "failed", name="media_file_status"),
        nullable=False,
        default="pending",
    )
    error_msg: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    shots: Mapped[list["Shot"]] = relationship(
        "Shot", back_populates="media_file", cascade="all, delete-orphan"
    )  # noqa: F821
    narration_segments: Mapped[list["NarrationSegment"]] = relationship(  # noqa: F821
        "NarrationSegment", back_populates="media_file", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<MediaFile id={self.id} filename={self.filename!r} status={self.status!r}>"
