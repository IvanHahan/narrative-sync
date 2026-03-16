# narrative-sync — AI Agent Guide

This document provides essential context for AI coding agents working on the narrative-sync project.

---

## Project Overview

**narrative-sync** is a semantic video composition tool that automatically maps narration to source footage using multimodal embeddings, actor recognition, and scene understanding. It exports FCPXML/AAF timelines for professional NLEs (Final Cut Pro, DaVinci Resolve, Adobe Premiere).

**Problem:** Professional video editors spend significant time manually matching B-roll footage to narration. There is no tool that semantically understands narration content and automatically suggests relevant footage clips.

**Solution:** The system ingests narration videos and source footage libraries, uses multimodal embeddings (speech + visual + captions + actor identity) to rank footage candidates per narration segment, and exports a non-destructive timeline ready for professional NLEs.

---

## Technology Stack

| Layer | Technology |
|-------|------------|
| Backend | Python 3.11 + FastAPI + SQLAlchemy 2 (async) |
| Package Manager | `uv` (fast, deterministic) |
| Database | PostgreSQL 16 + pgvector |
| Shot Detection | PySceneDetect |
| Thumbnails | FFmpeg |
| ASR | OpenAI Whisper API (Milestone 3+) |
| Visual Embeddings | CLIP ViT-B/32 (Milestone 4+) |
| Actor Recognition | ArcFace + YOLOv8 (Milestone 5+) |
| Frontend | React 18 + Vite + TypeScript + Tailwind CSS |
| Testing | pytest (backend), vitest (frontend) |
| Linting | ruff (Python), ESLint (TypeScript) |

---

## Project Structure

```
backend/                    FastAPI application
  app/
    api/
      routes/               HTTP route handlers (health, media, shots)
      deps.py               FastAPI dependencies (DB session)
    core/                   Config + DB engine
      config.py             Pydantic Settings
      database.py           AsyncEngine, AsyncSession
    models/                 SQLAlchemy ORM models
      media_file.py
      shot.py
      narration_segment.py
      actor.py
    schemas/                Pydantic request/response schemas
      media.py
      shot.py
    services/               Business logic
      ingestion.py          Pipeline orchestration
      shot_detection.py     PySceneDetect wrapper
      thumbnail.py          FFmpeg keyframe extraction
      asr.py                (M3) OpenAI Whisper API client
      embedding.py          (M4) CLIP embedding service
    workers/                BackgroundTasks entry points
      tasks.py
  alembic/                  Database migrations
  tests/                    pytest test suite
  Dockerfile
  pyproject.toml

frontend/                   React + Vite SPA
  src/
    api/                    Typed fetch API clients
      client.ts             Base request wrapper
      media.ts              Media API calls
      shots.ts              Shots API calls
    components/             Reusable UI components
      ShotCard.tsx
      UploadZone.tsx
      StatusBadge.tsx
    pages/                  Route-level page components
      Upload.tsx            / — upload narration + footage
      Project.tsx           /projects/:id — media library
    hooks/                  Custom React hooks
      usePolling.ts         Poll endpoint until status changes
  vite.config.ts
  tsconfig.json
  package.json
  Dockerfile

docs/                       Design, scope, tracker, methodology
  design.md                 Architecture overview, data model, design decisions
  scope.md                  Problem, solution, success metrics, out-of-scope
  tracker.md                Task status and acceptance criteria
  methodology.md            SSOT for process gates and quality bars
  handoff.md                Session handoff context
  DESIGN_FIRST.md           Original project plan
```

---

## Quick Start (Development)

### Prerequisites
- Docker, Docker Compose v2
- `ffmpeg` (bundled in backend image)

### With Docker (Recommended)
```bash
# 1. Configure environment
cp .env.example .env
# Edit .env — set OPENAI_API_KEY if you want ASR (Milestone 3+)

# 2. Start everything
docker compose up --build

# 3. Verify
curl http://localhost:8000/health
# → {"status":"ok"}

# 4. Open the UI
open http://localhost:3000
```

### Without Docker

**Backend:**
```bash
cd backend
cp ../.env.example .env   # edit as needed
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

---

## Build and Test Commands

### Backend
```bash
cd backend

# Install dependencies
uv sync

# Run database migrations
uv run alembic upgrade head

# Run development server
uv run uvicorn app.main:app --reload

# Run tests (requires running test DB)
uv run pytest --cov=app tests/

