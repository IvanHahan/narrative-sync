from __future__ import annotations

import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, ForeignKey, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Shot(Base):
    __tablename__ = "shots"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    media_file_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("media_files.id", ondelete="CASCADE"),
        nullable=False,
    )
    start_time: Mapped[float] = mapped_column(nullable=False)
    end_time: Mapped[float] = mapped_column(nullable=False)
    thumbnail_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    scene_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    visual_embedding: Mapped[list[float] | None] = mapped_column(
        Vector(512), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    media_file: Mapped["MediaFile"] = relationship(
        "MediaFile", back_populates="shots"
    )  # noqa: F821
    shot_actors: Mapped[list["ShotActor"]] = relationship(
        "ShotActor", back_populates="shot", cascade="all, delete-orphan"
    )  # noqa: F821

    def __repr__(self) -> str:
        return (
            f"<Shot id={self.id} start={self.start_time:.2f} end={self.end_time:.2f}>"
        )
