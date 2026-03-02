# Scope

## Problem
Professional video editors spend significant time manually matching B-roll footage to narration. There is no tool that semantically understands narration content and automatically suggests relevant footage clips.

## Solution
narrative-sync ingests narration videos and source footage libraries, uses multimodal embeddings (speech + visual + captions + actor identity) to rank footage candidates per narration segment, and exports a non-destructive timeline (FCPXML/AAF) ready for professional NLEs.

## Target Users
- Documentary editors
- Corporate video producers
- Content creators working with large stock / archival footage libraries

## Success Metrics
- A narration video + footage library can be fully processed (ingested, segmented, embedded) without manual intervention
- Semantic retrieval returns at least one relevant shot in top-3 candidates for >80% of narration segments (evaluated on a held-out test set)
- Actor detection recall >85% on enrolled actors
- FCPXML export opens without errors in Final Cut Pro, DaVinci Resolve, and Adobe Premiere
- Full pipeline (upload → export) completable by a non-technical user in under 30 minutes

## Out of Scope (MVP)
- Direct MP4 rendered export
- Real-time collaboration / multi-user
- Cloud hosting (local-first MVP)
- Transitions and effects in exported timeline
- Any video platform integrations (YouTube, Vimeo, etc.)

## Tech Decisions (locked)
| Decision | Choice | Rationale |
|---|---|---|
| Frontend | React (web) | Easy to share/deploy, backend handles file I/O |
| Database | PostgreSQL + pgvector | Vector similarity search, production-ready |
| ASR | OpenAI Whisper API | No local GPU required, fast, accurate |
| Visual embeddings | CLIP (ViT-B/32) | Strong zero-shot image-text alignment |
| Face recognition | ArcFace + YOLOv8 | State-of-the-art FR pipeline |
| Shot detection | PySceneDetect | Pure Python, handles cuts + transitions |
| Export | FCPXML (primary), AAF (future) | Broadest NLE compatibility |
| Package manager | uv | Fast, deterministic |
| Background tasks | FastAPI BackgroundTasks → Celery (M6+) | Simple now, scalable later |
