"""Threat analysis layer — explainable threat prioritization for fused tracks."""

from __future__ import annotations

import math

from pydantic import BaseModel

from app.config import settings
from app.models import FusedObject, Position3D, ThreatLevel, Velocity3D


class _ScoreFactor(BaseModel):
    """Single explainable contribution to the threat score."""

    points: int
    reason: str


class ThreatAnalysisLayer:
    """
    Deterministic, rule-based threat prioritization for fused tracks.

    Evaluates proximity and approach to the protected Ground Control Station (GCS),
    kinematics, object classification, and fusion quality.
    """

    HIGH_VELOCITY_MPS: float = 250.0
    ELEVATED_VELOCITY_MPS: float = 150.0
    MODERATE_VELOCITY_MPS: float = 80.0

    LOW_ALTITUDE_M: float = 1000.0
    VERY_LOW_ALTITUDE_M: float = 500.0
    MEDIUM_ALTITUDE_M: float = 3000.0

    APPROACH_STRONG: float = 0.7
    APPROACH_MODERATE: float = 0.4

    OBJECT_TYPE_POINTS: dict[str, int] = {
        "military_aircraft": 15,
        "drone": 12,
        "unknown": 10,
        "helicopter": 8,
        "commercial_aircraft": 3,
    }

    OBJECT_TYPE_LABELS: dict[str, str] = {
        "military_aircraft": "Military aircraft identified",
        "drone": "Drone detected in monitored airspace",
        "unknown": "Unknown object type",
        "helicopter": "Helicopter in monitored airspace",
        "commercial_aircraft": "Commercial aircraft",
    }

    def assess(self, fused_object: FusedObject) -> FusedObject:
        factors = self._collect_factors(fused_object)
        raw_score = sum(f.points for f in factors)
        threat_score = max(0, min(100, raw_score))
        threat_level = self._score_to_level(threat_score)
        reasons = [f.reason for f in factors if f.points > 0]

        if not reasons:
            reasons = ["No significant threat indicators"]

        return fused_object.model_copy(
            update={
                "threat_score": threat_score,
                "threat_level": threat_level,
                "threat_reasons": reasons,
            }
        )

    def assess_all(self, fused_objects: list[FusedObject]) -> list[FusedObject]:
        return [self.assess(obj) for obj in fused_objects]

    def _collect_factors(self, obj: FusedObject) -> list[_ScoreFactor]:
        factors: list[_ScoreFactor] = []
        gcs = settings.gcs_position

        factors.extend(self._distance_factors(obj.position, gcs))
        factors.extend(self._velocity_factors(obj.velocity))
        factors.extend(self._approach_factors(obj.position, obj.velocity, gcs))
        factors.extend(self._altitude_factors(obj.altitude))
        factors.extend(self._object_type_factors(obj.object_type))
        factors.extend(self._sensor_factors(obj.contributing_sensors))
        factors.extend(self._confidence_factors(obj.confidence))

        return factors

    def _distance_factors(self, position: Position3D, gcs: Position3D) -> list[_ScoreFactor]:
        dist = self._horizontal_distance(position, gcs)

        if dist <= settings.gcs_critical_radius_m:
            return [_ScoreFactor(points=25, reason="Within critical range of protected zone")]
        if dist <= settings.gcs_high_radius_m:
            return [_ScoreFactor(points=18, reason="Approaching protected zone")]
        if dist <= settings.gcs_monitor_radius_m:
            return [_ScoreFactor(points=10, reason="Within extended monitoring range")]

        return []

    def _velocity_factors(self, velocity: Velocity3D) -> list[_ScoreFactor]:
        speed = self._speed(velocity)

        if speed >= self.HIGH_VELOCITY_MPS:
            return [_ScoreFactor(points=20, reason="High velocity detected")]
        if speed >= self.ELEVATED_VELOCITY_MPS:
            return [_ScoreFactor(points=12, reason="Elevated velocity")]
        if speed >= self.MODERATE_VELOCITY_MPS:
            return [_ScoreFactor(points=5, reason="Moderate velocity")]

        return []

    def _approach_factors(
        self, position: Position3D, velocity: Velocity3D, gcs: Position3D
    ) -> list[_ScoreFactor]:
        to_gcs_x = gcs.x - position.x
        to_gcs_y = gcs.y - position.y
        dist_h = math.sqrt(to_gcs_x**2 + to_gcs_y**2)

        if dist_h < 100.0:
            return []

        dir_x, dir_y = to_gcs_x / dist_h, to_gcs_y / dist_h
        speed_h = math.sqrt(velocity.vx**2 + velocity.vy**2)

        if speed_h < 5.0:
            return []

        approach = (velocity.vx * dir_x + velocity.vy * dir_y) / speed_h

        if approach >= self.APPROACH_STRONG:
            return [_ScoreFactor(points=20, reason="Object approaching protected zone")]
        if approach >= self.APPROACH_MODERATE:
            return [_ScoreFactor(points=10, reason="Movement toward protected area")]

        return []

    def _altitude_factors(self, altitude: float) -> list[_ScoreFactor]:
        if altitude <= self.VERY_LOW_ALTITUDE_M:
            return [_ScoreFactor(points=15, reason=f"Very low altitude ({altitude:.0f} m)")]
        if altitude <= self.LOW_ALTITUDE_M:
            return [_ScoreFactor(points=10, reason=f"Low altitude ({altitude:.0f} m)")]
        if altitude <= self.MEDIUM_ALTITUDE_M:
            return [_ScoreFactor(points=5, reason=f"Medium altitude ({altitude:.0f} m)")]

        return []

    def _object_type_factors(self, object_type: str | None) -> list[_ScoreFactor]:
        if not object_type:
            return []

        key = object_type.lower()
        points = self.OBJECT_TYPE_POINTS.get(key)
        label = self.OBJECT_TYPE_LABELS.get(key)

        if points and label:
            return [_ScoreFactor(points=points, reason=label)]

        return []

    def _sensor_factors(self, sensors: list[str]) -> list[_ScoreFactor]:
        count = len(sensors)

        if count >= 3:
            return [
                _ScoreFactor(
                    points=10,
                    reason=f"Confirmed by {count} independent sensors",
                )
            ]
        if count == 2:
            return [_ScoreFactor(points=6, reason="Confirmed by 2 independent sensors")]

        return [_ScoreFactor(points=0, reason="Single sensor only — unconfirmed track")]

    def _confidence_factors(self, confidence: float) -> list[_ScoreFactor]:
        if confidence >= 0.8:
            return [_ScoreFactor(points=5, reason="High fusion confidence")]
        if confidence < 0.5:
            return [_ScoreFactor(points=-8, reason="Low fusion confidence — requires verification")]

        return []

    @staticmethod
    def _score_to_level(score: int) -> ThreatLevel:
        if score >= 80:
            return ThreatLevel.CRITICAL
        if score >= 60:
            return ThreatLevel.HIGH
        if score >= 35:
            return ThreatLevel.MEDIUM
        return ThreatLevel.LOW

    @staticmethod
    def _speed(velocity: Velocity3D) -> float:
        return math.sqrt(velocity.vx**2 + velocity.vy**2 + velocity.vz**2)

    @staticmethod
    def _horizontal_distance(a: Position3D, b: Position3D) -> float:
        return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2)
