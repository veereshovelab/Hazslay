"""Make one quota-guarded RR Nagar Weather API request and persist the result."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.weather.features import extract_features


def read_env(name: str) -> str:
    value = os.environ.get(name)
    if value:
        return value
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            key, separator, raw = line.partition("=")
            if separator and key.strip() == name:
                value = raw.strip().strip("'\"")
                if value:
                    return value
    raise RuntimeError(f"{name} is missing from environment and local .env")


def run_cli(url: str, sql: str, read_only: bool) -> Dict[str, Any]:
    args = ["npx", "supabase@latest", "db", "query", f"--remote={url}", "--output-format", "json"]
    if read_only:
        args.append("--read-only")
    else:
        args.append("--yes")
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".sql", delete=False) as query_file:
        query_file.write(sql)
        path = Path(query_file.name)
    args.extend(["--file", str(path)])
    try:
        result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, check=False)
    finally:
        path.unlink(missing_ok=True)
    if result.returncode:
        detail = result.stderr or result.stdout or f"CLI exit status {result.returncode}"
        detail = detail.replace(url, "[REDACTED]")
        detail = re.sub(r"postgres(?:ql)?://\S+", "postgresql://[REDACTED]", detail)
        raise RuntimeError(detail)
    output = result.stdout
    start, end = output.find("{"), output.rfind("}")
    if start < 0 or end < start:
        return {}
    return json.loads(output[start:end + 1])


def reserve_quota(url: str) -> int:
    sql = """
insert into public.api_usage (provider, day, count)
values ('google_weather', (now() at time zone 'utc')::date, 1)
on conflict (provider, day) do update
set count = public.api_usage.count + 1, updated_at = now()
where public.api_usage.count < 90
returning count;
"""
    result = run_cli(url, sql, read_only=False)
    rows = result.get("rows", [])
    if not rows:
        raise RuntimeError("Google Weather daily quota guard refused the call (90-request cap reached).")
    return int(rows[0]["count"])


def fetch_once(api_key: str) -> Dict[str, Any]:
    params = urllib.parse.urlencode({
        "key": api_key,
        "location.latitude": "12.927",
        "location.longitude": "77.519",
        "hours": "48",
        "pageSize": "48",
    })
    request = urllib.request.Request(
        f"https://weather.googleapis.com/v1/forecast/hours:lookup?{params}",
        headers={"Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"Google Weather returned HTTP {error.code}; request URL and key suppressed.") from None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as error:
        raise RuntimeError(f"Google Weather request failed ({type(error).__name__}); request URL and key suppressed.") from None


def persist(url: str, payload: Dict[str, Any], features: Dict[str, Any]) -> None:
    raw_json = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).replace("'", "''")
    features_json = json.dumps(features, separators=(",", ":"), ensure_ascii=False).replace("'", "''")
    sql = f"""
insert into public.weather_snapshots (source, location, raw, features)
values (
  'live',
  extensions.ST_SetSRID(extensions.ST_MakePoint(77.519, 12.927), 4326)::extensions.geography,
  '{raw_json}'::jsonb,
  '{features_json}'::jsonb
);
"""
    run_cli(url, sql, read_only=False)


def main() -> int:
    url = read_env("SUPABASE_DB_URL")
    api_key = read_env("GOOGLE_WEATHER_API_KEY")
    count = reserve_quota(url)
    payload = fetch_once(api_key)
    hours = payload.get("forecastHours", [])
    if not hours:
        raise RuntimeError("Google Weather returned no forecast hours; response was not persisted.")
    features = extract_features(payload)
    persist(url, payload, features)
    print(f"Google Weather probe logged: HTTP 200, {len(hours)} forecast hours, UTC daily request count {count}.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
