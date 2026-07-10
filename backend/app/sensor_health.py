"""Sensor health monitoring — tracks reliability, uptime, and detection statistics."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from app.config import settings
from app.models import OperationalStatus, SensorHealth, SensorInfo


@dataclass
class _SensorRuntime:
    """Mutable runtime statistics for a single sensor."""

    detection_count: int = 0
    confidence_sum: float = 0.0
    last_update: datetime | None = None
    active_detections: int = 0
    degradation_factor: float = 1.0
    ema_confidence: float = 0.0


class SensorHealthMonitor:
    """
    Tracks per-sensor health metrics and computes dynamic reliability.

    Reliability blends the sensor's base capability score with recent
    performance (confidence EMA) and any active degradation events.
    """

    def __init__(self) -> None:
        self._runtime: dict[str, _SensorRuntime] = {}
        self._status: dict[str, OperationalStatus] = {}

    def reset(self) -> None:
        self._runtime.clear()
        self._status.clear()

    def set_degradation(self, sensor_id: str, factor: float) -> None:
        """Set temporary degradation multiplier (1.0 = normal, 0.55 = degraded)."""
        rt = self._runtime.setdefault(sensor_id, _SensorRuntime())
        rt.degradation_factor = max(0.1, min(1.0, factor))

    def begin_cycle(self) -> None:
        """Reset per-cycle active detection counters."""
        for rt in self._runtime.values():
            rt.active_detections = 0

    def record_detection(self, sensor_id: str, confidence: float, timestamp: datetime) -> None:
        rt = self._runtime.setdefault(sensor_id, _SensorRuntime())
        rt.detection_count += 1
        rt.confidence_sum += confidence
        rt.last_update = timestamp
        rt.active_detections += 1
        alpha = settings.sensor_confidence_ema_alpha
        if rt.ema_confidence == 0.0:
            rt.ema_confidence = confidence
        else:
            rt.ema_confidence = alpha * confidence + (1.0 - alpha) * rt.ema_confidence

    def update_statuses(self, sensors: list[SensorInfo], now: datetime | None = None) -> None:
        """Recompute operational status from staleness and degradation."""
        now = now or datetime.now(timezone.utc)
        for sensor in sensors:
            rt = self._runtime.get(sensor.sensor_id)
            if rt is None or not sensor.is_active:
                self._status[sensor.sensor_id] = OperationalStatus.OFFLINE
                continue

            if rt.degradation_factor < settings.sensor_degraded_threshold:
                self._status[sensor.sensor_id] = OperationalStatus.DEGRADED
            elif rt.last_update is None:
                self._status[sensor.sensor_id] = OperationalStatus.ONLINE
            else:
                stale_s = (now - rt.last_update).total_seconds()
                if stale_s > settings.sensor_offline_timeout_seconds:
                    self._status[sensor.sensor_id] = OperationalStatus.OFFLINE
                elif stale_s > settings.sensor_stale_warning_seconds:
                    self._status[sensor.sensor_id] = OperationalStatus.DEGRADED
                else:
                    self._status[sensor.sensor_id] = OperationalStatus.ONLINE

    def effective_reliability(self, sensor: SensorInfo) -> float:
        """Current dynamic reliability used by the fusion engine."""
        rt = self._runtime.get(sensor.sensor_id)
        base = sensor.reliability_score
        if rt is None:
            return base

        perf_factor = rt.ema_confidence if rt.ema_confidence > 0 else base
        blended = 0.6 * base + 0.4 * perf_factor
        return round(max(0.1, min(1.0, blended * rt.degradation_factor)), 3)

    def get_health(self, sensor: SensorInfo, now: datetime | None = None) -> SensorHealth:
        now = now or datetime.now(timezone.utc)
        rt = self._runtime.get(sensor.sensor_id, _SensorRuntime())
        status = self._status.get(sensor.sensor_id, OperationalStatus.ONLINE)
        avg_conf = rt.confidence_sum / rt.detection_count if rt.detection_count else 0.0

        return SensorHealth(
            sensor_id=sensor.sensor_id,
            sensor_type=sensor.sensor_type,
            name=sensor.name,
            operational_status=status,
            is_online=status != OperationalStatus.OFFLINE and sensor.is_active,
            last_update=rt.last_update,
            detection_count=rt.detection_count,
            average_confidence=round(avg_conf, 3),
            reliability_score=self.effective_reliability(sensor),
            position_accuracy_m=sensor.position_accuracy_m,
            active_detections=rt.active_detections,
        )

    def get_all_health(self, sensors: list[SensorInfo]) -> list[SensorHealth]:
        self.update_statuses(sensors)
        return [self.get_health(s) for s in sensors]
