# Tracking Engine Architecture

## Overview

The Aevon tracking layer sits **between fusion and threat analysis**. It receives fused object snapshots from the fusion engine and maintains persistent, smoothed tracks with lifecycle management.

```
Fusion Engine  →  Tracking System  →  Threat Analysis
   (associate)      (Kalman + lifecycle)    (score)
```

Tracking is **independent** from fusion: it does not perform sensor association. It only maintains identity, smooths state, and manages track quality over time.

## State Vector

Each track with an active Kalman filter maintains a 6-dimensional state:

```
x = [px, py, pz, vx, vy, vz]
```

| Index | Variable | Unit | Description |
|-------|----------|------|-------------|
| 0 | px | m | East position |
| 1 | py | m | North position |
| 2 | pz | m | Altitude |
| 3 | vx | m/s | East velocity |
| 4 | vy | m/s | North velocity |
| 5 | vz | m/s | Vertical velocity |

## Constant-Velocity Kalman Filter

Implemented in `kalman_filter.py`.

### Prediction (time update)

Between sensor updates, the filter predicts forward:

```
p(t+Δt) = p(t) + v(t) · Δt
v(t+Δt) = v(t)
```

Process noise accounts for small manoeuvres not captured by the constant-velocity model.

### Correction (measurement update)

When a fused detection arrives, the filter incorporates it as a measurement. Measurement noise `R` is derived from fusion confidence — lower confidence → higher noise → less trust in the raw measurement.

If velocity is available in the fused object, a full 6D measurement is used. Otherwise, only position (3D) is measured.

### Coasting

When a track enters **LOST** state, the Kalman filter continues predicting without measurement updates. This maintains a best-estimate position during temporary sensor gaps.

## Track Lifecycle

```
NEW ──→ TENTATIVE ──→ CONFIRMED ──→ LOST ──→ DELETED
         ↑               │           │
         └───────────────┴───────────┘
              (re-acquired)
```

| State | Meaning |
|-------|---------|
| **NEW** | First observation received |
| **TENTATIVE** | ≥ `track_confirmation_tentative` updates (default: 2) |
| **CONFIRMED** | ≥ `track_confirmation_confirmed` updates (default: 4) |
| **LOST** | No measurement for ≥ `track_lost_timeout_seconds` (default: 5s) |
| **DELETED** | Lost for ≥ `track_delete_timeout_seconds` (default: 15s), removed from API |

## Per-Cycle Processing

1. **Predict** all active tracks forward by Δt since last cycle
2. **Update** tracks matched to incoming fused objects (Kalman correction)
3. **Coast** tracks not in the current fusion batch; transition to LOST if timeout exceeded
4. **Advance lifecycle** based on update counts and timeouts
5. **Prune** DELETED tracks from internal storage
6. **Emit** `FusedObject` list with tracking metadata for downstream layers

## Track Statistics

Each track maintains:

| Field | Description |
|-------|-------------|
| `track_age_seconds` | Time since first detection |
| `update_count` | Total measurement updates |
| `first_detected` | Timestamp of first observation |
| `last_updated` | Timestamp of last measurement |
| `average_confidence` | Mean fusion confidence across updates |
| `contributing_sensors` | Union of all sensors that contributed |
| `state_history` | Recent lifecycle transitions |

## Position History

The last N positions (default: 50) are stored per track in `position_history`. Each entry contains timestamp and (x, y, z). Exposed via the dashboard API on each `FusedObject`.

## Configuration

All thresholds in `config.py`:

| Setting | Default | Description |
|---------|---------|-------------|
| `track_confirmation_tentative` | 2 | Updates to reach TENTATIVE |
| `track_confirmation_confirmed` | 4 | Updates to reach CONFIRMED |
| `track_lost_timeout_seconds` | 5.0 | Seconds without update → LOST |
| `track_delete_timeout_seconds` | 15.0 | Seconds in LOST → DELETED |
| `track_history_size` | 50 | Max position history samples |
| `track_prediction_horizon_seconds` | 2.0 | Prediction lookahead for API |

## API Fields

Tracking extends `FusedObject` with:

- `track_state`, `track_age_seconds`, `update_count`
- `predicted_position`, `predicted_heading_deg`
- `position_history`, `state_history`
- `average_confidence`, `first_detected`

## Module Map

| File | Responsibility |
|------|----------------|
| `kalman_filter.py` | 6D constant-velocity Kalman filter |
| `tracking.py` | Lifecycle, statistics, history, orchestration |
| `config.py` | Configurable thresholds |
