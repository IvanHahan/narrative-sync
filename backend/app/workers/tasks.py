from __future__ import annotations

import asyncio
import logging

logger = logging.getLogger(__name__)


def run_ingestion_pipeline(media_file_id: str) -> None:
    """
    Entry point called by FastAPI BackgroundTasks.
    Runs the async ingestion pipeline synchronously in a new event loop.
    """
    from app.services.ingestion import ingest_footage

    try:
        asyncio.run(ingest_footage(media_file_id))
    except Exception:
        # Errors are already logged and persisted inside ingest_footage
        pass
