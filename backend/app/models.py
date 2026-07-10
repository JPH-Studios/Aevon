"""Pydantic data models for sensor detections, fused tracks, and API responses."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, computed_field


class ThreatLevel(str, Enum):
    """Categorical threat priority."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class TrackLifecycleState(str, Enum):
    """Lifecycle state of a persistent track."""

    NEW = "NEW"
    TENTATIVE = "TENTATIVE"
    CONFIRMED = "CONFIRMED"
    LOST = "LOST"
    DELETED = "DELETED"


class SensorType(str, Enum):
    """Supported sensor modalities."""

    RADAR = "radar"
    EO_IR = "eo_ir"
    ADSB = "adsb"
    ACOUSTIC = "acoustic"
    PASSIVE_RF = "passive_rf"
    SATELLITE = "satellite"
    GROUND_CAMERA = "ground_camera"


class OperationalStatus(str, Enum):
    """Current operational state of a sensor system."""

    ONLINE = "ONLINE"
    DEGRADED = "DEGRADED"
    OFFLINE = "OFFLINE"


class Position3D(BaseModel):
    """Unified 3D position in a common reference frame (meters)."""

    x: float = Field(..., description="East coordinate (m)")
    y: float = Field(..., description="North coordinate (m)")
    z: float = Field(..., description="Altitude (m)")


class Velocity3D(BaseModel):
    """Unified 3D velocity vector (m/s)."""

    vx: float = 0.0
    vy: float = 0.0
    vz: float = 0.0


class Uncertainty(BaseModel):
    """Measurement uncertainty for position and velocity."""

    position_std_m: float = Field(..., ge=0.0, description="Position standard deviation (m)")
    velocity_std_mps: Optional[float] = Field(None, ge=0.0, description="Velocity std (m/s)")


class RawSensorDetection(BaseModel):
    """Raw detection as received from a single sensor source."""

    sensor_id: str
    sensor_type: SensorType
    native_object_id: str = Field(..., description="Object ID in the sensor's native format")
    timestamp: datetime
    position: Position3D
    velocity: Optional[Velocity3D] = None
    uncertainty: Uncertainty
    confidence: float = Field(0.7, ge=0.0, le=1.0, description="Sensor-reported confidence")
    metadata: dict = Field(default_factory=dict)


class SensorInfo(BaseModel):
    """Registered sensor capability model."""

    sensor_id: str
    sensor_type: SensorType
    name: str
    range_km: float = Field(..., ge=0.0, description="Maximum detection range (km)")
    position_accuracy_m: float = Field(..., ge=0.0, description="Typical position error (m)")
    velocity_accuracy_mps: float = Field(0.0, ge=0.0, description="Typical velocity error (m/s)")
    update_rate_seconds: float = Field(..., gt=0.0, description="Nominal update interval (s)")
    reliability_score: float = Field(..., ge=0.0, le=1.0, description="Base reliability (0–1)")
    detection_probability: float = Field(..., ge=0.0, le=1.0, description="P(detect | in range)")
    operational_status: OperationalStatus = OperationalStatus.ONLINE
    coordinate_offset: Position3D = Field(default_factory=lambda: Position3D(x=0, y=0, z=0))
    is_active: bool = True

    @computed_field  # type: ignore[prop-decorator]
    @property
    def accuracy_rating(self) -> float:
        """Backward-compatible alias for reliability_score."""
        return self.reliability_score


class SensorHealth(BaseModel):
    """Runtime health and performance metrics for a sensor."""

    sensor_id: str
    sensor_type: SensorType
    name: str
    operational_status: OperationalStatus
    is_online: bool
    last_update: Optional[datetime] = None
    detection_count: int = 0
    average_confidence: float = Field(0.0, ge=0.0, le=1.0)
    reliability_score: float = Field(..., ge=0.0, le=1.0, description="Current dynamic reliability")
    position_accuracy_m: float = Field(..., ge=0.0)
    active_detections: int = 0


class TrackHistoryPoint(BaseModel):
    """Single point in a track's position history."""

    timestamp: datetime
    x: float
    y: float
    z: float


class FusedObject(BaseModel):
    """Unified track representing a single physical object across sensors."""

    track_id: str
    position: Position3D
    velocity: Velocity3D
    altitude: float = Field(..., description="Estimated altitude (m)")
    confidence: float = Field(..., ge=0.0, le=1.0)
    contributing_sensors: list[str] = Field(default_factory=list)
    last_updated: datetime
    object_type: Optional[str] = Field(None, description="Estimated object classification")
    threat_score: int = Field(0, ge=0, le=100)
    threat_level: ThreatLevel = ThreatLevel.LOW
    threat_reasons: list[str] = Field(default_factory=list)

    # Tracking engine fields
    track_state: TrackLifecycleState = TrackLifecycleState.NEW
    track_age_seconds: float = Field(0.0, ge=0.0)
    update_count: int = Field(0, ge=0)
    first_detected: Optional[datetime] = None
    average_confidence: float = Field(0.0, ge=0.0, le=1.0)
    predicted_position: Optional[Position3D] = None
    predicted_heading_deg: float = 0.0
    position_history: list[TrackHistoryPoint] = Field(default_factory=list)
    state_history: list[str] = Field(default_factory=list)


class ThreatAssessment(BaseModel):
    """Threat analysis output for a fused track."""

    track_id: str
    threat_score: int = Field(..., ge=0, le=100)
    threat_level: ThreatLevel
    reasons: list[str] = Field(default_factory=list)
    confidence: float = Field(..., ge=0.0, le=1.0)
    assessed_at: datetime


class DashboardSnapshot(BaseModel):
    """Real-time operational picture for the dashboard API."""

    timestamp: datetime
    fused_objects: list[FusedObject]
    active_sensors: list[SensorInfo]
    sensor_health: list[SensorHealth] = Field(default_factory=list)
    total_detections_ingested: int = 0
    simulation_detections: int = 0
    operational_summary: Optional[OperationalSummaryResponse] = None


from app.operator_models import OperationalSummaryResponse  # noqa: E402

DashboardSnapshot.model_rebuild()
