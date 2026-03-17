# Local Pipeline Plan

## Overview

A standalone, filesystem-based pipeline for debugging and tuning the core narrative-sync algorithm. This pipeline operates independently of the web application (no FastAPI, no PostgreSQL, no React UI) to enable rapid iteration on algorithmic components.

**Goal:** Enable researchers/developers to run the full narrative→footage matching pipeline locally with minimal setup and fast feedback loops.

**Philosophy:** Start small, build incrementally. Each phase should be independently useful and testable.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    Local Pipeline Architecture (Multimodal)                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────────────┐         ┌──────────────────┐                         │
│  │  Narration Video │         │  Footage Videos  │                         │
│  └────────┬─────────┘         └────────┬─────────┘                         │
│           │                            │                                    │
│           ▼                            ▼                                    │
│  ┌──────────────────┐         ┌──────────────────┐                         │
│  │ Extract Audio    │         │ Detect Shots     │                         │
│  └────────┬─────────┘         └────────┬─────────┘                         │
│           │                            │                                    │
│           ▼                            ▼                                    │
│  ┌──────────────────┐         ┌──────────────────┐                         │
│  │ Transcribe (ASR) │         │ Extract Clips    │                         │
│  └────────┬─────────┘         └────────┬─────────┘                         │
│           │                            │                                    │
│           ▼                            ▼                                    │
│  ┌──────────────────┐         ┌──────────────────┐                         │
│  │ Text Embedding   │         │ Video Embedding  │                         │
│  │ (Gemini)         │         │ (Gemini)         │                         │
│  └────────┬─────────┘         └────────┬─────────┘                         │
│           │                            │                                    │
│           └────────────┬───────────────┘                                    │
│                        ▼                                                    │
│           ┌──────────────────────────┐                                      │
│           │  Same Embedding Space    │                                      │
│           │  (3072-dim vectors)      │                                      │
│           └────────────┬─────────────┘                                      │
│                        ▼                                                    │
│           ┌──────────────────────────┐                                      │
│           │  Cosine Similarity Match │                                      │
│           └────────────┬─────────────┘                                      │
│                        ▼                                                    │
│           ┌──────────────────────────┐                                      │
│           │  Export FCPXML Timeline  │                                      │
│           └──────────────────────────┘                                      │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Design Principles

1. **Filesystem as Database**: All intermediate and final outputs are JSON/NPZ files on disk
2. **Idempotent Stages**: Each phase can be re-run safely; it skips already-computed outputs
3. **Reusable Components**: Extract common logic from `backend/app/services/` into `pipeline/core/`
4. **Clear Interfaces**: Each stage has well-defined input/output contracts
5. **CLI-First**: Primary interface is a command-line script; Python API secondary
6. **Multimodal by Design**: Both text and video share the same embedding space (Gemini)

---

## Video Encoding Strategy

### Decision: Video Clip Embeddings with Gemini

**Approach:** Extract actual video clips for each shot → encode using Gemini Embedding 2 multimodal model.

**Key Change from Previous Plan:**
- **OLD**: Single thumbnail per shot + CLIP embeddings (512-dim)
- **NEW**: Video clip per shot + Gemini embeddings (3072-dim)

**Justification:**

| Strategy | Pros | Cons | Verdict |
|----------|------|------|---------|
| **Video Clips + Gemini (chosen)** | Native motion understanding, same model for text+video, better semantic alignment | Requires video extraction, higher storage temporarily | ✅ **All Phases** |
| Single Keyframe + CLIP | Fast, simple | Misses motion, different embedding space from text | ❌ Replaced |
| Multi-Frame (3-5 frames) | Captures visual diversity | Complex aggregation, still needs separate text model | ❌ Overcomplicated |

**Why Gemini Embedding 2:**
- Single model encodes both video clips and text in the same 3072-dim space
- Enables direct cosine similarity comparison between narration text and footage shots
- Native video understanding (not just frame-by-frame)
- State-of-the-art multimodal performance

**Storage Strategy:**
- Video clips are extracted temporarily for embedding generation
- After embedding, clips can be deleted to save space (keep only embeddings + metadata)
- Configurable retention policy in CLI

---

## Asset Descriptions (Optional)

Users can provide optional text descriptions for footage and image assets to improve embedding accuracy. These descriptions are provided in a separate YAML file and combined with visual content during multimodal embedding.

### Description File Format

