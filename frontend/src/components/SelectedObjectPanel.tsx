import type { FusedObject } from "../types";
import {
  formatTrackNumber,
  headingFromVelocity,
  speedMps,
  distanceToGcs,
} from "../utils/mapCoords";
import { objectTypeLabel } from "../utils/tactical";
import { threatBadgeClass, threatTextClass, trackStateBadgeClass } from "../utils/theme";

interface SelectedObjectPanelProps {
  track: FusedObject | null;
  fusionMode: boolean;
  onClose: () => void;
}

function formatAge(seconds: number): string {
  if (seconds < 60) return `${seconds.toFixed(0)}s`;
  return `${(seconds / 60).toFixed(1)}m`;
}

export function SelectedObjectPanel({ track, fusionMode, onClose }: SelectedObjectPanelProps) {
  if (!track) {
    return (
      <section className="aevon-panel flex h-full flex-col p-4">
        <h2 className="text-xs font-medium uppercase tracking-widest text-aevon-muted">
          Track Detail
        </h2>
        <p className="mt-4 flex flex-1 items-center justify-center text-center text-sm text-aevon-muted">
          Select a fused track on the map to view identity, sensors, and threat assessment
        </p>
      </section>
    );
  }

  const heading =
    track.predicted_heading_deg || headingFromVelocity(track.velocity.vx, track.velocity.vy);

  return (
    <section className="aevon-panel-active flex h-full max-h-[640px] flex-col overflow-y-auto p-4">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-xs font-medium uppercase tracking-widest text-aevon-muted">
          Track Detail
        </h2>
        <button
          type="button"
          onClick={onClose}
          className="rounded px-1.5 text-xs text-aevon-muted transition-colors hover:text-aevon-text"
        >
          ✕
        </button>
      </div>

      <div className="space-y-4 font-mono text-sm">
        <header>
          <p className="text-xl font-bold text-aevon-brand">
            TRACK {formatTrackNumber(track.track_id)}
          </p>
          <p className="text-xs text-aevon-muted">{track.track_id}</p>
        </header>

        <div className="rounded-lg border border-aevon-border bg-aevon-bg-secondary/60 p-3">
          <p className="text-[10px] uppercase text-aevon-muted">Classification</p>
          <p className="text-base font-semibold text-aevon-text">
            {objectTypeLabel(track.object_type)}
          </p>
          <div className="mt-2 flex flex-wrap gap-2">
            <span
              className={`rounded border px-2 py-0.5 text-[10px] font-medium ${trackStateBadgeClass(track.track_state)}`}
            >
              {track.track_state}
            </span>
            <span
              className={`rounded border px-2 py-0.5 text-[10px] font-medium ${threatBadgeClass(track.threat_level)}`}
            >
              {track.threat_level}
            </span>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-2">
          <Metric label="Confidence" value={`${(track.confidence * 100).toFixed(0)}%`} accent />
          <Metric
            label="Threat"
            value={track.threat_level}
            valueClass={threatTextClass(track.threat_level)}
          />
          <Metric label="Altitude" value={`${track.altitude.toFixed(0)} m`} />
          <Metric label="Speed" value={`${speedMps(track).toFixed(0)} m/s`} />
          <Metric label="Heading" value={`${heading.toFixed(0)}°`} />
          <Metric label="Range GCS" value={`${(distanceToGcs(track) / 1000).toFixed(1)} km`} />
          <Metric label="Position E" value={`${track.position.x.toFixed(0)} m`} />
          <Metric label="Position N" value={`${track.position.y.toFixed(0)} m`} />
          <Metric label="Velocity X" value={`${track.velocity.vx.toFixed(0)} m/s`} />
          <Metric label="Velocity Y" value={`${track.velocity.vy.toFixed(0)} m/s`} />
          <Metric label="Track Age" value={formatAge(track.track_age_seconds)} />
          <Metric label="Updates" value={String(track.update_count)} />
        </div>

        {track.predicted_position && (
          <div className="rounded-lg border border-aevon-cyan/30 bg-aevon-cyan/5 px-3 py-2">
            <p className="text-[10px] uppercase text-aevon-cyan">Prediction (+2s)</p>
            <p className="mt-1 text-xs text-aevon-text">
              E {track.predicted_position.x.toFixed(0)} · N {track.predicted_position.y.toFixed(0)}{" "}
              · Alt {track.predicted_position.z.toFixed(0)} m · Hdg {heading.toFixed(0)}°
            </p>
          </div>
        )}

        {fusionMode && <FusionExplanation track={track} />}

        {track.threat_reasons.length > 0 && (
          <div className="rounded-lg border border-aevon-border bg-aevon-bg-secondary/40 p-3">
            <p className="mb-2 text-[10px] uppercase text-aevon-muted">Threat Assessment</p>
            <ul className="space-y-1.5">
              {track.threat_reasons.map((r) => (
                <li key={r} className="flex gap-2 text-xs text-aevon-text">
                  <span className="text-aevon-brand">✓</span>
                  <span>{r}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </section>
  );
}

function FusionExplanation({ track }: { track: FusedObject }) {
  const sensorCount = track.contributing_sensors.length;

  return (
    <div className="rounded-lg border border-aevon-brand/30 bg-aevon-brand/5 p-3">
      <p className="text-[10px] uppercase tracking-widest text-aevon-brand">
        Fusion Explanation
      </p>
      <p className="mt-1 text-xs font-semibold text-aevon-text">
        AEVON TRACK {formatTrackNumber(track.track_id)}
      </p>
      <p className="mt-2 text-[10px] uppercase text-aevon-muted">Created from</p>
      <ul className="mt-1 space-y-0.5">
        {track.contributing_sensors.map((s) => (
          <li key={s} className="text-xs text-aevon-cyan">
            ✓ {s}
          </li>
        ))}
        {sensorCount === 0 && (
          <li className="text-xs text-aevon-muted">Awaiting sensor confirmation</li>
        )}
      </ul>
      <div className="mt-3 grid grid-cols-2 gap-2 border-t border-aevon-brand/20 pt-2">
        <div>
          <p className="text-[10px] text-aevon-muted">Raw Detections</p>
          <p className="text-lg font-semibold text-aevon-cyan">{sensorCount}</p>
        </div>
        <div>
          <p className="text-[10px] text-aevon-muted">Fused Object</p>
          <p className="text-lg font-semibold text-aevon-brand">1</p>
        </div>
      </div>
      {sensorCount >= 2 && (
        <p className="mt-2 text-[10px] text-aevon-muted">
          ✓ Confirmed by {sensorCount} independent sensors
        </p>
      )}
    </div>
  );
}

function Metric({
  label,
  value,
  accent,
  valueClass,
}: {
  label: string;
  value: string;
  accent?: boolean;
  valueClass?: string;
}) {
  return (
    <div className="rounded-lg border border-aevon-border bg-aevon-bg-secondary/50 px-2 py-1.5">
      <p className="text-[10px] uppercase text-aevon-muted">{label}</p>
      <p className={`font-medium ${accent ? "text-aevon-cyan" : ""} ${valueClass ?? ""}`}>
        {value}
      </p>
    </div>
  );
}
