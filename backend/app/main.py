"""Single-process FastAPI MVP with in-memory scenario simulation and static UI."""

from __future__ import annotations

import asyncio
import copy
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.app.weather.features import extract_features, load_thresholds
from backend.app.weather.scenario import ScenarioProvider
from backend.app.weather.state_machine import ThreatStateMachine
from backend.app.agents.sentinel import SentinelAgent
from backend.app.routing.planner import _point_to_segment_m
from backend.app.eval.metrics import demand_met_pct
from scripts.run_supply_demo import build_supply_output


ROOT = Path(__file__).resolve().parents[2]
app = FastAPI(title="RR Nagar Emergency Coordination MVP", version="0.1.0")


class AdvanceRequest(BaseModel):
    hours: float = Field(default=1.0, ge=0.0, le=48.0)


class InjectHazardRequest(BaseModel):
    name: str = "Demo injected road hazard"
    lat: float = Field(default=12.929, ge=12.84, le=13.00)
    lon: float = Field(default=77.515, ge=77.40, le=77.60)
    severity: int = Field(default=5, ge=1, le=5)
    radius_m: float = Field(default=220, ge=20, le=1000)


FACILITIES = [
    {"id": "20000000-0000-4000-8000-000000000001", "name": "Demo Relief Depot - Kengeri North", "kind": "relief_depot", "lat": 12.915, "lon": 77.483, "synthetic": True},
    {"id": "20000000-0000-4000-8000-000000000002", "name": "Demo Relief Depot - Nayandahalli", "kind": "relief_depot", "lat": 12.943, "lon": 77.521, "synthetic": True},
    {"id": "20000000-0000-4000-8000-000000000003", "name": "Demo Relief Depot - Nagarbhavi", "kind": "relief_depot", "lat": 12.960, "lon": 77.512, "synthetic": True},
    {"id": "20000000-0000-4000-8000-000000000004", "name": "Demo Relief Depot - Banashankari", "kind": "relief_depot", "lat": 12.926, "lon": 77.547, "synthetic": True},
    {"id": "20000000-0000-4000-8000-000000000005", "name": "Demo Relief Depot - Kumbalgodu Far Store", "kind": "relief_depot", "lat": 12.863, "lon": 77.440, "synthetic": True},
    {"id": "20000000-0000-4000-8000-000000000006", "name": "Demo Relief Camp - RR Nagar East", "kind": "relief_camp", "lat": 12.927, "lon": 77.523, "synthetic": True},
    {"id": "20000000-0000-4000-8000-000000000007", "name": "Demo Relief Camp - Jnana Bharathi", "kind": "relief_camp", "lat": 12.945, "lon": 77.502, "synthetic": True},
    {"id": "20000000-0000-4000-8000-000000000008", "name": "Demo Relief Camp - Vijayanagar", "kind": "relief_camp", "lat": 12.965, "lon": 77.530, "synthetic": True},
    {"id": "20000000-0000-4000-8000-000000000009", "name": "Demo Relief Camp - Mysore Road South", "kind": "relief_camp", "lat": 12.917, "lon": 77.507, "synthetic": True},
    {"id": "20000000-0000-4000-8000-000000000010", "name": "Demo Relief Camp - Nagarbhavi West", "kind": "relief_camp", "lat": 12.961, "lon": 77.494, "synthetic": True},
    {"id": "20000000-0000-4000-8000-000000000011", "name": "Demo Relief Camp - Banashankari Edge", "kind": "relief_camp", "lat": 12.932, "lon": 77.545, "synthetic": True},
]

FLOOD_SPOTS = [
    {"name": "Demo Mysore Road underpass", "lat": 12.929, "lon": 77.515, "radius_m": 180, "severity": 4, "expected_depth_cm": 72},
    {"name": "Demo Nayandahalli low bridge", "lat": 12.943, "lon": 77.521, "radius_m": 180, "severity": 4, "expected_depth_cm": 58},
    {"name": "Demo Kengeri lake bund junction", "lat": 12.915, "lon": 77.483, "radius_m": 180, "severity": 3, "expected_depth_cm": 44},
    {"name": "Demo Vrishabhavathi crossing", "lat": 12.930, "lon": 77.500, "radius_m": 180, "severity": 5, "expected_depth_cm": 86},
]

VEHICLE_ROWS = [
    (12.915, 77.483, "KA-00-DEMO-0001", "idle"),
    (12.943, 77.521, "KA-00-DEMO-0002", "idle"),
    (12.960, 77.512, "KA-00-DEMO-0003", "idle"),
    (12.915, 77.483, "KA-00-DEMO-0004", "idle"),
    (12.926, 77.547, "KA-00-DEMO-0005", "idle"),
    (12.863, 77.440, "KA-00-DEMO-0006", "idle"),
    (12.960, 77.512, "KA-00-DEMO-0007", "idle"),
    (12.863, 77.440, "KA-00-DEMO-0008", "idle"),
]

