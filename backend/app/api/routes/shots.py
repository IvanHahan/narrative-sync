from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, select

from app.api.deps import DBSession
from app.models.shot import Shot
from app.schemas.shot import PaginatedShotsResponse, ShotResponse, ShotUpdate

router = APIRouter(prefix="/api/shots", tags=["shots"])


@router.get("", response_model=PaginatedShotsResponse)
async def list_shots(
    db: DBSession,
    media_file_id: uuid.UUID | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
) -> PaginatedShotsResponse:
    """List shots, optionally filtered by media_file_id."""
    stmt = select(Shot)
    count_stmt = select(func.count(Shot.id))

    if media_file_id is not None:
        stmt = stmt.where(Shot.media_file_id == media_file_id)
        count_stmt = count_stmt.where(Shot.media_file_id == media_file_id)

    total_result = await db.execute(count_stmt)
    total = total_result.scalar_one()

    stmt = (
        stmt.order_by(Shot.start_time).offset((page - 1) * page_size).limit(page_size)
    )
    result = await db.execute(stmt)
    shots = result.scalars().all()

    return PaginatedShotsResponse(
        items=[ShotResponse.model_validate(s) for s in shots],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{shot_id}", response_model=ShotResponse)
async def get_shot(shot_id: uuid.UUID, db: DBSession) -> ShotResponse:
    """Get a single shot by ID."""
    result = await db.execute(select(Shot).where(Shot.id == shot_id))
    shot = result.scalar_one_or_none()
    if shot is None:
        raise HTTPException(status_code=404, detail="Shot not found")
    return ShotResponse.model_validate(shot)


@router.patch("/{shot_id}", response_model=ShotResponse)
async def update_shot(
    shot_id: uuid.UUID, update: ShotUpdate, db: DBSession
) -> ShotResponse:
    """Update shot metadata (scene description, etc.)."""
    result = await db.execute(select(Shot).where(Shot.id == shot_id))
    shot = result.scalar_one_or_none()
    if shot is None:
        raise HTTPException(status_code=404, detail="Shot not found")

    if update.scene_description is not None:
        shot.scene_description = update.scene_description

    await db.commit()
    await db.refresh(shot)
    return ShotResponse.model_validate(shot)
