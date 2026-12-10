"""OSRM alternatives, naive baseline, hazard scoring, and live reroute entrypoint."""

from __future__ import annotations

import math
import urllib.parse
import urllib.request
import json
import urllib.error
from typing import Any, Dict, List, Optional, Sequence, Tuple


Coordinate = Tuple[float, float]  # latitude, longitude


def _point_to_segment_m(point: Coordinate, a: Coordinate, b: Coordinate) -> float:
    lat0 = math.radians(point[0])
    scale_x = 111320.0 * math.cos(lat0)
    scale_y = 110540.0
    px, py = point[1] * scale_x, point[0] * scale_y
    ax, ay = a[1] * scale_x, a[0] * scale_y
    bx, by = b[1] * scale_x, b[0] * scale_y
    dx, dy = bx - ax, by - ay
    denom = dx * dx + dy * dy
    t = 0.0 if denom == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / denom))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def hazard_risk(route: Dict[str, Any], hazards: Sequence[Dict[str, Any]]) -> Tuple[float, bool, List[str]]:
    coords_lonlat = (route.get("geometry") or {}).get("coordinates", [])
    try:
        coords = [(float(lat), float(lon)) for lon, lat in coords_lonlat]
    except (TypeError, ValueError):
        return 0.0, True, ["invalid route geometry"]
    if len(coords) < 2:
        return 0.0, True, ["invalid route geometry"]
    if any(not math.isfinite(lat) or not math.isfinite(lon) or not -90 <= lat <= 90 or not -180 <= lon <= 180 for lat, lon in coords):
        return 0.0, True, ["invalid route coordinates"]
    score = 0.0
    unsafe = False
    crossed: List[str] = []
    for hazard in hazards:
        center = (float(hazard["lat"]), float(hazard["lon"]))
        radius = float(hazard.get("radius_m", 180.0))
        if not math.isfinite(radius) or radius <= 0:
            raise ValueError("hazard radius_m must be a finite positive distance")
        distance = min(_point_to_segment_m(center, a, b) for a, b in zip(coords, coords[1:]))
        if distance <= radius:
            severity = int(hazard.get("severity", 1))
            score += severity * max(0.0, 1.0 - distance / radius)
            crossed.append(str(hazard.get("name", "hazard")))
            if severity >= 4 and float(hazard.get("expected_depth_cm", 0.0)) > float(hazard.get("vehicle_wading_depth_cm", 0.0)):
                unsafe = True
    return round(score, 4), unsafe, crossed


def plan_from_alternatives(
    routes: Sequence[Dict[str, Any]],
    hazards: Sequence[Dict[str, Any]],
    risk_penalty_seconds: float = 900.0,
) -> Dict[str, Any]:
    if not routes:
        return {"status": "no_route", "baseline": None, "safe": None}
    valid_routes = []
    for route in routes:
        if not isinstance(route, dict):
            continue
        try:
            distance, duration = float(route.get("distance")), float(route.get("duration"))
        except (TypeError, ValueError):
            continue
        if math.isfinite(distance) and distance >= 0 and math.isfinite(duration) and duration >= 0:
            valid_routes.append(route)
    if not valid_routes:
        return {"status": "no_route", "baseline": None, "safe": None}
    baseline = min(valid_routes, key=lambda route: float(route["distance"]))
    scored = []
    for route in valid_routes:
        risk, unsafe, crossed = hazard_risk(route, hazards)
        scored.append((route, risk, unsafe, crossed, float(route["duration"]) + risk * risk_penalty_seconds))
    safe_routes = [entry for entry in scored if not entry[2]]
    if not safe_routes:
        return {"status": "no_safe_route", "baseline": baseline, "safe": None}
    selected = min(safe_routes, key=lambda entry: entry[4])
    safe = dict(selected[0])
    safe.update({"risk_score": selected[1], "risk_penalty_s": selected[4] - float(selected[0].get("duration", 0.0)), "crossed_hazards": selected[3]})
    return {
        "status": "ok",
        "baseline": baseline,
        "safe": safe,
        "extra_distance_m": round(float(safe.get("distance", 0)) - float(baseline.get("distance", 0)), 2),
        "extra_duration_s": round(float(safe.get("duration", 0)) - float(baseline.get("duration", 0)), 2),
    }


class OSRMProvider:
    def __init__(self, base_url: str = "https://router.project-osrm.org", timeout_s: int = 15) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_s = timeout_s
        self.cache: Dict[Tuple[Any, ...], Dict[str, Any]] = {}

    def alternatives(self, origin: Coordinate, destination: Coordinate, hazard_version: int = 0) -> List[Dict[str, Any]]:
        key = (origin, destination, "standard", hazard_version)
        if key in self.cache:
            return self.cache[key]["routes"]
        coords = f"{origin[1]},{origin[0]};{destination[1]},{destination[0]}"
        query = urllib.parse.urlencode({"alternatives": 3, "overview": "full", "geometries": "geojson", "steps": "true", "annotations": "duration,distance"})
        request = urllib.request.Request(f"{self.base_url}/route/v1/driving/{coords}?{query}", headers={"Accept": "application/json"})
        with urllib.request.urlopen(request, timeout=self.timeout_s) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if payload.get("code") != "Ok":
            raise RuntimeError("OSRM returned no route.")
        self.cache[key] = payload
        return payload.get("routes", [])

    def plan(self, origin: Coordinate, destination: Coordinate, hazards: Sequence[Dict[str, Any]], hazard_version: int = 0) -> Dict[str, Any]:
        try:
            alternatives = self.alternatives(origin, destination, hazard_version)
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
            return {"status": "provider_error", "baseline": None, "safe": None}
        return plan_from_alternatives(alternatives, hazards)

    def reroute_from_position(self, current_position: Coordinate, destination: Coordinate, hazards: Sequence[Dict[str, Any]], hazard_version: int) -> Dict[str, Any]:
        """Replan from latest truck telemetry after a hazard-version change."""
        return self.plan(current_position, destination, hazards, hazard_version)
