"""Run the compact deterministic needs + greedy broker demo in memory."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.agents.coordinator import rationale
from backend.app.broker.scoring import GreedyBroker
from backend.app.needs.assessor import assess_camp


CAMP = "20000000-0000-4000-8000-000000000006"
FAR_DEPOT = "20000000-0000-4000-8000-000000000005"
DEPOTS = [
    {"facility_id": "20000000-0000-4000-8000-000000000001", "item_code": "WATER", "reliability": .92, "expiry_days": 200, "stock": {"qty_on_hand": 240, "qty_reserved": 0, "min_reserve_pct": .15}},
    {"facility_id": "20000000-0000-4000-8000-000000000002", "item_code": "WATER", "reliability": .86, "expiry_days": 260, "stock": {"qty_on_hand": 12000, "qty_reserved": 1200, "min_reserve_pct": .2}},
    {"facility_id": "20000000-0000-4000-8000-000000000003", "item_code": "WATER", "reliability": .78, "expiry_days": 290, "stock": {"qty_on_hand": 9000, "qty_reserved": 900, "min_reserve_pct": .2}},
    {"facility_id": "20000000-0000-4000-8000-000000000004", "item_code": "WATER", "reliability": .89, "expiry_days": 320, "stock": {"qty_on_hand": 11000, "qty_reserved": 1000, "min_reserve_pct": .2}},
    {"facility_id": "20000000-0000-4000-8000-000000000001", "item_code": "ORS", "reliability": .92, "expiry_days": 36, "stock": {"qty_on_hand": 900, "qty_reserved": 50, "min_reserve_pct": .15}},
    {"facility_id": "20000000-0000-4000-8000-000000000002", "item_code": "ORS", "reliability": .86, "expiry_days": 220, "stock": {"qty_on_hand": 1800, "qty_reserved": 180, "min_reserve_pct": .2}},
    {"facility_id": "20000000-0000-4000-8000-000000000001", "item_code": "RATION", "reliability": .92, "expiry_days": 200, "stock": {"qty_on_hand": 300, "qty_reserved": 30, "min_reserve_pct": .15}},
    {"facility_id": "20000000-0000-4000-8000-000000000002", "item_code": "RTE", "reliability": .86, "expiry_days": 33, "stock": {"qty_on_hand": 700, "qty_reserved": 70, "min_reserve_pct": .15}},
    {"facility_id": "20000000-0000-4000-8000-000000000005", "item_code": "MEDS", "reliability": .96, "expiry_days": 380, "stock": {"qty_on_hand": 520, "qty_reserved": 20, "min_reserve_pct": .1}},
    {"facility_id": "20000000-0000-4000-8000-000000000005", "item_code": "INSULIN", "reliability": .96, "expiry_days": 140, "cold_chain_required": True, "stock": {"qty_on_hand": 360, "qty_reserved": 20, "min_reserve_pct": .1}},
]


def build_supply_output(allow_live_coordinator=True):
    groups = {"adult": 720, "child": 210, "infant": 42, "elderly": 86, "pregnant": 21, "medically_dependent": 18, "disabled": 12}
    needs = assess_camp(CAMP, groups, {"WATER": 180, "RATION": 45}, horizon_days=2, buffer_fraction=.2)
    needs.append({"facility_id": CAMP, "item_code": "TARP", "required": 10, "on_hand": 0, "inbound": 0, "shortfall": 10, "criticality": 3, "time_to_stockout_h": None})
    weights = {"WATER": (1.0, .001, 5), "ORS": (.02, .00004, 5), "RATION": (4.0, .012, 4), "RTE": (.6, .002, 4), "MEDS": (.3, .0005, 5), "INSULIN": (.25, .0004, 5), "TARP": (2.5, .008, 3)}
    lines = []
    for line in needs:
        weight, volume, criticality = weights[line["item_code"]]
        lines.append({**line, "unit_weight_kg": weight, "unit_volume_m3": volume, "criticality": criticality, "deadline_h": 4.0})
    substitutes = {"RATION": [{"item_code": "RTE", "ratio": 1.0, "quality_penalty": .12}]}
    routes = {}
    distance = {"20000000-0000-4000-8000-000000000001": (4.0, .25, .08, True), "20000000-0000-4000-8000-000000000002": (8.0, .5, .35, False), "20000000-0000-4000-8000-000000000003": (5.0, .35, .1, True), "20000000-0000-4000-8000-000000000004": (9.0, .6, .12, True), FAR_DEPOT: (19.0, 1.5, .2, True)}
    for source, (km, eta, risk, passable) in distance.items():
        routes[(source, CAMP)] = {"distance_km": km, "eta_h": eta, "risk": risk, "passable": passable}
    vehicles = [
        {"id": f"vehicle-{i}", "capacity_kg": kg, "capacity_m3": volume, "cold_chain": cold}
        for i, (kg, volume, cold) in enumerate([(900, 5, False), (2500, 14, False), (7000, 34, False), (1200, 7, False), (6000, 8, False), (1800, 11, True), (1400, 8, False), (900, 6, True)], 1)
    ]
    result = GreedyBroker(substitutions=substitutes).allocate(lines, DEPOTS, vehicles, routes)
    return [dict(line, rationale=rationale(line, allow_live=allow_live_coordinator)) for line in result]


def main() -> int:
    print(json.dumps(build_supply_output(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
