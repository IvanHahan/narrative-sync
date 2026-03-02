from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Actor(Base):
    __tablename__ = "actors"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    shot_actors: Mapped[list["ShotActor"]] = relationship(
        "ShotActor", back_populates="actor", cascade="all, delete-orphan"
    )  # noqa: F821

    def __repr__(self) -> str:
        return f"<Actor id={self.id} name={self.name!r}>"


class ShotActor(Base):
    __tablename__ = "shot_actors"

    shot_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("shots.id", ondelete="CASCADE"), primary_key=True
    )
    actor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("actors.id", ondelete="CASCADE"),
        primary_key=True,
    )
    confidence: Mapped[float] = mapped_column(Float, nullable=False)

    shot: Mapped["Shot"] = relationship(
        "Shot", back_populates="shot_actors"
    )  # noqa: F821
    actor: Mapped[Actor] = relationship("Actor", back_populates="shot_actors")

    def __repr__(self) -> str:
        return f"<ShotActor shot={self.shot_id} actor={self.actor_id} conf={self.confidence:.2f}>"
