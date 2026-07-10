import type { FusedObject } from "../types";
import {
  formatObjectType,
  formatSensorShort,
  formatTrackNumber,
  threatColor,
} from "../utils/mapCoords";
import { threatBadgeClass, trackStateBadgeClass } from "../utils/theme";

interface TrackListProps {
  objects: FusedObject[];
  selectedTrackId?: string | null;
  onSelectTrack?: (trackId: string) => void;
}

export function TrackList({
  objects,
  selectedTrackId,
  onSelectTrack,
}: TrackListProps) {
  return (
    <section className="aevon-panel p-4">
      <h2 className="mb-3 text-xs font-medium uppercase tracking-widest text-aevon-muted">
        Fused Track List
      </h2>
      {objects.length === 0 ? (
        <p className="text-sm text-aevon-muted">No tracks — waiting for sensor fusion</p>
      ) : (
        <ul className="max-h-64 space-y-2 overflow-y-auto">
          {objects.map((obj) => {
            const selected = obj.track_id === selectedTrackId;
            return (
              <li
                key={obj.track_id}
                role={onSelectTrack ? "button" : undefined}
                tabIndex={onSelectTrack ? 0 : undefined}
                onClick={() => onSelectTrack?.(obj.track_id)}
                onKeyDown={(e) => {
                  if (onSelectTrack && (e.key === "Enter" || e.key === " ")) {
                    onSelectTrack(obj.track_id);
                  }
                }}
                className={`rounded-lg border px-3 py-2 transition-all ${
                  selected
                    ? "aevon-panel-active"
                    : "border-aevon-border hover:border-aevon-brand/25"
                } ${onSelectTrack ? "cursor-pointer" : ""}`}
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-sm text-aevon-brand">
                      #{formatTrackNumber(obj.track_id)}
                    </span>
                    <span
                      className={`rounded border px-1.5 py-0.5 text-[10px] font-medium ${trackStateBadgeClass(obj.track_state)}`}
                    >
                      {obj.track_state}
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span
                      className={`rounded border px-2 py-0.5 text-[10px] font-medium ${threatBadgeClass(obj.threat_level)}`}
                    >
                      {obj.threat_level}
                    </span>
                    <span
                      className="font-mono text-sm font-medium"
                      style={{ color: threatColor(obj.threat_level) }}
                    >
                      {obj.threat_score}
                    </span>
                  </div>
                </div>
                <p className="mt-1 text-xs text-aevon-muted">
                  {formatObjectType(obj.object_type)} · Age{" "}
                  {obj.track_age_seconds.toFixed(0)}s ·{" "}
                  <span className="text-aevon-cyan">
                    {(obj.confidence * 100).toFixed(0)}%
                  </span>{" "}
                  · {obj.contributing_sensors.map(formatSensorShort).join(" + ")}
                </p>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
