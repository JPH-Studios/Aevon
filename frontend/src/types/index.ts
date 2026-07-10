export type SensorType =
  | "radar"
  | "eo_ir"
  | "adsb"
  | "acoustic"
  | "passive_rf"
  | "satellite"
  | "ground_camera";

export type OperationalStatus = "ONLINE" | "DEGRADED" | "OFFLINE";

export type ThreatLevel = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";

export type TrackLifecycleState = "NEW" | "TENTATIVE" | "CONFIRMED" | "LOST";

export interface Position3D {
  x: number;
  y: number;
  z: number;
}

export interface Velocity3D {
  vx: number;
  vy: number;
  vz: number;
}

export interface SensorInfo {
  sensor_id: string;
  sensor_type: SensorType;
  name: string;
  range_km: number;
  position_accuracy_m: number;
  velocity_accuracy_mps: number;
  update_rate_seconds: number;
  reliability_score: number;
  detection_probability: number;
  operational_status: OperationalStatus;
  coordinate_offset: Position3D;
  is_active: boolean;
  accuracy_rating: number;
}

export interface SensorHealth {
  sensor_id: string;
  sensor_type: SensorType;
  name: string;
  operational_status: OperationalStatus;
  is_online: boolean;
  last_update: string | null;
  detection_count: number;
  average_confidence: number;
  reliability_score: number;
  position_accuracy_m: number;
  active_detections: number;
}

export interface TrackHistoryPoint {
  timestamp: string;
  x: number;
  y: number;
  z: number;
}

export interface FusedObject {
  track_id: string;
  position: Position3D;
  velocity: Velocity3D;
  altitude: number;
  confidence: number;
  contributing_sensors: string[];
  last_updated: string;
  object_type: string | null;
  threat_score: number;
  threat_level: ThreatLevel;
  threat_reasons: string[];
  track_state: TrackLifecycleState;
  track_age_seconds: number;
  update_count: number;
  first_detected: string | null;
  average_confidence: number;
  predicted_position: Position3D | null;
  predicted_heading_deg: number;
  position_history: TrackHistoryPoint[];
  state_history: string[];
}

export interface SituationStats {
  active_tracks: number;
  critical_threats: number;
  high_threats: number;
  medium_threats: number;
  low_threats: number;
  unknown_objects: number;
  active_sensors: number;
  multi_sensor_confirmed: number;
}

export interface PriorityThreat {
  track_id: string;
  track_label: string;
  threat_score: number;
  threat_level: ThreatLevel;
  object_type: string | null;
  confidence: number;
  contributing_sensors: string[];
  explanation: string;
}

export interface OperationalSummary {
  timestamp: string;
  situation_summary: string;
  highest_priority_threats: PriorityThreat[];
  recommended_attention: string[];
  stats: SituationStats;
}

export interface DashboardSnapshot {
  timestamp: string;
  fused_objects: FusedObject[];
  active_sensors: SensorInfo[];
  sensor_health: SensorHealth[];
  total_detections_ingested: number;
  simulation_detections: number;
  operational_summary: OperationalSummary | null;
}
