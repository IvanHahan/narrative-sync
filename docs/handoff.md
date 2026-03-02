# Handoff

## Last Session Summary
First session — project kickstarted from scratch. Design doc (`DESIGN_FIRST.md`) analyzed; tech decisions locked (React web, PostgreSQL+pgvector, OpenAI Whisper API). All process governance docs created and repo fully scaffolded with working FastAPI backend, React frontend, and Docker Compose environment.

## Active Branch
`main` (initial setup — no feature branches yet)

## Completed This Session
- T-001: Repo scaffold, pyproject.toml, Docker Compose, .env.example, README
- T-002: Database schema + Alembic migrations (media_files, shots, narration_segments, actors, shot_actors)
- T-003: Media upload endpoint + status polling
- T-004: Shot detection service (PySceneDetect)
- T-005: Thumbnail extraction service (FFmpeg)
- T-006: Shots API endpoints

## In Progress (carry over)
None

## Blockers
None

## Next Recommended Task
T-007 — ASR service (OpenAI Whisper API). Start in `backend/app/services/asr.py`, wire up to `POST /api/media/transcribe` or auto-trigger after ingestion.

## Environment Notes
- Requires `docker` + `docker compose` v2
- Requires system `ffmpeg` inside the backend Docker image (Dockerfile installs it)
- `OPENAI_API_KEY` must be set in `.env` for ASR (T-007+)
- `conda activate ml` not relevant here — project uses `uv` inside Docker

## Open Decisions
- Background task runner: currently FastAPI `BackgroundTasks`. Upgrade to Celery+Redis when M6 work starts (see `docs/design.md`)
- AAF export: deferred to post-MVP. FCPXML is primary target.
- Deployment: local-first for MVP. Cloud deployment design not started.
