"""Rationale-only Coordinator; it never changes decisions or quantities."""

from __future__ import annotations

import json
import os
import urllib.request
from typing import Any, Dict


def rationale(decision: Dict[str, Any], allow_live: bool = True) -> str:
    template = (
        "{decision} for {item} from {source}; {qty:g} units, ETA {eta:g} h. "
        "Reasons: {reasons}. Numbers and constraints were set by deterministic code."
    )
    values = {
        "decision": str(decision.get("decision", "DEFER")),
        "item": str(decision.get("item_code", "item")),
        "source": str(decision.get("source_facility_id", "no feasible source")),
        "qty": float(decision.get("qty", 0.0)),
        "eta": float(decision.get("eta_h", 0.0)),
        "reasons": ", ".join(decision.get("reason_codes", [])) or "no feasible route or stock",
    }
    fallback = template.format(**values)
    if (not allow_live or os.environ.get("LLM_MODE", "replay").lower() != "live" or not os.environ.get("NVIDIA_API_KEY_SUPER")):
        return fallback
    # Only explanatory text is requested; returned prose never feeds numeric fields.
    url = os.environ.get("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1").rstrip("/") + "/chat/completions"
    body = json.dumps({
        "model": os.environ.get("NEMOTRON_SUPER_MODEL", "nvidia/nemotron-3-super-120b-a12b"),
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": "Write one short rationale sentence. Do not change any supplied decision or quantity."},
            {"role": "user", "content": json.dumps({k: decision.get(k) for k in ("decision", "item_code", "source_facility_id", "qty", "eta_h", "reason_codes")})},
        ],
    }).encode("utf-8")
    request = urllib.request.Request(url, body, headers={"Authorization": "Bearer " + os.environ["NVIDIA_API_KEY_SUPER"], "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            result = json.loads(response.read().decode("utf-8"))
        text = str(result["choices"][0]["message"]["content"]).strip()
        return text[:300] if text and len(text.split(".")) <= 3 else fallback
    except Exception:
        return fallback
