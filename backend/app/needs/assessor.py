"""Small, tunable per-camp need calculator for the synthetic MVP."""

from __future__ import annotations

from typing import Any, Dict, Iterable, List


DEFAULT_DAILY_RATES = {
    "WATER": {"adult": 15.0, "child": 10.0, "infant": 7.5, "elderly": 15.0, "pregnant": 18.0, "medically_dependent": 18.0, "disabled": 15.0},
    "RATION": {"adult": 0.15, "child": 0.12, "infant": 0.08, "elderly": 0.15, "pregnant": 0.18, "medically_dependent": 0.18, "disabled": 0.15},
    "ORS": {"adult": 0.02, "child": 0.05, "infant": 0.06, "elderly": 0.03, "pregnant": 0.04, "medically_dependent": 0.08, "disabled": 0.04},
    "MEDS": {"medically_dependent": 0.08, "elderly": 0.01},
    "INSULIN": {"medically_dependent": 0.04},
}


def assess_line(
    facility_id: str,
    item_code: str,
    population_groups: Dict[str, int],
    on_hand: float,
    inbound: float = 0.0,
    horizon_days: float = 2.0,
    buffer_fraction: float = 0.2,
    daily_rates: Dict[str, Dict[str, float]] = DEFAULT_DAILY_RATES,
    criticality: int = 3,
) -> Dict[str, Any]:
    rates = daily_rates.get(item_code, {})
    demand_per_day = sum(int(count) * float(rates.get(group, 0.0)) for group, count in population_groups.items())
    required = demand_per_day * horizon_days * (1 + buffer_fraction)
    shortfall = max(0.0, required - float(on_hand) - float(inbound))
    return {
        "facility_id": facility_id,
        "item_code": item_code,
        "required": round(required, 3),
        "on_hand": round(float(on_hand), 3),
        "inbound": round(float(inbound), 3),
        "shortfall": round(shortfall, 3),
        "criticality": int(criticality),
        "time_to_stockout_h": round(float(on_hand) / demand_per_day * 24, 2) if demand_per_day else None,
        "rationale": {"demand_per_day": round(demand_per_day, 3), "horizon_days": horizon_days, "buffer_fraction": buffer_fraction},
    }


def assess_camp(
    facility_id: str,
    population_groups: Dict[str, int],
    inventory_by_code: Dict[str, float],
    horizon_days: float = 2.0,
    buffer_fraction: float = 0.2,
) -> List[Dict[str, Any]]:
    criticality = {"WATER": 5, "RATION": 4, "ORS": 5, "MEDS": 5, "INSULIN": 5}
    return [
        assess_line(facility_id, code, population_groups, inventory_by_code.get(code, 0.0), horizon_days=horizon_days, buffer_fraction=buffer_fraction, criticality=criticality[code])
        for code in criticality
    ]
