import type { SituationStats } from "../types";

interface StatsBarProps {
  stats: SituationStats | null;
  simulationDetections: number;
  loading?: boolean;
}

export function StatsBar({ stats, simulationDetections, loading }: StatsBarProps) {
  const items = [
    { label: "Fused Tracks", value: stats?.active_tracks ?? "—", style: "brand" as const },
    { label: "Raw Detections", value: simulationDetections, style: "cyan" as const },
    {
      label: "High / Critical",
      value: stats ? stats.high_threats + stats.critical_threats : "—",
      style: "warn" as const,
    },
    { label: "Multi-Sensor", value: stats?.multi_sensor_confirmed ?? "—", style: "default" as const },
    { label: "Sensors Active", value: stats?.active_sensors ?? "—", style: "default" as const },
    { label: "Unknown", value: stats?.unknown_objects ?? "—", style: "default" as const },
  ];

  const valueClass = (style: string, value: number | string) => {
    if (loading) return "animate-pulse text-aevon-muted";
    if (style === "brand") return "text-aevon-brand";
    if (style === "cyan") return "text-aevon-cyan";
    if (style === "warn" && typeof value === "number" && value > 0) return "text-aevon-high";
    return "text-aevon-text";
  };

  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
      {items.map(({ label, value, style }) => (
        <div
          key={label}
          className="rounded-xl border border-aevon-border bg-aevon-surface px-3 py-2.5 transition-colors hover:border-aevon-border/80"
        >
          <p className={`font-mono text-xl font-semibold ${valueClass(style, value)}`}>
            {loading ? "…" : value}
          </p>
          <p className="mt-0.5 text-[10px] uppercase tracking-wider text-aevon-muted">
            {label}
          </p>
        </div>
      ))}
    </div>
  );
}
