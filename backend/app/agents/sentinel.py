"""Weather Sentinel: validated interpretation, bounded by deterministic rules."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from backend.app.agents.llm_client import LLMClient
from backend.app.weather.state_machine import LEVELS, ThreatStateMachine


THREAT_TYPES = {"flood", "cyclone", "heatwave", "cold_wave", "thunderstorm", "other"}
TRENDS = {"improving", "steady", "worsening"}


def _sentences(value: str) -> int:
    return sum(1 for char in value if char in ".!?" )


def validate_assessment(value: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(value, dict):
        return None
    if value.get("level") not in LEVELS or value.get("threat_type") not in THREAT_TYPES or value.get("trend") not in TRENDS:
        return None
    confidence = value.get("confidence")
    if not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
        return None
    reasoning = value.get("reasoning")
    actions = value.get("recommended_actions")
    if not isinstance(reasoning, str) or _sentences(reasoning) > 3:
        return None
    if not isinstance(actions, list) or not all(isinstance(item, str) for item in actions):
        return None
    if not isinstance(value.get("affected_area_hint"), str) or not isinstance(value.get("key_metrics"), dict):
        return None
    return value


def deterministic_assessment(features: Dict[str, Any], rule_level: str) -> Dict[str, Any]:
    thunder = float(features.get("thunderstorm_probability_pct", 0.0))
    rain = float(features.get("peak_hourly_rain_mm", 0.0))
    threat = "thunderstorm" if thunder >= 60 and rain < 15 else "flood"
    actions: List[str] = ["Pre-position essential supplies at exposed camps.", "Avoid routes intersecting active flood-prone spots."]
    if rule_level == "EMERGENCY":
        actions = ["Dispatch only on a verified passable route.", "Prioritize medically dependent camp residents."]
    return {
        "level": rule_level,
        "threat_type": threat,
        "trend": features.get("trend", "steady"),
        "confidence": float(features.get("confidence", 0.0)),
        "affected_area_hint": "Synthetic RR Nagar demo area",
        "key_metrics": {
            "rain_24h_mm": features.get("rain_accumulation_mm", {}).get("24h", 0.0),
            "peak_hourly_rain_mm": rain,
        },
        "reasoning": "Rain and exposure rules set the current threat level. Supply decisions remain deterministic.",
        "recommended_actions": actions,
    }


class SentinelAgent:
    def __init__(self, client: Optional[LLMClient] = None, thresholds: Optional[Dict[str, Any]] = None) -> None:
        self.client = client or LLMClient()
        self.rules = ThreatStateMachine(thresholds)

    def assess(self, features: Dict[str, Any], previous: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        compact = {
            "rain_accumulation_mm": features.get("rain_accumulation_mm", {}),
            "peak_hourly_rain_mm": features.get("peak_hourly_rain_mm", 0.0),
            "hours_to_onset": features.get("hours_to_onset"),
            "hours_to_peak": features.get("hours_to_peak"),
            "hours_to_clear": features.get("hours_to_clear"),
            "thunderstorm_probability_pct": features.get("thunderstorm_probability_pct", 0.0),
            "gust_kmh": features.get("gust_kmh", 0.0),
            "visibility_m": features.get("visibility_m", 0.0),
            "heat_index_c": features.get("heat_index_c", 0.0),
            "trend": features.get("trend", "steady"),
            "confidence": features.get("confidence", 0.0),
            "previous": previous or {},
        }
        rule_level = self.rules.rule_level(features)
        proposed, source = self.client.complete(compact)
        assessment = validate_assessment(proposed)
        fallback_used = assessment is None
        if fallback_used:
            assessment = deterministic_assessment(features, rule_level)
            source = "rules-fallback"
        assert assessment is not None
        if abs(LEVELS.index(assessment["level"]) - LEVELS.index(rule_level)) > 1:
            assessment = dict(assessment)
            assessment["level"] = rule_level
            assessment["disagreement"] = True
        assessment.update({
            "onset_at": features.get("onset_at"),
            "peak_at": features.get("peak_at"),
            "clears_at": features.get("clears_at"),
            "hours_to_onset": features.get("hours_to_onset"),
            "expected_duration_h": features.get("expected_duration_h"),
            "rule_level": rule_level,
            "fallback_used": fallback_used,
            "source": source,
        })
        return assessment
