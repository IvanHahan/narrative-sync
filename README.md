# narrative-sync

Semantic video composition tool — automatically maps narration to source footage using multimodal embeddings, actor recognition, and scene understanding. Exports FCPXML/AAF timelines for professional NLEs.

## Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11 + FastAPI + SQLAlchemy 2 (async) |
| Database | PostgreSQL 16 + pgvector |
| Shot Detection | PySceneDetect |
| Thumbnails | FFmpeg |
| ASR | OpenAI Whisper API |
| Visual Embeddings | CLIP ViT-B/32 (Milestone 4) |
| Actor Recognition | ArcFace + YOLOv8 (Milestone 5) |
| Frontend | React 18 + Vite + TypeScript + Tailwind CSS |
| Package Manager (Python) | uv |

## Quick Start

**Prerequisites:** Docker, Docker Compose v2, `ffmpeg` (bundled in backend image)

```bash
# 1. Clone and configure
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

## Development (without Docker)

### Backend

```bash
cd backend
cp ../.env.example .env   # edit as needed
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Tests

```bash
# Backend (requires a running test DB)
cd backend
uv run pytest --cov=app tests/

# Frontend
cd frontend
npm run test
```

### Linting

```bash
cd backend && uv run ruff check .
cd frontend && npm run lint
```

## Project Structure

```
backend/        FastAPI application
  app/
    api/routes/ HTTP route handlers
    core/       Config + DB engine
    models/     SQLAlchemy ORM models
    schemas/    Pydantic request/response schemas
    services/   Business logic (ingestion, shot detection, thumbnails)
    workers/    BackgroundTasks entry points
  alembic/      Database migrations
  tests/

frontend/       React + Vite SPA
  src/
    api/        Typed fetch API clients
    components/ Reusable UI components
    hooks/      Custom React hooks
    pages/      Route-level page components

docs/           Design, scope, tracker, methodology
docker-compose.yml
```

## Milestones

See [docs/tracker.md](docs/tracker.md) for current status.

| Milestone | Status |
|---|---|
| M1 — Project Setup & Scaffold | ✅ Done |
| M2 — Media Ingestion & Shot Segmentation | ✅ Done |
| M3 — Speech Processing (ASR) | 🔲 Next |
| M4 — Visual & Scene Processing | 🔲 Backlog |
| M5 — Actor Recognition | 🔲 Backlog |
| M6 — Semantic Retrieval Engine | 🔲 Backlog |
| M7 — Metadata Editing UI | 🔲 Backlog |
| M8 — Track Type Management | 🔲 Backlog |
| M9 — Timeline Export (FCPXML) | 🔲 Backlog |
| M10 — MVP Testing | 🔲 Backlog |

## License

MIT
