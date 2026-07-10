import type { FusedObject, TrackHistoryPoint } from "../../types";
import { BRAND, threatColor } from "../../utils/theme";

interface TrackHistoryTrailProps {
  history: TrackHistoryPoint[];
  project: (x: number, y: number) => { x: number; y: number };
  threatLevel: FusedObject["threat_level"];
  selected: boolean;
  predictedPosition?: { x: number; y: number; z: number } | null;
}

export function TrackHistoryTrail({
  history,
  project,
  threatLevel,
  selected,
  predictedPosition,
}: TrackHistoryTrailProps) {
  if (history.length < 2) return null;

  const screenPoints = history.map((p) => project(p.x, p.y));
  const color = selected ? BRAND.cyan : threatColor(threatLevel);
  const baseWidth = selected ? 2.5 : 1.25;

  return (
    <g>
      {screenPoints.slice(1).map((pt, i) => {
        const prev = screenPoints[i];
        const progress = (i + 1) / (screenPoints.length - 1);
        const opacity = 0.08 + progress * (selected ? 0.65 : 0.4);
        const width = baseWidth * (0.5 + progress * 0.5);

        return (
          <line
            key={`seg-${i}`}
            x1={prev.x}
            y1={prev.y}
            x2={pt.x}
            y2={pt.y}
            stroke={color}
            strokeWidth={width}
            strokeLinecap="round"
            opacity={opacity}
          />
        );
      })}

      {screenPoints.slice(0, -1).map((pt, i) => {
        const progress = i / Math.max(screenPoints.length - 1, 1);
        return (
          <circle
            key={`dot-${i}`}
            cx={pt.x}
            cy={pt.y}
            r={selected ? 2 : 1.5}
            fill={color}
            opacity={0.1 + progress * 0.15}
          />
        );
      })}

      {selected && predictedPosition && (() => {
        const pred = project(predictedPosition.x, predictedPosition.y);
        const current = screenPoints[screenPoints.length - 1];
        return (
          <g>
            <line
              x1={current.x}
              y1={current.y}
              x2={pred.x}
              y2={pred.y}
              stroke={BRAND.cyan}
              strokeWidth={1.5}
              strokeDasharray="3 4"
              opacity={0.7}
            />
            <circle
              cx={pred.x}
              cy={pred.y}
              r={6}
              fill="none"
              stroke={BRAND.cyan}
              strokeWidth={1.5}
              opacity={0.85}
            />
            <text
              x={pred.x}
              y={pred.y - 10}
              textAnchor="middle"
              fill={BRAND.cyan}
              fontSize={7}
              fontFamily="monospace"
            >
              +2s
            </text>
          </g>
        );
      })()}
    </g>
  );
}
