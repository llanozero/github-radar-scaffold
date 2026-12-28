"""Git-backed deduplication store using data/seen.json."""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from typing import Any


def load_seen(path: Path) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def prune_seen(seen: dict[str, dict[str, Any]], ttl_days: int) -> dict[str, dict[str, Any]]:
    cutoff = datetime.now(timezone.utc) - timedelta(days=ttl_days)
    kept: dict[str, dict[str, Any]] = {}
    for repo_name, meta in seen.items():
        ts_str = meta.get("last_seen", "")
        try:
            ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            if ts >= cutoff:
                kept[repo_name] = meta
        except ValueError:
            kept[repo_name] = meta
    return kept


def save_seen(path: Path, seen: dict[str, dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(seen, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
