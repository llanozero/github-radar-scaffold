#!/usr/bin/env python3
"""Example isolated module: reads standardized JSON input and emits standardized JSON output.

This module intentionally does NOT import `shared/` so it can run inside any
independent Docker container or virtual environment without dependency conflicts.
"""

import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Filter MCP/API-ready repositories from latest.json")
    parser.add_argument("--input", required=True, help="Path to latest.json")
    parser.add_argument("--output", required=True, help="Path to output JSON file")
    args = parser.parse_args()

    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    ready = [
        {
            "full_name": item["full_name"],
            "url": item["url"],
            "score": item["score"],
            "integration_idea": item["integration_idea"],
        }
        for item in data.get("items", [])
        if item.get("has_mcp_or_api")
    ]

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps({"module": "mcp-api-ready-filter", "count": len(ready), "items": ready}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"[example_module] Exported {len(ready)} MCP/API-ready items -> {out_path}")


if __name__ == "__main__":
    main()
