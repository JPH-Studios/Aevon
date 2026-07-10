"""Application configuration for the Aevon fusion platform."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "Aevon"
    app_version: str = "0.1.0"
    debug: bool = False

    # API
    api_prefix: str = "/api/v1"
    host: str = "0.0.0.0"
    port: int = 8000

    # Fusion engine defaults
    fusion_time_window_seconds: float = 5.0
    position_association_threshold_m: float = 500.0
    min_fusion_confidence: float = 0.3

    # Sensor simulation
    sensor_tick_interval_seconds: float = 1.0
    default_airspace_bounds_km: float = 100.0

    # Sensor health monitoring
    sensor_stale_warning_seconds: float = 15.0
    sensor_offline_timeout_seconds: float = 45.0
    sensor_degraded_threshold: float = 0.75
    sensor_confidence_ema_alpha: float = 0.3
    sensor_degradation_probability: float = 0.02
    sensor_degradation_duration_seconds: float = 20.0
    sensor_degradation_factor: float = 0.55

    # Tracking engine
    track_confirmation_tentative: int = 2
    track_confirmation_confirmed: int = 4
    track_lost_timeout_seconds: float = 5.0
    track_delete_timeout_seconds: float = 15.0
    track_history_size: int = 50
    track_prediction_horizon_seconds: float = 2.0

    # Protected Ground Control Station (GCS) — reference point for threat analysis
    gcs_position_x: float = 0.0
    gcs_position_y: float = 0.0
    gcs_position_z: float = 0.0
    gcs_critical_radius_m: float = 5000.0
    gcs_high_radius_m: float = 15000.0
    gcs_monitor_radius_m: float = 30000.0

    @property
    def gcs_position(self) -> "Position3D":
        from app.models import Position3D

        return Position3D(x=self.gcs_position_x, y=self.gcs_position_y, z=self.gcs_position_z)


settings = Settings()
