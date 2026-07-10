import type { FusedObject } from "../types";
export const GCS_POSITION = { x: 0, y: 0 };

/** Default visible radius in meters (30 km monitoring zone). */
export const DEFAULT_VIEW_RADIUS_M = 30_000;

export function headingFromVelocity(vx: number, vy: number): number {
  return (Math.atan2(vx, vy) * 180) / Math.PI;
}

export function worldToScreen(
  wx: number,
  wy: number,
  width: number,
  height: number,
  zoom: number,
  panX: number,
  panY: number,
  viewRadius: number = DEFAULT_VIEW_RADIUS_M,
): { x: number; y: number } {
  const baseScale = Math.min(width, height) / (2 * viewRadius);
  const scale = baseScale * zoom;
  const cx = width / 2 + panX;
  const cy = height / 2 + panY;
  return {
    x: cx + wx * scale,
    y: cy - wy * scale,
  };
}

export function formatTrackNumber(trackId: string): string {
  const match = trackId.match(/(\d+)$/);
  return match ? match[1].padStart(3, "0") : trackId;
}

export function formatObjectType(type: string | null): string {
  if (!type) return "Unknown";
  return type
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

export function formatSensorShort(sensorId: string): string {
  if (sensorId.startsWith("RADAR")) return "RADAR";
  if (sensorId.startsWith("EOIR")) return "EO/IR";
  if (sensorId.startsWith("ADSB")) return "ADS-B";
  if (sensorId.startsWith("RF")) return "RF";
  if (sensorId.startsWith("ACOUSTIC")) return "ACOUSTIC";
  if (sensorId.startsWith("SAT")) return "SAT";
  if (sensorId.startsWith("CAM")) return "CAM";
  return sensorId.split("-")[0];
}

export { threatColor } from "./theme";

export function distanceToGcs(obj: FusedObject): number {
  return Math.sqrt(obj.position.x ** 2 + obj.position.y ** 2);
}

export function speedMps(obj: FusedObject): number {
  const { vx, vy, vz } = obj.velocity;
  return Math.sqrt(vx ** 2 + vy ** 2 + vz ** 2);
}
