import { useCallback, useRef, useState } from "react";
import type { FusedObject, SensorInfo, ThreatLevel } from "../types";
import {
  DEFAULT_VIEW_RADIUS_M,
  formatTrackNumber,
  headingFromVelocity,
  threatColor,
  worldToScreen,
} from "../utils/mapCoords";
import { BRAND } from "../utils/theme";
import { MapChrome } from "./map/MapChrome";
import { TacticalTrackMarker, ThreatGlowFilters } from "./map/TacticalTrackMarker";
import { TrackHistoryTrail } from "./map/TrackHistoryTrail";

interface AirMapProps {
  tracks: FusedObject[];
  sensors: SensorInfo[];
  selectedTrackId: string | null;
  fusionMode: boolean;
  onFusionModeChange: (enabled: boolean) => void;
  onSelectTrack: (trackId: string | null) => void;
}

const MAP_WIDTH = 800;
const MAP_HEIGHT = 600;

export function AirMap({
  tracks,
  sensors,
  selectedTrackId,
  fusionMode,
  onFusionModeChange,
  onSelectTrack,
}: AirMapProps) {
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [isPanning, setIsPanning] = useState(false);
  const panStart = useRef({ x: 0, y: 0, panX: 0, panY: 0 });

  const project = useCallback(
    (wx: number, wy: number) =>
      worldToScreen(wx, wy, MAP_WIDTH, MAP_HEIGHT, zoom, pan.x, pan.y),
    [zoom, pan],
  );

  const handleZoomIn = () => setZoom((z) => Math.min(z * 1.4, 8));
  const handleZoomOut = () => setZoom((z) => Math.max(z / 1.4, 0.4));
  const handleReset = () => {
    setZoom(1);
    setPan({ x: 0, y: 0 });
  };

  const onPointerDown = (e: React.PointerEvent<SVGSVGElement>) => {
    if ((e.target as Element).closest("[data-track]")) return;
    if (e.button !== 0) return;
    setIsPanning(true);
    panStart.current = { x: e.clientX, y: e.clientY, panX: pan.x, panY: pan.y };
    e.currentTarget.setPointerCapture(e.pointerId);
  };

  const onPointerMove = (e: React.PointerEvent<SVGSVGElement>) => {
    if (!isPanning) return;
    setPan({
      x: panStart.current.panX + (e.clientX - panStart.current.x),
      y: panStart.current.panY + (e.clientY - panStart.current.y),
    });
  };

  const onPointerUp = () => setIsPanning(false);

  const selectedTrack = tracks.find((t) => t.track_id === selectedTrackId);

  return (
    <div className="relative overflow-hidden rounded-xl border border-aevon-border bg-aevon-bg">
      <div className="absolute left-0 right-0 top-0 z-10 flex items-center justify-between gap-2 border-b border-aevon-border bg-aevon-bg-secondary/95 px-3 py-2 backdrop-blur-sm">
        <div className="flex items-center gap-3">
          <span className="font-mono text-xs uppercase tracking-widest text-aevon-brand">
            Air Situation Display
          </span>
          <span className="hidden font-mono text-[10px] text-aevon-muted sm:inline">
            {tracks.length} fused tracks
          </span>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => onFusionModeChange(!fusionMode)}
            className={`rounded border px-2 py-1 font-mono text-[10px] uppercase tracking-wide transition-colors ${
              fusionMode
                ? "border-aevon-brand/50 bg-aevon-brand/10 text-aevon-brand"
                : "border-aevon-border text-aevon-muted hover:border-aevon-cyan/40 hover:text-aevon-cyan"
            }`}
          >
            Fusion {fusionMode ? "ON" : "OFF"}
          </button>
          <span className="font-mono text-[10px] text-aevon-muted">
            {(zoom * 100).toFixed(0)}%
          </span>
        </div>
      </div>

      <svg
        viewBox={`0 0 ${MAP_WIDTH} ${MAP_HEIGHT}`}
        className={`block w-full ${isPanning ? "cursor-grabbing" : "cursor-grab"}`}
        style={{ aspectRatio: `${MAP_WIDTH}/${MAP_HEIGHT}` }}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onPointerLeave={onPointerUp}
      >
        <defs>
          <pattern id="grid-dots" width="20" height="20" patternUnits="userSpaceOnUse">
            <circle cx="1" cy="1" r="0.4" fill={BRAND.border} />
          </pattern>
          <filter id="glow-brand">
            <feGaussianBlur stdDeviation="2.5" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
          <ThreatGlowFilters />
        </defs>

        <MapChrome
          mapWidth={MAP_WIDTH}
          mapHeight={MAP_HEIGHT}
          viewRadiusM={DEFAULT_VIEW_RADIUS_M}
          project={project}
          sensors={sensors}
        />

        {tracks
          .filter((t) => t.track_id !== selectedTrackId)
          .map((track) => (
            <TrackHistoryTrail
              key={`trail-${track.track_id}`}
              history={track.position_history}
              project={project}
              threatLevel={track.threat_level}
              selected={false}
            />
          ))}

        {selectedTrack && (
          <TrackHistoryTrail
            key={`trail-selected-${selectedTrack.track_id}`}
            history={selectedTrack.position_history}
            project={project}
            threatLevel={selectedTrack.threat_level}
            selected
            predictedPosition={selectedTrack.predicted_position}
          />
        )}

        {tracks
          .filter((t) => t.track_id !== selectedTrackId)
          .map((track) => (
            <TacticalTrackMarker
              key={track.track_id}
              track={track}
              screen={project(track.position.x, track.position.y)}
              heading={headingFromVelocity(track.velocity.vx, track.velocity.vy)}
              selected={false}
              showLabels={fusionMode}
              onSelect={() => onSelectTrack(track.track_id)}
            />
          ))}

        {selectedTrack && (
          <TacticalTrackMarker
            key={selectedTrack.track_id}
            track={selectedTrack}
            screen={project(selectedTrack.position.x, selectedTrack.position.y)}
            heading={headingFromVelocity(
              selectedTrack.velocity.vx,
              selectedTrack.velocity.vy,
            )}
            selected
            showLabels={fusionMode}
            onSelect={() => onSelectTrack(null)}
          />
        )}

        {fusionMode && selectedTrack && (
          <FusionMapOverlay track={selectedTrack} project={project} />
        )}
      </svg>

      <div className="absolute bottom-3 left-3 z-10 flex flex-col gap-1">
        <MapButton onClick={handleZoomIn} label="+" title="Zoom in" />
        <MapButton onClick={handleZoomOut} label="−" title="Zoom out" />
        <MapButton onClick={handleReset} label="⌂" title="Reset view" />
      </div>

      <MapLegend />
    </div>
  );
}

