"""Pydantic data models for simulated sensor output."""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from app.models import Position3D, SensorType, Uncertainty, Velocity3D


class ObjectType(str, Enum):
    """Category of airborne object in the simulation."""

    COMMERCIAL_AIRCRAFT = "commercial_aircraft"
    MILITARY_AIRCRAFT = "military_aircraft"
    HELICOPTER = "helicopter"
    DRONE = "drone"
    UNKNOWN = "unknown"


class SimulatedAirObject(BaseModel):
    """Ground-truth state of an airborne object."""

    object_id: str
    object_type: ObjectType
    position: Position3D
    velocity: Velocity3D
    altitude: float = Field(..., description="Altitude above reference (m)")
    heading_deg: float = Field(..., description="Heading in degrees (0=North, clockwise)")


class SimulatedDetection(BaseModel):
    """Noisy sensor observation of an airborne object."""

    sensor_id: str
    sensor_type: SensorType
    native_object_id: str
    timestamp: datetime
    position: Position3D
    velocity: Velocity3D
    altitude: float = Field(..., description="Reported altitude (m)")
    uncertainty: Uncertainty
    confidence: float = Field(..., ge=0.0, le=1.0)
    metadata: dict = Field(default_factory=dict)


class SimulationSnapshot(BaseModel):
    """Current simulation state and all active sensor detections."""

    timestamp: datetime
    simulation_time_seconds: float
    objects: list[SimulatedAirObject]
    detections: list[SimulatedDetection]
