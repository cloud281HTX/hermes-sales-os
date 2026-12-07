import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict


def atomic_write_text(path: Path, content: str) -> None:
    """Write text atomically to prevent partial reads between Worker and Checker."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp_")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
            tmp_file.write(content)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def append_jsonl(path: Path, record: Dict[str, Any]) -> None:
    """Append a single JSON line safely."""
    path.parent.mkdir(parents=True, exist_ok=True)
    record.setdefault("timestamp", datetime.now(timezone.utc).isoformat())
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def emit_result(status: str, summary: str, details: Dict[str, Any] | None = None) -> None:
    """Print machine-readable JSON for the Checker Bot."""
    payload = {"status": status, "summary": summary, "details": details or {}}
    print(json.dumps(payload, indent=2))
