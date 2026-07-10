"""Unified sensor capability catalog — single source of truth for all sensor types."""

from __future__ import annotations

from dataclasses import dataclass

from app.models import OperationalStatus, Position3D, SensorInfo, SensorType


@dataclass(frozen=True)
class SensorDefinition:
    """Static capability profile for a sensor system."""

    sensor_id: str
    sensor_type: SensorType
    name: str
    range_km: float
    position_accuracy_m: float
    velocity_accuracy_mps: float
    update_rate_seconds: float
    reliability_score: float
    detection_probability: float
    id_prefix: str
    coordinate_offset: Position3D
    # Simulation-specific behaviour flags
    rf_emission_only: bool = False
    weather_sensitive: bool = False
    fov_degrees: float | None = None
    camera_heading_deg: float = 0.0


SENSOR_CATALOG: list[SensorDefinition] = [
    # --- Existing modalities (upgraded) ---
    SensorDefinition(
        sensor_id="RADAR-01",
        sensor_type=SensorType.RADAR,
        name="Primary Surveillance Radar",
        range_km=120.0,
        position_accuracy_m=20.0,
        velocity_accuracy_mps=2.0,
        update_rate_seconds=1.0,
        reliability_score=0.85,
        detection_probability=0.95,
        id_prefix="R",
        coordinate_offset=Position3D(x=0, y=0, z=0),
    ),
    SensorDefinition(
        sensor_id="EOIR-01",
        sensor_type=SensorType.EO_IR,
        name="Electro-Optical / IR Tracker",
        range_km=40.0,
        position_accuracy_m=5.0,
        velocity_accuracy_mps=0.5,
        update_rate_seconds=3.0,
        reliability_score=0.92,
        detection_probability=0.90,
        id_prefix="EO",
        coordinate_offset=Position3D(x=120.0, y=-45.0, z=2.0),
    ),
    SensorDefinition(
        sensor_id="ADSB-01",
        sensor_type=SensorType.ADSB,
        name="ADS-B Ground Receiver",
        range_km=200.0,
        position_accuracy_m=50.0,
        velocity_accuracy_mps=5.0,
        update_rate_seconds=2.0,
        reliability_score=0.78,
        detection_probability=0.70,
        id_prefix="ADSB",
        coordinate_offset=Position3D(x=-200.0, y=80.0, z=0),
    ),
    # --- New modalities ---
    SensorDefinition(
        sensor_id="RF-01",
        sensor_type=SensorType.PASSIVE_RF,
        name="RF Emission Detector",
        range_km=80.0,
        position_accuracy_m=800.0,
        velocity_accuracy_mps=0.0,
        update_rate_seconds=2.0,
        reliability_score=0.70,
        detection_probability=0.60,
        id_prefix="RF",
        coordinate_offset=Position3D(x=50.0, y=30.0, z=5.0),
        rf_emission_only=True,
    ),
    SensorDefinition(
        sensor_id="ACOUSTIC-01",
        sensor_type=SensorType.ACOUSTIC,
        name="Acoustic Array",
        range_km=5.0,
        position_accuracy_m=200.0,
        velocity_accuracy_mps=0.0,
        update_rate_seconds=4.0,
        reliability_score=0.55,
        detection_probability=0.50,
        id_prefix="AC",
        coordinate_offset=Position3D(x=0, y=0, z=0),
        weather_sensitive=True,
    ),
    SensorDefinition(
        sensor_id="SAT-01",
        sensor_type=SensorType.SATELLITE,
        name="Satellite Observation",
        range_km=500.0,
        position_accuracy_m=100.0,
        velocity_accuracy_mps=10.0,
        update_rate_seconds=30.0,
        reliability_score=0.65,
        detection_probability=0.85,
        id_prefix="SAT",
        coordinate_offset=Position3D(x=0, y=0, z=0),
    ),
    SensorDefinition(
        sensor_id="CAM-01",
        sensor_type=SensorType.GROUND_CAMERA,
        name="Ground Surveillance Camera",
        range_km=8.0,
        position_accuracy_m=3.0,
        velocity_accuracy_mps=1.0,
        update_rate_seconds=2.0,
        reliability_score=0.88,
        detection_probability=0.75,
        id_prefix="CAM",
        coordinate_offset=Position3D(x=0, y=0, z=3.0),
        fov_degrees=90.0,
        camera_heading_deg=45.0,
    ),
]


def definition_to_sensor_info(defn: SensorDefinition) -> SensorInfo:
    """Convert a catalog entry to a registry SensorInfo model."""
    return SensorInfo(
        sensor_id=defn.sensor_id,
        sensor_type=defn.sensor_type,
        name=defn.name,
        range_km=defn.range_km,
        position_accuracy_m=defn.position_accuracy_m,
        velocity_accuracy_mps=defn.velocity_accuracy_mps,
        update_rate_seconds=defn.update_rate_seconds,
        reliability_score=defn.reliability_score,
        detection_probability=defn.detection_probability,
        operational_status=OperationalStatus.ONLINE,
        coordinate_offset=defn.coordinate_offset,
        is_active=True,
    )


def get_definition(sensor_id: str) -> SensorDefinition | None:
    return next((d for d in SENSOR_CATALOG if d.sensor_id == sensor_id), None)
