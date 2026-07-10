interface ExplanationBannerProps {
  rawDetections: number;
  fusedTracks: number;
  sensorAgreement: string;
  loading?: boolean;
}

export function ExplanationBanner({
  rawDetections,
  fusedTracks,
  sensorAgreement,
  loading,
}: ExplanationBannerProps) {
  return (
    <section className="rounded-xl border border-aevon-brand/20 bg-aevon-bg-secondary px-5 py-4">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="max-w-2xl">
          <p className="font-mono text-xs uppercase tracking-widest text-aevon-brand">
            Operational Intelligence
          </p>
          <p className="mt-1.5 text-sm leading-relaxed text-aevon-text">
            Aevon fuses multiple sensor feeds into{" "}
            <span className="font-medium text-aevon-brand">one trusted operational picture</span>.
            Each track represents a single physical object confirmed across independent sensors.
          </p>
        </div>

        <div className="flex shrink-0 flex-wrap items-center gap-4 sm:gap-6">
          <LiveStat
            label="Raw Detections"
            value={loading ? "…" : rawDetections}
            accent="cyan"
          />
          <Arrow />
          <LiveStat
            label="Fused Tracks"
            value={loading ? "…" : fusedTracks}
            accent="brand"
          />
          <div className="hidden h-8 w-px bg-aevon-border sm:block" />
          <LiveStat
            label="Sensor Agreement"
            value={loading ? "…" : sensorAgreement}
            accent={sensorAgreement === "High" ? "brand" : "default"}
          />
        </div>
      </div>
    </section>
  );
}

function LiveStat({
  label,
  value,
  accent,
}: {
  label: string;
  value: number | string;
  accent: "brand" | "cyan" | "default";
}) {
  const valueClass =
    accent === "brand"
      ? "text-aevon-brand"
      : accent === "cyan"
        ? "text-aevon-cyan"
        : "text-aevon-text";

  return (
    <div className="text-center sm:text-left">
      <p className={`font-mono text-2xl font-semibold tabular-nums ${valueClass}`}>
        {value}
      </p>
      <p className="mt-0.5 font-mono text-[10px] uppercase tracking-wider text-aevon-muted">
        {label}
      </p>
    </div>
  );
}

function Arrow() {
  return (
    <span className="font-mono text-lg text-aevon-cyan/50" aria-hidden>
      →
    </span>
  );
}
