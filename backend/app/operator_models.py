"""Response models for the operator assistant API."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.models import ThreatLevel


class PriorityThreat(BaseModel):
    """A track flagged for operator attention."""

    track_id: str
    track_label: str = Field(..., description="Human-readable label, e.g. Track 003")
    threat_score: int = Field(..., ge=0, le=100)
    threat_level: ThreatLevel
    object_type: str | None = None
    confidence: float = Field(..., ge=0.0, le=1.0)
    contributing_sensors: list[str] = Field(default_factory=list)
    explanation: str


class SituationStats(BaseModel):
    """Aggregate counts for the current operational picture."""

    active_tracks: int = 0
    critical_threats: int = 0
    high_threats: int = 0
    medium_threats: int = 0
    low_threats: int = 0
    unknown_objects: int = 0
    active_sensors: int = 0
    multi_sensor_confirmed: int = 0


class OperationalSummaryResponse(BaseModel):
    """Operator assistant analysis of the current air situation."""

    timestamp: datetime
    situation_summary: str
    highest_priority_threats: list[PriorityThreat]
    recommended_attention: list[str]
    stats: SituationStats
