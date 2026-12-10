"""Print the three MVP comparison metrics for the deterministic demo scenario."""

from __future__ import annotations

import json
from typing import Any, Dict

from backend.app.main import _comparison_metrics


def run() -> Dict[str, Any]:
    return _comparison_metrics()


def main() -> int:
    print(json.dumps(run(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
