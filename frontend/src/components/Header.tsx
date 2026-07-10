interface HeaderProps {
  status: "connected" | "disconnected" | "loading";
  lastUpdated?: string;
  onReset?: () => void;
  resetting?: boolean;
}

export function Header({ status, lastUpdated, onReset, resetting }: HeaderProps) {
  const statusColor =
    status === "connected"
      ? "bg-aevon-brand shadow-[0_0_6px_rgba(200,255,0,0.5)]"
      : status === "loading"
        ? "bg-aevon-medium"
        : "bg-aevon-critical";

  return (
    <header className="border-b border-aevon-border bg-aevon-bg-secondary/95 px-4 py-3 backdrop-blur-sm sm:px-6">
      <div className="mx-auto flex max-w-[1600px] items-center justify-between gap-4">
        <div>
          <h1 className="font-mono text-xl font-bold tracking-[0.2em] text-aevon-brand">
            AEVON
          </h1>
          <p className="text-xs text-aevon-muted sm:text-sm">
            Air Situational Awareness — Multi-Sensor Fusion Command
          </p>
        </div>
        <div className="flex items-center gap-3 sm:gap-4">
          {onReset && (
            <button
              type="button"
              onClick={onReset}
              disabled={resetting}
              className="rounded-lg border border-aevon-border bg-aevon-surface px-3 py-1.5 font-mono text-xs text-aevon-muted transition-all hover:border-aevon-brand/50 hover:text-aevon-brand disabled:opacity-50"
            >
              {resetting ? "Resetting…" : "Reset Demo"}
            </button>
          )}
          <div className="flex items-center gap-2 text-xs sm:text-sm">
            <span className={`h-2 w-2 rounded-full ${statusColor}`} />
            <span className="capitalize text-aevon-muted">{status}</span>
            {lastUpdated && (
              <span className="hidden text-aevon-muted sm:inline">
                · {new Date(lastUpdated).toLocaleTimeString()}
              </span>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}
