"""Persist demo hazard buffers using schema-qualified PostGIS functions."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.risk.hazard_engine import BUILD_DEMO_BUFFERS_SQL


def read_db_url() -> str:
    value = os.environ.get("SUPABASE_DB_URL")
    if value:
        return value
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            key, separator, raw = line.partition("=")
            if separator and key.strip() == "SUPABASE_DB_URL":
                value = raw.strip().strip("'\"")
                if value:
                    return value
    raise RuntimeError("SUPABASE_DB_URL is missing from environment and local .env")


def main() -> int:
    url = read_db_url()
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".sql", delete=False) as query_file:
        query_file.write(BUILD_DEMO_BUFFERS_SQL)
        sql_path = Path(query_file.name)
    try:
        result = subprocess.run(
            ["npx", "supabase@latest", "db", "query", f"--remote={url}", "--file", str(sql_path), "--yes"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
    finally:
        sql_path.unlink(missing_ok=True)
    if result.returncode:
        message = (result.stderr or result.stdout or f"CLI exit status {result.returncode}").replace(url, "[REDACTED]")
        message = re.sub(r"postgres(?:ql)?://\S+", "postgresql://[REDACTED]", message)
        print(message, file=sys.stderr)
        return result.returncode
    print("Persisted demo flood buffers for seeded spots.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
