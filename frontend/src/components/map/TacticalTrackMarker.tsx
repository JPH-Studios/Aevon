import type { FusedObject } from "../../types";
import { formatTrackNumber } from "../../utils/mapCoords";
import {
  categorizeObject,
  objectTypeLabel,
  threatGlowBlur,
  threatGlowColor,
  threatGlowOpacity,
} from "../../utils/tactical";
import { BRAND, threatColor } from "../../utils/theme";

interface TacticalTrackMarkerProps {
  track: FusedObject;
  screen: { x: number; y: number };
  heading: number;
  selected: boolean;
  showLabels: boolean;
  onSelect: () => void;
}

export function TacticalTrackMarker({
  track,
  screen,
  heading,
  selected,
  showLabels,
  onSelect,
}: TacticalTrackMarkerProps) {
  const color = threatColor(track.threat_level);
  const glowId = `glow-${track.threat_level}`;
  const category = categorizeObject(track.object_type);
  const prominent = selected || track.threat_level === "CRITICAL" || track.threat_level === "HIGH";
  const showDetail = selected || (showLabels && prominent);

  return (
    <g
      data-track
      transform={`translate(${screen.x}, ${screen.y})`}
      onClick={(e) => {
        e.stopPropagation();
        onSelect();
      }}
      className="cursor-pointer"
      filter={selected ? "url(#glow-selected)" : `url(#${glowId})`}
    >
      {selected && (
        <circle
          r={28}
          fill="none"
          stroke={BRAND.brand}
          strokeWidth={1.5}
          opacity={0.7}
          strokeDasharray="4 3"
        />
      )}

      <g transform={`rotate(${heading})`}>
        <polygon
          points="0,-18 -5,-8 5,-8"
          fill={color}
          opacity={0.95}
        />
        <line x1={0} y1={-8} x2={0} y2={6} stroke={color} strokeWidth={1.5} opacity={0.6} />
      </g>

      <ObjectIcon category={category} color={color} selected={selected} />

      <circle
        r={selected ? 14 : 11}
        fill={`${color}18`}
        stroke={selected ? BRAND.brand : color}
        strokeWidth={selected ? 2 : 1.25}
        opacity={0.9}
      />

      <g transform={`rotate(${-heading})`}>
        {showDetail ? (
          <DetailedLabel track={track} color={color} />
        ) : (
          <CompactLabel track={track} color={color} />
        )}
      </g>
    </g>
  );
}

function ObjectIcon({
  category,
  color,
  selected,
}: {
  category: ReturnType<typeof categorizeObject>;
  color: string;
  selected: boolean;
}) {
  const s = selected ? 1.15 : 1;
  switch (category) {
    case "drone":
      return (
        <g transform={`scale(${s})`} fill={color} stroke={BRAND.bg} strokeWidth={0.5}>
          <rect x={-4} y={-3} width={8} height={6} rx={1} />
          <line x1={-6} y1={-1} x2={-4} y2={-1} stroke={color} strokeWidth={1} />
          <line x1={4} y1={-1} x2={6} y2={-1} stroke={color} strokeWidth={1} />
          <line x1={-6} y1={1} x2={-4} y2={1} stroke={color} strokeWidth={1} />
          <line x1={4} y1={1} x2={6} y2={1} stroke={color} strokeWidth={1} />
        </g>
      );
    case "helicopter":
      return (
        <g transform={`scale(${s})`} fill="none" stroke={color} strokeWidth={1.2}>
          <ellipse cx={0} cy={2} rx={5} ry={2.5} />
          <line x1={-8} y1={0} x2={8} y2={0} />
          <line x1={0} y1={0} x2={0} y2={-5} />
          <circle cx={0} cy={2} r={1.5} fill={color} />
        </g>
      );
    case "aircraft":
      return (
        <g transform={`scale(${s})`} fill={color}>
          <path d="M0,-8 L-7,4 L0,1 L7,4 Z" />
        </g>
      );
    default:
      return (
        <g transform={`scale(${s})`} fill="none" stroke={color} strokeWidth={1.5}>
          <path d="M0,-7 L7,0 L0,7 L-7,0 Z" />
          <circle cx={0} cy={0} r={2} fill={color} />
        </g>
      );
  }
}

function CompactLabel({ track, color }: { track: FusedObject; color: string }) {
  return (
    <text
      y={22}
      textAnchor="middle"
      fill={color}
      fontSize={8}
      fontFamily="monospace"
      fontWeight="bold"
    >
      #{formatTrackNumber(track.track_id)}
    </text>
  );
}

function DetailedLabel({
  track,
  color,
}: {
  track: FusedObject;
  color: string;
}) {
  const lines = [
    `TRACK ${formatTrackNumber(track.track_id)}`,
    objectTypeLabel(track.object_type),
    track.threat_level,
    `${(track.confidence * 100).toFixed(0)}%`,
  ];

  return (
    <g>
      <rect
        x={-36}
        y={14}
        width={72}
        height={lines.length * 11 + 6}
        rx={3}
        fill={`${BRAND.bg}E6`}
        stroke={color}
        strokeWidth={0.75}
        opacity={0.95}
      />
      {lines.map((line, i) => (
        <text
          key={line}
          y={26 + i * 11}
          textAnchor="middle"
          fill={i === 2 ? color : i === 0 ? BRAND.brand : BRAND.muted}
          fontSize={i === 0 ? 8 : 7}
          fontFamily="monospace"
          fontWeight={i <= 1 ? "bold" : "normal"}
        >
          {line}
        </text>
      ))}
    </g>
  );
}

export function ThreatGlowFilters() {
  const levels = ["CRITICAL", "HIGH", "MEDIUM", "LOW"] as const;
  return (
    <>
      {levels.map((level) => (
        <filter key={level} id={`glow-${level}`} x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur
            stdDeviation={threatGlowBlur(level)}
            result="blur"
          />
          <feFlood
            floodColor={threatGlowColor(level)}
            floodOpacity={threatGlowOpacity(level)}
            result="color"
          />
          <feComposite in="color" in2="blur" operator="in" result="glow" />
          <feMerge>
            <feMergeNode in="glow" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
      ))}
      <filter id="glow-selected" x="-60%" y="-60%" width="220%" height="220%">
        <feGaussianBlur stdDeviation="4" result="blur" />
        <feFlood floodColor={BRAND.brand} floodOpacity={0.5} result="color" />
        <feComposite in="color" in2="blur" operator="in" result="glow" />
        <feMerge>
          <feMergeNode in="glow" />
          <feMergeNode in="SourceGraphic" />
        </feMerge>
      </filter>
    </>
  );
}