# Run linting
uv run ruff check .

# Run type checking
uv run mypy .
```

### Frontend
```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev

# Run tests
npm run test

# Run linting
npm run lint

# Build for production
npm run build
```

---

## Code Style Guidelines

### Python (Backend)

**Tool:** ruff with configuration in `pyproject.toml`:
```toml
[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "N", "W", "UP"]
```

**Conventions:**
- Use `from __future__ import annotations` at the top of every file
- Type hints are required (Python 3.11+ syntax: `float | None`, `list[str]`)
- Use `Mapped[T]` from SQLAlchemy for model column definitions
- Use async/await patterns throughout (SQLAlchemy async, FastAPI async)
- Docstrings for all public functions and classes
- Log with `logging.getLogger(__name__)` — not print statements

**Example model:**
```python
from __future__ import annotations
import uuid
from sqlalchemy import String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class MediaFile(Base):
    __tablename__ = "media_files"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    filename: Mapped[str] = mapped_column(String(512), nullable=False)

    def __repr__(self) -> str:
        return f"<MediaFile id={self.id} filename={self.filename!r}>"
```

### TypeScript (Frontend)

**Tool:** ESLint + TypeScript strict mode

**Conventions:**
- Use functional components with hooks
- Type all props and function returns explicitly
- Use the `client` from `api/client.ts` for all API calls
- Prefer `clsx` + `tailwind-merge` for class name handling
- Components use PascalCase, hooks use camelCase starting with `use`

**Example component:**
```typescript
import { useState } from 'react'

interface Props {
  title: string
  onUpload: (file: File) => void
}

export default function UploadZone({ title, onUpload }: Props) {
  const [isDragging, setIsDragging] = useState(false)
  // ...
}
```

---

## Testing Instructions

### Backend Tests

**Framework:** pytest with pytest-asyncio

**Configuration in `pyproject.toml`:**
```toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

**Key files:**
- `backend/tests/conftest.py` — Fixtures for async DB setup and HTTP client
- `backend/tests/test_health.py` — Health endpoint tests
- `backend/tests/test_api.py` — API integration tests

**Requirements:**
- Tests require a running PostgreSQL test database
- Default test DB URL: `postgresql+asyncpg://narrative:narrative@localhost:5432/narrative_sync_test`
- Minimum coverage target: 70% for service layer

**Running tests:**
```bash
cd backend
uv run pytest --cov=app tests/
```

### Frontend Tests

**Framework:** vitest with @testing-library/react

**Key files:**
- `frontend/src/__tests__/setup.ts` — Test setup

**Running tests:**
```bash
cd frontend
npm run test
```

---

## Architecture Patterns

### Backend Architecture

```
HTTP Request → Route Handler → Service → Model → Database
                    ↓
            BackgroundTasks (workers/tasks.py)
```

**Route Handlers** (`api/routes/`):
- Validate input with Pydantic schemas
- Call services for business logic
- Return Pydantic response models
- Use dependency injection for DB sessions via `deps.DBSession`

**Services** (`services/`):
- Pure business logic, no HTTP-specific code
- Can be called from routes or background tasks
- Handle errors and logging

**Models** (`models/`):
- SQLAlchemy 2.0 declarative models
- Use `Mapped[T]` column definitions
- Define relationships with type hints

**Schemas** (`schemas/`):
- Pydantic v2 models for request/response validation
- Use `model_config = {"from_attributes": True}` for ORM compatibility

### Background Processing

Currently uses FastAPI `BackgroundTasks`. Tasks are defined in `workers/tasks.py` and services in `services/`. Upgrade path to Celery + Redis is documented for M6+ when task queuing/retries become necessary.

### Database

**Key tables:**
- `media_files` — Uploaded files (narration, footage, image, audio)
- `shots` — Video shots detected within footage
- `narration_segments` — ASR segments from narration
- `actors` — Actor profiles
- `shot_actors` — Many-to-many: actors detected in shots

**Migrations:** Alembic with async support. New migrations:
```bash
cd backend
uv run alembic revision --autogenerate -m "description"
uv run alembic upgrade head
```

---

## Security Considerations

- All secrets via environment variables (`.env`, never committed)
- `.env.example` documents all required variables without real values
- No hardcoded credentials anywhere in source
- `OPENAI_API_KEY` must never be logged
- API returns RFC 7807 problem details for errors: `{"title": ..., "detail": ..., "status": ...}`

