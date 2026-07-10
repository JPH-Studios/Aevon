"""Sensor simulation engine — generates realistic multi-sensor observations."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from datetime import datetime, timezone

import numpy as np

from app.config import settings
from app.models import Position3D, SensorType, Uncertainty, Velocity3D
from app.sensor_catalog import SENSOR_CATALOG, SensorDefinition
from app.simulation_models import (
    ObjectType,
    SimulatedAirObject,
    SimulatedDetection,
    SimulationSnapshot,
)
from app.sensors import SensorRegistry, create_default_sensor_registry


# Object types that emit RF signatures detectable by passive RF sensors
_RF_EMITTING_TYPES = {
    ObjectType.COMMERCIAL_AIRCRAFT,
    ObjectType.MILITARY_AIRCRAFT,
    ObjectType.DRONE,
}


@dataclass
class _AirObjectState:
    """Internal mutable state for a simulated airborne object."""

    object_id: str
    object_type: ObjectType
    x: float
    y: float
    z: float
    vx: float
    vy: float
    vz: float
    heading_deg: float
    turn_rate_deg_s: float = 0.0


def _heading_from_velocity(vx: float, vy: float) -> float:
    """Compute heading in degrees (0=North, clockwise)."""
    return (math.degrees(math.atan2(vx, vy)) + 360.0) % 360.0


def _speed(vx: float, vy: float, vz: float = 0.0) -> float:
    return math.sqrt(vx * vx + vy * vy + vz * vz)


def _distance_m(x1: float, y1: float, x2: float, y2: float) -> float:
    return math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)


def _angle_diff_deg(a: float, b: float) -> float:
    diff = abs(a - b) % 360.0
    return min(diff, 360.0 - diff)


class SensorSimulationEngine:
    """
    Simulates multiple airborne objects and produces heterogeneous,
    noisy sensor observations from seven sensor modalities.

    Sensors have different ranges, accuracies, update rates, and
    failure modes including temporary degradation and weather effects.
    """

    def __init__(self, registry: SensorRegistry | None = None, seed: int | None = 42) -> None:
        self.registry = registry or create_default_sensor_registry()
        self._rng = np.random.default_rng(seed)
        self._random = random.Random(seed)
        self._sim_time: float = 0.0
        self._last_real_time: datetime | None = None
        self._objects: list[_AirObjectState] = self._create_initial_objects()
        self._sensor_last_update: dict[tuple[str, str], float] = {}
        self._native_id_map: dict[tuple[str, str], str] = {}
        self._profiles: list[SensorDefinition] = list(SENSOR_CATALOG)

        # Dynamic environmental / health simulation state
        self._degradation_until: dict[str, float] = {}
        self._weather_factor: float = 1.0
        self._weather_change_at: float = 0.0

    @property
    def simulation_time_seconds(self) -> float:
        return self._sim_time

    def get_degradation_factors(self) -> dict[str, float]:
        """Current degradation multipliers per sensor (for health monitor)."""
        factors: dict[str, float] = {}
        for profile in self._profiles:
            if self._sim_time < self._degradation_until.get(profile.sensor_id, 0.0):
                factors[profile.sensor_id] = settings.sensor_degradation_factor
            else:
                factors[profile.sensor_id] = 1.0
        return factors

    def _create_initial_objects(self) -> list[_AirObjectState]:
        """Bootstrap a diverse set of airborne objects in the operational airspace."""
        scenarios = [
            ("OBJ-001", ObjectType.COMMERCIAL_AIRCRAFT, 5000, 8000, 10000, 180, -20, 0, 0.0),
            ("OBJ-002", ObjectType.MILITARY_AIRCRAFT, -12000, 15000, 8000, 220, 40, 0, 0.3),
            ("OBJ-003", ObjectType.HELICOPTER, 3000, -4000, 800, 25, 15, 0, -0.8),
            ("OBJ-004", ObjectType.DRONE, -6000, -3000, 400, 35, -25, 2, 1.2),
            ("OBJ-005", ObjectType.COMMERCIAL_AIRCRAFT, 15000, -10000, 11000, -160, 10, 0, 0.0),
            ("OBJ-006", ObjectType.UNKNOWN, -8000, 6000, 2500, 90, 60, -5, -0.5),
        ]
        objects: list[_AirObjectState] = []
        for obj_id, obj_type, x, y, z, vx, vy, vz, turn_rate in scenarios:
            heading = _heading_from_velocity(vx, vy)
            objects.append(
                _AirObjectState(
                    object_id=obj_id,
                    object_type=obj_type,
                    x=float(x),
                    y=float(y),
                    z=float(z),
                    vx=float(vx),
                    vy=float(vy),
                    vz=float(vz),
                    heading_deg=heading,
                    turn_rate_deg_s=turn_rate,
                )
            )
        return objects

    def advance(self, dt_seconds: float) -> None:
        """Advance all object positions and environmental conditions."""
        if dt_seconds <= 0:
            return

        self._sim_time += dt_seconds
        self._update_environment()

        for obj in self._objects:
            obj.heading_deg = (obj.heading_deg + obj.turn_rate_deg_s * dt_seconds) % 360.0

            if abs(obj.turn_rate_deg_s) > 0.01:
                heading_rad = math.radians(obj.heading_deg)
                speed = _speed(obj.vx, obj.vy)
                obj.vx = speed * math.sin(heading_rad)
                obj.vy = speed * math.cos(heading_rad)

            obj.x += obj.vx * dt_seconds
            obj.y += obj.vy * dt_seconds
            obj.z += obj.vz * dt_seconds

            obj.z = max(200.0, min(15000.0, obj.z))

            if abs(obj.x) > 25000 or abs(obj.y) > 25000:
                obj.vx *= -1
                obj.vy *= -1
                obj.heading_deg = _heading_from_velocity(obj.vx, obj.vy)

    def _update_environment(self) -> None:
        """Simulate weather changes and random sensor degradation events."""
        if self._sim_time >= self._weather_change_at:
            self._weather_factor = self._random.uniform(0.45, 1.0)
            self._weather_change_at = self._sim_time + self._random.uniform(30.0, 90.0)

        for profile in self._profiles:
            if self._sim_time >= self._degradation_until.get(profile.sensor_id, 0.0):
                if self._random.random() < settings.sensor_degradation_probability:
                    duration = settings.sensor_degradation_duration_seconds
                    self._degradation_until[profile.sensor_id] = self._sim_time + duration

    def _sync_to_real_time(self) -> None:
        """Advance simulation based on wall-clock elapsed time since last snapshot."""
        now = datetime.now(timezone.utc)
        if self._last_real_time is None:
            self._last_real_time = now
            return

        elapsed = (now - self._last_real_time).total_seconds()
        self._last_real_time = now
        self.advance(min(elapsed, 2.0))

    def _object_to_model(self, obj: _AirObjectState) -> SimulatedAirObject:
        return SimulatedAirObject(
            object_id=obj.object_id,
            object_type=obj.object_type,
            position=Position3D(x=obj.x, y=obj.y, z=obj.z),
            velocity=Velocity3D(vx=obj.vx, vy=obj.vy, vz=obj.vz),
            altitude=obj.z,
            heading_deg=round(obj.heading_deg, 1),
        )

    def _get_native_id(self, sensor_id: str, object_id: str, prefix: str) -> str:
        key = (sensor_id, object_id)
        if key not in self._native_id_map:
            suffix = self._random.randint(1000, 9999)
            self._native_id_map[key] = f"{prefix}-{suffix}"
        return self._native_id_map[key]

    def _is_degraded(self, profile: SensorDefinition) -> bool:
        return self._sim_time < self._degradation_until.get(profile.sensor_id, 0.0)

    def _effective_detection_probability(self, profile: SensorDefinition) -> float:
        prob = profile.detection_probability
        if profile.weather_sensitive:
            prob *= self._weather_factor
        if self._is_degraded(profile):
            prob *= 0.75
        return prob

    def _in_range(self, obj: _AirObjectState, profile: SensorDefinition) -> bool:
        sensor_x = profile.coordinate_offset.x
        sensor_y = profile.coordinate_offset.y
        dist_km = _distance_m(obj.x, obj.y, sensor_x, sensor_y) / 1000.0
        return dist_km <= profile.range_km

    def _in_camera_fov(self, obj: _AirObjectState, profile: SensorDefinition) -> bool:
        if profile.fov_degrees is None:
            return True
        sensor_x = profile.coordinate_offset.x
        sensor_y = profile.coordinate_offset.y
        bearing = _heading_from_velocity(obj.x - sensor_x, obj.y - sensor_y)
        return _angle_diff_deg(bearing, profile.camera_heading_deg) <= profile.fov_degrees / 2.0

    def _can_detect_object(self, obj: _AirObjectState, profile: SensorDefinition) -> bool:
        if not self._in_range(obj, profile):
            return False
        if profile.rf_emission_only and obj.object_type not in _RF_EMITTING_TYPES:
            return False
        if profile.sensor_type == SensorType.GROUND_CAMERA and not self._in_camera_fov(obj, profile):
            return False
        return True

    def _should_sensor_report(self, profile: SensorDefinition, object_id: str) -> bool:
        """Check update rate and detection probability for this sensor-object pair."""
        key = (profile.sensor_id, object_id)
        last = self._sensor_last_update.get(key, -profile.update_rate_seconds)

        if self._sim_time - last < profile.update_rate_seconds:
            return False

        if self._random.random() > self._effective_detection_probability(profile):
            return False

        self._sensor_last_update[key] = self._sim_time
        return True

    def _add_noise(self, value: float, std: float) -> float:
        return float(value + self._rng.normal(0.0, std))

    def _compute_confidence(self, profile: SensorDefinition, position_std: float) -> float:
        """Derive detection confidence from sensor reliability and noise."""
        base = profile.reliability_score
        noise_penalty = min(0.25, position_std / 500.0)
        confidence = base - noise_penalty

        if self._is_degraded(profile):
            confidence *= settings.sensor_degradation_factor

        if profile.weather_sensitive:
            confidence *= self._weather_factor

        if profile.sensor_type == SensorType.PASSIVE_RF:
            confidence *= 0.85

        return round(max(0.1, min(1.0, confidence)), 3)

    def _generate_detection(
        self, obj: _AirObjectState, profile: SensorDefinition, timestamp: datetime
    ) -> SimulatedDetection:
        """
        Produce a noisy observation in the sensor's native coordinate frame.
        Ingestion later applies the coordinate offset correction.
        """
        pos_std = profile.position_accuracy_m
        vel_std = profile.velocity_accuracy_mps

        if self._is_degraded(profile):
            pos_std *= 1.8
            vel_std *= 1.5

        noisy_x = self._add_noise(obj.x - profile.coordinate_offset.x, pos_std)
        noisy_y = self._add_noise(obj.y - profile.coordinate_offset.y, pos_std)
        noisy_z = self._add_noise(obj.z - profile.coordinate_offset.z, pos_std * 0.5)

        # RF sensors provide rough bearing-based position, not exact coordinates
        if profile.sensor_type == SensorType.PASSIVE_RF:
            bearing_error = self._rng.normal(0.0, math.radians(8.0))
            dist = _distance_m(obj.x, obj.y, profile.coordinate_offset.x, profile.coordinate_offset.y)
            bearing = math.atan2(obj.x - profile.coordinate_offset.x, obj.y - profile.coordinate_offset.y)
            bearing += bearing_error
            noisy_x = profile.coordinate_offset.x + dist * math.sin(bearing)
            noisy_y = profile.coordinate_offset.y + dist * math.cos(bearing)
            noisy_z = self._add_noise(obj.z, pos_std * 0.3)

        noisy_vx = self._add_noise(obj.vx, vel_std) if vel_std > 0 else 0.0
        noisy_vy = self._add_noise(obj.vy, vel_std) if vel_std > 0 else 0.0
        noisy_vz = self._add_noise(obj.vz, vel_std * 0.5) if vel_std > 0 else 0.0

        confidence = self._compute_confidence(profile, pos_std)
        native_id = self._get_native_id(profile.sensor_id, obj.object_id, profile.id_prefix)

        metadata: dict = {
            "object_type": obj.object_type.value,
            "heading_deg": round(obj.heading_deg, 1),
            "ground_truth_object_id": obj.object_id,
            "sensor_degraded": self._is_degraded(profile),
        }

        if profile.sensor_type == SensorType.PASSIVE_RF:
            metadata["classification_hint"] = obj.object_type.value
            metadata["emission_detected"] = True

        if profile.weather_sensitive:
            metadata["weather_factor"] = round(self._weather_factor, 2)

        return SimulatedDetection(
            sensor_id=profile.sensor_id,
            sensor_type=profile.sensor_type,
            native_object_id=native_id,
            timestamp=timestamp,
            position=Position3D(x=noisy_x, y=noisy_y, z=noisy_z),
            velocity=Velocity3D(vx=noisy_vx, vy=noisy_vy, vz=noisy_vz),
            altitude=noisy_z,
            uncertainty=Uncertainty(
                position_std_m=pos_std,
                velocity_std_mps=vel_std if vel_std > 0 else None,
            ),
            confidence=confidence,
            metadata=metadata,
        )

    def get_snapshot(self, advance: bool = True) -> SimulationSnapshot:
        """
        Return current ground-truth objects and all active sensor detections.
        Advances simulation time by default based on wall-clock elapsed time.
        """
        if advance:
            self._sync_to_real_time()

        timestamp = datetime.now(timezone.utc)
        detections: list[SimulatedDetection] = []

        for profile in self._profiles:
            for obj in self._objects:
                if not self._can_detect_object(obj, profile):
                    continue
                if not self._should_sensor_report(profile, obj.object_id):
                    continue
                detections.append(self._generate_detection(obj, profile, timestamp))

        return SimulationSnapshot(
            timestamp=timestamp,
            simulation_time_seconds=round(self._sim_time, 2),
            objects=[self._object_to_model(o) for o in self._objects],
            detections=detections,
        )

    def reset(self, seed: int | None = 42) -> None:
        """Reset simulation to initial state."""
        self._rng = np.random.default_rng(seed)
        self._random = random.Random(seed)
        self._sim_time = 0.0
        self._last_real_time = None
        self._objects = self._create_initial_objects()
        self._sensor_last_update.clear()
        self._native_id_map.clear()
        self._degradation_until.clear()
        self._weather_factor = 1.0
        self._weather_change_at = 0.0


# Singleton — initialized in main.py with shared sensor registry
simulation_engine: SensorSimulationEngine | None = None