function FusionMapOverlay({
  track,
  project,
}: {
  track: FusedObject;
  project: (x: number, y: number) => { x: number; y: number };
}) {
  const pos = project(track.position.x, track.position.y);
  const sensorCount = track.contributing_sensors.length;

  return (
    <g transform={`translate(${pos.x + 50}, ${pos.y - 40})`}>
      <rect
        x={0}
        y={0}
        width={130}
        height={52 + sensorCount * 12}
        rx={4}
        fill={`${BRAND.bg}F0`}
        stroke={BRAND.brand}
        strokeWidth={0.75}
        strokeOpacity={0.6}
      />
      <text x={8} y={14} fill={BRAND.brand} fontSize={8} fontFamily="monospace" fontWeight="bold">
        AEVON TRACK {formatTrackNumber(track.track_id)}
      </text>
      <text x={8} y={26} fill={BRAND.muted} fontSize={7} fontFamily="monospace">
        Fused from {sensorCount} sensor{sensorCount !== 1 ? "s" : ""}:
      </text>
      {track.contributing_sensors.map((s, i) => (
        <text
          key={s}
          x={12}
          y={38 + i * 12}
          fill={BRAND.cyan}
          fontSize={7}
          fontFamily="monospace"
        >
          ✓ {s}
        </text>
      ))}
      <text
        x={8}
        y={46 + sensorCount * 12}
        fill={BRAND.muted}
        fontSize={7}
        fontFamily="monospace"
      >
        {sensorCount} detections → 1 track
      </text>
    </g>
  );
}

function MapLegend() {
  const levels: { level: ThreatLevel; label: string }[] = [
    { level: "CRITICAL", label: "Critical" },
    { level: "HIGH", label: "High" },
    { level: "MEDIUM", label: "Medium" },
    { level: "LOW", label: "Low" },
  ];

  return (
    <div className="absolute bottom-3 right-3 z-10 max-w-[140px] rounded-lg border border-aevon-border bg-aevon-surface/95 px-3 py-2 backdrop-blur-sm">
      <p className="mb-1.5 font-mono text-[10px] uppercase tracking-widest text-aevon-muted">
        Threat Level
      </p>
      <div className="space-y-1">
        {levels.map(({ level, label }) => (
          <div key={level} className="flex items-center gap-2">
            <span
              className="h-2 w-2 rounded-full"
              style={{
                backgroundColor: threatColor(level),
                boxShadow: `0 0 6px ${threatColor(level)}66`,
              }}
            />
            <span className="font-mono text-[10px] text-aevon-text">{label}</span>
          </div>
        ))}
      </div>
      <div className="mt-2 space-y-1 border-t border-aevon-border pt-2">
        <LegendRow color={BRAND.brand} label="GCS / Protected" glow />
        <LegendRow color={BRAND.cyan} label="Track history" />
        <LegendRow color={BRAND.muted} label="Sensor coverage" dashed />
      </div>
    </div>
  );
}

function LegendRow({
  color,
  label,
  glow,
  dashed,
}: {
  color: string;
  label: string;
  glow?: boolean;
  dashed?: boolean;
}) {
  return (
    <div className="flex items-center gap-2">
      <span
        className="h-2 w-2 rounded-full"
        style={{
          backgroundColor: color,
          boxShadow: glow ? `0 0 4px ${color}88` : undefined,
          border: dashed ? `1px dashed ${color}` : undefined,
        }}
      />
      <span className="font-mono text-[10px] text-aevon-muted">{label}</span>
    </div>
  );
}

function MapButton({
  label,
  onClick,
  title,
}: {
  label: string;
  onClick: () => void;
  title: string;
}) {
  return (
    <button
      type="button"
      title={title}
      onClick={onClick}
      className="flex h-8 w-8 items-center justify-center rounded-lg border border-aevon-border bg-aevon-surface/95 font-mono text-sm text-aevon-brand transition-all hover:border-aevon-brand/40 hover:bg-aevon-bg-secondary"
    >
      {label}
    </button>
  );
}
