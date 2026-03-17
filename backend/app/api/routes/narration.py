from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, select

from app.api.deps import DBSession
from app.models.narration_segment import NarrationSegment
from app.schemas.narration import (
    NarrationSegmentResponse,
    NarrationSegmentUpdate,
    PaginatedNarrationSegmentsResponse,
)

router = APIRouter(prefix="/api/narration", tags=["narration"])


@router.get("", response_model=PaginatedNarrationSegmentsResponse)
async def list_narration_segments(
    db: DBSession,
    media_file_id: uuid.UUID | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
) -> PaginatedNarrationSegmentsResponse:
    """List narration segments, optionally filtered by media_file_id."""
    stmt = select(NarrationSegment)
    count_stmt = select(func.count(NarrationSegment.id))

    if media_file_id is not None:
        stmt = stmt.where(NarrationSegment.media_file_id == media_file_id)
        count_stmt = count_stmt.where(NarrationSegment.media_file_id == media_file_id)

    total_result = await db.execute(count_stmt)
    total = total_result.scalar_one()

    stmt = (
        stmt.order_by(NarrationSegment.start_time)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    result = await db.execute(stmt)
    segments = result.scalars().all()

    return PaginatedNarrationSegmentsResponse(
        items=[NarrationSegmentResponse.model_validate(s) for s in segments],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{segment_id}", response_model=NarrationSegmentResponse)
async def get_narration_segment(
    segment_id: uuid.UUID, db: DBSession
) -> NarrationSegmentResponse:
    """Get a single narration segment by ID."""
    result = await db.execute(
        select(NarrationSegment).where(NarrationSegment.id == segment_id)
    )
    segment = result.scalar_one_or_none()
    if segment is None:
        raise HTTPException(status_code=404, detail="Narration segment not found")
    return NarrationSegmentResponse.model_validate(segment)


@router.patch("/{segment_id}", response_model=NarrationSegmentResponse)
async def update_narration_segment(
    segment_id: uuid.UUID, update: NarrationSegmentUpdate, db: DBSession
) -> NarrationSegmentResponse:
    """Update narration segment text."""
    result = await db.execute(
        select(NarrationSegment).where(NarrationSegment.id == segment_id)
    )
    segment = result.scalar_one_or_none()
    if segment is None:
        raise HTTPException(status_code=404, detail="Narration segment not found")

    if update.text is not None:
        segment.text = update.text

    await db.commit()
    await db.refresh(segment)
    return NarrationSegmentResponse.model_validate(segment)
