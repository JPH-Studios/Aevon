# Sensor Intelligence Architecture

## Philosophy

**Aevon does not treat all sensors equally.** It models sensor uncertainty and dynamically weights information based on reliability, operational health, and measurement confidence.

Each sensor system has distinct capabilities, limitations, and failure modes. The fusion engine uses this heterogeneity to produce a more trustworthy operational picture than any single sensor could provide alone.

## Pipeline Position

```
Sensor Simulation → Ingestion → Fusion → Tracking → Threat Analysis → Dashboard
        ↑                              ↑
   sensor_catalog              sensor_health (reliability)
```

## Sensor Types

| Type | ID | Range | Accuracy | Update Rate | Reliability | Characteristics |
|------|-----|-------|----------|-------------|-------------|-----------------|
| Radar | RADAR-01 | 120 km | ±20 m | 1 s | 85% | Long range, high update rate |
| EO/IR | EOIR-01 | 40 km | ±5 m | 3 s | 92% | Very high precision, slower updates |
| ADS-B | ADSB-01 | 200 km | ±50 m | 2 s | 78% | Cooperative transponder, intermittent |
| RF Detection | RF-01 | 80 km | ±800 m | 2 s | 70% | Emission-based, rough position, classification hint |
| Acoustic | ACOUSTIC-01 | 5 km | ±200 m | 4 s | 55% | Short range, weather-dependent |
| Satellite | SAT-01 | 500 km | ±100 m | 30 s | 65% | Very large coverage, slow updates |
| Ground Camera | CAM-01 | 8 km | ±3 m | 2 s | 88% | High precision, limited field of view (90°) |

## Capability Model

Defined in `sensor_catalog.py` as `SensorDefinition` and exposed via `SensorInfo`:

| Field | Description |
|-------|-------------|
| `sensor_id` | Unique identifier |
| `sensor_type` | Modality enum |
| `range_km` | Maximum detection range |
| `position_accuracy_m` | Typical position error (σ) |
| `velocity_accuracy_mps` | Typical velocity error |
| `update_rate_seconds` | Nominal reporting interval |
| `reliability_score` | Base reliability (0–1) |
| `detection_probability` | P(detect \| object in range) |
| `operational_status` | ONLINE / DEGRADED / OFFLINE |

## Dynamic Reliability

Sensors are not always perfect. The simulation models:

- **Temporary degradation** — random events reduce reliability to ~55% for ~20 seconds
- **Detection failures** — Bernoulli dropout per sensor-object pair
- **Weather effects** — acoustic sensors lose performance in poor conditions
- **Confidence variation** — each detection carries a computed confidence score

Example: Radar normally reports confidence 0.85; during degradation it drops to ~0.55.

## Sensor Health Monitoring

`SensorHealthMonitor` (`sensor_health.py`) tracks:

| Metric | Description |
|--------|-------------|
| `operational_status` | ONLINE, DEGRADED, or OFFLINE |
| `last_update` | Timestamp of most recent detection |
| `detection_count` | Total detections since startup |
| `average_confidence` | Mean confidence across all detections |
| `reliability_score` | Current dynamic reliability (base × performance × degradation) |
| `active_detections` | Detections in the current cycle |

### API

```
GET /api/v1/sensors/health
```

Returns `SensorHealth[]` for all registered sensors.

## Fusion Integration

The fusion engine weights each measurement:

```
weight = (confidence × reliability × health_factor) / σ²
```

Where:
- **confidence** — sensor-reported detection confidence
- **reliability** — dynamic score from health monitor
- **health_factor** — 1.0 for ONLINE, 0.6 for DEGRADED
- **σ** — position uncertainty from the sensor capability model

OFFLINE sensors are excluded entirely. Degraded sensors automatically contribute less to fused position estimates.

Multi-sensor bonus scales with contributing sensor count (up to 5+ sensors).

## Configuration

Settings in `config.py`:

| Setting | Default | Purpose |
|---------|---------|---------|
| `sensor_stale_warning_seconds` | 15 | Mark DEGRADED if no recent update |
| `sensor_offline_timeout_seconds` | 45 | Mark OFFLINE if stale |
| `sensor_degraded_threshold` | 0.75 | Degradation factor below this → DEGRADED |
| `sensor_confidence_ema_alpha` | 0.3 | EMA smoothing for confidence tracking |
| `sensor_degradation_probability` | 0.02 | Per-tick chance of degradation event |
| `sensor_degradation_duration_seconds` | 20 | How long degradation lasts |
| `sensor_degradation_factor` | 0.55 | Reliability multiplier during degradation |

## Module Map

| Module | Role |
|--------|------|
| `sensor_catalog.py` | Single source of truth for sensor definitions |
| `sensors.py` | Registry and ingestion normalization |
| `sensor_health.py` | Runtime health tracking and dynamic reliability |
| `simulation.py` | Heterogeneous sensor observation generation |
| `fusion.py` | Uncertainty- and reliability-weighted fusion |
| `models.py` | `SensorInfo`, `SensorHealth`, `OperationalStatus` |

## Modality-Specific Behaviour

### RF Detection
- Only detects objects with RF emissions (aircraft, drones)
- Position derived from bearing estimate, not exact coordinates
- Provides `classification_hint` in metadata for fusion

### Acoustic
- Short range (5 km)
- `weather_factor` (0.45–1.0) modulates detection probability and confidence

### Satellite
- 30-second update interval
- Large coverage area (500 km)

### Ground Camera
- 90° field of view from fixed heading
- Only detects objects within FOV and range
- Highest local precision (±3 m)