SCENARIO = ScenarioProvider(ROOT / "scenarios" / "monsoon_escalation.json")
BASE_TIME = datetime.fromisoformat(SCENARIO.template["forecastHours"][0]["interval"]["startTime"].replace("Z", "+00:00"))
THRESHOLDS = load_thresholds()
MACHINE = ThreatStateMachine(THRESHOLDS)


class _ReplayOnlyClient:
    def complete(self, compact_input: Dict[str, Any]):
        from backend.app.agents.llm_client import LLMClient

        client = LLMClient()
        replay = client.replay_file.read_text(encoding="utf-8")
        import json

        return json.loads(replay).get("default"), "replay"


SENTINEL = SentinelAgent(client=_ReplayOnlyClient(), thresholds=THRESHOLDS)
SIM = {"elapsed_h": 0.0, "running": False, "speed": 60.0, "hazard_version": 1}
HAZARDS: List[Dict[str, Any]] = copy.deepcopy(FLOOD_SPOTS)
ALLOCATIONS = build_supply_output(allow_live_coordinator=False)
TRUCKS: List[Dict[str, Any]] = []


def _compute_weather() -> Dict[str, Any]:
    clock = BASE_TIME + timedelta(hours=SIM["elapsed_h"])
    features = extract_features(SCENARIO.forecast(clock), THRESHOLDS)
    threat = MACHINE.update(features)
    assessment = SENTINEL.assess(features)
    assessment.update(threat)
    return {"clock_utc": clock.isoformat().replace("+00:00", "Z"), "features": features, "threat": assessment}


WEATHER = _compute_weather()


def _start_trucks() -> None:
    destinations = [facility for facility in FACILITIES if facility["kind"] == "relief_camp"]
    sources = [facility for facility in FACILITIES if facility["kind"] == "relief_depot"]
    for index, truck in enumerate(TRUCKS[:4]):
        allocation = next((item for item in ALLOCATIONS if item.get("decision", "").startswith("DISPATCH") and item.get("qty", 0) > 0), None)
        source = next((facility for facility in sources if facility["id"] == (allocation or {}).get("source_facility_id")), sources[index % len(sources)])
        destination = destinations[index % len(destinations)]
        truck.update({"status": "EN_ROUTE", "origin": [source["lat"], source["lon"]], "destination": [destination["lat"], destination["lon"]], "progress": 0.0, "route_status": "SCHEMATIC"})


def _advance_trucks(dt_seconds: float) -> None:
    if not SIM["running"]:
        return
    for truck in TRUCKS:
        if truck["status"] not in ("EN_ROUTE", "REROUTED"):
            continue
        truck["progress"] = min(1.0, truck.get("progress", 0.0) + dt_seconds * SIM["speed"] / 75000.0)
        origin, destination = truck["origin"], truck["destination"]
        t = truck["progress"]
        truck["lat"] = origin[0] + (destination[0] - origin[0]) * t
        truck["lon"] = origin[1] + (destination[1] - origin[1]) * t
        if t >= 1.0:
            truck["status"] = "DELIVERED"


def _state() -> Dict[str, Any]:
    metrics = _comparison_metrics()
    return {
        "synthetic": True,
        "sim": {**SIM, "clock_utc": WEATHER["clock_utc"]},
        "weather": WEATHER["features"],
        "threat": WEATHER["threat"],
        "facilities": FACILITIES,
        "vehicles": TRUCKS,
        "hazards": HAZARDS,
        "allocations": ALLOCATIONS,
        "evaluation": metrics,
        "routes": {
            "source": "demo schematic; OSRM live provider unavailable during probe",
            **_state_routes(),
        },
    }


def _corridor_hazard_km(points: List[List[float]]) -> float:
    total = 0.0
    for start, end in zip(points, points[1:]):
        a, b = (float(start[0]), float(start[1])), (float(end[0]), float(end[1]))
        lat_scale = 110540.0
        lon_scale = 111320.0 * math.cos(math.radians((a[0] + b[0]) / 2))
        segment_m = math.hypot((b[0] - a[0]) * lat_scale, (b[1] - a[1]) * lon_scale)
        steps = max(1, int(segment_m / 25))
        hit = 0
        for step in range(steps):
            t = (step + 0.5) / steps
            point = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            if any(_point_to_segment_m((float(h["lat"]), float(h["lon"])), point, point) <= float(h.get("radius_m", 180)) for h in HAZARDS):
                hit += 1
        total += segment_m * hit / steps
    return round(total / 1000, 2)


