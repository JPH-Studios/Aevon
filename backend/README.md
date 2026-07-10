# Aevon Backend

Python/FastAPI service for multi-sensor fusion, tracking, and threat analysis.

## Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API docs: http://localhost:8000/docs

## Architecture

| Module | Responsibility |
|--------|----------------|
| `sensors.py` | Sensor ingestion and normalization |
| `fusion.py` | Multi-sensor association, weighted fusion, confidence scoring |
| `tracking.py` | Kalman filter, lifecycle states, prediction, track history |
| `threat_analysis.py` | Priority scoring and explanations |
| `main.py` | Dashboard and ingestion REST API |

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/dashboard` | Full operational snapshot |
| GET | `/api/v1/objects` | Fused tracks sorted by threat |
| GET | `/api/v1/sensors` | Active sensor registry |
| GET | `/api/v1/analysis/summary` | Operator assistant situational summary |
| GET | `/api/v1/simulation` | Simulated sensor detections |
| POST | `/api/v1/simulation/reset` | Reset simulation state |
| POST | `/api/v1/detections` | Ingest raw detections |

## Configuration

Environment variables (or `.env`):

```
DEBUG=false
FUSION_TIME_WINDOW_SECONDS=5.0
POSITION_ASSOCIATION_THRESHOLD_M=500.0
```
