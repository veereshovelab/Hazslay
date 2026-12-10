"""Secret-safe Phase 0 connectivity checks for the RR Nagar demo."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import NamedTuple


class Check(NamedTuple):
    name: str
    passed: bool
    detail: str


def request_json(url: str, *, headers: dict[str, str] | None = None) -> tuple[int, object]:
    request = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.status, json.loads(response.read().decode("utf-8"))


def check_database() -> Check:
    database_url = os.environ.get("SUPABASE_DB_URL")
    psql = shutil.which("psql")
    if not database_url:
        return Check("Supabase Postgres/PostGIS", False, "SUPABASE_DB_URL is missing")
    if not psql:
        return Check("Supabase Postgres/PostGIS", False, "psql is unavailable")
    sql = "create extension if not exists postgis; select postgis_version();"
    try:
        result = subprocess.run(
            [psql, database_url, "-X", "-v", "ON_ERROR_STOP=1", "-At", "-c", sql],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (subprocess.SubprocessError, OSError):
        return Check("Supabase Postgres/PostGIS", False, "connection or PostGIS check failed")
    return Check("Supabase Postgres/PostGIS", True, "connected; PostGIS responded")


def check_nvidia(key_name: str, model_name: str, default_model: str) -> Check:
    api_key = os.environ.get(key_name)
    model_id = os.environ.get(model_name, default_model)
    base_url = os.environ.get("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1").rstrip("/")
    if not api_key:
        return Check(model_name, False, f"{key_name} is missing")
    try:
        status, body = request_json(f"{base_url}/models", headers={"Authorization": f"Bearer {api_key}"})
        available = {
            str(model.get("id"))
            for model in body.get("data", [])
            if isinstance(model, dict)
        } if isinstance(body, dict) else set()
        if model_id in available:
            return Check(model_name, status == 200, f"configured model available: {model_id}")
        closest = sorted(available, key=lambda item: (model_id not in item, len(item)))[:3]
        suggestion = ", ".join(closest) if closest else "no model IDs returned"
        return Check(model_name, False, f"configured model not listed; closest IDs: {suggestion}")
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return Check(model_name, False, "NVIDIA model-list request failed")


def check_weather() -> Check:
    api_key = os.environ.get("GOOGLE_WEATHER_API_KEY")
    if not api_key:
        return Check("Google Weather hourly forecast", False, "GOOGLE_WEATHER_API_KEY is missing")
    query = urllib.parse.urlencode(
        {
            "key": api_key,
            "location.latitude": "12.927",
            "location.longitude": "77.519",
            "hours": "48",
            "pageSize": "48",
        }
    )
    try:
        status, body = request_json(f"https://weather.googleapis.com/v1/forecast/hours:lookup?{query}")
        if not isinstance(body, dict) or not body.get("forecastHours"):
            return Check("Google Weather hourly forecast", False, f"HTTP {status}; response had no forecast hours")
        # Phase 0 is pre-migration, so the persistent quota table does not exist yet.
        return Check("Google Weather hourly forecast", status == 200, f"HTTP {status}; Phase 0 counter: not initialized")
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return Check("Google Weather hourly forecast", False, "hourly forecast request failed")


def check_osrm() -> Check:
    coords = "77.519,12.927;77.521,12.943"
    url = f"https://router.project-osrm.org/route/v1/driving/{coords}?overview=false"
    try:
        status, body = request_json(url)
        routes = body.get("routes", []) if isinstance(body, dict) else []
        return Check("OSRM Bengaluru route", status == 200 and bool(routes), f"HTTP {status}; route found" if routes else f"HTTP {status}; no route")
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return Check("OSRM Bengaluru route", False, "route request failed")


def main() -> int:
    required = ("SUPABASE_DB_URL", "NVIDIA_API_KEY_LIGHTNING", "NVIDIA_API_KEY_SUPER", "GOOGLE_WEATHER_API_KEY")
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        print("Phase 0 connectivity checks")
        print(f"{'Check':38} {'Status':8} Details")
        for name in ("SUPABASE_DB_URL", "NVIDIA_API_KEY_LIGHTNING", "NVIDIA_API_KEY_SUPER", "GOOGLE_WEATHER_API_KEY"):
            state = "FAIL" if name in missing else "SKIP"
            print(f"{name:38} {state:8} {'required environment variable is missing' if state == 'FAIL' else 'not attempted'}")
        print(f"{'OSRM Bengaluru route':38} {'SKIP':8} not attempted because Phase 0 prerequisites are missing")
        print(f"\nStopped: required environment variables are missing: {', '.join(missing)}")
        return 1
    checks = [
        check_database(),
        check_nvidia("NVIDIA_API_KEY_LIGHTNING", "NEMOTRON_LIGHTNING_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b"),
        check_nvidia("NVIDIA_API_KEY_SUPER", "NEMOTRON_SUPER_MODEL", "nvidia/nemotron-3-super-120b-a12b"),
        check_weather(),
        check_osrm(),
    ]
    print("Phase 0 connectivity checks")
    print(f"{'Check':38} {'Status':8} Details")
    for check in checks:
        print(f"{check.name:38} {'PASS' if check.passed else 'FAIL':8} {check.detail}")
    return 0 if all(check.passed for check in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
