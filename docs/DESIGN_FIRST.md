# Semantic Video Composition App — Project Plan

## 1. Overview
**Objective:** Build a tool that automatically maps narration video to source footage and media using semantic embeddings, actor recognition, and scene understanding, producing XML/AAF timelines for professional editors.

**Goals:**
- Reduce manual B-roll matching.
- Enable actor-specific retrieval.
- Support multimodal content (visual + speech + captions).
- Provide metadata editing and timeline preview.
- Export non-destructive XML/AAF for NLEs.

---

## 2. Milestones

### Milestone 1 — Project Setup
- Define project architecture.
- Set up repository, backend, and frontend scaffolding.
- Establish database schema for media, shots, actors, narration segments.

### Milestone 2 — Media Ingestion & Shot Segmentation
- Implement media upload module.
- Integrate shot detection (hard cuts + gradual transitions).
- Store shot metadata (start/end times, thumbnails).

### Milestone 3 — Speech Processing
- ASR for narration and footage with speech.
- Segment transcripts with timestamps.
- Generate speech embeddings per segment.

### Milestone 4 — Visual & Scene Processing
- Extract keyframes from each shot.
- Compute visual embeddings (CLIP or equivalent).
- Optional scene caption generation.
- Action recognition for dynamic scenes.

### Milestone 5 — Actor Recognition
- UI for actor profile creation with reference images.
- Face detection and embedding extraction on footage.
- Actor matching to shots; store detected actors per shot.
- Confidence scoring and manual correction interface.

### Milestone 6 — Semantic Retrieval Engine
- Embed narration segments.
- Compute similarity with candidate shots (weighted speech + visual + caption + actor).
- Generate top-k candidate shots for each narration segment.

### Milestone 7 — Metadata Editing UI
- Media library panel with shot thumbnails and metadata.
- Actor panel for enrollment and corrections.
- Candidate panel for reviewing suggested shots per narration block.
- Timeline panel showing narration and assigned clips.
- Drag-and-drop assignment, in/out trimming.

### Milestone 8 — Track Type Management
- Support track types: overlay, example, mixed.
- Assign per shot during retrieval or manually.
- Handle audio ducking and overlay behavior in timeline.

### Milestone 9 — Timeline Assembly & Export
- Generate FCPXML / AAF based on mapped shots and in/out points.
- Include track type and audio adjustments.
- Ensure timeline is compatible with Premiere, DaVinci, and Final Cut.

### Milestone 10 — MVP Testing & Iteration
- Test full pipeline with sample narration + footage.
- Evaluate actor recognition accuracy.
- Validate semantic retrieval relevance.
- Collect user feedback on UI and workflow.

---

## 3. Technology Stack

- **Backend:** Python + FastAPI
- **Database:** PostgreSQL or SQLite (metadata and embeddings)
- **ASR:** Whisper / Azure Speech / OpenAI audio models
- **Visual Embeddings:** CLIP / BLIP2
- **Actor Recognition:** ArcFace / FaceNet + YOLOv8 face detection
- **Action Recognition:** VideoMAE / TimeSformer
- **Frontend/UI:** React or Electron
- **Export:** FCPXML / AAF library for timeline generation

---

## 4. Data Model

### Footage Chunk
- shot_id, start_time, end_time
- visual_embedding, caption_embedding
- speech_segments: start_time, end_time, text, embedding
- actors_present: list
- scene_description

### Narration Segment
- segment_id, start_time, end_time
- text, embedding
- matched_shots: shot_id, in_trim, out_trim, track_type, volume_adjust

### Actor Profile
- actor_id, name
- reference_images
- embeddings

---

## 5. User Workflow

1. Upload narration video.
2. Upload source footage and optional images/audio clips.
3. Create actor profiles with reference images.
4. System segments footage, extracts embeddings, detects actors, generates captions.
5. User reviews/corrects metadata for shots (actors, captions, dialogue).
6. System generates candidate shots for narration segments.
7. User approves or replaces shots, adjusts in/out points and track type.
8. Preview timeline with narration + B-roll overlays.
9. Export FCPXML / AAF for professional editing.

---

## 6. Timeline & Deliverables

| Phase | Duration | Deliverables |
|-------|---------|-------------|
| Setup & Architecture | 2 weeks | Repo, database, basic UI scaffolding |
| Media Ingestion & Shot Segmentation | 2 weeks | Upload, shot detection, thumbnails |
| Speech Processing | 2 weeks | ASR + speech embeddings |
| Visual & Scene Processing | 3 weeks | Keyframes, embeddings, captions, action recognition |
| Actor Recognition | 2 weeks | Actor UI, detection, embedding, mapping |
| Semantic Retrieval Engine | 3 weeks | Embedding similarity, candidate ranking |
| Metadata Editing & Timeline UI | 4 weeks | Library, timeline, drag-drop assignment |
| Track Type & Audio Handling | 2 weeks | Overlay/example/mixed, ducking |
| Timeline Export | 2 weeks | FCPXML / AAF generation |
| Testing & Iteration | 3 weeks | MVP validation, bug fixes, UX adjustments |

---

## 7. MVP Scope

- Upload narration + footage
- Shot segmentation + embedding extraction
- Actor enrollment + detection
- Automatic candidate retrieval
- Metadata correction UI
- Timeline preview
- Track type management (overlay / example / mixed)
- XML/AAF export for NLEs

---

## 8. Future Enhancements

- Full automation with minimal manual approval
- Multi-actor context reasoning
- Scene emotion/pose embedding
- Incremental learning from user corrections
- Direct rendered export (MP4) for short-form platforms
- Advanced timeline editing features (transitions, effects)