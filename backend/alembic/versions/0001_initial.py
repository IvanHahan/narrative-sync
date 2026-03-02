"""Initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-03-02

"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

from alembic import op

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Enable pgvector extension
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # media_files
    op.create_table(
        "media_files",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True),
        sa.Column("filename", sa.String(512), nullable=False),
        sa.Column("file_path", sa.Text, nullable=False),
        sa.Column(
            "file_type",
            sa.Enum("narration", "footage", "image", "audio", name="media_file_type"),
            nullable=False,
        ),
        sa.Column("duration", sa.Float, nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "pending", "processing", "processed", "failed", name="media_file_status"
            ),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("error_msg", sa.Text, nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    # shots
    op.create_table(
        "shots",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "media_file_id",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("media_files.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("start_time", sa.Float, nullable=False),
        sa.Column("end_time", sa.Float, nullable=False),
        sa.Column("thumbnail_path", sa.Text, nullable=True),
        sa.Column("scene_description", sa.Text, nullable=True),
        sa.Column("visual_embedding", Vector(512), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_shots_media_file_id", "shots", ["media_file_id"])

    # narration_segments
    op.create_table(
        "narration_segments",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "media_file_id",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("media_files.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("start_time", sa.Float, nullable=False),
        sa.Column("end_time", sa.Float, nullable=False),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("embedding", Vector(1536), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_narration_segments_media_file_id", "narration_segments", ["media_file_id"]
    )

    # actors
    op.create_table(
        "actors",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    # shot_actors
    op.create_table(
        "shot_actors",
        sa.Column(
            "shot_id",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("shots.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "actor_id",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("actors.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("confidence", sa.Float, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("shot_actors")
    op.drop_table("actors")
    op.drop_index(
        "ix_narration_segments_media_file_id", table_name="narration_segments"
    )
    op.drop_table("narration_segments")
    op.drop_index("ix_shots_media_file_id", table_name="shots")
    op.drop_table("shots")
    op.drop_table("media_files")
    op.execute("DROP TYPE IF EXISTS media_file_type")
    op.execute("DROP TYPE IF EXISTS media_file_status")
    op.execute("DROP EXTENSION IF EXISTS vector")
