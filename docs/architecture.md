# Aevon — System Architecture

## Overview

Aevon follows a layered pipeline architecture. Data flows from raw sensor detections through normalization, fusion, tracking, and threat analysis before reaching the operator dashboard.

```
┌─────────────────────────────────────────────────────────────────┐
│                        Sensor Sources                           │
│   Radar    EO/IR    ADS-B    Acoustic    Passive RF             │
└──────────┬──────────┬──────────┬──────────┬──────────┬──────────┘
           │          │          │          │          │
           ▼          ▼          ▼          ▼          ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Sensor Ingestion Layer                        │
│   • Validate detections                                         │
│   • Apply coordinate offset correction                          │
│   • Normalize to RawSensorDetection                             │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Multi-Sensor Fusion Engine                    │
│   • Temporal/spatial association                                │
│   • Uncertainty-weighted merging                                │
│   • Duplicate track removal                                     │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Tracking System                            │
│   • Persistent track identity                                   │
│   • State update (position, velocity)                           │
│   • Track lifecycle (birth, coast, death)                       │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Threat Analysis Layer                        │
│   • Priority scoring                                            │
│   • Confidence estimation                                       │
│   • Factor-based explanations                                   │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Dashboard API                              │
│   GET  /api/v1/dashboard                                        │
│   GET  /api/v1/objects                                          │
│   GET  /api/v1/sensors                                          │
│   POST /api/v1/detections                                       │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   React Dashboard (Frontend)                    │
│   • Real-time track list                                        │
│   • Sensor status panel                                         │
│   • Threat-ranked display                                       │
└─────────────────────────────────────────────────────────────────┘
```

## Backend Modules

### `app/models.py`

Pydantic models defining the contract between all layers:

- `RawSensorDetection` — input from any sensor
- `FusedObject` — output of fusion + tracking
- `ThreatAssessment` — threat layer output
- `DashboardSnapshot` — API response for the dashboard

### `app/sensors.py` — Sensor Ingestion Layer

**Responsibilities:**

- Maintain a registry of known sensors with full capability metadata
- Accept raw detections and validate sensor IDs
- Apply coordinate offset transforms to align sensor frames
- Count total ingestions for dashboard metrics

**Key classes:** `SensorRegistry`, `SensorIngestionLayer`

**Related modules:** `sensor_catalog.py` (definitions), `sensor_health.py` (runtime monitoring)

Aevon does not treat all sensors equally — each modality has distinct range, accuracy, update rate, and reliability. See [sensors.md](./sensors.md).

### `app/fusion.py` — Fusion Engine

**Responsibilities:**

- Associate detections that represent the same physical object
- Weight contributions by sensor uncertainty, reliability, health, and confidence
- Produce fused position/velocity estimates
- Remove duplicate tracks

**Key class:** `FusionEngine`

**Weight formula:** `(confidence × reliability × health) / σ²` — degraded sensors automatically contribute less.

### `app/tracking.py` — Tracking System

**Responsibilities:**

- Maintain persistent tracks independent of fusion association
- Smooth state with a constant-velocity Kalman filter (6D: position + velocity)
- Manage lifecycle: NEW → TENTATIVE → CONFIRMED → LOST → DELETED
- Predict next position and heading during sensor gaps (coasting)
- Store position history and track statistics for the dashboard

**Key classes:** `TrackingSystem`, `ConstantVelocityKalmanFilter` (`kalman_filter.py`)

**Configuration:** `track_confirmation_*`, `track_lost_timeout_seconds`, `track_delete_timeout_seconds`, `track_history_size` in `config.py`

See [tracking.md](./tracking.md) for full architecture.

### `app/threat_analysis.py` — Threat Analysis

**Responsibilities:**

- Compute priority scores from kinematic and fusion metadata
- Generate human-readable explanations
- Rank objects for operator attention

**Key class:** `ThreatAnalysisLayer`

**Planned enhancements:** configurable rule engine, trajectory classification

### `app/main.py` — Dashboard API

FastAPI application wiring all subsystems together. Exposes REST endpoints and handles CORS for the frontend dev server.

### `app/config.py` — Configuration

Pydantic Settings for fusion thresholds, API config, and simulation parameters. Loaded from environment variables or `.env`.

## Frontend Architecture

```
frontend/src/
├── types/        Shared TypeScript interfaces (mirror backend models)
├── services/     API client (fetch-based, proxied in dev)
├── components/   Presentational UI components
└── pages/        Dashboard page with polling loop
```

The dashboard polls `/api/v1/dashboard` every 2 seconds. Components are stateless; the `Dashboard` page owns data fetching and passes props down.

**Planned enhancements:** WebSocket subscription, map canvas, track detail drawer, alert toasts.

## Data Flow (Single Detection)

1. Client POSTs a `RawSensorDetection` to `/api/v1/detections`
2. `SensorIngestionLayer.ingest()` validates and offset-corrects
3. `FusionEngine.process_detections()` associates or creates a track
4. `TrackingSystem.update_from_fusion()` persists track state
5. `ThreatAnalysisLayer.assess_all()` adds scores and explanations
6. Response returns enriched `FusedObject` list
7. Dashboard poll picks up updated snapshot

## Technology Choices

| Component | Choice | Rationale |
|-----------|--------|-----------|
| Backend framework | FastAPI | Async-ready, automatic OpenAPI, Pydantic integration |
| Data validation | Pydantic v2 | Type-safe models shared across layers |
| Numerics | NumPy, SciPy, scikit-learn | Foundation for future fusion/ML algorithms |
| Frontend | React + TypeScript | Component model, strong typing for API contracts |
| Styling | Tailwind CSS 4 | Rapid dashboard UI with design tokens |
| Build tool | Vite | Fast dev server with API proxy |

## Deployment (Future)

```
┌──────────┐     ┌──────────┐     ┌──────────────┐
│ Frontend │────▶│  Nginx   │────▶│ FastAPI (xN) │
│  (static)│     │  reverse │     │  + workers   │
└──────────┘     │  proxy   │     └──────┬───────┘
                 └──────────┘            │
                                         ▼
                                  ┌──────────────┐
                                  │ Sensor feeds │
                                  │ (sim / live) │
                                  └──────────────┘
```

## Configuration Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `FUSION_TIME_WINDOW_SECONDS` | 5.0 | Max time delta for association |
| `POSITION_ASSOCIATION_THRESHOLD_M` | 500.0 | Spatial gate for matching |
| `MIN_FUSION_CONFIDENCE` | 0.3 | Floor confidence for fused tracks |
| `SENSOR_TICK_INTERVAL_SECONDS` | 1.0 | Simulation update rate |