```yaml
# assets_descriptions.yaml
assets:
  broll_a.mp4: "Aerial drone footage of mountains at sunset, golden hour lighting"
  interview_john.mp4: "Close-up interview with John, soft natural lighting, office background"
  establishing_shot.mp4: "Wide establishing shot of city skyline, blue hour"
  hero_image.jpg: "Product hero shot on white background, studio lighting"
```

**Key Points:**
- Asset matching uses filename (basename) as the key
- Descriptions are optional — if not provided, the field is omitted/null
- All shots from the same footage video **inherit** the asset-level description
- Wildcard patterns for matching multiple files: *considered for future versions*

### How Descriptions Are Used

**Phase 2 (Shot Detection):**
- Load descriptions from YAML if `--descriptions` flag is provided
- Store description in `shots.json` metadata at the source level
- Each shot inherits the asset description from its parent footage

**Phase 3 (Multimodal Embeddings):**
- When encoding video clips, combine visual content with text description
- Gemini supports multimodal inputs — both video and text context are passed together
- The description provides semantic context beyond pure visual content

```python
# Embed video clip WITH description context
result = genai.embed_content(
    model="models/gemini-embedding-exp-03-07",
    content=[
        {
            "mime_type": "video/mp4",
            "data": video_data
        },
        f"Description: {asset_description}"  # Text context
    ],
    task_type="RETRIEVAL_DOCUMENT"
)
```

**Benefits:**
- Helps the embedding model understand semantic context (e.g., "aerial drone" vs just pixels)
- Improves matching for footage where visual content alone is ambiguous
- Allows users to add production notes, location info, or content tags

---

## Directory Structure

```
pipeline/                       # New top-level directory
├── pyproject.toml              # Separate package: "narrative-sync-pipeline"
├── README.md                   # Quick start guide
├── pipeline/                   # Main package
│   ├── __init__.py
│   ├── cli.py                  # Command-line interface (Typer or argparse)
│   ├── config.py               # Pipeline configuration (Pydantic)
│   ├── core/                   # Reusable components (extracted from backend)
│   │   ├── __init__.py
│   │   ├── audio.py            # Audio extraction (FFmpeg wrapper)
│   │   ├── asr.py              # ASR transcription (OpenAI Whisper)
│   │   ├── shots.py            # Shot detection (PySceneDetect)
│   │   ├── video_clips.py      # Video clip extraction (NEW)
│   │   ├── embeddings.py       # Gemini multimodal embeddings (UPDATED)
│   │   ├── actors.py           # Face detection/recognition
│   │   └── media.py            # Media file utilities (duration, etc.)
│   ├── stages/                 # Pipeline stages (orchestration)
│   │   ├── __init__.py
│   │   ├── base.py             # Base stage class
│   │   ├── s1_transcribe.py    # Phase 1: Audio extraction + ASR (narration only)
│   │   ├── s2_detect_shots.py  # Phase 2: Shot detection + clip extraction
│   │   ├── s3_embed.py         # Phase 3: Multimodal embeddings (text + video)
│   │   ├── s4_recognize.py     # Phase 4: Actor recognition
│   │   ├── s5_match.py         # Phase 5: Semantic matching (cosine similarity)
│   │   └── s6_export.py        # Phase 6: Timeline export
│   ├── models/                 # Pydantic models (filesystem-native)
│   │   ├── __init__.py
│   │   ├── source.py           # Source video metadata
│   │   ├── transcript.py       # Transcription output
│   │   ├── shot.py             # Shot boundaries + clip paths
│   │   └── match.py            # Match results
│   └── io/                     # I/O utilities
│       ├── __init__.py
│       ├── storage.py          # Filesystem storage abstraction
│       └── serialization.py    # JSON/NPZ serialization
├── scripts/                    # Convenience scripts
│   ├── run_pipeline.py         # Full pipeline runner
│   └── run_phase1.py           # Phase 1 only (for testing)
└── tests/                      # Pipeline-specific tests
    ├── conftest.py
    ├── test_audio.py
    ├── test_asr.py
    └── test_pipeline.py
```

---

## Data Models (Filesystem-Native)

### Phase 1 Output: `transcript.json`

```json
{
  "source_id": "narration_001",
  "source_path": "/path/to/narration.mp4",
  "audio_path": "/output/narration_001/audio.wav",
  "duration_seconds": 245.5,
  "language": "en",
  "segments": [
    {
      "id": "seg_001",
      "start_time": 0.0,
      "end_time": 5.2,
      "text": "Welcome to our documentary about...",
      "word_timestamps": [
        {"word": "Welcome", "start": 0.0, "end": 0.4},
        {"word": "to", "start": 0.4, "end": 0.5}
      ]
    }
  ],
  "metadata": {
    "asr_model": "whisper-1",
    "processed_at": "2024-03-17T14:30:00Z"
  }
}
```

