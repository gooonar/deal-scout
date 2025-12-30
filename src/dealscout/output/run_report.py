from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def write_run_report(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=True, indent=2))
