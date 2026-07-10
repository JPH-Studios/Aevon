import type { SensorInfo } from "../../types";
import { GCS_POSITION } from "../../utils/mapCoords";
import {
  PROTECTION_ZONES_M,
  formatCoordinateKm,
  sensorCoverageColor,
} from "../../utils/tactical";
import { BRAND } from "../../utils/theme";

const GRID_STEP_M = 5_000;
const RANGE_RINGS_M = [5_000, 15_000, 30_000];

interface MapChromeProps {
  mapWidth: number;
  mapHeight: number;
  viewRadiusM: number;
  project: (wx: number, wy: number) => { x: number; y: number };
  sensors: SensorInfo[];
}

export function MapChrome({
  mapWidth,
  mapHeight,
  viewRadiusM,
  project,
  sensors,
}: MapChromeProps) {
  const gcsScreen = project(GCS_POSITION.x, GCS_POSITION.y);

  const gridLines: { x1: number; y1: number; x2: number; y2: number; label?: string }[] = [];
  for (let m = -viewRadiusM; m <= viewRadiusM; m += GRID_STEP_M) {
    const a = project(m, -viewRadiusM);
    const b = project(m, viewRadiusM);
    gridLines.push({ x1: a.x, y1: a.y, x2: b.x, y2: b.y, label: m === 0 ? undefined : formatCoordinateKm(m) });

    const c = project(-viewRadiusM, m);
    const d = project(viewRadiusM, m);
    gridLines.push({ x1: c.x, y1: c.y, x2: d.x, y2: d.y });
  }

  const rangeRings = RANGE_RINGS_M.map((radius) => {
    const edge = project(radius, 0);
    return { radius: Math.abs(edge.x - gcsScreen.x), label: `${radius / 1000} km` };
  });

  return (
    <>
      <rect width={mapWidth} height={mapHeight} fill={BRAND.bg} />
      <rect width={mapWidth} height={mapHeight} fill="url(#grid-dots)" opacity={0.4} />

      {gridLines.map((line, i) => (
        <g key={i}>
          <line
            x1={line.x1}
            y1={line.y1}
            x2={line.x2}
            y2={line.y2}
            stroke={BRAND.border}
            strokeWidth={line.label ? 0.75 : 0.5}
            opacity={line.label ? 0.85 : 0.45}
          />
          {line.label && (
            <text
              x={line.x1 + 4}
              y={line.y1 - 3}
              fill={BRAND.muted}
              fontSize={8}
              fontFamily="monospace"
              opacity={0.5}
            >
              {line.label}
            </text>
          )}
        </g>
      ))}

      {PROTECTION_ZONES_M.map((zone) => {
        const edge = project(zone.radius, 0);
        const r = Math.abs(edge.x - gcsScreen.x);
        return (
          <circle
            key={zone.label}
            cx={gcsScreen.x}
            cy={gcsScreen.y}
            r={r}
            fill={zone.color}
            fillOpacity={zone.opacity}
            stroke={zone.color}
            strokeWidth={0.5}
            strokeOpacity={zone.opacity * 2}
          />
        );
      })}

      {rangeRings.map((ring, i) => (
        <g key={i}>
          <circle
            cx={gcsScreen.x}
            cy={gcsScreen.y}
            r={ring.radius}
            fill="none"
            stroke={BRAND.cyan}
            strokeWidth={0.75}
            strokeDasharray={i === 0 ? "none" : "5 4"}
            opacity={0.18 + i * 0.06}
          />
          <text
            x={gcsScreen.x + ring.radius + 3}
            y={gcsScreen.y - 2}
            fill={BRAND.cyan}
            fontSize={8}
            fontFamily="monospace"
            opacity={0.4}
          >
            {ring.label}
          </text>
        </g>
      ))}

      {sensors.map((sensor) => {
        const pos = project(sensor.coordinate_offset.x, sensor.coordinate_offset.y);
        const rangeEdge = project(
          sensor.coordinate_offset.x + sensor.range_km * 1000,
          sensor.coordinate_offset.y,
        );
        const coverageR = Math.abs(rangeEdge.x - pos.x);
        const color = sensorCoverageColor(sensor.sensor_type);

        return (
          <g key={sensor.sensor_id} opacity={0.35}>
            <circle
              cx={pos.x}
              cy={pos.y}
              r={coverageR}
              fill={color}
              fillOpacity={0.04}
              stroke={color}
              strokeWidth={0.5}
              strokeDasharray="3 5"
              strokeOpacity={0.25}
            />
            <circle cx={pos.x} cy={pos.y} r={3} fill={color} opacity={0.6} />
          </g>
        );
      })}

      <NorthIndicator x={mapWidth - 44} y={52} />

      <CardinalLabel x={gcsScreen.x} y={22} label="N" />
      <CardinalLabel x={mapWidth - 18} y={gcsScreen.y + 4} label="E" />
      <CardinalLabel x={gcsScreen.x} y={mapHeight - 12} label="S" />
      <CardinalLabel x={14} y={gcsScreen.y + 4} label="W" />

      <g filter="url(#glow-brand)">
        <circle
          cx={gcsScreen.x}
          cy={gcsScreen.y}
          r={12}
          fill={`${BRAND.brand}18`}
          stroke={BRAND.brand}
          strokeWidth={1.5}
        />
        <circle cx={gcsScreen.x} cy={gcsScreen.y} r={3.5} fill={BRAND.brand} />
        <line x1={gcsScreen.x - 16} y1={gcsScreen.y} x2={gcsScreen.x + 16} y2={gcsScreen.y} stroke={BRAND.brand} strokeWidth={0.5} opacity={0.5} />
        <line x1={gcsScreen.x} y1={gcsScreen.y - 16} x2={gcsScreen.x} y2={gcsScreen.y + 16} stroke={BRAND.brand} strokeWidth={0.5} opacity={0.5} />
      </g>
      <text
        x={gcsScreen.x}
        y={gcsScreen.y + 24}
        textAnchor="middle"
        fill={BRAND.brand}
        fontSize={9}
        fontFamily="monospace"
        fontWeight="bold"
      >
        GCS
      </text>
      <text
        x={gcsScreen.x}
        y={gcsScreen.y + 34}
        textAnchor="middle"
        fill={BRAND.muted}
        fontSize={7}
        fontFamily="monospace"
        opacity={0.6}
      >
        PROTECTED
      </text>
    </>
  );
}

function NorthIndicator({ x, y }: { x: number; y: number }) {
  return (
    <g transform={`translate(${x}, ${y})`}>
      <circle r={18} fill={`${BRAND.bg}CC`} stroke={BRAND.border} strokeWidth={1} />
      <polygon points="0,-12 -4,2 4,2" fill={BRAND.brand} />
      <text y={14} textAnchor="middle" fill={BRAND.muted} fontSize={8} fontFamily="monospace" fontWeight="bold">
        N
      </text>
    </g>
  );
}

function CardinalLabel({ x, y, label }: { x: number; y: number; label: string }) {
  return (
    <text
      x={x}
      y={y}
      textAnchor="middle"
      fill={BRAND.muted}
      fontSize={10}
      fontFamily="monospace"
      fontWeight="bold"
      opacity={0.45}
    >
      {label}
    </text>
  );
}