**Required environment variables:**
```bash
DATABASE_URL=postgresql+asyncpg://narrative:narrative@localhost:5432/narrative_sync
UPLOAD_DIR=./uploads
OPENAI_API_KEY=sk-...  # Required for ASR (Milestone 3+)
DEBUG=false
```

---

## Development Workflow

The project follows a documented methodology in `docs/methodology.md` (SSOT).

### Session Workflow
1. Load context: `handoff.md` → `scope.md` → `design.md` → `tracker.md`
2. Emit **Opening Brief**
3. Pick the highest-priority `not-started` or `in-progress` task from `tracker.md`
4. Implement changes in small, verifiable increments
5. Run verification steps defined in the task's acceptance criteria
6. Update `tracker.md` task status
7. Emit **Closing Report** and update `handoff.md`

### Definition of Done
A task is **Done** when:
- [ ] Code written and all acceptance criteria verified
- [ ] Tests added (unit where pure logic, integration where I/O is involved)
- [ ] No new linting errors (`ruff check`, `tsc --noEmit`)
- [ ] `docker compose up` still healthy
- [ ] `tracker.md` status set to `done`
- [ ] `handoff.md` updated

### Branching
- `main` — stable, deployable
- `dev` — active development branch
- Feature branches: `feature/<task-id>-<short-description>`

---

## File Storage

Local filesystem under `UPLOAD_DIR` (default: `./uploads/`). Organized as:
```
uploads/
  <media_file_id>/
    original.<ext>
    thumbnails/
      <shot_id>.jpg
```

Cloud storage (S3/Azure Blob) is a future enhancement — abstract behind a `storage.py` service from the start.

---

## Error Handling

- All background tasks wrap processing in try/except
- On failure, set `media_files.status = 'failed'` and store traceback in `error_msg`
- API returns RFC 7807 problem details for errors
- Non-fatal errors (like thumbnail extraction failure) are logged but don't stop processing

---

## Key Dependencies

### Backend
- FastAPI, uvicorn — Web framework
- SQLAlchemy 2.0 (asyncio), asyncpg, alembic — Database
- pydantic, pydantic-settings — Validation and config
- python-multipart, aiofiles — File handling
- scenedetect — Shot detection
- ffmpeg-python, pillow — Media processing
- openai — ASR (Whisper API)
- pgvector — Vector similarity search

### Frontend
- react, react-dom, react-router-dom — Core React
- @tanstack/react-query — Data fetching
- tailwindcss, clsx, tailwind-merge — Styling
- vitest, @testing-library/react — Testing

---

## Troubleshooting

### Migration issues
```bash
cd backend
uv run alembic downgrade -1  # Roll back
# Fix the migration
uv run alembic upgrade head   # Re-apply
```

### Docker issues
```bash
docker compose logs <service>  # Check logs
docker compose down -v         # Full reset (loses data)
```

### Embedding dimension issues
If embeddings have wrong dimensions, wipe the affected tables and re-process:
```sql
TRUNCATE shots, narration_segments CASCADE;
```

---

## Documentation References

- `docs/design.md` — Architecture overview, data model, design decisions
- `docs/scope.md` — Problem definition, success metrics, out-of-scope items
- `docs/tracker.md` — Task status, acceptance criteria
- `docs/methodology.md` — Process gates, quality bars, templates
- `docs/handoff.md` — Session handoff context
- `docs/DESIGN_FIRST.md` — Original project plan
- `.github/copilot-instructions.md` — Detailed agent instructions

---

## Milestone Status

| Milestone | Status |
|-----------|--------|
| M1 — Project Setup & Scaffold | ✅ Done |
| M2 — Media Ingestion & Shot Segmentation | ✅ Done |
| M3 — Speech Processing (ASR) | 🔲 Next (T-007) |
| M4 — Visual & Scene Processing | 🔲 Backlog |
| M5 — Actor Recognition | 🔲 Backlog |
| M6 — Semantic Retrieval Engine | 🔲 Backlog |
| M7 — Metadata Editing UI | 🔲 Backlog |
| M8 — Track Type Management | 🔲 Backlog |
| M9 — Timeline Export (FCPXML) | 🔲 Backlog |
| M10 — MVP Testing | 🔲 Backlog |

See `docs/tracker.md` for detailed task status.

---

## License

MIT
