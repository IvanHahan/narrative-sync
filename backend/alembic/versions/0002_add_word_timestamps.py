"""Add word_timestamps column to narration_segments

Revision ID: 0002_add_word_timestamps
Revises: 0001_initial
Create Date: 2026-03-16

"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "0002_add_word_timestamps"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "narration_segments",
        sa.Column("word_timestamps", sa.JSON, nullable=True),
    )


def downgrade() -> None:
    op.drop_column("narration_segments", "word_timestamps")
