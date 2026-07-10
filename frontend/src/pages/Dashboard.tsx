import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AirMap } from "../components/AirMap";
import { ExplanationBanner } from "../components/ExplanationBanner";
import { Header } from "../components/Header";
import { OperatorAssistantPanel } from "../components/OperatorAssistantPanel";
import { SelectedObjectPanel } from "../components/SelectedObjectPanel";
import { SensorPanel } from "../components/SensorPanel";
import { StatsBar } from "../components/StatsBar";
import { TrackList } from "../components/TrackList";
import { api } from "../services/api";
import { computeSensorAgreement } from "../utils/tactical";
import type { DashboardSnapshot } from "../types";

const POLL_INTERVAL_MS = 2000;

export function Dashboard() {
  const [snapshot, setSnapshot] = useState<DashboardSnapshot | null>(null);
  const [status, setStatus] = useState<"connected" | "disconnected" | "loading">("loading");
  const [error, setError] = useState<string | null>(null);
  const [selectedTrackId, setSelectedTrackId] = useState<string | null>(null);
  const [fusionMode, setFusionMode] = useState(false);
  const [resetting, setResetting] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  const refresh = useCallback(async () => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    try {
      const data = await api.getDashboard(controller.signal);
      if (controller.signal.aborted) return;

      setSnapshot(data);
      setStatus("connected");
      setError(null);

      setSelectedTrackId((prev) => {
        if (prev && !data.fused_objects.some((t) => t.track_id === prev)) {
          return null;
        }
        return prev;
      });
    } catch {
      if (controller.signal.aborted) return;
      setStatus("disconnected");
      setError("Unable to reach fusion backend — is ./start.sh running?");
    }
  }, []);

  useEffect(() => {
    refresh();
    const interval = setInterval(refresh, POLL_INTERVAL_MS);
    return () => {
      clearInterval(interval);
      abortRef.current?.abort();
    };
  }, [refresh]);

  const handleReset = async () => {
    setResetting(true);
    try {
      await api.resetSimulation();
      setSelectedTrackId(null);
      await refresh();
    } catch {
      setError("Failed to reset simulation");
    } finally {
      setResetting(false);
    }
  };

  const tracks = useMemo(
    () => snapshot?.fused_objects ?? [],
    [snapshot?.fused_objects],
  );

  const selectedTrack = tracks.find((t) => t.track_id === selectedTrackId) ?? null;
  const summary = snapshot?.operational_summary ?? null;
  const loading = status === "loading" && !snapshot;
  const sensorAgreement = useMemo(() => computeSensorAgreement(tracks), [tracks]);

  return (
    <div className="min-h-screen bg-aevon-bg">
      <Header
        status={status}
        lastUpdated={snapshot?.timestamp}
        onReset={handleReset}
        resetting={resetting}
      />

      <main className="mx-auto max-w-[1600px] space-y-4 p-4">
        {error && (
          <div className="rounded-xl border border-aevon-critical/40 bg-aevon-critical/10 px-4 py-3 text-sm text-aevon-critical">
            {error}
          </div>
        )}

        <ExplanationBanner
          rawDetections={snapshot?.simulation_detections ?? 0}
          fusedTracks={tracks.length}
          sensorAgreement={sensorAgreement}
          loading={loading}
        />

        <StatsBar
          stats={summary?.stats ?? null}
          simulationDetections={snapshot?.simulation_detections ?? 0}
          loading={loading}
        />

        <div className="grid gap-4 xl:grid-cols-[1fr_300px_300px]">
          <AirMap
            tracks={tracks}
            sensors={snapshot?.active_sensors ?? []}
            selectedTrackId={selectedTrackId}
            fusionMode={fusionMode}
            onFusionModeChange={setFusionMode}
            onSelectTrack={setSelectedTrackId}
          />
          <OperatorAssistantPanel
            summary={summary}
            onSelectTrack={setSelectedTrackId}
            selectedTrackId={selectedTrackId}
          />
          <SelectedObjectPanel
            track={selectedTrack}
            fusionMode={fusionMode}
            onClose={() => setSelectedTrackId(null)}
          />
        </div>

        <div className="grid gap-4 lg:grid-cols-2">
          <TrackList
            objects={tracks}
            selectedTrackId={selectedTrackId}
            onSelectTrack={setSelectedTrackId}
          />
          <SensorPanel health={snapshot?.sensor_health ?? []} />
        </div>
      </main>
    </div>
  );
}
