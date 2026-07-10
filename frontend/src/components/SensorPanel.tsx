import type { SensorHealth } from "../types";
import { formatSensorType, sensorStatusBadgeClass } from "../utils/theme";

interface SensorPanelProps {
  health: SensorHealth[];
}

function formatLastUpdate(iso: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleTimeString();
}

export function SensorPanel({ health }: SensorPanelProps) {
  return (
    <section className="aevon-panel p-4">
      <h2 className="mb-3 text-xs font-medium uppercase tracking-widest text-aevon-muted">
        Sensor Intelligence
      </h2>
      {health.length === 0 ? (
        <p className="text-sm text-aevon-muted">No sensors registered</p>
      ) : (
        <ul className="space-y-2">
          {health.map((sensor) => (
            <li
              key={sensor.sensor_id}
              className="rounded-lg border border-aevon-border bg-aevon-bg-secondary/40 px-3 py-2.5 transition-colors hover:border-aevon-cyan/30"
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="text-sm font-medium text-aevon-text">{sensor.sensor_id}</p>
                  <p className="text-xs text-aevon-muted">
                    {formatSensorType(sensor.sensor_type)}
                  </p>
                </div>
                <span
                  className={`shrink-0 rounded border px-1.5 py-0.5 text-[10px] font-medium ${sensorStatusBadgeClass(sensor.operational_status)}`}
                >
                  {sensor.operational_status}
                </span>
              </div>

              <div className="mt-2 grid grid-cols-2 gap-x-3 gap-y-1 font-mono text-[11px]">
                <div>
                  <span className="text-aevon-muted">Reliability </span>
                  <span className="text-aevon-cyan">
                    {(sensor.reliability_score * 100).toFixed(0)}%
                  </span>
                </div>
                <div>
                  <span className="text-aevon-muted">Accuracy </span>
                  <span className="text-aevon-text">
                    ±{sensor.position_accuracy_m.toFixed(0)}m
                  </span>
                </div>
                <div>
                  <span className="text-aevon-muted">Last Update </span>
                  <span className="text-aevon-text">{formatLastUpdate(sensor.last_update)}</span>
                </div>
                <div>
                  <span className="text-aevon-muted">Active </span>
                  <span className="text-aevon-brand">{sensor.active_detections}</span>
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
