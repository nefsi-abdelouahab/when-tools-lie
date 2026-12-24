"""Offline command line: preview a manifest, run it with the mock, replay a log.

    python -m when_tools_lie.agents preview experiments/pilot/manifest.json
    python -m when_tools_lie.agents mock-run experiments/pilot/manifest.json runs/mock.jsonl
    python -m when_tools_lie.agents replay experiments/pilot/manifest.json runs/mock.jsonl
    python -m when_tools_lie.agents analyze experiments/pilot/manifest.json runs/pilot-1.jsonl
    python -m when_tools_lie.agents live-run experiments/pilot/manifest.json runs/pilot-1.jsonl
    python -m when_tools_lie.agents compare MANIFEST LOG [MANIFEST LOG ...]

compare analyses version 3 runs of one seed group against their control.

live-run refuses unless the manifest is in live mode, complete and approved
by the owner, and at least one Groq key (GROQ_API_KEY, GROQ_API_KEY_1..n) is
available from the environment or the git-ignored .env; several keys rotate.
Rerun the same command to resume after a daily-limit stop.
"""
import json
import sys
from collections import Counter
from pathlib import Path

from .analysis import report, robustness_report
from .credentials import load_credential_pool
from .groq import GroqAdapter
from .manifest import load_manifest
from .mock import MockAdapter
from .plan import preview
from .runner import LiveRunRefused, replay, run

ROOT = Path(__file__).resolve().parents[3]


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("preview", "mock-run", "replay", "live-run",
                                          "analyze", "compare"):
        print(__doc__)
        return 2
    if argv[0] == "compare":
        pairs = argv[1:]
        if len(pairs) < 4 or len(pairs) % 2:
            print("compare needs at least two MANIFEST LOG pairs")
            return 2
        runs = {pairs[i]: (load_manifest(pairs[i]), Path(pairs[i + 1]))
                for i in range(0, len(pairs), 2)}
        print(json.dumps(robustness_report(runs), indent=2, default=str))
        return 0
    manifest = load_manifest(argv[1])
    if argv[0] == "preview":
        print(json.dumps(preview(manifest), indent=2))
    elif argv[0] == "mock-run":
        if manifest.mode != "mock":
            print("mock-run needs a manifest in mock mode")
            return 2
        # The mock never touches the network, so pacing and retry waits are skipped.
        print(json.dumps(run(manifest, MockAdapter(model_id=manifest.model), argv[2],
                             sleep=lambda s: None), indent=2))
    elif argv[0] == "live-run":
        if manifest.provider != "groq":
            print("live-run supports the groq provider only")
            return 2
        try:
            adapter = GroqAdapter(load_credential_pool("GROQ_API_KEY", ROOT), manifest.model or "",
                                  timeout_s=manifest.timeout_s,
                                  options=manifest.provider_options)
            summary = run(manifest, adapter, argv[2],
                          reserved_seeds=ROOT / "experiments" / "reserved-seeds.json")
        except (LiveRunRefused, ValueError, RuntimeError) as err:
            print(err)
            return 1
        print(json.dumps(summary, indent=2))
    elif argv[0] == "analyze":
        print(json.dumps(report(manifest, argv[2]), indent=2, default=str))
    else:
        rows = replay(manifest, argv[2])
        print(json.dumps({"attempts": len(rows),
                          "statuses": dict(Counter(r["status"] for r in rows))}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
