# Face Detection Video Streaming System

Real-time face detection pipeline built with FastAPI, React, PostgreSQL, and WebSockets.
Bounding boxes are drawn using **Pillow only — OpenCV is not used anywhere**.

![Architecture](./architecture.png)

---

## Table of Contents
1. [Architecture Overview](#architecture-overview)
2. [Prerequisites](#prerequisites)
3. [Quick Start (Docker — 5 minutes)](#quick-start-docker)
4. [Local Development Setup](#local-development-setup)
5. [API Reference](#api-reference)
6. [Project Structure](#project-structure)
7. [Design Decisions](#design-decisions)
8. [Running Tests](#running-tests)
9. [Environment Variables](#environment-variables)
10. [AI Collaboration Log](#ai-collaboration-log)

---

## Architecture Overview

```
Browser Webcam
     │  getUserMedia()
     │  JPEG frames via WebSocket
     ▼
┌─────────────────────────────────────────────────────┐
│                docker-compose.yml                   │
│                                                     │
│  ┌──────────┐    ┌──────────────────────────────┐  │
│  │ frontend │    │          backend              │  │
│  │  nginx   │───▶│  FastAPI + Uvicorn :8000      │  │
│  │  :80     │    │                               │  │
│  └──────────┘    │  EP1 WS /api/ingest/{id}      │  │
│                  │   • face_recognition (dlib)   │  │
│                  │   • Pillow ROI draw            │  │
│                  │   • persist → PostgreSQL       │  │
│                  │   • publish to stream registry │  │
│                  │                               │  │
│                  │  EP2 WS /api/stream/ws/{id}   │  │
│                  │   • subscribe to registry     │  │
│                  │   • forward annotated JPEG    │  │
│                  │                               │  │
│                  │  EP3 GET /api/rois/{id}       │  │
│                  │   • query stored ROI data     │  │
│                  │   • paginated JSON response   │  │
│                  └──────────────┬───────────────┘  │
│                                 │ asyncpg           │
│                  ┌──────────────▼───────────────┐  │
│                  │   db  (postgres:16-alpine)    │  │
│                  │   rois table · pg_data volume │  │
│                  └───────────────────────────────┘  │
└─────────────────────────────────────────────────────┘
```

### Data Flow (per frame)
1. Browser captures webcam frame → encodes JPEG → sends via WebSocket to `/api/ingest/{session_id}`
2. Backend decodes JPEG with Pillow → runs `face_recognition.face_locations()` (dlib HOG model)
3. If face found: draws axis-aligned bounding box with `Pillow.ImageDraw.rectangle()` → stores ROI in PostgreSQL
4. Annotated JPEG published to `stream_registry` → forwarded to all WebSocket consumers on `/api/stream/ws/{session_id}`
5. Browser receives annotated JPEG → draws on `<canvas>` element
6. Frontend polls `/api/rois/{session_id}` every 2 s to display historical ROI data

---

## Prerequisites

- **Docker** ≥ 24 and **Docker Compose** ≥ 2.20
- That is all for the Docker path.

For local development additionally:
- Python 3.11+
- Node.js 20+
- CMake (for dlib/face_recognition compilation)
- PostgreSQL 16 running locally

---

## Quick Start (Docker)

```bash
# 1. Clone / download the project
cd face-detection-system

# 2. Build and start all services
docker compose up --build

# 3. Open the app
open http://localhost
```

The first build takes **5–10 minutes** because `dlib` (the face detection C++ library) must compile from source inside the container. Subsequent builds are fast thanks to Docker layer caching.

Once running:
- **Frontend** → http://localhost
- **API docs** → http://localhost:8000/docs
- **Health check** → http://localhost:8000/health

Click **▶ START CAMERA**, grant webcam permission, and the system will begin streaming, detecting, and recording.

---

## Local Development Setup

### Backend

```bash
cd backend

# Install system deps (Ubuntu/Debian)
sudo apt-get install -y build-essential cmake libopenblas-dev liblapack-dev

# Install system deps (macOS)
brew install cmake

# Create virtualenv
python3.11 -m venv .venv
source .venv/bin/activate

# Install Python deps (~5 min for dlib compilation)
pip install -r requirements.txt

# Start local PostgreSQL (or use Docker for just the DB)
docker run -d --name facedb \
  -e POSTGRES_DB=facedb \
  -e POSTGRES_USER=faceuser \
  -e POSTGRES_PASSWORD=facepass \
  -p 5432:5432 postgres:16-alpine

# Copy and edit env
cp .env.example .env
# Edit DATABASE_URL to point to localhost:5432

# Run backend
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev        # starts Vite dev server on http://localhost:5173
```

The Vite config proxies `/api` to `http://localhost:8000` automatically.

---

## API Reference

### Endpoint 1 — Ingest (WebSocket)
```
WS /api/ingest/{session_id}
```
- **Producer sends**: raw JPEG bytes (binary WebSocket message)
- **Server responds** (JSON per frame):
```json
{
  "frame": 42,
  "face_detected": true,
  "roi": { "x": 120, "y": 80, "width": 200, "height": 220 }
}
```

### Endpoint 2 — Stream (WebSocket + MJPEG)
```
WS  /api/stream/ws/{session_id}   ← React frontend uses this
GET /api/stream/{session_id}       ← MJPEG fallback (<img src="...">)
```
- Receives annotated JPEG blobs (binary)

### Endpoint 3 — ROI Data (REST)
```
GET /api/rois/{session_id}?skip=0&limit=500
```
Response:
```json
{
  "session_id": "uuid-here",
  "total": 1024,
  "rois": [
    {
      "id": 1,
      "session_id": "uuid-here",
      "frame_number": 0,
      "timestamp": "2024-01-01T12:00:00Z",
      "x": 120, "y": 80, "width": 200, "height": 220,
      "confidence": null
    }
  ]
}
```

```
GET /api/rois/{session_id}/latest
```
Returns the single most-recent ROI record (or `null`).

### Health
```
GET /health
→ { "status": "ok", "version": "1.0.0", "database": "connected" }
```

---

## Project Structure

```
face-detection-system/
├── docker-compose.yml
├── architecture.png
├── README.md
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── .env.example
│   └── app/
│       ├── main.py              # FastAPI app, CORS, startup
│       ├── api/
│       │   ├── ingest.py        # Endpoint 1: WS frame receiver
│       │   ├── stream.py        # Endpoint 2: WS/MJPEG frame sender
│       │   └── rois.py          # Endpoint 3: ROI REST queries
│       ├── core/
│       │   └── config.py        # Pydantic settings (env-driven)
│       ├── db/
│       │   └── session.py       # Async SQLAlchemy engine & session
│       ├── models/
│       │   └── roi.py           # ROI ORM model (rois table)
│       ├── schemas/
│       │   └── roi.py           # Pydantic request/response schemas
│       ├── services/
│       │   ├── face_detection.py   # detect + Pillow draw (NO OpenCV)
│       │   ├── roi_service.py      # DB CRUD for ROIs
│       │   └── stream_registry.py  # asyncio fan-out pub/sub
│       └── tests/
│           ├── test_face_detection.py
│           └── test_schemas.py
│
└── frontend/
    ├── Dockerfile
    ├── nginx.conf
    ├── package.json
    ├── vite.config.js
    ├── index.html
    └── src/
        ├── App.jsx
        ├── main.jsx
        ├── index.css
        ├── components/
        │   ├── VideoPanel.jsx   # webcam capture + annotated canvas
        │   ├── ROIPanel.jsx     # live ROI data table
        │   └── StatusBar.jsx    # session ID + health indicators
        ├── hooks/
        │   ├── useIngest.js     # WS sender (webcam → backend)
        │   └── useStream.js     # WS receiver (annotated frames)
        └── services/
            └── api.js           # REST calls for ROI data
```

---

## Design Decisions

| Decision | Choice | Reason |
|---|---|---|
| Face detection library | `face_recognition` (dlib) | No OpenCV; HOG model fast on CPU |
| ROI drawing | `Pillow.ImageDraw` | Explicitly no OpenCV |
| Database | PostgreSQL | Relational; ROI data has fixed schema; strong indexing |
| ORM | SQLAlchemy 2 async | Non-blocking; fits FastAPI async model |
| Streaming protocol | WebSocket (binary) | Lower latency than HTTP polling; MJPEG fallback for compatibility |
| Fan-out | `asyncio.Queue` per subscriber | No Redis dependency; sufficient for single-face, single-session use case |
| Frontend build | React + Vite | Fast HMR in dev; small static build |
| Container web server | nginx | Serves static files + reverse-proxies API in one container |
| Frame drop strategy | `queue.put_nowait` + skip | Prevents slow consumers from OOM-ing the server |
| Detection model | HOG (default) | CPU-friendly; CNN available via `FACE_DETECTION_MODEL=cnn` env var |

---

## Running Tests

```bash
cd backend
source .venv/bin/activate
pytest --cov=app --cov-report=term-missing
```

Tests cover:
- `BoundingBox` dataclass immutability and field access
- JPEG encode/decode round-trip with Pillow
- `resize_if_needed` aspect ratio preservation
- `draw_roi` non-mutation of original frame, pixel colour changes
- Pydantic schema validation (valid and invalid inputs)

Tests are intentionally free of database and network dependencies for fast CI.

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `postgresql+asyncpg://...` | Async SQLAlchemy connection string |
| `DATABASE_URL_SYNC` | `postgresql://...` | Sync connection (Alembic) |
| `DEBUG` | `false` | Enable SQLAlchemy query logging |
| `FACE_DETECTION_MODEL` | `hog` | `hog` (fast/CPU) or `cnn` (accurate/GPU) |
| `JPEG_QUALITY` | `80` | Output JPEG quality 1–95 |
| `FRAME_RATE` | `15` | Target FPS hint for client |
| `MAX_FRAME_DIMENSION` | `1280` | Resize frames larger than this |
| `DETECTION_UPSAMPLE` | `1` | face_recognition upsample count |
| `ALLOWED_ORIGINS` | `[...]` | CORS allowed origins (JSON array) |

---

## AI Collaboration Log

This project was developed with AI assistance (Claude, Anthropic). The following areas involved AI generation or significant AI-assisted drafting:

- **Initial scaffolding**: directory structure, boilerplate files
- **SQLAlchemy model and session setup**: async engine pattern
- **FastAPI route signatures and dependency injection**: `Depends(get_db)` pattern
- **`stream_registry.py`**: asyncio Queue fan-out pattern
- **Pydantic schemas**: field validators and `model_validate`
- **Test cases**: structure and coverage ideas for `test_face_detection.py`
- **Frontend hooks**: WebSocket lifecycle management in `useIngest.js` / `useStream.js`
- **README**: structure and wording

All AI-generated code was reviewed, understood, and verified by the developer before submission. The core algorithm decisions (HOG vs CNN, Pillow over OpenCV, asyncio Queue over Redis pub/sub) reflect deliberate engineering choices made and validated by the developer.
