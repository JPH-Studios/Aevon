import type { ThreatLevel, TrackLifecycleState, OperationalStatus } from "../types";

/** Brand palette — single source of truth for non-Tailwind contexts (SVG, inline styles). */
export const BRAND = {
  bg: "#080B0F",
  bgSecondary: "#11161C",
  surface: "#171D24",
  border: "#232B36",
  brand: "#C8FF00",
  cyan: "#00D9FF",
  text: "#F5F7FA",
  muted: "#94A3B8",
  critical: "#FF3344",
  high: "#FF8A00",
  medium: "#FFD600",
  low: "#22C55E",
} as const;

export function threatColor(level: ThreatLevel): string {
  switch (level) {
    case "CRITICAL":
      return BRAND.critical;
    case "HIGH":
      return BRAND.high;
    case "MEDIUM":
      return BRAND.medium;
    default:
      return BRAND.low;
  }
}

export function threatBadgeClass(level: ThreatLevel): string {
  switch (level) {
    case "CRITICAL":
      return "border-aevon-critical/40 bg-aevon-critical/10 text-aevon-critical";
    case "HIGH":
      return "border-aevon-high/40 bg-aevon-high/10 text-aevon-high";
    case "MEDIUM":
      return "border-aevon-medium/40 bg-aevon-medium/10 text-aevon-medium";
    default:
      return "border-aevon-low/40 bg-aevon-low/10 text-aevon-low";
  }
}

export function threatTextClass(level: ThreatLevel): string {
  switch (level) {
    case "CRITICAL":
      return "text-aevon-critical";
    case "HIGH":
      return "text-aevon-high";
    case "MEDIUM":
      return "text-aevon-medium";
    default:
      return "text-aevon-low";
  }
}

export function formatSensorType(type: string): string {
  return type.replace(/_/g, "/").toUpperCase();
}

export function sensorStatusBadgeClass(status: OperationalStatus): string {
  switch (status) {
    case "ONLINE":
      return "border-aevon-brand/40 bg-aevon-brand/10 text-aevon-brand";
    case "DEGRADED":
      return "border-aevon-medium/40 bg-aevon-medium/10 text-aevon-medium";
    default:
      return "border-aevon-muted/40 bg-aevon-muted/10 text-aevon-muted";
  }
}

export function trackStateBadgeClass(state: TrackLifecycleState): string {
  switch (state) {
    case "CONFIRMED":
      return "border-aevon-brand/40 bg-aevon-brand/10 text-aevon-brand";
    case "TENTATIVE":
      return "border-aevon-cyan/40 bg-aevon-cyan/10 text-aevon-cyan";
    case "LOST":
      return "border-aevon-muted/40 bg-aevon-muted/10 text-aevon-muted";
    default:
      return "border-aevon-medium/40 bg-aevon-medium/10 text-aevon-medium";
  }
}