def _comparison_metrics() -> Dict[str, Any]:
    shortfalls = [float(row.get("shortfall", 0)) for row in ALLOCATIONS]
    smart_delivered = [float(row.get("qty", 0)) for row in ALLOCATIONS]
    nearest_stock = {"WATER": 240, "ORS": 900, "MEDS": 520, "INSULIN": 360, "RATION": 300, "TARP": 0}
    baseline_delivered = [nearest_stock.get(row["item_code"], 0) for row in ALLOCATIONS]
    smart_eta = min((float(row["eta_h"]) for row in ALLOCATIONS if row.get("qty", 0) > 0 and row.get("eta_h") is not None), default=0)
    baseline_eta = 0.25 if any(quantity > 0 for quantity in baseline_delivered) else 0.0
    routes = _state_routes()
    return {
        "demand_met_pct": {"smart": demand_met_pct(shortfalls, smart_delivered), "baseline": demand_met_pct(shortfalls, baseline_delivered)},
        "km_in_hazard_zones": {"smart": _corridor_hazard_km(routes["safe"]), "baseline": _corridor_hazard_km(routes["naive"])},
        "time_to_first_dispatch_min": {"smart": round(smart_eta * 60, 1), "baseline": round(baseline_eta * 60, 1)},
        "basis": "synthetic allocations and representative schematic corridor; weather-blind nearest source baseline",
    }


def _state_routes() -> Dict[str, List[List[float]]]:
    return {"naive": [[12.915, 77.483], [12.927, 77.523]], "safe": [[12.915, 77.483], [12.920, 77.500], [12.927, 77.523]]}


for index, (lat, lon, plate, status) in enumerate(VEHICLE_ROWS):
    TRUCKS.append({"id": f"vehicle-{index + 1}", "plate": plate, "lat": lat, "lon": lon, "status": status, "synthetic": True, "progress": 0.0})


@app.get("/healthz")
def healthz() -> Dict[str, Any]:
    return {"status": "ok", "database": "not queried by MVP runtime", "weather": "scenario", "llm": "replay"}


@app.get("/api/state")
def get_state() -> Dict[str, Any]:
    return _state()


@app.post("/api/sim/start")
def start_sim() -> Dict[str, Any]:
    SIM["running"] = True
    _start_trucks()
    return _state()


@app.post("/api/sim/pause")
def pause_sim() -> Dict[str, Any]:
    SIM["running"] = False
    return _state()


@app.post("/api/sim/advance")
def advance_sim(request: AdvanceRequest) -> Dict[str, Any]:
    SIM["elapsed_h"] = min(47.0, SIM["elapsed_h"] + request.hours)
    global WEATHER
    WEATHER = _compute_weather()
    return _state()


@app.post("/api/sim/reset")
def reset_sim() -> Dict[str, Any]:
    SIM.update({"elapsed_h": 0.0, "running": False, "speed": 60.0, "hazard_version": 1})
    HAZARDS[:] = copy.deepcopy(FLOOD_SPOTS)
    for index, (lat, lon, plate, _) in enumerate(VEHICLE_ROWS):
        TRUCKS[index].update({"lat": lat, "lon": lon, "plate": plate, "status": "idle", "progress": 0.0})
        for route_key in ("origin", "destination", "route_status"):
            TRUCKS[index].pop(route_key, None)
    MACHINE.level = "NORMAL"
    MACHINE.calm_polls = 0
    global WEATHER
    WEATHER = _compute_weather()
    return _state()


@app.post("/api/inject/hazard")
def inject_hazard(request: InjectHazardRequest) -> Dict[str, Any]:
    SIM["hazard_version"] += 1
    HAZARDS.append({"name": request.name, "lat": request.lat, "lon": request.lon, "radius_m": request.radius_m, "severity": request.severity, "expected_depth_cm": 90, "injected": True})
    for truck in TRUCKS:
        if truck["status"] in ("EN_ROUTE", "REROUTED"):
            # MVP fallback reroutes from the current position around the injected circle.
            current = [truck["lat"], truck["lon"]]
            truck["origin"] = current
            truck["destination"] = [truck["destination"][0] + 0.002, truck["destination"][1] + 0.002]
            truck["progress"] = 0.0
            truck["status"] = "REROUTED"
            truck["route_status"] = "REROUTED_SCHEMATIC"
    return _state()


@app.post("/api/sim/speed")
def set_speed(payload: Dict[str, float]) -> Dict[str, Any]:
    SIM["speed"] = max(1.0, min(1000.0, float(payload.get("multiplier", 60.0))))
    return _state()


@app.websocket("/ws/stream")
async def ws_stream(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        while True:
            _advance_trucks(1.0)
            await websocket.send_json({"type": "telemetry", "vehicles": TRUCKS, "sim": SIM})
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        return


app.mount("/", StaticFiles(directory=str(ROOT / "frontend"), html=True), name="frontend")
