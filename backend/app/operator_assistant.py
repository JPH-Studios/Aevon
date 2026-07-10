"""AI Operator Assistant — explainable operational summaries for fused tracks."""

from __future__ import annotations

import math
import re
from datetime import datetime, timezone

from app.config import settings
from app.models import FusedObject, SensorInfo, ThreatLevel
from app.operator_models import OperationalSummaryResponse, PriorityThreat, SituationStats


class OperatorAssistant:
    """
    Rule-based operator assistant that synthesizes fused tracks, threat levels,
    and sensor coverage into human-readable operational guidance.
    """

    ATTENTION_THRESHOLD = ThreatLevel.MEDIUM
    MAX_PRIORITY_THREATS = 3

    APPROACH_KEYWORDS = ("approaching", "toward protected", "critical range")
    VELOCITY_KEYWORDS = ("high velocity", "elevated velocity")
    SENSOR_KEYWORDS = ("independent sensors", "confirmed by")

    def generate_summary(
        self,
        tracks: list[FusedObject],
        sensors: list[SensorInfo],
    ) -> OperationalSummaryResponse:
        sorted_tracks = sorted(tracks, key=lambda t: t.threat_score, reverse=True)
        stats = self._compute_stats(sorted_tracks, sensors)
        priority = self._build_priority_threats(sorted_tracks)
        summary = self._build_situation_summary(sorted_tracks, stats, priority)
        recommendations = self._build_recommendations(sorted_tracks, stats, priority)

        return OperationalSummaryResponse(
            timestamp=datetime.now(timezone.utc),
            situation_summary=summary,
            highest_priority_threats=priority,
            recommended_attention=recommendations,
            stats=stats,
        )

    def _compute_stats(
        self, tracks: list[FusedObject], sensors: list[SensorInfo]
    ) -> SituationStats:
        return SituationStats(
            active_tracks=len(tracks),
            critical_threats=sum(1 for t in tracks if t.threat_level == ThreatLevel.CRITICAL),
            high_threats=sum(1 for t in tracks if t.threat_level == ThreatLevel.HIGH),
            medium_threats=sum(1 for t in tracks if t.threat_level == ThreatLevel.MEDIUM),
            low_threats=sum(1 for t in tracks if t.threat_level == ThreatLevel.LOW),
            unknown_objects=sum(
                1 for t in tracks if self._is_unknown_type(t.object_type)
            ),
            active_sensors=len(sensors),
            multi_sensor_confirmed=sum(
                1 for t in tracks if len(t.contributing_sensors) >= 2
            ),
        )

    def _build_priority_threats(self, tracks: list[FusedObject]) -> list[PriorityThreat]:
        attention = [
            t for t in tracks if self._threat_level_rank(t.threat_level) >= self._threat_level_rank(self.ATTENTION_THRESHOLD)
        ]
        candidates = attention or tracks[:1]
        top = candidates[: self.MAX_PRIORITY_THREATS]

        return [
            PriorityThreat(
                track_id=t.track_id,
                track_label=self._track_label(t.track_id),
                threat_score=t.threat_score,
                threat_level=t.threat_level,
                object_type=self._format_object_type(t.object_type),
                confidence=t.confidence,
                contributing_sensors=t.contributing_sensors,
                explanation=self._explain_track(t),
            )
            for t in top
        ]

    def _build_situation_summary(
        self,
        tracks: list[FusedObject],
        stats: SituationStats,
        priority: list[PriorityThreat],
    ) -> str:
        if stats.active_tracks == 0:
            return (
                "Airspace is clear. No fused tracks are currently active across "
                f"{stats.active_sensors} registered sensors."
            )

        parts: list[str] = []

        parts.append(
            f"{stats.active_tracks} active track{'s' if stats.active_tracks != 1 else ''} "
            f"monitored across {stats.active_sensors} sensors."
        )

        attention_count = stats.critical_threats + stats.high_threats
        if attention_count > 0:
            parts.append(
                f"{attention_count} object{'s' if attention_count != 1 else ''} "
                f"require{'s' if attention_count == 1 else ''} elevated attention."
            )
        elif stats.medium_threats > 0:
            parts.append(
                f"{stats.medium_threats} track{'s' if stats.medium_threats != 1 else ''} "
                "at medium threat level — routine monitoring recommended."
            )
        else:
            parts.append("All tracks are at low threat level.")

        if stats.unknown_objects > 0:
            parts.append(
                f"{stats.unknown_objects} unknown object{'s' if stats.unknown_objects != 1 else ''} "
                "detected and under assessment."
            )

        if priority:
            top_track = next(
                (t for t in tracks if t.track_id == priority[0].track_id), None
            )
            parts.append(self._top_priority_sentence(priority[0], top_track))

        return " ".join(parts)

    def _top_priority_sentence(
        self, priority: PriorityThreat, top_track: FusedObject | None
    ) -> str:
        label = priority.track_label
        reasons = self._key_reasons(top_track.threat_reasons if top_track else [])

        if reasons:
            reason_text = self._join_reasons(reasons)
            return (
                f"{label} has the highest priority because it {reason_text}."
            )

        return (
            f"{label} has the highest priority with a threat score of "
            f"{priority.threat_score} ({priority.threat_level.value})."
        )

    def _build_recommendations(
        self,
        tracks: list[FusedObject],
        stats: SituationStats,
        priority: list[PriorityThreat],
    ) -> list[str]:
        if stats.active_tracks == 0:
            return ["Continue routine sensor surveillance. No immediate action required."]

        recommendations: list[str] = []

        for pt in priority:
            if pt.threat_level in (ThreatLevel.CRITICAL, ThreatLevel.HIGH):
                recommendations.append(
                    f"Prioritize monitoring of {pt.track_label} — {pt.explanation}"
                )

        unconfirmed = [t for t in tracks if len(t.contributing_sensors) < 2]
        if unconfirmed:
            labels = ", ".join(self._track_label(t.track_id) for t in unconfirmed[:3])
            recommendations.append(
                f"Verify unconfirmed track{'s' if len(unconfirmed) > 1 else ''} "
                f"({labels}) with additional sensor coverage."
            )

        unknowns = [t for t in tracks if self._is_unknown_type(t.object_type)]
        for track in unknowns[:2]:
            recommendations.append(
                f"Classify {self._track_label(track.track_id)} — object type is unknown."
            )

        low_confidence = [t for t in tracks if t.confidence < 0.5]
        for track in low_confidence[:2]:
            recommendations.append(
                f"Cross-check {self._track_label(track.track_id)} — fusion confidence is "
                f"{track.confidence * 100:.0f}%."
            )

        approaching = [
            t for t in tracks
            if any(k in r.lower() for r in t.threat_reasons for k in self.APPROACH_KEYWORDS)
        ]
        for track in approaching[:2]:
            dist_km = self._distance_to_gcs_km(track)
            if track.track_id not in {p.track_id for p in priority[:1]}:
                recommendations.append(
                    f"{self._track_label(track.track_id)} is approaching the protected "
                    f"area ({dist_km:.1f} km from GCS)."
                )

        if not recommendations:
            recommendations.append(
                "Maintain standard surveillance posture. No immediate operator action required."
            )

        return recommendations[:5]

    def _explain_track(self, track: FusedObject) -> str:
        parts: list[str] = []

        dist_km = self._distance_to_gcs_km(track)
        parts.append(f"{dist_km:.1f} km from protected zone")

        obj = self._format_object_type(track.object_type)
        if obj != "Unknown":
            parts.append(f"identified as {obj.lower()}")

        speed = self._speed(track)
        if speed >= 150:
            parts.append(f"traveling at {speed:.0f} m/s")

        sensor_count = len(track.contributing_sensors)
        if sensor_count >= 3:
            parts.append("confirmed by three independent sensors")
        elif sensor_count == 2:
            parts.append("confirmed by two sensors")

        parts.append(
            f"threat level {track.threat_level.value} (score {track.threat_score})"
        )

        return ", ".join(parts) + "."

    def _key_reasons(self, reasons: list[str]) -> list[str]:
        """Select the most operationally relevant reasons for narrative summary."""
        selected: list[str] = []
        lower_map = [(r, r.lower()) for r in reasons]

        for keywords, _template in [
            (self.APPROACH_KEYWORDS, None),
            (self.VELOCITY_KEYWORDS, None),
            (self.SENSOR_KEYWORDS, None),
            (("low altitude", "very low altitude"), None),
            (("military", "drone", "unknown"), None),
        ]:
            for original, lower in lower_map:
                if any(k in lower for k in keywords):
                    selected.append(self._reason_to_clause(original))
                    break

        if not selected and reasons:
            selected.append(self._reason_to_clause(reasons[0]))

        return selected[:3]

    def _reason_to_clause(self, reason: str) -> str:
        """Convert a threat reason string into a grammatical clause fragment."""
        lower = reason.lower()

        if "approaching protected zone" in lower or "object approaching" in lower:
            return "is approaching the protected area"
        if "movement toward protected" in lower:
            return "is moving toward the protected area"
        if "within critical range" in lower:
            return "is within critical range of the protected zone"
        if "high velocity" in lower:
            return "has high velocity"
        if "elevated velocity" in lower:
            return "is traveling at elevated velocity"
        if "independent sensors" in lower or "confirmed by" in lower:
            match = re.search(r"(\d+) independent sensors", lower)
            if match:
                n = match.group(1)
                return f"is confirmed by {n} independent sensors"
            return "is confirmed by multiple independent sensors"
        if "unknown object" in lower or "unknown" in lower:
            return "is an unknown object type"
        if "military" in lower:
            return "is identified as military aircraft"
        if "drone" in lower:
            return "is identified as a drone"
        if "low altitude" in lower or "very low altitude" in lower:
            return "is operating at low altitude"

        return reason[0].lower() + reason[1:] if reason else "presents elevated risk indicators"

    @staticmethod
    def _join_reasons(clauses: list[str]) -> str:
        if len(clauses) == 1:
            return clauses[0]
        if len(clauses) == 2:
            return f"{clauses[0]} and {clauses[1]}"
        return ", ".join(clauses[:-1]) + f", and {clauses[-1]}"

    @staticmethod
    def _track_number(track_id: str) -> str:
        match = re.search(r"(\d+)$", track_id)
        return match.group(1).lstrip("0") or "0" if match else track_id

    @classmethod
    def _track_label(cls, track_id: str) -> str:
        num = cls._track_number(track_id)
        return f"Track {num.zfill(3)}"

    @staticmethod
    def _format_object_type(object_type: str | None) -> str:
        if not object_type:
            return "Unknown"
        return object_type.replace("_", " ").title()

    @staticmethod
    def _is_unknown_type(object_type: str | None) -> bool:
        if not object_type:
            return True
        return object_type.lower() in ("unknown",)

    @staticmethod
    def _threat_level_rank(level: ThreatLevel) -> int:
        return {
            ThreatLevel.LOW: 0,
            ThreatLevel.MEDIUM: 1,
            ThreatLevel.HIGH: 2,
            ThreatLevel.CRITICAL: 3,
        }[level]

    @staticmethod
    def _distance_to_gcs_km(track: FusedObject) -> float:
        gcs = settings.gcs_position
        dx = track.position.x - gcs.x
        dy = track.position.y - gcs.y
        return math.sqrt(dx**2 + dy**2) / 1000.0

    @staticmethod
    def _speed(track: FusedObject) -> float:
        v = track.velocity
        return math.sqrt(v.vx**2 + v.vy**2 + v.vz**2)


operator_assistant = OperatorAssistant()
