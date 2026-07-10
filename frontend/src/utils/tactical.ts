import type { FusedObject, ThreatLevel } from "../types";
import { BRAND, threatColor } from "./theme";

export type ObjectCategory = "drone" | "aircraft" | "helicopter" | "unknown";

export function categorizeObject(type: string | null): ObjectCategory {
  if (!type) return "unknown";
  const t = type.toLowerCase();
  if (t.includes("drone")) return "drone";
  if (t.includes("helicopter")) return "helicopter";
  if (t.includes("aircraft") || t.includes("commercial") || t.includes("military")) {
    return "aircraft";
  }
  return "unknown";
}

export function objectTypeLabel(type: string | null): string {
  const cat = categorizeObject(type);
  switch (cat) {
    case "drone":
      return "Drone";
    case "helicopter":
      return "Helicopter";
    case "aircraft":
      return "Aircraft";
    default:
      return "Unknown";
  }
}

export function threatGlowColor(level: ThreatLevel): string {
  return threatColor(level);
}

export function threatGlowOpacity(level: ThreatLevel): number {
  switch (level) {
    case "CRITICAL":
      return 0.55;
    case "HIGH":
      return 0.45;
    case "MEDIUM":
      return 0.35;
    default:
      return 0.25;
  }
}

export function threatGlowBlur(level: ThreatLevel): number {
  switch (level) {
    case "CRITICAL":
      return 6;
    case "HIGH":
      return 5;
    case "MEDIUM":
      return 4;
    default:
      return 3;
  }
}

export function computeSensorAgreement(tracks: FusedObject[]): string {
  if (tracks.length === 0) return "—";
  const avg =
    tracks.reduce((sum, t) => sum + t.contributing_sensors.length, 0) / tracks.length;
  if (avg >= 2.5) return "High";
  if (avg >= 1.5) return "Medium";
  return "Low";
}

export function sensorCoverageColor(sensorType: string): string {
  switch (sensorType) {
    case "radar":
      return BRAND.cyan;
    case "eo_ir":
      return BRAND.brand;
    case "adsb":
      return "#A78BFA";
    case "passive_rf":
      return "#F472B6";
    case "acoustic":
      return "#FB923C";
    case "satellite":
      return "#60A5FA";
    case "ground_camera":
      return "#34D399";
    default:
      return BRAND.muted;
  }
}

/** GCS protection radii (meters) — matches backend defaults. */
export const PROTECTION_ZONES_M = [
  { radius: 5_000, label: "CRITICAL", color: BRAND.critical, opacity: 0.12 },
  { radius: 15_000, label: "HIGH", color: BRAND.high, opacity: 0.08 },
  { radius: 30_000, label: "MONITOR", color: BRAND.cyan, opacity: 0.05 },
] as const;

export function formatCoordinateKm(meters: number): string {
  const km = meters / 1000;
  return km % 1 === 0 ? `${km} km` : `${km.toFixed(0)} km`;
}
