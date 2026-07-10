export function DemoBanner() {
  return (
    <section className="rounded-xl border border-aevon-brand/20 bg-aevon-bg-secondary px-5 py-4">
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div>
          <p className="font-mono text-xs uppercase tracking-widest text-aevon-brand">
            Multi-Sensor Fusion Platform
          </p>
          <p className="mt-1.5 max-w-2xl text-sm leading-relaxed text-aevon-text">
            Three independent sensors observe the same airspace with conflicting IDs,
            positions, and noise. Aevon fuses them into{" "}
            <span className="font-medium text-aevon-brand">one trusted operational picture</span>{" "}
            and prioritizes threats automatically.
          </p>
        </div>
        <div className="flex shrink-0 items-center gap-4 font-mono text-xs text-aevon-muted">
          <PipelineStep n={1} label="Raw Sensors" />
          <span className="text-aevon-cyan/60">→</span>
          <PipelineStep n={2} label="Fusion" accent />
          <span className="text-aevon-cyan/60">→</span>
          <PipelineStep n={3} label="Threat Rank" />
        </div>
      </div>
    </section>
  );
}

function PipelineStep({
  n,
  label,
  accent,
}: {
  n: number;
  label: string;
  accent?: boolean;
}) {
  return (
    <div className="text-center">
      <p
        className={`text-lg font-semibold ${accent ? "text-aevon-brand" : "text-aevon-cyan"}`}
      >
        {n}
      </p>
      <p className="mt-0.5">{label}</p>
    </div>
  );
}
