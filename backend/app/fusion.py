"""Multi-sensor fusion engine — associates detections and deduplicates tracks."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.config import settings
from app.models import (
    FusedObject,
    OperationalStatus,
    Position3D,
    RawSensorDetection,
    SensorInfo,
    Velocity3D,
)


@dataclass
class _WeightedDetection:
    """Detection enriched with fusion weights."""

    detection: RawSensorDetection
    confidence: float
    sensor_reliability: float
    health_factor: float = 1.0


@dataclass
class _InternalTrack:
    """Persistent fused track state."""

    track_id: str
    position: Position3D
    velocity: Velocity3D
    altitude: float
    confidence: float
    contributing_sensors: list[str] = field(default_factory=list)
    object_type: str | None = None
    last_updated: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class FusionEngine:
    """
    Associates noisy detections from independent sensors into unified tracks.

    Native sensor IDs are never used for matching — only spatial, velocity,
    and temporal proximity with uncertainty-weighted fusion.

    Fusion weights each measurement by detection confidence, sensor reliability,
    operational health, and measurement uncertainty (σ²).
    """

    VELOCITY_GATE_MPS: float = 40.0
    ASSOCIATION_THRESHOLD: float = 0.4
    TRACK_STALE_SECONDS: float = 30.0
    TRACK_ID_PREFIX: str = "AEVON_TRACK_"

    def __init__(self) -> None:
        self._tracks: dict[str, _InternalTrack] = {}
        self._next_track_num: int = 1
        self._sensor_reliability: dict[str, float] = {}
        self._sensor_status: dict[str, OperationalStatus] = {}
        self._last_affected: set[str] = set()

    def set_sensor_registry(self, sensors: list[SensorInfo]) -> None:
        self._sensor_reliability = {s.sensor_id: s.reliability_score for s in sensors}
        self._sensor_status = {s.sensor_id: s.operational_status for s in sensors}

    def update_sensor_reliability(self, reliability_map: dict[str, float]) -> None:
        """Apply dynamic reliability from the health monitor."""
        self._sensor_reliability.update(reliability_map)

    def update_sensor_status(self, status_map: dict[str, OperationalStatus]) -> None:
        self._sensor_status.update(status_map)

    @property
    def fused_objects(self) -> list[FusedObject]:
        return [self._to_fused_object(t) for t in self._tracks.values()]

    @property
    def last_affected_track_ids(self) -> set[str]:
        return set(self._last_affected)

    def process_detections(self, detections: list[RawSensorDetection]) -> list[FusedObject]:
        self._last_affected = set()
        if not detections:
            return []

        weighted = [self._enrich(d) for d in detections if self._is_usable(d)]
        if not weighted:
            return self.fused_objects

        assigned: dict[str, list[_WeightedDetection]] = {tid: [] for tid in self._tracks}
        unassigned: list[_WeightedDetection] = []
        claimed_tracks: set[str] = set()

        for wd in sorted(weighted, key=lambda w: w.confidence * w.sensor_reliability, reverse=True):
            track_id = self._match_existing_track(wd, exclude=claimed_tracks)
            if track_id:
                assigned[track_id].append(wd)
                claimed_tracks.add(track_id)
            else:
                unassigned.append(wd)

        for track_id, group in assigned.items():
            if group:
                self._update_track(track_id, group)
                self._last_affected.add(track_id)

        clusters = self._cluster_detections(unassigned)
        for cluster in clusters:
            track_id = self._allocate_track_id()
            self._tracks[track_id] = self._fuse_cluster(track_id, cluster)
            self._last_affected.add(track_id)

        latest = max(d.timestamp for d in detections)
        self._prune_stale_tracks(latest)

        return self.fused_objects

    def get_affected_objects(self) -> list[FusedObject]:
        """Tracks created or updated in the last processing batch."""
        return [
            self._to_fused_object(self._tracks[tid])
            for tid in self._last_affected
            if tid in self._tracks
        ]

    def _is_usable(self, detection: RawSensorDetection) -> bool:
        status = self._sensor_status.get(detection.sensor_id, OperationalStatus.ONLINE)
        return status != OperationalStatus.OFFLINE

    def _enrich(self, detection: RawSensorDetection) -> _WeightedDetection:
        confidence = detection.confidence
        if confidence <= 0:
            confidence = self._parse_confidence(detection.metadata)

        reliability = self._sensor_reliability.get(detection.sensor_id, 0.75)
        status = self._sensor_status.get(detection.sensor_id, OperationalStatus.ONLINE)
        health_factor = 1.0 if status == OperationalStatus.ONLINE else 0.6

        return _WeightedDetection(
            detection=detection,
            confidence=confidence,
            sensor_reliability=reliability,
            health_factor=health_factor,
        )

    @staticmethod
    def _parse_confidence(metadata: dict) -> float:
        raw = metadata.get("confidence", 0.7)
        try:
            return max(0.0, min(1.0, float(raw)))
        except (TypeError, ValueError):
            return 0.7

    def _match_existing_track(
        self, wd: _WeightedDetection, exclude: set[str]
    ) -> str | None:
        best_id: str | None = None
        best_score = 0.0
        det = wd.detection

        for track_id, track in self._tracks.items():
            if track_id in exclude:
                continue
            score = self._association_score(det, track, wd)
            if score > best_score:
                best_score = score
                best_id = track_id

        return best_id if best_score >= self.ASSOCIATION_THRESHOLD else None

    def _association_score(
        self, det: RawSensorDetection, track: _InternalTrack, wd: _WeightedDetection
    ) -> float:
        dist = self._position_distance(det.position, track.position)
        pos_gate = max(
            det.uncertainty.position_std_m * 3,
            settings.position_association_threshold_m * 0.3,
        )
        if dist > pos_gate:
            return 0.0

        spatial_score = 1.0 - min(1.0, dist / pos_gate)

        det_vel = det.velocity or Velocity3D()
        vel_diff = self._velocity_difference(det_vel, track.velocity)
        if vel_diff > self.VELOCITY_GATE_MPS:
            return 0.0
        velocity_score = 1.0 - min(1.0, vel_diff / self.VELOCITY_GATE_MPS)

        dt = abs((det.timestamp - track.last_updated).total_seconds())
        if dt > settings.fusion_time_window_seconds * 2:
            return 0.0
        time_score = 1.0 - min(1.0, dt / (settings.fusion_time_window_seconds * 2))

        quality = wd.confidence * wd.sensor_reliability * wd.health_factor
        return (0.5 * spatial_score + 0.3 * velocity_score + 0.2 * time_score) * quality

    def _cluster_detections(self, items: list[_WeightedDetection]) -> list[list[_WeightedDetection]]:
        if not items:
            return []

        n = len(items)
        parent = list(range(n))

        def find(i: int) -> int:
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        def union(i: int, j: int) -> None:
            pi, pj = find(i), find(j)
            if pi != pj:
                parent[pi] = pj

        for i in range(n):
            for j in range(i + 1, n):
                if items[i].detection.sensor_id == items[j].detection.sensor_id:
                    continue
                if self._detections_associated(items[i].detection, items[j].detection):
                    union(i, j)

        groups: dict[int, list[_WeightedDetection]] = {}
        for i, item in enumerate(items):
            root = find(i)
            groups.setdefault(root, []).append(item)

        return list(groups.values())

    def _detections_associated(self, a: RawSensorDetection, b: RawSensorDetection) -> bool:
        dist = self._position_distance(a.position, b.position)
        combined_std = math.sqrt(
            a.uncertainty.position_std_m**2 + b.uncertainty.position_std_m**2
        )
        gate = max(combined_std * 2.5, 80.0)
        if dist > gate:
            return False

        va = a.velocity or Velocity3D()
        vb = b.velocity or Velocity3D()
        if self._velocity_difference(va, vb) > self.VELOCITY_GATE_MPS:
            return False

        dt = abs((a.timestamp - b.timestamp).total_seconds())
        if dt > settings.fusion_time_window_seconds:
            return False

        return True

    def _update_track(self, track_id: str, group: list[_WeightedDetection]) -> None:
        prior = self._tracks.get(track_id)
        self._tracks[track_id] = self._fuse_cluster(track_id, group, prior=prior)

    def _fuse_cluster(
        self,
        track_id: str,
        group: list[_WeightedDetection],
        prior: _InternalTrack | None = None,
    ) -> _InternalTrack:
        pos = self._weighted_position(group)
        vel = self._weighted_velocity(group)
        batch_sensors = {wd.detection.sensor_id for wd in group}
        prior_sensors = set(prior.contributing_sensors) if prior else set()
        sensors = sorted(prior_sensors | batch_sensors)
        confidence = self._compute_confidence(group, total_sensor_count=len(sensors))
        latest = max(wd.detection.timestamp for wd in group)
        object_type = self._extract_object_type(group) or (prior.object_type if prior else None)

        return _InternalTrack(
            track_id=track_id,
            position=pos,
            velocity=vel,
            altitude=pos.z,
            confidence=confidence,
            contributing_sensors=sensors,
            object_type=object_type,
            last_updated=latest,
        )

    def _measurement_weight(self, wd: _WeightedDetection) -> float:
        """
        Fusion weight = (confidence × reliability × health) / σ²

        Degraded sensors automatically contribute less to the fused estimate.
        """
        std = max(wd.detection.uncertainty.position_std_m, 1.0)
        quality = wd.confidence * wd.sensor_reliability * wd.health_factor
        return quality / (std * std)

    def _weighted_position(self, group: list[_WeightedDetection]) -> Position3D:
        weights = [self._measurement_weight(wd) for wd in group]
        total = sum(weights) or 1.0
        x = sum(w * wd.detection.position.x for w, wd in zip(weights, group)) / total
        y = sum(w * wd.detection.position.y for w, wd in zip(weights, group)) / total
        z = sum(w * wd.detection.position.z for w, wd in zip(weights, group)) / total
        return Position3D(x=x, y=y, z=z)

    def _weighted_velocity(self, group: list[_WeightedDetection]) -> Velocity3D:
        weights = [self._measurement_weight(wd) for wd in group]
        total = sum(weights) or 1.0
        vx = sum(w * (wd.detection.velocity.vx if wd.detection.velocity else 0.0) for w, wd in zip(weights, group)) / total
        vy = sum(w * (wd.detection.velocity.vy if wd.detection.velocity else 0.0) for w, wd in zip(weights, group)) / total
        vz = sum(w * (wd.detection.velocity.vz if wd.detection.velocity else 0.0) for w, wd in zip(weights, group)) / total
        return Velocity3D(vx=vx, vy=vy, vz=vz)

    def _compute_confidence(
        self, group: list[_WeightedDetection], total_sensor_count: int = 1
    ) -> float:
        sensor_bonus = {1: 0.35, 2: 0.55, 3: 0.70, 4: 0.80, 5: 0.88}.get(
            min(total_sensor_count, 5), 0.92
        )

        positions = [wd.detection.position for wd in group]
        if len(positions) > 1:
            cx = sum(p.x for p in positions) / len(positions)
            cy = sum(p.y for p in positions) / len(positions)
            cz = sum(p.z for p in positions) / len(positions)
            spread = math.sqrt(
                sum((p.x - cx) ** 2 + (p.y - cy) ** 2 + (p.z - cz) ** 2 for p in positions)
                / len(positions)
            )
            consistency = max(0.0, 1.0 - spread / 200.0)
        else:
            consistency = 0.7

        avg_reliability = sum(wd.sensor_reliability * wd.health_factor for wd in group) / len(group)
        avg_detection_conf = sum(wd.confidence for wd in group) / len(group)

        raw = (
            0.35 * sensor_bonus
            + 0.30 * consistency
            + 0.20 * avg_reliability
            + 0.15 * avg_detection_conf
        )
        return round(max(settings.min_fusion_confidence, min(1.0, raw)), 3)

    def _prune_stale_tracks(self, reference_time: datetime) -> None:
        stale = [
            tid
            for tid, track in self._tracks.items()
            if abs((reference_time - track.last_updated).total_seconds()) > self.TRACK_STALE_SECONDS
            and tid not in self._last_affected
        ]
        for tid in stale:
            del self._tracks[tid]

    def _allocate_track_id(self) -> str:
        track_id = f"{self.TRACK_ID_PREFIX}{self._next_track_num:03d}"
        self._next_track_num += 1
        return track_id

    def _to_fused_object(self, track: _InternalTrack) -> FusedObject:
        return FusedObject(
            track_id=track.track_id,
            position=track.position,
            velocity=track.velocity,
            altitude=track.altitude,
            confidence=track.confidence,
            contributing_sensors=track.contributing_sensors,
            object_type=track.object_type,
            last_updated=track.last_updated,
        )

    @staticmethod
    def _extract_object_type(group: list[_WeightedDetection]) -> str | None:
        for wd in group:
            obj_type = wd.detection.metadata.get("object_type")
            if obj_type:
                return str(obj_type)
            hint = wd.detection.metadata.get("classification_hint")
            if hint:
                return str(hint)
        return None

    @staticmethod
    def _position_distance(a: Position3D, b: Position3D) -> float:
        return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2)

    @staticmethod
    def _velocity_difference(a: Velocity3D, b: Velocity3D) -> float:
        return math.sqrt((a.vx - b.vx) ** 2 + (a.vy - b.vy) ** 2 + (a.vz - b.vz) ** 2)

    def clear(self) -> None:
        self._tracks.clear()
        self._next_track_num = 1
        self._last_affected.clear()