**Note:** Only narration videos are transcribed. Footage videos are NOT processed through ASR.

### Phase 2 Output: `shots.json` (per footage file)

```json
{
  "source_id": "footage_001",
  "source_path": "/path/to/footage.mp4",
  "description": "Aerial drone footage of mountains at sunset, golden hour lighting",
  "duration_seconds": 120.0,
  "shots": [
    {
      "id": "shot_001",
      "start_time": 0.0,
      "end_time": 5.3,
      "video_clip_path": "/output/footage_001/clips/shot_001.mp4",
      "thumbnail_path": "/output/footage_001/thumbnails/shot_001.jpg"
    },
    {
      "id": "shot_002",
      "start_time": 5.3,
      "end_time": 12.1,
      "video_clip_path": "/output/footage_001/clips/shot_002.mp4",
      "thumbnail_path": "/output/footage_001/thumbnails/shot_002.jpg"
    }
  ],
  "metadata": {
    "detector": "ContentDetector",
    "threshold": 27.0,
    "processed_at": "2024-03-17T14:31:00Z"
  }
}
```

**Key Changes:**
- Added `video_clip_path` for each shot (actual video segment, not just thumbnail)
- Clips are used for Gemini video embedding
- Thumbnails retained for UI/debugging purposes

### Output Directory Structure

```
output/
├── config.yaml                 # Pipeline configuration used for this run
├── narration/
│   ├── audio.wav               # Extracted audio
│   └── transcript.json         # ASR output
├── footage/
│   ├── broll_a/
│   │   ├── shots.json          # Shot boundaries + clip paths
│   │   ├── clips/              # Shot video clips (temporary, for embedding)
│   │   │   ├── shot_001.mp4
│   │   │   └── shot_002.mp4
│   │   ├── thumbnails/         # Shot thumbnails (for UI/debug)
│   │   │   ├── shot_001.jpg
│   │   │   └── shot_002.jpg
│   │   └── embeddings.npz      # Video embeddings per shot (Phase 3)
│   └── broll_b/
│       └── ...
├── narration_embeddings.npz    # Text embeddings per transcript segment (Phase 3)
└── matches.json                # Final matches (Phase 5)
```

### Phase 3 Output: `embeddings.npz`

Both text and video embeddings stored as NumPy arrays:

```python
# embeddings.npz structure
{
    # Narration text embeddings (from transcript segments)
    "narration/seg_001": np.array([...]),  # 3072-dim
    "narration/seg_002": np.array([...]),
    
    # Footage video embeddings (from shot clips)
    "footage/broll_a/shot_001": np.array([...]),  # 3072-dim
    "footage/broll_a/shot_002": np.array([...]),
    "footage/broll_b/shot_001": np.array([...]),
    
    # Metadata
    "_metadata": {
        "model": "gemini-embedding-exp-03-07",
        "dimension": 3072,
        "content_type": "multimodal",  # both text and video
        "processed_at": "2024-03-17T14:32:00Z"
    }
}
```

---

## Implementation Phases

### Phase 1: Audio Extraction + ASR (Narration Only)

**Goal:** Transcribe the narration video only. Footage videos are NOT transcribed.

**Deliverables:**
1. `pipeline/core/audio.py` - Audio extraction from video
2. `pipeline/core/asr.py` - OpenAI Whisper transcription
3. `pipeline/stages/s1_transcribe.py` - Stage orchestration
4. `pipeline/models/transcript.py` - Pydantic models
5. `pipeline/cli.py` - CLI entry point for Phase 1

**CLI Interface:**

```bash
# Transcribe narration only
python -m pipeline transcribe-narration \
  --input /path/to/narration.mp4 \
  --output ./output/narration/

# Or process a batch of narration files
python -m pipeline transcribe-narration-batch \
  --manifest ./narrations.json \
  --output ./output/
```

**Inputs:**
- Narration video file with audio track
- OpenAI API key (via `OPENAI_API_KEY` env var or `--api-key`)

**Outputs:**
- `audio.wav` - Extracted audio (16kHz mono WAV for Whisper)
- `transcript.json` - Structured transcription with word timestamps

