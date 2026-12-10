"""Greedy scored allocation with stock, reserve, route, cold-chain, and capacity gates."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional


ROOT = Path(__file__).resolve().parents[3]
WEIGHTS = json.loads((ROOT / "config" / "weights.yaml").read_text(encoding="utf-8"))["broker"]


def usable_stock(stock: Dict[str, Any]) -> float:
    reserve = max(float(stock.get("qty_reserved", 0)), float(stock["qty_on_hand"]) * float(stock.get("min_reserve_pct", 0)))
    return max(0.0, float(stock["qty_on_hand"]) - reserve)


def score_candidate(line: Dict[str, Any], supplier: Dict[str, Any], route: Dict[str, Any], qty: float, quality_penalty: float = 0.0) -> Dict[str, float]:
    need = max(float(line["shortfall"]), 0.001)
    fill_fraction = min(1.0, qty / need)
    stock = supplier["stock"]
    depletion = qty / max(usable_stock(stock), 0.001)
    hours_left = max(float(line.get("time_to_stockout_h") or 24), 1.0)
    urgency = min(4.0, 24.0 / hours_left)
    utility = float(line["criticality"]) * fill_fraction * urgency
    eta_cost = WEIGHTS["eta"] * float(route["eta_h"])
    risk_cost = WEIGHTS["risk"] * float(route["risk"])
    distance_cost = WEIGHTS["distance"] * float(route["distance_km"])
    reserve_cost = WEIGHTS["reserve_depletion"] * depletion
    expiry_days = supplier.get("expiry_days", 365)
    expiry_priority = 1.0 / max(float(expiry_days), 1.0)
    expiry_credit = WEIGHTS["expiry_priority"] * expiry_priority
    stop_cost = WEIGHTS["extra_stops"] * float(route.get("extra_stops", 0))
    quality_cost = WEIGHTS["substitution_quality"] * quality_penalty
    reliability_cost = WEIGHTS["unreliable_supplier"] * (1.0 - float(supplier["reliability"]))
    total_cost = eta_cost + risk_cost + distance_cost + reserve_cost + stop_cost + quality_cost + reliability_cost - expiry_credit
    return {
        "utility": utility,
        "cost": total_cost,
        "net_score": utility - total_cost,
        "eta_cost": eta_cost,
        "risk_cost": risk_cost,
        "distance_cost": distance_cost,
        "reserve_cost": reserve_cost,
        "expiry_credit": expiry_credit,
        "stop_cost": stop_cost,
        "substitution_quality_cost": quality_cost,
        "reliability_cost": reliability_cost,
    }


class GreedyBroker:
    def __init__(self, substitutions: Optional[Dict[str, List[Dict[str, Any]]]] = None) -> None:
        self.substitutions = substitutions or {}

    def allocate(self, lines: List[Dict[str, Any]], suppliers: List[Dict[str, Any]], vehicles: List[Dict[str, Any]], routes: Dict[Any, Dict[str, Any]]) -> List[Dict[str, Any]]:
        remaining = {s["facility_id"] + ":" + s["item_code"]: usable_stock(s["stock"]) for s in suppliers}
        vehicle_remaining = {v["id"]: {"kg": float(v["capacity_kg"]), "m3": float(v["capacity_m3"])} for v in vehicles if v.get("available", True)}
        output: List[Dict[str, Any]] = []
        ordered_lines = sorted(lines, key=lambda line: (-int(line["criticality"]), float(line.get("time_to_stockout_h") or 24)))
        for line in ordered_lines:
            qty_needed = float(line["shortfall"])
            if qty_needed <= 0:
                output.append({**line, "decision": "SKIP", "qty": 0.0, "reason_codes": ["NO_SHORTFALL"]})
                continue
            options: List[Dict[str, Any]] = []
            for supplier in suppliers:
                is_substitute = supplier["item_code"] != line["item_code"]
                ratio = 1.0
                quality_penalty = 0.0
                if is_substitute:
                    match = next((x for x in self.substitutions.get(line["item_code"], []) if x["item_code"] == supplier["item_code"]), None)
                    if not match:
                        continue
                    ratio = float(match["ratio"])
                    quality_penalty = float(match.get("quality_penalty", 0.0))
                available = remaining.get(supplier["facility_id"] + ":" + supplier["item_code"], 0.0)
                if available <= 0:
                    continue
                if supplier.get("cold_chain_required") and not any(v.get("cold_chain") and vehicle_remaining[v["id"]]["kg"] > 0 for v in vehicles if v["id"] in vehicle_remaining):
                    continue
                route = routes.get((supplier["facility_id"], line["facility_id"]))
                if not route or not route.get("passable", False) or float(route["eta_h"]) > float(line.get("deadline_h", 999)):
                    continue
                for vehicle in vehicles:
                    cap = vehicle_remaining.get(vehicle["id"])
                    if not cap or (supplier.get("cold_chain_required") and not vehicle.get("cold_chain")):
                        continue
                    unit_weight = float(line["unit_weight_kg"])
                    unit_volume = float(line["unit_volume_m3"])
                    by_vehicle = min(cap["kg"] / max(unit_weight, 0.0001), cap["m3"] / max(unit_volume, 0.000001))
                    send_qty = min(qty_needed, available * ratio, by_vehicle)
                    if send_qty <= 0:
                        continue
                    score = score_candidate(line, supplier, route, send_qty, quality_penalty)
                    options.append({"supplier": supplier, "route": route, "vehicle": vehicle, "qty": send_qty, "ratio": ratio, "substitute": is_substitute, "score": score, "quality_penalty": quality_penalty})
            options.sort(key=lambda option: option["score"]["net_score"], reverse=True)
            if not options:
                output.append({**line, "decision": "SKIP" if int(line["criticality"]) < 4 else "DEFER", "qty": 0.0, "reason_codes": ["NO_FEASIBLE_SOURCE"]})
                continue
            chosen = options[0]
            chosen_distance = float(chosen["route"]["distance_km"])
            nearer = [option for option in options if float(option["route"]["distance_km"]) < chosen_distance]
            far_source = chosen_distance > 10 and not nearer and int(line["criticality"]) >= 4
            if nearer:
                nearest_best = max(nearer, key=lambda option: option["score"]["net_score"])
                if chosen["score"]["net_score"] <= nearest_best["score"]["net_score"]:
                    chosen = nearest_best
                    far_source = False
                else:
                    far_source = chosen_distance > 10
            elif chosen_distance > 10 and int(line["criticality"]) < 4:
                output.append({**line, "decision": "DEFER" if int(line["criticality"]) >= 4 else "SKIP", "qty": 0.0, "reason_codes": ["FAR_SOURCE_NOT_ALLOWED"]})
                continue
            if chosen["score"]["net_score"] <= 0:
                output.append({**line, "decision": "SKIP", "qty": 0.0, "reason_codes": ["NON_POSITIVE_NET_SCORE"], "score_breakdown": chosen["score"]})
                continue
            supplier = chosen["supplier"]
            vehicle = chosen["vehicle"]
            sent = float(chosen["qty"])
            key = supplier["facility_id"] + ":" + supplier["item_code"]
            remaining[key] -= sent / chosen["ratio"]
            vehicle_remaining[vehicle["id"]]["kg"] -= sent * float(line["unit_weight_kg"])
            vehicle_remaining[vehicle["id"]]["m3"] -= sent * float(line["unit_volume_m3"])
            reasons = ["POSITIVE_NET_SCORE"]
            if chosen["substitute"]:
                reasons.append("SUBSTITUTE_SELECTED")
            if far_source:
                reasons.append("CRITICAL_FAR_SOURCE_RULE" if not nearer else "FAR_SOURCE_SCORE_WINS")
            if sent < qty_needed:
                reasons.append("CAPACITY_OR_STOCK_LIMIT")
            output.append({
                **line,
                "decision": "DISPATCH_WITH_SUBSTITUTE" if chosen["substitute"] else "DISPATCH_NOW",
                "source_facility_id": supplier["facility_id"],
                "source_item_code": supplier["item_code"],
                "vehicle_id": vehicle["id"],
                "qty": round(sent, 3),
                "eta_h": chosen["route"]["eta_h"],
                "route_risk": chosen["route"]["risk"],
                "score_breakdown": chosen["score"],
                "reason_codes": reasons,
            })
        return output
