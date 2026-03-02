# Design

## Architecture Overview

```
┌─────────────┐    HTTP/REST    ┌──────────────────────────────────┐
│  React SPA  │ ◄──────────── ▶│  FastAPI Backend                 │
│  (Vite)     │                │                                  │
│  :3000      │                │  ┌─────────┐  ┌──────────────┐  │
└─────────────┘                │  │ Routes  │  │ BackgroundTasks│  │
                               │  └────┬────┘  └──────┬───────┘  │
                               │       │               │          │
                               │  ┌────▼────────────────▼──────┐  │
                               │  │         Services            │  │
                               │  │  ingestion / shot_detect /  │  │
                               │  │  thumbnail / asr / embed    │  │
                               │  └────────────┬───────────────┘  │
                               │               │                  │
                               │  ┌────────────▼───────────────┐  │
                               │  │    SQLAlchemy (async)       │  │
                               │  └────────────┬───────────────┘  │
                               └───────────────┼──────────────────┘
                                               │
                               ┌───────────────▼──────────────────┐
                               │  PostgreSQL 16 + pgvector        │
                               │  (metadata + embeddings)         │
                               └──────────────────────────────────┘
```

## Backend Structure

```
backend/
  app/
    api/
      routes/
        health.py          # GET /health
        media.py           # POST /api/media/upload, GET /api/media/<id>/status
        shots.py           # GET /api/shots, GET /api/shots/<id>, PATCH /api/shots/<id>
        narration.py       # (M3) narration segments
        actors.py          # (M5) actor profiles
      deps.py              # Shared FastAPI dependencies (DB session, etc.)
    core/
      config.py            # Pydantic-settings: DB URL, upload dir, API keys
      database.py          # AsyncEngine, AsyncSession, get_db dependency
      logging.py           # Structured logging setup
    models/
      media_file.py
      shot.py
      narration_segment.py
      actor.py
    schemas/
      media.py             # MediaFileCreate, MediaFileResponse
      shot.py              # ShotResponse, ShotUpdate
    services/
      ingestion.py         # Orchestrates full pipeline per media file
      shot_detection.py    # PySceneDetect wrapper
      thumbnail.py         # FFmpeg keyframe extraction
      asr.py               # (M3) OpenAI Whisper API client
      embedding.py         # (M4) CLIP embedding service
    workers/
      tasks.py             # BackgroundTasks task definitions
  alembic/
    versions/
    env.py
    alembic.ini
  tests/
    conftest.py            # Async test DB setup
    test_health.py
    test_media.py
    test_shot_detection.py
  Dockerfile
  pyproject.toml
```

## Frontend Structure

```
frontend/
  src/
    api/
      client.ts            # Typed fetch wrapper
      media.ts             # Media API calls
      shots.ts             # Shots API calls
    components/
      ui/                  # shadcn/ui re-exports
      ShotCard.tsx         # Thumbnail + metadata card
      UploadZone.tsx       # Drag-and-drop file input
      StatusBadge.tsx      # Processing status indicator
    pages/
      Upload.tsx           # / — upload narration + footage
      Project.tsx          # /projects/:id — media library
    hooks/
      usePolling.ts        # Poll an endpoint until status changes
    App.tsx
    main.tsx
  vite.config.ts
  tsconfig.json
  package.json
  Dockerfile
```

## Data Model (DDL summary)

```sql
-- Stores uploaded files (narration or footage)
CREATE TABLE media_files (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  filename    TEXT NOT NULL,
  file_path   TEXT NOT NULL,
  file_type   TEXT NOT NULL CHECK (file_type IN ('narration', 'footage', 'image', 'audio')),
  duration    FLOAT,
  status      TEXT NOT NULL DEFAULT 'pending'
              CHECK (status IN ('pending', 'processing', 'processed', 'failed')),
  error_msg   TEXT,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Video shots detected within a footage file
CREATE TABLE shots (
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  media_file_id     UUID NOT NULL REFERENCES media_files(id) ON DELETE CASCADE,
  start_time        FLOAT NOT NULL,
  end_time          FLOAT NOT NULL,
  thumbnail_path    TEXT,
  scene_description TEXT,
  visual_embedding  vector(512),   -- CLIP ViT-B/32
  created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ON shots USING ivfflat (visual_embedding vector_cosine_ops);

-- Speech segments from ASR
CREATE TABLE narration_segments (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  media_file_id UUID NOT NULL REFERENCES media_files(id) ON DELETE CASCADE,
  start_time    FLOAT NOT NULL,
  end_time      FLOAT NOT NULL,
  text          TEXT NOT NULL,
  embedding     vector(1536),  -- text-embedding-3-small
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ON narration_segments USING ivfflat (embedding vector_cosine_ops);

-- Actor profiles
CREATE TABLE actors (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name       TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Actor detections per shot (M5)
CREATE TABLE shot_actors (
  shot_id    UUID NOT NULL REFERENCES shots(id) ON DELETE CASCADE,
  actor_id   UUID NOT NULL REFERENCES actors(id) ON DELETE CASCADE,
  confidence FLOAT NOT NULL,
  PRIMARY KEY (shot_id, actor_id)
);
```

## Key Design Decisions

### Background Processing
Tasks (ingestion, shot detection, thumbnail extraction, ASR, embedding) run as FastAPI `BackgroundTasks` in M1–M2. Upgrade path to **Celery + Redis** documented for M6 when task queuing/retries become necessary.

### File Storage
Local filesystem under `UPLOAD_DIR` (default: `./uploads/`). Organized as:
```
uploads/
  <media_file_id>/
    original.<ext>
    thumbnails/
      <shot_id>.jpg
```
Cloud storage (S3/Azure Blob) is a future enhancement — abstract behind a `storage.py` service from the start.

### Embedding Strategy (M4+)
- Visual: CLIP `ViT-B/32` → 512-dim vectors stored in `shots.visual_embedding`
- Text (narration): OpenAI `text-embedding-3-small` → 1536-dim vectors stored in `narration_segments.embedding`
- Retrieval: cosine similarity via pgvector. Weighted combination of visual + speech + caption scores computed in Python.

### Error Handling
- All background tasks wrap processing in try/except; on failure set `media_files.status = 'failed'` and store traceback in `error_msg`
- API returns RFC 7807 problem details for errors (`{"title": ..., "detail": ..., "status": ...}`)