**Key Design Decisions:**
1. **Narration Only:** ONLY narration videos are transcribed, not footage
2. **Audio Format:** Extract to 16kHz mono WAV (Whisper's optimal input)
3. **FFmpeg Wrapper:** Use `ffmpeg-python` library (already in backend deps)
4. **ASR Client:** Use `openai` Python SDK directly (simpler than backend's async)
5. **Error Handling:** Fail fast with clear error messages; log to stderr
6. **Caching:** Skip if `transcript.json` already exists (unless `--force`)

**Code Reuse Strategy:**
- Extract core logic from `backend/app/services/asr.py` into sync version
- Keep `transcribe_media()` signature similar but remove DB dependency
- Use same Pydantic-like models but filesystem-native

**Success Criteria:**
- [ ] Can transcribe a 60s narration video in < 30 seconds
- [ ] Word-level timestamps are accurate (±0.1s)
- [ ] CLI exits with code 0 on success, non-zero on failure
- [ ] Output JSON is valid and follows schema
- [ ] Running again with same input skips re-processing (idempotent)

---

### Phase 2: Shot Detection + Video Clip Extraction

**Goal:** Detect shot boundaries in footage videos and extract actual video clips (not just thumbnails). Optionally load and store asset descriptions.

**Deliverables:**
1. `pipeline/core/shots.py` - Shot detection (extracted from backend)
2. `pipeline/core/video_clips.py` - Video clip extraction (NEW)
3. `pipeline/core/thumbnails.py` - Thumbnail extraction (for UI/debug)
4. `pipeline/core/descriptions.py` - Asset description loading from YAML (NEW)
5. `pipeline/stages/s2_detect_shots.py` - Stage orchestration
6. `pipeline/models/shot.py` - Shot data models (updated with clip paths and description)

**CLI Interface:**

```bash
# Detect shots in footage + extract clips
python -m pipeline detect-shots \
  --input /path/to/footage.mp4 \
  --output ./output/footage/ \
  --extract-clips  # Required flag to extract video segments

# With asset descriptions
python -m pipeline detect-shots \
  --input ./footage/ \
  --output ./output/footage/ \
  --extract-clips \
  --descriptions ./assets_descriptions.yaml

# With custom threshold
python -m pipeline detect-shots \
  --input /path/to/footage.mp4 \
  --output ./output/footage/ \
  --extract-clips \
  --threshold 30.0

# Clean up clips after embedding (to save space)
python -m pipeline detect-shots \
  --input /path/to/footage.mp4 \
  --output ./output/footage/ \
  --extract-clips \
  --cleanup-clips  # Delete clips after embedding phase
```

**Inputs:**
- Video file(s)
- (Optional) Detection threshold
- `--extract-clips` flag (required to enable clip extraction)

**Outputs:**
- `shots.json` - Shot boundaries, clip paths, and metadata
- `clips/*.mp4` - Video segment for each shot (temporary)
- `thumbnails/*.jpg` - Keyframe at midpoint of each shot (for UI)

**Key Design Decisions:**
1. **Detector:** PySceneDetect `ContentDetector` (same as backend)
2. **Video Clip Extraction:** Use FFmpeg to extract segments between shot boundaries
3. **Clip Format:** MP4 (H.264) for compatibility with Gemini API
4. **Thumbnail:** Midpoint of each shot using FFmpeg (for debugging/UI)
5. **Parallel Processing:** Use `multiprocessing` for multiple footage files
6. **Cleanup Option:** Allow deleting clips after embedding to save disk space
7. **Description Inheritance:** All shots from the same footage video share the asset-level description

**Video Clip Extraction:**
```python
# Example FFmpeg command for clip extraction
ffmpeg -i input.mp4 -ss 00:00:05.3 -to 00:00:12.1 \
  -c:v libx264 -crf 23 -preset fast \
  -c:a aac -b:a 128k \
  shot_002.mp4
```

**Code Reuse Strategy:**
- Extract `detect_shots()` from `backend/app/services/shot_detection.py`
- Extract `extract_shot_thumbnail()` from `backend/app/services/thumbnail.py`
- Create new `extract_video_clip()` function
- Remove DB dependencies, return pure data structures

**Success Criteria:**
- [ ] Detects ≥90% of hard cuts in test footage
- [ ] Video clips are valid MP4s and playable
- [ ] Shot count is reasonable (not 1000 shots for a 30s clip)
- [ ] Stage is idempotent (re-run skips existing outputs)
- [ ] Thumbnails are valid JPEGs and viewable

---

### Phase 3: Multimodal Embeddings (Gemini)

**Goal:** Generate embeddings for both narration text and footage video clips using Gemini Embedding 2 in the same embedding space. Video embeddings incorporate optional asset descriptions for improved semantic context.

**Deliverables:**
1. `pipeline/core/embeddings.py` - Gemini multimodal embedding service (NEW)
2. `pipeline/stages/s3_embed.py` - Embedding stage (updated)
3. Efficient batch processing for video and text embeddings
4. Rate limiting and retry logic for Gemini API

**CLI Interface:**

```bash
# Generate embeddings for all processed content (text + video)
python -m pipeline embed \
  --transcript ./output/narration/transcript.json \
  --shots ./output/footage/*/shots.json \
  --output ./output/embeddings.npz

# With asset descriptions (for improved video embeddings)
python -m pipeline embed \
  --transcript ./output/narration/transcript.json \
  --shots ./output/footage/*/shots.json \
  --descriptions ./assets_descriptions.yaml \
  --output ./output/embeddings.npz

# Embed narration text only
python -m pipeline embed-text \
  --transcript ./output/narration/transcript.json \
  --output ./output/narration_embeddings.npz

# Embed footage video clips only
python -m pipeline embed-video \
  --shots ./output/footage/*/shots.json \
  --output ./output/footage_embeddings.npz
```

**Inputs:**
- `transcript.json` - From Phase 1 (narration text segments)
- `shots.json` files - From Phase 2 (video clip paths)
- Google API key (via `GOOGLE_API_KEY` env var)

**Outputs:**
- `embeddings.npz` - NumPy archive with embeddings keyed by segment/shot ID
  - Text embeddings: `narration/seg_001`, `narration/seg_002`, ...
  - Video embeddings: `footage/broll_a/shot_001`, ...
  - All 3072-dim vectors in the same embedding space

**Key Design Decisions:**
1. **Embedding Model:** Gemini Embedding 2 (`models/gemini-embedding-exp-03-07`)
   - 3072-dim vectors
   - Supports both video clips and text
   - Single embedding space enables direct comparison
2. **Text Encoding:** Direct text input (transcript segments)
3. **Video Encoding:** Video clip file path as input (MP4 segments)
4. **Multimodal Context:** When asset descriptions are available, combine video + text for embedding:
   ```python
   content=[
       {"mime_type": "video/mp4", "data": video_data},
       f"Description: {asset_description}"
   ]
   ```
5. **Storage:** NPZ format (compressed numpy arrays) for efficiency
6. **Batching:** Process in batches respecting Gemini API rate limits
7. **Error Handling:** Retry with exponential backoff on API errors

**Gemini API Integration:**
```python
import google.generativeai as genai

genai.configure(api_key=os.environ["GOOGLE_API_KEY"])

# Text embedding
result = genai.embed_content(
    model="models/gemini-embedding-exp-03-07",
    content="This is a narration segment about...",
    task_type="RETRIEVAL_DOCUMENT"
)
text_embedding = result["embedding"]  # 3072-dim

# Video embedding
with open("shot_001.mp4", "rb") as f:
    video_data = f.read()

result = genai.embed_content(
    model="models/gemini-embedding-exp-03-07",
    content={
        "mime_type": "video/mp4",
        "data": video_data
    },
    task_type="RETRIEVAL_DOCUMENT"
)
video_embedding = result["embedding"]  # 3072-dim (same space!)
```

**Rate Limiting Strategy:**
- Gemini API has quotas on requests per minute
- Implement exponential backoff (2s, 4s, 8s, ...)
- Batch requests where possible
- Provide progress bar for long-running operations

**Success Criteria:**
- [ ] All embeddings have correct dimensions (3072)
- [ ] Text and video embeddings are in the same space (comparable via cosine similarity)
- [ ] Similar narration text and footage have higher cosine similarity
- [ ] Processing speed: >10 clips/minute (respecting API rate limits)
- [ ] Handles API errors gracefully with retry logic
- [ ] Embeddings file is loadable and contains both text and video entries

---

### Phase 4: Actor Recognition

**Goal:** Detect and recognize actors in footage shots.

**Deliverables:**
1. `pipeline/core/actors.py` - Face detection and recognition
2. `pipeline/stages/s4_recognize.py` - Actor recognition stage
3. Actor enrollment workflow for known faces

**CLI Interface:**

```bash
# Enroll a new actor
python -m pipeline enroll-actor \
  --name "John Doe" \
  --images ./actors/john/*.jpg \
  --output ./output/actors/

# Recognize actors in footage
python -m pipeline recognize-actors \
  --shots ./output/footage/shots.json \
  --actors ./output/actors/ \
  --output ./output/footage/actors.json
```

**Outputs:**
- `actors.json` - Actor profiles and embeddings
- `shot_actors.json` - Actor detections per shot

**Note:** Actor recognition is still image-based (ArcFace) and runs on thumbnails, not video clips.

---

### Phase 5: Semantic Matching

**Goal:** Match narration segments to relevant shots based on cosine similarity between text and video embeddings.

**Deliverables:**
1. `pipeline/core/matching.py` - Matching algorithms
2. `pipeline/stages/s5_match.py` - Matching stage
3. Configurable scoring weights (embedding similarity, actor, etc.)

**CLI Interface:**

```bash
# Run semantic matching
python -m pipeline match \
  --embeddings ./output/embeddings.npz \
  --config ./matching_config.yaml \
  --output ./output/matches.json
```

**Matching Algorithm:**
```python
# For each narration segment
for seg_id, text_emb in narration_embeddings.items():
    scores = []
    for shot_id, video_emb in footage_embeddings.items():
        # Cosine similarity (vectors are already normalized)
        similarity = np.dot(text_emb, video_emb)
        scores.append((shot_id, similarity))
    
    # Get top-K matches
    top_k = sorted(scores, key=lambda x: x[1], reverse=True)[:config.top_k]
    matches[seg_id] = top_k
```

**Outputs:**
- `matches.json` - Ranked shot candidates per narration segment

---

### Phase 6: Timeline Export

**Goal:** Export final matches to FCPXML for editing in Final Cut Pro.

**Deliverables:**
1. `pipeline/core/export.py` - FCPXML generation
2. `pipeline/stages/s6_export.py` - Export stage

**CLI Interface:**

```bash
# Export to FCPXML
python -m pipeline export \
  --matches ./output/matches.json \
  --format fcpxml \
  --output ./output/timeline.fcpxml
```

---

## CLI Design

### Top-Level Command Structure

```
pipeline [OPTIONS] COMMAND [ARGS]

Options:
  --verbose, -v     Enable verbose logging
  --config, -c      Path to config file
  --version         Show version

Commands:
  transcribe-narration    Extract audio and transcribe narration (Phase 1)
  detect-shots            Detect shot boundaries + extract clips (Phase 2)
  embed                   Generate multimodal embeddings (Phase 3)
  embed-text              Generate text embeddings only
  embed-video             Generate video embeddings only
  enroll-actor            Enroll actor profile
  recognize-actors        Recognize actors in footage (Phase 4)
  match                   Match narration to shots (Phase 5)
  export                  Export timeline (Phase 6)
  run                     Run full pipeline (all phases)
```

### Configuration File

```yaml
# pipeline_config.yaml
openai:
  api_key: ${OPENAI_API_KEY}  # Supports env var interpolation
  asr_model: whisper-1

google:
  api_key: ${GOOGLE_API_KEY}  # Required for Gemini embeddings

gemini:
  embedding_model: models/gemini-embedding-exp-03-07
  embedding_dimension: 3072
  rate_limit_rpm: 60  # Requests per minute (adjust based on quota)

shot_detection:
  detector: ContentDetector
  threshold: 27.0
  min_shot_duration: 1.0  # seconds
  extract_clips: true     # Extract video segments
  clip_codec: libx264
  clip_quality: 23        # CRF value (lower = higher quality)

# Optional: Path to asset descriptions YAML file
# If provided, descriptions are loaded and used during embedding
descriptions:
  path: ./assets_descriptions.yaml

matching:
  weights:
    embedding: 1.0        # Cosine similarity from Gemini
    actor: 0.0            # Actor matching (optional)
  top_k: 5                # Top-K candidates per segment
  similarity_threshold: 0.5  # Minimum similarity to include

export:
  format: fcpxml
  timeline_name: "My Documentary"
```

### Environment Variables

```bash
# Required
export OPENAI_API_KEY="sk-..."        # For Whisper ASR (Phase 1)
export GOOGLE_API_KEY="..."           # For Gemini Embeddings (Phase 3)

# Optional
export PIPELINE_CONFIG="./config.yaml"  # Default config path
export PIPELINE_VERBOSE="1"             # Enable verbose logging
```

---

## Code Reuse Strategy

### From Backend to Pipeline

| Backend Component | Pipeline Destination | Strategy |
|-------------------|---------------------|----------|
| `services/asr.py` | `core/asr.py` | Extract DB logic, keep Whisper client |
| `services/shot_detection.py` | `core/shots.py` | Remove DB, return dataclasses |
| `services/thumbnail.py` | `core/thumbnails.py` | Reuse as-is |
| `services/embedding.py` | `core/embeddings.py` | Complete rewrite for Gemini |
| `models/narration_segment.py` | `models/transcript.py` | Convert to Pydantic, filesystem-native |
| `models/shot.py` | `models/shot.py` | Add video_clip_path field |

### New Components

| Component | Purpose |
|-----------|---------|
| `core/video_clips.py` | Extract video segments using FFmpeg |
| `core/embeddings.py` | Gemini multimodal embedding client |
| `core/descriptions.py` | Asset description loading from YAML |

### Shared Code Considerations

To avoid duplication, we have two options:

1. **Option A: Extract to shared package (later)**
   - Create `packages/core/` with shared logic
   - Both `backend/` and `pipeline/` depend on it
   - More complex, but DRY

2. **Option B: Copy and adapt (recommended for now)**
   - Copy relevant code to `pipeline/core/`
   - Modify to remove DB dependencies
   - Simpler, allows pipeline to evolve independently
   - Can extract shared package later if needed

**Recommendation:** Start with Option B. The pipeline is for experimentation; keeping it independent allows faster iteration.

---

## Testing Strategy

### Unit Tests

```python
# tests/test_audio.py
def test_extract_audio(tmp_path, sample_video):
    output_path = tmp_path / "audio.wav"
    result = extract_audio(sample_video, output_path)
    assert result.exists()
    assert result.stat().st_size > 0

# tests/test_asr.py
def test_transcribe_sample(mock_whisper_client, sample_audio):
    transcript = transcribe_audio(sample_audio, client=mock_whisper_client)
    assert len(transcript.segments) > 0
    assert transcript.segments[0].text

# tests/test_video_clips.py (NEW)
def test_extract_video_clip(tmp_path, sample_video):
    output_path = tmp_path / "clip.mp4"
    result = extract_video_clip(
        sample_video, output_path,
        start_time=1.0, end_time=3.0
    )
    assert result.exists()
    # Verify clip duration is approximately 2 seconds

# tests/test_embeddings.py (NEW)
def test_gemini_text_embedding(mock_gemini_client):
    embedding = embed_text("Test text", client=mock_gemini_client)
    assert len(embedding) == 3072

def test_gemini_video_embedding(mock_gemini_client, sample_video_clip):
    embedding = embed_video(sample_video_clip, client=mock_gemini_client)
    assert len(embedding) == 3072
```

### Integration Tests

```python
# tests/test_pipeline.py
def test_phase1_end_to_end(tmp_path, sample_narration_video):
    """Test full Phase 1 pipeline on a narration video."""
    output_dir = tmp_path / "output"
    result = run_transcribe_stage(sample_narration_video, output_dir)
    
    assert (output_dir / "audio.wav").exists()
    assert (output_dir / "transcript.json").exists()
    
    # Validate JSON schema
    transcript = Transcript.load(output_dir / "transcript.json")
    assert transcript.duration_seconds > 0
    assert len(transcript.segments) > 0

def test_phase2_end_to_end(tmp_path, sample_footage_video):
    """Test full Phase 2 pipeline on a footage video."""
    output_dir = tmp_path / "output"
    result = run_detect_shots_stage(
        sample_footage_video, output_dir, extract_clips=True
    )
    
    assert (output_dir / "shots.json").exists()
    assert (output_dir / "clips").exists()
    assert len(list((output_dir / "clips").glob("*.mp4"))) > 0

def test_phase3_multimodal_embeddings(tmp_path, sample_transcript, sample_shots):
    """Test that text and video embeddings are comparable."""
    embeddings = run_embed_stage(sample_transcript, sample_shots, tmp_path)
    
    # Both should have 3072 dimensions
    assert embeddings["narration/seg_001"].shape == (3072,)
    assert embeddings["footage/shot_001"].shape == (3072,)
    
    # Should be able to compute cosine similarity
    text_emb = embeddings["narration/seg_001"]
    video_emb = embeddings["footage/shot_001"]
    similarity = np.dot(text_emb, video_emb)
    assert -1.0 <= similarity <= 1.0
```

### Test Data

- `tests/fixtures/` - Small sample videos (< 5s each)
- `tests/fixtures/sample_narration.mp4` - Synthetic narration
- `tests/fixtures/sample_footage.mp4` - Synthetic footage with cuts

---

## Development Workflow

### Phase 1 Development Steps

1. **Setup (30 min)**
   ```bash
   mkdir -p pipeline
   cd pipeline
   uv init --package narrative-sync-pipeline
   # Add dependencies: openai, ffmpeg-python, pydantic, typer, google-generativeai
   ```

2. **Core Audio Module (1 hour)**
   - Implement `extract_audio()` using FFmpeg
   - Handle common errors (no audio track, unsupported format)
   - Write unit tests

3. **Core ASR Module (1 hour)**
   - Implement `transcribe_audio()` using OpenAI Whisper
   - Support both file paths and file-like objects
   - Handle API errors gracefully
   - Write unit tests with mocked client

4. **Stage Orchestration (1 hour)**
   - Implement `TranscribeStage` class
   - Handle input/output file paths
   - Implement idempotency check
   - Add progress logging

5. **CLI (30 min)**
   - Implement `transcribe-narration` command
   - Add argument parsing and validation
   - Test end-to-end with real video

6. **Documentation (30 min)**
   - Write README with quick start
   - Document CLI usage
   - Add example workflow

**Total Estimated Time:** 4-5 hours for Phase 1

---

## Future Considerations

### Performance Optimization

- **Parallel Processing:** Process multiple footage files concurrently
- **Caching:** Cache embeddings to avoid recomputation
- **API Efficiency:** Batch requests to Gemini API where possible
- **Lazy Loading:** Only load models when needed
- **Clip Cleanup:** Delete video clips after embedding to save disk space

### Extensibility

- **Plugin Architecture:** Allow custom matching algorithms
- **Custom ASR:** Support local Whisper models (faster-whisper, whisper.cpp)
- **Custom Embeddings:** Support other multimodal embedding models
- **Export Formats:** Add AAF, EDL, XML export

### Integration with Web App

Eventually, the web app could:
1. Use the pipeline package as a dependency
2. Trigger pipeline runs via API
3. Display pipeline progress/status
4. Use pipeline outputs for UI rendering

---

## Success Metrics

| Metric | Target |
|--------|--------|
| Setup time | < 5 minutes (install deps, set API keys) |
| Phase 1 runtime (60s narration) | < 30 seconds |
| Phase 2 runtime (60s footage) | < 60 seconds (shot detection + clip extraction) |
| Phase 3 runtime (10 shots + 5 segments) | < 2 minutes (respecting Gemini rate limits) |
| End-to-end runtime (5min narration + 5min footage) | < 10 minutes |
| Embedding comparison accuracy | Cosine similarity distinguishes relevant from irrelevant shots |
| Code reuse from backend | > 50% of service logic |
| Test coverage | > 70% for core modules |
| CLI usability | Zero config for basic usage (just API keys) |

---

## Appendix: Dependencies

```toml
# pipeline/pyproject.toml
[project]
name = "narrative-sync-pipeline"
version = "0.1.0"
requires-python = ">=3.11"

dependencies = [
    # Core
    "pydantic>=2.7.0",
    "typer>=0.12.0",
    "pyyaml>=6.0",
    
    # Media processing
    "ffmpeg-python>=0.2.0",
    "scenedetect[opencv]>=0.6.4",
    "pillow>=10.4.0",
    
    # AI/ML
    "openai>=1.35.0",
    "google-generativeai>=0.7.0",  # NEW: Gemini multimodal embeddings
    "numpy>=1.26.0",
]

[dependency-groups]
dev = [
    "pytest>=8.2.0",
    "pytest-cov>=5.0.0",
    "ruff>=0.5.0",
    "mypy>=1.10.0",
]
```

---

## Next Steps

1. **Review this plan** - Ensure it meets requirements and scope
2. **Create Phase 1 implementation plan** - Break down into atomic tasks
3. **Set up pipeline directory structure** - Initialize package, add deps (including `google-generativeai`)
4. **Implement Phase 1** - Audio extraction + ASR (narration only)
5. **Implement Phase 2** - Shot detection + video clip extraction
6. **Implement Phase 3** - Gemini multimodal embeddings
7. **Test and iterate** - Validate with real videos

---

*Document Version: 2.1*
*Last Updated: 2026-03-17*
*Changes: Added optional asset descriptions feature for improved embedding accuracy; descriptions can be provided via YAML and combined with video content during multimodal embedding*
