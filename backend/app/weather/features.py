"""Pure feature extraction for Google Weather hourly-shaped forecasts."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


ROOT = Path(__file__).resolve().parents[3]
THRESHOLDS_PATH = ROOT / "config" / "thresholds.yaml"


def load_thresholds() -> Dict[str, Any]:
    # The file is JSON-compatible YAML so this core path needs no YAML dependency.
    return json.loads(THRESHOLDS_PATH.read_text(encoding="utf-8"))


def _number(value: Any, default: float = 0.0) -> float:
    if isinstance(value, dict):
        return _number(value.get("value", value.get("degrees", value.get("percent", default))), default)
    try:
        number = float(value)
    except (TypeError, ValueError):
        if value is None:
            return default
        raise ValueError("weather measurement must be numeric") from None
    if not math.isfinite(number):
        raise ValueError("weather measurement must be finite")
    return number


def _hourly_mm(hour: Dict[str, Any]) -> float:
    precipitation = hour.get("precipitation") or {}
    if not isinstance(precipitation, dict):
        raise ValueError("precipitation must be an object")
    qpf = precipitation.get("qpf") or {}
    if not isinstance(qpf, dict):
        raise ValueError("precipitation.qpf must be an object")
    quantity = qpf.get("quantity", {})
    if not isinstance(quantity, dict):
        raise ValueError("precipitation.qpf.quantity must be an object")
    value = _number(quantity)
    unit = str(quantity.get("unit", "MILLIMETERS")).lower() if isinstance(quantity, dict) else "millimeters"
    if unit in ("millimeters", "millimetres", "mm"):
        return value
    if unit in ("inches", "inch", "in"):
        return value * 25.4
    raise ValueError("unsupported precipitation quantity unit")


def _visibility_m(hour: Dict[str, Any]) -> float:
    visibility = hour.get("visibility") or {}
    if not isinstance(visibility, dict):
        raise ValueError("visibility must be an object")
    distance = visibility.get("distance", 10000.0)
    unit = visibility.get("unit", "METERS")
    if isinstance(distance, dict):
        unit = distance.get("unit", unit)
    value = _number(distance, 10000.0)
    normalized_unit = str(unit).upper()
    if normalized_unit in ("METER", "METERS", "METRE", "METRES", "M"):
        return value
    if normalized_unit in ("KILOMETER", "KILOMETERS", "KILOMETRE", "KILOMETRES", "KM"):
        return value * 1000.0
    if normalized_unit in ("MILE", "MILES", "MI"):
        return value * 1609.344
    raise ValueError("unsupported visibility distance unit")


def _gust_kmh(hour: Dict[str, Any]) -> float:
    wind = hour.get("wind") or {}
    if not isinstance(wind, dict):
        raise ValueError("wind must be an object")
    gust = wind.get("gust", {})
    value = _number(gust)
    unit = str(gust.get("unit", "KILOMETERS_PER_HOUR")).upper() if isinstance(gust, dict) else "KILOMETERS_PER_HOUR"
    if unit in ("KILOMETERS_PER_HOUR", "KILOMETRES_PER_HOUR", "KMH", "KPH"):
        return value
    if unit in ("MILE_PER_HOUR", "MILES_PER_HOUR", "MPH"):
        return value * 1.609344
    raise ValueError("unsupported wind gust unit")


def _timestamp(hour: Dict[str, Any]) -> datetime:
    interval = hour.get("interval") or {}
    if not isinstance(interval, dict):
        raise ValueError("forecast hour interval must be an object")
    raw = hour.get("forecastTime") or interval.get("startTime")
    if raw is None:
        raise ValueError("forecast hour is missing interval.startTime")
    value = str(raw).replace("Z", "+00:00")
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def extract_features(payload: Dict[str, Any], thresholds: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Return rain windows, threat timing, weather extremes, trend, and confidence."""
    if not isinstance(payload, dict):
        raise ValueError("weather response must be an object")
    limits = thresholds or load_thresholds()
    raw_hours = payload.get("forecastHours", [])
    if not isinstance(raw_hours, list) or any(not isinstance(hour, dict) for hour in raw_hours):
        raise ValueError("forecastHours must be a list of hourly objects")
    hours: List[Dict[str, Any]] = sorted(raw_hours, key=_timestamp)
    if not hours:
        return {
            "rain_accumulation_mm": {"1h": 0.0, "3h": 0.0, "6h": 0.0, "12h": 0.0, "24h": 0.0, "48h": 0.0},
            "peak_hourly_rain_mm": 0.0,
            "onset_at": None,
            "peak_at": None,
            "clears_at": None,
            "hours_to_onset": None,
            "hours_to_peak": None,
            "hours_to_clear": None,
            "expected_duration_h": None,
            "trend": "steady",
            "confidence": 0.0,
        }

    times = [_timestamp(hour) for hour in hours]
    rain = [_hourly_mm(hour) for hour in hours]
    windows = (1, 3, 6, 12, 24, 48)
    accumulations = {f"{window}h": round(sum(rain[:window]), 2) for window in windows}
    onset_index = next((i for i, value in enumerate(rain) if value >= float(limits["onset_hourly_rain_mm"])), None)
    peak_index = max(range(len(rain)), key=rain.__getitem__)
    quiet = float(limits["quiet_hourly_rain_mm"])
    quiet_hours = int(limits["quiet_hours_to_clear"])
    wet_indices = [i for i, value in enumerate(rain) if value > quiet]
    last_wet = wet_indices[-1] if wet_indices else None
    clear_confirmed = last_wet is not None and len(rain) - last_wet - 1 >= quiet_hours and all(
        value <= quiet for value in rain[last_wet + 1:last_wet + quiet_hours + 1]
    )
    onset = times[onset_index] if onset_index is not None else None
    peak = times[peak_index]
    clears = times[last_wet] if clear_confirmed and last_wet is not None else None
    if clears is not None:
        from datetime import timedelta

        clears = clears + timedelta(hours=quiet_hours)
    origin = times[0]
    to_hours = lambda value: round((value - origin).total_seconds() / 3600, 2) if value else None

    probability = []
    for hour in hours[:6]:
        precipitation = hour.get("precipitation") or {}
        if not isinstance(precipitation, dict):
            raise ValueError("precipitation must be an object")
        probability.append(min(1.0, max(0.0, _number(precipitation.get("probability", {})) / 100.0)))
    current_six = sum(rain[:6])
    next_six = sum(rain[6:12])
    trend = "worsening" if next_six > current_six * 1.1 else "improving" if next_six < current_six * 0.9 else "steady"
    gusts = [_gust_kmh(hour) for hour in hours]
    visibilities = [_visibility_m(hour) for hour in hours]
    heat_indices = [_number(hour.get("heatIndex", {})) for hour in hours]
    pressures = []
    for hour in hours:
        pressure = hour.get("airPressure") or {}
        if not isinstance(pressure, dict):
            raise ValueError("airPressure must be an object")
        pressures.append(_number(pressure.get("meanSeaLevelMillibars", 0.0)))
    thunder = [_number(hour.get("thunderstormProbability", {})) for hour in hours]

    return {
        "rain_accumulation_mm": accumulations,
        "peak_hourly_rain_mm": round(max(rain), 2),
        "current_hourly_rain_mm": round(rain[0], 2),
        "onset_at": onset.isoformat().replace("+00:00", "Z") if onset else None,
        "peak_at": peak.isoformat().replace("+00:00", "Z"),
        "clears_at": clears.isoformat().replace("+00:00", "Z") if clears else None,
        "hours_to_onset": to_hours(onset),
        "hours_to_peak": to_hours(peak),
        "hours_to_clear": to_hours(clears),
        "expected_duration_h": round((clears - onset).total_seconds() / 3600, 2) if clears and onset else None,
        "thunderstorm_probability_pct": round(max(thunder), 1),
        "gust_kmh": round(max(gusts), 1),
        "visibility_m": round(min(visibilities), 1),
        "heat_index_c": round(max(heat_indices), 1),
        "pressure_trend_mb": round(pressures[-1] - pressures[0], 2) if pressures else 0.0,
        "trend": trend,
        "confidence": round(sum(probability) / len(probability), 3) if probability else 0.0,
    }
