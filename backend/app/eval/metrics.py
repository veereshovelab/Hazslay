"""Pure aggregate metrics for the compact smart-versus-baseline comparison."""

from __future__ import annotations

import math
from typing import Sequence


def demand_met_pct(shortfalls: Sequence[float], delivered: Sequence[float]) -> float:
    """Return bounded demand coverage; each delivery is capped to its demand line."""
    if len(shortfalls) != len(delivered):
        raise ValueError("shortfalls and delivered must have matching lengths")
    demands = [float(value) for value in shortfalls]
    quantities = [float(value) for value in delivered]
    if any(not math.isfinite(value) or value < 0 for value in demands + quantities):
        raise ValueError("demand and delivery quantities must be finite and non-negative")
    total_demand = sum(demands)
    if total_demand == 0:
        return 0.0
    delivered_total = sum(min(demand, quantity) for demand, quantity in zip(demands, quantities))
    return round(100.0 * delivered_total / total_demand, 1)
