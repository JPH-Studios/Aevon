"""Aevon — Multi-sensor fusion platform API."""

from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.fusion import FusionEngine
from app.models import (
    DashboardSnapshot,
    FusedObject,
    OperationalStatus,
    RawSensorDetection,
    SensorHealth,
    SensorInfo,
)
from app.operator_assistant import operator_assistant
from app.operator_models import OperationalSummaryResponse
from app.sensor_health import SensorHealthMonitor
from app.sensors import SensorIngestionLayer, create_default_sensor_registry
from app.simulation import SensorSimulationEngine
from app.simulation_models import SimulatedDetection, SimulationSnapshot
from app.threat_analysis import ThreatAnalysisLayer
from app.tracking import TrackingSystem

# --- Platform subsystems ---

sensor_registry = create_default_sensor_registry()
health_monitor = SensorHealthMonitor()
ingestion = SensorIngestionLayer(sensor_registry)
simulation_engine = SensorSimulationEngine(registry=sensor_registry)
fusion_engine = FusionEngine()
fusion_engine.set_sensor_registry(sensor_registry.list_all())
tracking = TrackingSystem()
threat_analysis = ThreatAnalysisLayer()


def simulated_to_raw(detection: SimulatedDetection) -> RawSensorDetection:
    metadata = {**detection.metadata, "confidence": detection.confidence}
    return RawSensorDetection(
        sensor_id=detection.sensor_id,
        sensor_type=detection.sensor_type,
        native_object_id=detection.native_object_id,
        timestamp=detection.timestamp,
        position=detection.position,
        velocity=detection.velocity,
        uncertainty=detection.uncertainty,
        confidence=detection.confidence,
        metadata=metadata,
    )


def _sync_sensor_health(detections: list[RawSensorDetection]) -> list[SensorHealth]:
    """Update health monitor from detections and push reliability into fusion."""
    health_monitor.begin_cycle()

    for det in detections:
        health_monitor.record_detection(det.sensor_id, det.confidence, det.timestamp)

    for sensor_id, factor in simulation_engine.get_degradation_factors().items():
        health_monitor.set_degradation(sensor_id, factor)

    sensors = sensor_registry.list_all()
    health_list = health_monitor.get_all_health(sensors)

    reliability_map = {h.sensor_id: h.reliability_score for h in health_list}
    status_map = {h.sensor_id: h.operational_status for h in health_list}
    fusion_engine.update_sensor_reliability(reliability_map)
    fusion_engine.update_sensor_status(status_map)

    for h in health_list:
        sensor_registry.update_operational_status(h.sensor_id, h.operational_status)

    return health_list


def _run_fusion_pipeline() -> tuple[list[FusedObject], SimulationSnapshot, list[SensorHealth]]:
    """Simulation → ingestion → fusion → tracking → threat analysis."""
    snap = simulation_engine.get_snapshot()
    raw = [simulated_to_raw(d) for d in snap.detections]
    health = _sync_sensor_health(raw)
    normalized = ingestion.normalize_batch(raw)
    fused = fusion_engine.process_detections(normalized)
    tracked = tracking.update_from_fusion(fused)
    assessed = threat_analysis.assess_all(tracked)
    return assessed, snap, health


def _build_snapshot() -> DashboardSnapshot:
    tracks, sim_snap, health = _run_fusion_pipeline()
    sensors = sensor_registry.list_active()
    summary = operator_assistant.generate_summary(tracks, sensors)
    return DashboardSnapshot(
        timestamp=datetime.now(timezone.utc),
        fused_objects=sorted(tracks, key=lambda o: o.threat_score, reverse=True),
        active_sensors=sensors,
        sensor_health=health,
        total_detections_ingested=ingestion.total_ingested,
        simulation_detections=len(sim_snap.detections),
        operational_summary=summary,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    fusion_engine.clear()
    tracking.clear()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Multi-sensor fusion platform for real-time operational intelligence.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "http://localhost:3000"],
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ValueError)
async def value_error_handler(_request: Request, exc: ValueError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


# --- Dashboard API ---

@app.get("/")
async def root():
    return {"service": settings.app_name, "version": settings.app_version, "status": "operational"}


@app.get(f"{settings.api_prefix}/dashboard", response_model=DashboardSnapshot)
async def get_dashboard() -> DashboardSnapshot:
    """Real-time fused operational picture with operator summary."""
    return _build_snapshot()


@app.get(f"{settings.api_prefix}/objects", response_model=list[FusedObject])
async def get_fused_objects() -> list[FusedObject]:
    """Fused tracks sorted by threat score."""
    tracks, _, _ = _run_fusion_pipeline()
    return sorted(tracks, key=lambda o: o.threat_score, reverse=True)


@app.get(f"{settings.api_prefix}/sensors", response_model=list[SensorInfo])
async def get_sensors() -> list[SensorInfo]:
    return sensor_registry.list_active()


@app.get(f"{settings.api_prefix}/sensors/health", response_model=list[SensorHealth])
async def get_sensor_health() -> list[SensorHealth]:
    """Sensor health metrics — online status, reliability, detection counts."""
    _, _, health = _run_fusion_pipeline()
    return health


# --- Operator Assistant API ---

@app.get(f"{settings.api_prefix}/analysis/summary", response_model=OperationalSummaryResponse)
async def get_operational_summary() -> OperationalSummaryResponse:
    tracks, _, _ = _run_fusion_pipeline()
    return operator_assistant.generate_summary(tracks, sensor_registry.list_active())


# --- Simulation API ---

@app.get(f"{settings.api_prefix}/simulation", response_model=SimulationSnapshot)
async def get_simulation() -> SimulationSnapshot:
    return simulation_engine.get_snapshot()


@app.post(f"{settings.api_prefix}/simulation/reset")
async def reset_simulation():
    simulation_engine.reset()
    fusion_engine.clear()
    tracking.clear()
    ingestion.reset_counter()
    health_monitor.reset()
    return {"status": "reset", "simulation_time_seconds": 0.0}


# --- Ingestion API ---

@app.post(f"{settings.api_prefix}/detections", response_model=list[FusedObject])
async def ingest_detections(detections: list[RawSensorDetection]) -> list[FusedObject]:
    """Ingest raw detections; returns tracks affected by this batch."""
    if not detections:
        return []

    _sync_sensor_health(detections)
    normalized = ingestion.ingest_batch(detections)
    fusion_engine.process_detections(normalized)
    affected = fusion_engine.get_affected_objects()
    tracked = tracking.update_from_fusion(affected)
    return threat_analysis.assess_all(tracked)


@app.post(f"{settings.api_prefix}/detections/single", response_model=FusedObject)
async def ingest_single_detection(detection: RawSensorDetection) -> FusedObject:
    results = await ingest_detections([detection])
    if not results:
        raise HTTPException(status_code=404, detail="No fused object produced for this detection")
    return results[0]
