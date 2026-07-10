import type { OperationalSummary } from "../types";
import { threatBadgeClass } from "../utils/theme";

interface OperatorAssistantPanelProps {
  summary: OperationalSummary | null;
  onSelectTrack: (trackId: string) => void;
  selectedTrackId: string | null;
}

export function OperatorAssistantPanel({
  summary,
  onSelectTrack,
  selectedTrackId,
}: OperatorAssistantPanelProps) {
  if (!summary) {
    return (
      <section className="aevon-panel flex h-full flex-col p-4">
        <h2 className="text-xs font-medium uppercase tracking-widest text-aevon-muted">
          Operator Assistant
        </h2>
        <p className="mt-3 text-sm text-aevon-muted">Awaiting situational analysis…</p>
      </section>
    );
  }

  return (
    <section className="aevon-panel flex h-full flex-col p-4">
      <div className="mb-3 flex items-center gap-2">
        <span className="h-2 w-2 animate-pulse rounded-full bg-aevon-brand shadow-[0_0_6px_rgba(200,255,0,0.4)]" />
        <h2 className="text-xs font-medium uppercase tracking-widest text-aevon-muted">
          Operator Assistant
        </h2>
      </div>

      <p className="text-sm leading-relaxed text-aevon-text">{summary.situation_summary}</p>

      {summary.highest_priority_threats.length > 0 && (
        <div className="mt-4">
          <p className="mb-2 font-mono text-[10px] uppercase tracking-widest text-aevon-muted">
            Priority Threats
          </p>
          <ul className="space-y-2">
            {summary.highest_priority_threats.map((threat) => {
              const selected = selectedTrackId === threat.track_id;
              return (
                <li key={threat.track_id}>
                  <button
                    type="button"
                    onClick={() => onSelectTrack(threat.track_id)}
                    className={`w-full rounded-lg border px-3 py-2 text-left transition-all ${
                      selected
                        ? "aevon-panel-active"
                        : "border-aevon-border hover:border-aevon-brand/30"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-sm text-aevon-brand">
                        {threat.track_label}
                      </span>
                      <span
                        className={`rounded border px-1.5 py-0.5 text-[10px] font-medium ${threatBadgeClass(threat.threat_level)}`}
                      >
                        {threat.threat_level}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-aevon-muted">{threat.explanation}</p>
                  </button>
                </li>
              );
            })}
          </ul>
        </div>
      )}

      {summary.recommended_attention.length > 0 && (
        <div className="mt-4 border-t border-aevon-border pt-3">
          <p className="mb-2 font-mono text-[10px] uppercase tracking-widest text-aevon-muted">
            Recommended Actions
          </p>
          <ul className="space-y-1.5">
            {summary.recommended_attention.slice(0, 4).map((item) => (
              <li key={item} className="flex gap-2 text-xs text-aevon-muted">
                <span className="text-aevon-cyan">▸</span>
                {item}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
