# Aevon — Project Description

## Mission

Aevon is a software prototype for **multi-sensor fusion** in defense and airspace monitoring contexts. The goal is to build a system that takes raw, heterogeneous sensor observations and produces a single, reliable, real-time operational picture that operators can act on.

## Problem Statement

Modern airspace is observed by many independent sensor systems:

- **Surveillance radar** — long range, moderate accuracy, high update rate
- **Electro-optical / infrared (EO/IR)** — high precision, limited field of view
- **ADS-B** — cooperative transponder data, identity-rich but not universal
- **Acoustic and passive RF** — supplementary modalities with unique characteristics

Each sensor reports detections in its own coordinate frame, with its own object IDs, timestamps, noise characteristics, and confidence levels. An operator staring at three separate sensor feeds sees three inconsistent pictures of the same airspace.

Aevon solves this by **fusing** detections into unified tracks — one identity per physical object — and **assessing** which objects matter most.

## Core Concepts

### Heterogeneous Sensor Inputs

Simulated and real sensors in Aevon differ along several axes:

| Property | Variation |
|----------|-----------|
| Accuracy | Position std from ~10 m (EO/IR) to ~200 m (radar) |
| Coordinate offset | Each sensor has a calibration offset in the common frame |
| Timestamps | Detections arrive asynchronously with latency jitter |
| Object IDs | Native IDs are sensor-specific (e.g. `R-1042`, `EO-7`, `A3B9F1`) |
| Noise | Gaussian position/velocity perturbations on every measurement |

### Unified Data Model

All sensor outputs are normalized into a common structure (`RawSensorDetection`) with:

- 3D position and velocity in a shared reference frame (meters)
- Measurement uncertainty (standard deviations)
- Sensor metadata (type, ID, accuracy rating)
- Timestamp in UTC

### Fused Tracks

When multiple detections refer to the same physical object, the fusion engine produces a `FusedObject`:

- Single track ID maintained over time
- Best-estimate position and velocity
- Fusion confidence score
- List of contributing sensors
- Threat priority and explanation

## Target Users

- **Operators** — view the fused dashboard, monitor threat-ranked tracks
- **Engineers** — extend fusion algorithms, add sensor types, tune parameters
- **Analysts** — review threat assessments and fusion confidence

## Scope (v0.1.0 Skeleton)

This initial release establishes:

- Project structure and configuration
- Pydantic data models for the full pipeline
- Module boundaries for ingestion → fusion → tracking → threat analysis
- REST API for dashboard and detection ingestion
- React dashboard with real-time polling

**Not yet implemented:**

- Advanced association algorithms (Hungarian assignment, gating)
- Kalman / particle filtering for state estimation
- Sensor simulation engine with realistic trajectories
- WebSocket streaming
- Geospatial map visualization

## Future Roadmap

1. **Sensor simulation** — generate multi-sensor scenarios in `data/sensor_simulations/`
2. **Fusion algorithms** — probabilistic data association, track merging/splitting
3. **State estimation** — Kalman filters per track, maneuver detection
4. **Threat models** — configurable rule sets and ML-based scoring
5. **Live dashboard** — map view, track history, alert notifications
