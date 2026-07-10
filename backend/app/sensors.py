"""Sensor ingestion layer — receives raw detections and normalizes them."""

from app.models import Position3D, RawSensorDetection, SensorInfo
from app.sensor_catalog import SENSOR_CATALOG, definition_to_sensor_info


class SensorRegistry:
    """Maintains registered sensors and their calibration metadata."""

    def __init__(self) -> None:
        self._sensors: dict[str, SensorInfo] = {}

    def register(self, sensor: SensorInfo) -> None:
        self._sensors[sensor.sensor_id] = sensor

    def get(self, sensor_id: str) -> SensorInfo | None:
        return self._sensors.get(sensor_id)

    def list_all(self) -> list[SensorInfo]:
        return list(self._sensors.values())

    def list_active(self) -> list[SensorInfo]:
        return [s for s in self._sensors.values() if s.is_active]

    def update_operational_status(self, sensor_id: str, status) -> None:
        sensor = self._sensors.get(sensor_id)
        if sensor is not None:
            self._sensors[sensor_id] = sensor.model_copy(update={"operational_status": status})


class SensorIngestionLayer:
    """
    Receives raw sensor detections in heterogeneous formats and converts
    them into a unified RawSensorDetection structure.
    """

    def __init__(self, registry: SensorRegistry) -> None:
        self.registry = registry
        self._detection_count: int = 0

    @property
    def total_ingested(self) -> int:
        return self._detection_count

    def ingest(self, detection: RawSensorDetection) -> RawSensorDetection:
        """
        Validate and normalize a raw detection.
        Applies coordinate offset correction based on sensor calibration.
        """
        sensor = self.registry.get(detection.sensor_id)
        if sensor is None:
            raise ValueError(f"Unknown sensor: {detection.sensor_id}")

        corrected = self._apply_coordinate_offset(detection, sensor)
        self._detection_count += 1
        return corrected

    def ingest_batch(self, detections: list[RawSensorDetection]) -> list[RawSensorDetection]:
        return [self.ingest(d) for d in detections]

    def normalize_batch(self, detections: list[RawSensorDetection]) -> list[RawSensorDetection]:
        """Apply coordinate correction without incrementing ingestion counter."""
        result: list[RawSensorDetection] = []
        for detection in detections:
            sensor = self.registry.get(detection.sensor_id)
            if sensor is None:
                raise ValueError(f"Unknown sensor: {detection.sensor_id}")
            result.append(self._apply_coordinate_offset(detection, sensor))
        return result

    def reset_counter(self) -> None:
        self._detection_count = 0

    def _apply_coordinate_offset(
        self, detection: RawSensorDetection, sensor: SensorInfo
    ) -> RawSensorDetection:
        offset = sensor.coordinate_offset
        corrected_position = Position3D(
            x=detection.position.x + offset.x,
            y=detection.position.y + offset.y,
            z=detection.position.z + offset.z,
        )
        return detection.model_copy(update={"position": corrected_position})


def create_default_sensor_registry() -> SensorRegistry:
    """Bootstrap all catalog sensors into the registry."""
    registry = SensorRegistry()
    for definition in SENSOR_CATALOG:
        registry.register(definition_to_sensor_info(definition))
    return registry
