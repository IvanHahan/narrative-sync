from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_upload_media_invalid_file_type(client: AsyncClient) -> None:
    """Uploading with an invalid file_type returns 422."""
    import io

    response = await client.post(
        "/api/media/upload",
        params={"file_type": "invalid"},
        files={"file": ("test.mp4", io.BytesIO(b"fake"), "video/mp4")},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_get_media_status_not_found(client: AsyncClient) -> None:
    """Unknown media_file_id returns 404."""
    import uuid

    response = await client.get(f"/api/media/{uuid.uuid4()}/status")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_list_shots_empty(client: AsyncClient) -> None:
    """Shot list is empty for a non-existent media_file_id."""
    import uuid

    response = await client.get(f"/api/shots?media_file_id={uuid.uuid4()}")
    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_get_shot_not_found(client: AsyncClient) -> None:
    import uuid

    response = await client.get(f"/api/shots/{uuid.uuid4()}")
    assert response.status_code == 404
