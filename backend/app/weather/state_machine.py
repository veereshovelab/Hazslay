"""Monotonic-up / two-poll-down emergency threat state machine."""

from __future__ import annotations

from typing import Any, Dict, Optional


LEVELS = ("NORMAL", "WATCH", "WARNING", "EMERGENCY")


class ThreatStateMachine:
    def __init__(self, thresholds: Optional[Dict[str, Any]] = None) -> None:
        self.level = "NORMAL"
        self.calm_polls = 0
        self.thresholds = thresholds or {}

    def rule_level(self, features: Dict[str, Any]) -> str:
        rain24 = float(features.get("rain_accumulation_mm", {}).get("24h", 0.0))
        onset = features.get("hours_to_onset")
        onset = float(onset) if onset is not None else 999.0
        current = float(features.get("current_hourly_rain_mm", 0.0))
        if current >= float(self.thresholds.get("emergency_current_rain_mm", 15.0)) and onset <= 0:
            return "EMERGENCY"
        if rain24 >= float(self.thresholds.get("rain_very_heavy_24h_mm", 115.6)) and onset <= float(self.thresholds.get("warning_onset_hours", 3)):
            return "WARNING"
        if rain24 >= float(self.thresholds.get("rain_heavy_24h_mm", 64.5)) and onset <= float(self.thresholds.get("watch_onset_hours", 12)):
            return "WATCH"
        return "NORMAL"

    def update(self, features: Dict[str, Any]) -> Dict[str, Any]:
        proposed = self.rule_level(features)
        current_rank = LEVELS.index(self.level)
        proposed_rank = LEVELS.index(proposed)
        previous = self.level
        if proposed_rank > current_rank:
            self.level = proposed
            self.calm_polls = 0
        elif proposed_rank < current_rank:
            self.calm_polls += 1
            if self.calm_polls >= 2:
                self.level = proposed
                self.calm_polls = 0
        else:
            self.calm_polls = 0
        return {
            "level": self.level,
            "rule_level": proposed,
            "previous_level": previous,
            "upward_transition": LEVELS.index(self.level) > LEVELS.index(previous),
            "calmer_polls": self.calm_polls,
        }
