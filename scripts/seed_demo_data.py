"""Apply the idempotent synthetic RR Nagar seed via Supabase CLI."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SQL_FILE = ROOT / "scripts" / "seed_demo_data.sql"
REQUIRED = "SUPABASE_DB_URL"


def database_url() -> str:
    value = os.environ.get(REQUIRED)
    if value:
        return value
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            key, separator, raw_value = line.partition("=")
            if separator and key.strip() == REQUIRED:
                value = raw_value.strip().strip("'\"")
                if value:
                    return value
    raise RuntimeError("SUPABASE_DB_URL is missing from the environment and local .env")


def redact(text: str, url: str) -> str:
    safe = text.replace(url, "[REDACTED]")
    return re.sub(r"postgres(?:ql)?://\S+", "postgresql://[REDACTED]", safe)


def main() -> int:
    if not SQL_FILE.is_file():
        print("Seed SQL is missing.", file=sys.stderr)
        return 1
    url = database_url()
    command = [
        "npx", "supabase@latest", "db", "query",
        f"--remote={url}", "--file", str(SQL_FILE), "--yes",
    ]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    if result.returncode:
        message = redact(result.stderr or result.stdout, url)
        print(message or f"Supabase CLI exited with status {result.returncode} (no detail captured).", file=sys.stderr)
        return result.returncode
    print("Synthetic seed applied: 1 area, 5 depots, 6 camps, 8 vehicles, 12 items, 23 inventory batches, 4 flood-prone spots.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
