# Tracker

## Status Key
`not-started` | `in-progress` | `done` | `blocked`

---

## Milestone 1 — Project Setup

### T-001 — Repo scaffold & tooling
**Status:** `done` ✅
**Description:** Create directory structure, pyproject.toml, Docker Compose, .env.example, README.
**Acceptance Criteria:**
1. `docker compose up` starts postgres + backend + frontend without errors
2. `GET /health` returns `{"status": "ok"}`
3. `uv sync` installs all backend dependencies cleanly
4. `npm install && npm run dev` starts the frontend dev server

---

### T-002 — Database schema & migrations
**Status:** `done` ✅
**Description:** Define SQLAlchemy models and Alembic migrations for core entities.
**Models:** `media_files`, `shots`, `narration_segments`, `actors`, `shot_actors`
**Acceptance Criteria:**
1. `alembic upgrade head` runs without errors on a fresh PostgreSQL instance
2. All tables exist with correct columns and foreign keys
3. pgvector extension enabled; `shots.visual_embedding` is `vector(512)`, `narration_segments.embedding` is `vector(1536)`
4. Models have proper `__repr__` and are importable from `app.models`

---

## Milestone 2 — Media Ingestion & Shot Segmentation

### T-003 — Media upload endpoint
**Status:** `done` ✅
**Description:** `POST /api/media/upload` — accept multipart file, save to disk, create DB record, enqueue background ingestion.
**Acceptance Criteria:**
1. Upload a valid MP4 → response `201` with `{"media_file_id": "<uuid>", "status": "pending"}`
2. File saved to `UPLOAD_DIR/<media_file_id>/original.<ext>`
3. DB record created in `media_files` with correct `file_type` (`narration` or `footage`)
4. `GET /api/media/<id>/status` returns current processing status

---

### T-004 — Shot detection service
**Status:** `done` ✅
**Description:** Background task that runs PySceneDetect on an uploaded footage file and writes shot records to DB.
**Acceptance Criteria:**
1. Given a 60-second test MP4 with 5 clear cuts, detects ≥4 shots
2. Each shot record has valid `start_time`, `end_time` (seconds, float)
3. Background task updates `media_files.status` to `processed` on completion, `failed` on error
4. Errors are logged with traceback (do not silently swallow)

---

### T-005 — Thumbnail extraction service
**Status:** `done` ✅
**Description:** For each detected shot, extract a keyframe at the midpoint using FFmpeg.
**Acceptance Criteria:**
1. Each shot record gets a non-null `thumbnail_path` pointing to an existing JPEG file
2. JPEG is ≥1px and opens without error (validate with Pillow)
3. Thumbnails stored at `UPLOAD_DIR/<media_file_id>/thumbnails/<shot_id>.jpg`

---

### T-006 — Shots API
**Status:** `done` ✅
**Description:** REST endpoints for listing and updating shots.
**Endpoints:** `GET /api/shots`, `GET /api/shots/<id>`, `PATCH /api/shots/<id>`
**Acceptance Criteria:**
1. `GET /api/shots?media_file_id=<id>` returns paginated shot list with thumbnail URLs
2. `PATCH /api/shots/<id>` updates `scene_description` and returns updated record
3. 404 returned for unknown IDs
4. Response schemas validated by Pydantic

---

## Milestone 3 — Speech Processing

### T-007 — ASR service (Whisper API)
**Status:** `done` ✅
**Description:** Transcribe narration video using OpenAI Whisper API, store timestamped segments.
**Acceptance Criteria:**
1. ✅ Given narration video, produces `narration_segments` records with `text`, `start_time`, `end_time`
2. ✅ Each segment's word-level timestamps are stored
3. ✅ `OPENAI_API_KEY` not logged

---

## Backlog (future milestones)

- T-008 — CLIP visual embeddings per shot
- T-009 — Actor profile UI + enrollment
- T-010 — Face detection + actor matching
- T-011 — Semantic retrieval engine
- T-012 — Metadata editing UI (library + timeline)
- T-013 — Track type management (overlay/example/mixed)
- T-014 — FCPXML export
