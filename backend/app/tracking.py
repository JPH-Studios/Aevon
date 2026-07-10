"""Tracking system — Kalman filtering, lifecycle management, and track history."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.config import settings
from app.kalman_filter import ConstantVelocityKalmanFilter
from app.models import (
    FusedObject,
    Position3D,
    TrackHistoryPoint,
    TrackLifecycleState,
    Velocity3D,
)


@dataclass
class _StateTransition:
    state: TrackLifecycleState
    timestamp: datetime


@dataclass
class _InternalTrack:
    """Full internal state for a single tracked object."""

    track_id: str
    lifecycle: TrackLifecycleState = TrackLifecycleState.NEW
    kf: ConstantVelocityKalmanFilter | None = None

    first_detected: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_updated: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_prediction: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    lost_since: datetime | None = None

    update_count: int = 0
    miss_count: int = 0
    confidence_sum: float = 0.0
    contributing_sensors: list[str] = field(default_factory=list)
    object_type: str | None = None

    position_history: deque[TrackHistoryPoint] = field(default_factory=deque)
    state_history: list[_StateTransition] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.state_history:
            self.state_history.append(
                _StateTransition(TrackLifecycleState.NEW, self.first_detected)
            )

    @property
    def average_confidence(self) -> float:
        if self.update_count == 0:
            return 0.0
        return self.confidence_sum / self.update_count

    @property
    def track_age_seconds(self) -> float:
        now = datetime.now(timezone.utc)
        return (now - self.first_detected).total_seconds()

    def transition_to(self, new_state: TrackLifecycleState, now: datetime) -> None:
        if self.lifecycle == new_state:
            return
        self.lifecycle = new_state
        self.state_history.append(_StateTransition(new_state, now))
        # Keep state history bounded
        max_history = 20
        if len(self.state_history) > max_history:
            self.state_history = self.state_history[-max_history:]


class TrackingSystem:
    """
    Maintains persistent object tracks independent of the fusion engine.

  Receives fused detections each cycle and:
    1. Predicts all tracks forward with a Kalman filter
    2. Updates matched tracks with new measurements
    3. Manages lifecycle: NEW → TENTATIVE → CONFIRMED → LOST → DELETED
    4. Stores position history and track statistics
    """

    def __init__(self) -> None:
        self._tracks: dict[str, _InternalTrack] = {}
        self._last_cycle_time: datetime | None = None

    @property
    def track_count(self) -> int:
        return len([t for t in self._tracks.values() if t.lifecycle != TrackLifecycleState.DELETED])

    def update_from_fusion(self, fused_objects: list[FusedObject]) -> list[FusedObject]:
        now = datetime.now(timezone.utc)
        dt = self._compute_dt(now)
        self._last_cycle_time = now

        updated_ids = {obj.track_id for obj in fused_objects}

        # --- Predict all active tracks forward ---
        for track in self._tracks.values():
            if track.lifecycle == TrackLifecycleState.DELETED:
                continue
            if track.kf is not None:
                track.kf.predict(dt)
            track.last_prediction = now

        # --- Measurement update for matched tracks ---
        for fused in fused_objects:
            if fused.track_id in self._tracks:
                self._apply_measurement(self._tracks[fused.track_id], fused, now)
            else:
                self._create_track(fused, now)

        # --- Handle tracks missing from this fusion cycle ---
        for track_id, track in self._tracks.items():
            if track_id not in updated_ids and track.lifecycle != TrackLifecycleState.DELETED:
                self._handle_miss(track, now)

        self._prune_deleted()
        return [self._to_fused_object(t) for t in self._tracks.values() if t.lifecycle != TrackLifecycleState.DELETED]

    def _prune_deleted(self) -> None:
        """Remove tracks that have reached DELETED state from memory."""
        self._tracks = {
            tid: t
            for tid, t in self._tracks.items()
            if t.lifecycle != TrackLifecycleState.DELETED
        }

    def _compute_dt(self, now: datetime) -> float:
        if self._last_cycle_time is None:
            return settings.sensor_tick_interval_seconds
        dt = (now - self._last_cycle_time).total_seconds()
        return max(0.01, min(dt, 5.0))

    def _create_track(self, fused: FusedObject, now: datetime) -> None:
        track = _InternalTrack(
            track_id=fused.track_id,
            lifecycle=TrackLifecycleState.NEW,
            first_detected=now,
            last_updated=now,
            contributing_sensors=list(fused.contributing_sensors),
            object_type=fused.object_type,
            position_history=deque(maxlen=settings.track_history_size),
        )
        self._apply_measurement(track, fused, now, is_new=True)
        self._tracks[fused.track_id] = track

    def _apply_measurement(
        self,
        track: _InternalTrack,
        fused: FusedObject,
        now: datetime,
        is_new: bool = False,
    ) -> None:
        track.update_count += 1
        track.confidence_sum += fused.confidence
        track.contributing_sensors = list(
            set(track.contributing_sensors + fused.contributing_sensors)
        )
        if fused.object_type:
            track.object_type = fused.object_type
        track.last_updated = now
        track.miss_count = 0
        track.lost_since = None

        # Initialise or update Kalman filter
        if track.kf is None:
            track.kf = ConstantVelocityKalmanFilter(fused.position, fused.velocity)

        measurement_noise = self._confidence_to_noise(fused.confidence)
        track.kf.update(fused.position, fused.velocity, measurement_noise)

        self._record_history(track, now)
        self._advance_lifecycle(track, now, had_measurement=True)

        if is_new:
            track.transition_to(TrackLifecycleState.NEW, now)

    def _handle_miss(self, track: _InternalTrack, now: datetime) -> None:
        track.miss_count += 1

        since_update = (now - track.last_updated).total_seconds()
        if since_update >= settings.track_lost_timeout_seconds:
            if track.lifecycle not in (TrackLifecycleState.LOST, TrackLifecycleState.DELETED):
                track.transition_to(TrackLifecycleState.LOST, now)
                track.lost_since = track.lost_since or now

        self._advance_lifecycle(track, now, had_measurement=False)

    def _advance_lifecycle(
        self, track: _InternalTrack, now: datetime, had_measurement: bool
    ) -> None:
        if track.lifecycle == TrackLifecycleState.DELETED:
            return

        if had_measurement:
            if track.lifecycle == TrackLifecycleState.LOST:
                # Re-acquired after coasting
                if track.update_count >= settings.track_confirmation_confirmed:
                    track.transition_to(TrackLifecycleState.CONFIRMED, now)
                elif track.update_count >= settings.track_confirmation_tentative:
                    track.transition_to(TrackLifecycleState.TENTATIVE, now)
                else:
                    track.transition_to(TrackLifecycleState.NEW, now)
            elif track.lifecycle == TrackLifecycleState.NEW:
                if track.update_count >= settings.track_confirmation_tentative:
                    track.transition_to(TrackLifecycleState.TENTATIVE, now)
            elif track.lifecycle == TrackLifecycleState.TENTATIVE:
                if track.update_count >= settings.track_confirmation_confirmed:
                    track.transition_to(TrackLifecycleState.CONFIRMED, now)

        if track.lifecycle == TrackLifecycleState.LOST and track.lost_since:
            lost_duration = (now - track.lost_since).total_seconds()
            if lost_duration >= settings.track_delete_timeout_seconds:
                track.transition_to(TrackLifecycleState.DELETED, now)

    def _record_history(self, track: _InternalTrack, now: datetime) -> None:
        if track.kf is None:
            return
        pos = track.kf.position
        track.position_history.append(
            TrackHistoryPoint(timestamp=now, x=pos.x, y=pos.y, z=pos.z)
        )

    @staticmethod
    def _confidence_to_noise(confidence: float) -> float:
        """Map fusion confidence (0–1) to measurement noise std (meters)."""
        return max(10.0, 200.0 * (1.0 - confidence))

    def _to_fused_object(self, track: _InternalTrack) -> FusedObject:
        if track.kf is not None:
            position = track.kf.position
            velocity = track.kf.velocity
            altitude = track.kf.altitude
            predicted = track.kf.predict_position(settings.track_prediction_horizon_seconds)
            heading = ConstantVelocityKalmanFilter.heading_deg(velocity)
        else:
            position = Position3D(x=0, y=0, z=0)
            velocity = Velocity3D()
            altitude = 0.0
            predicted = position
            heading = 0.0

        return FusedObject(
            track_id=track.track_id,
            position=position,
            velocity=velocity,
            altitude=altitude,
            confidence=min(1.0, track.average_confidence) if track.update_count else 0.0,
            contributing_sensors=sorted(track.contributing_sensors),
            object_type=track.object_type,
            last_updated=track.last_updated,
            track_state=track.lifecycle,
            track_age_seconds=round(track.track_age_seconds, 1),
            update_count=track.update_count,
            first_detected=track.first_detected,
            average_confidence=round(track.average_confidence, 3),
            predicted_position=predicted,
            predicted_heading_deg=round(heading, 1),
            position_history=list(track.position_history),
            state_history=[s.state.value for s in track.state_history],
        )

    def clear(self) -> None:
        self._tracks.clear()
        self._last_cycle_time = None
