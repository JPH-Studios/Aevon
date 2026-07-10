# Aevon

**Multi-sensor fusion platform for real-time operational intelligence.**

Aevon combines heterogeneous sensor inputs — radar, EO/IR, ADS-B, RF, acoustic, satellite, and ground cameras — into a single trusted operational picture with automated threat prioritization and operator guidance.

Aevon does not treat all sensors equally. It models sensor uncertainty and dynamically weights information based on reliability.

## Hackathon Demo (30 seconds)

1. **Problem:** Three sensors watch the same airspace. Each reports different object IDs, noisy positions, and missing detections.
2. **Fusion:** Aevon associates detections without using sensor-native IDs and produces unified `AEVON_TRACK_*` identities.
3. **Result:** One clean map, threat-ranked tracks, and an AI operator summary explaining what needs attention.

```bash
./install.sh   # once
./start.sh     # every time
```

Open **http://localhost:5173**

## Project Structure

```
Aevon/
├── backend/          # FastAPI fusion engine
├── frontend/         # React situational awareness dashboard
├── data/             # Sensor simulations and examples
└── docs/             # Architecture documentation
```

## System Pipeline

```
Sensor Simulation → Ingestion → Fusion → Tracking → Threat Analysis → Dashboard
                                                          ↓
                                               Operator Assistant
```

| Layer | Module | Purpose |
|-------|--------|---------|
| Simulation | `simulation.py` | 7 sensor modalities with degradation & weather |
| Ingestion | `sensors.py` | Capability registry, normalization |
| Sensor Health | `sensor_health.py` | Dynamic reliability, status monitoring |
| Fusion | `fusion.py` | Associate across sensors, weighted fusion |
| Tracking | `tracking.py` | Kalman smoothing, lifecycle states, prediction, history |
| Threat Analysis | `threat_analysis.py` | Score and explain priority |
| Operator Assistant | `operator_assistant.py` | Situational summary for operators |
| API | `main.py` | REST endpoints |

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/dashboard` | Full picture + operator summary |
| GET | `/api/v1/objects` | Fused tracks by threat |
| GET | `/api/v1/analysis/summary` | Operator assistant summary |
| GET | `/api/v1/simulation` | Raw simulated detections |
| POST | `/api/v1/simulation/reset` | Reset demo scenario |
| GET | `/api/v1/sensors` | Active sensor registry |
| GET | `/api/v1/sensors/health` | Sensor health and reliability metrics |
| POST | `/api/v1/detections` | Ingest external detections |

API docs: http://localhost:8000/docs

## Deploy on Vercel

This repo is configured for **Vercel Services** (frontend + backend in one project).

1. Import [PhilipHim/Aevon](https://github.com/PhilipHim/Aevon) on [vercel.com/new](https://vercel.com/new)
2. Leave **Root Directory** empty (repository root — `vercel.json` is at the top level)
3. Vercel auto-detects:
   - **frontend** — Vite (`frontend/`)
   - **backend** — FastAPI (`backend/`, entrypoint `main:app`)
4. Deploy

API routes are proxied via `/api/*` to the FastAPI service. The dashboard calls `/api/v1/...` on the same domain.

Local development still uses `./start.sh` (separate ports with Vite proxy).

- **Reset Demo** (header button) — restarts simulation and clears fusion state
- **Click tracks** on map or list — view fused object details
- **Operator Assistant panel** — live situational summary and recommended actions

## Documentation

- [Architecture](docs/architecture.md)
- [Sensor Intelligence](docs/sensors.md)
- [Tracking Engine](docs/tracking.md)
- [Project Description](docs/project_description.md)

## Status

Hackathon-ready prototype (v0.1.0). Heterogeneous sensor simulation, reliability-weighted fusion, Kalman tracking, threat scoring, and operator assistant.
