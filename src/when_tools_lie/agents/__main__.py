"""Offline command line: preview a manifest, run it with the mock, replay a log.

    python -m when_tools_lie.agents preview experiments/pilot/manifest.json
    python -m when_tools_lie.agents mock-run experiments/pilot/manifest.json runs/mock.jsonl
    python -m when_tools_lie.agents replay experiments/pilot/manifest.json runs/mock.jsonl

Live runs are not available here until the provider adapter exists and the
owner approves a live manifest.
"""
import json
import sys
from collections import Counter

from .manifest import load_manifest
from .mock import MockAdapter
from .plan import preview
from .runner import replay, run


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("preview", "mock-run", "replay"):
        print(__doc__)
        return 2
    manifest = load_manifest(argv[1])
    if argv[0] == "preview":
        print(json.dumps(preview(manifest), indent=2))
    elif argv[0] == "mock-run":
        if manifest.mode != "mock":
            print("mock-run needs a manifest in mock mode")
            return 2
        print(json.dumps(run(manifest, MockAdapter(), argv[2]), indent=2))
    else:
        rows = replay(manifest, argv[2])
        print(json.dumps({"attempts": len(rows),
                          "statuses": dict(Counter(r["status"] for r in rows))}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
