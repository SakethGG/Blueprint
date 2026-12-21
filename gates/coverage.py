"""Stage 2 gate: every functional requirement maps to at least one block.

Each architecture block lists the requirement ids it serves in "covers".
Pass when every requirement is covered and every id a block names exists.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gates.common import GateResult, main

NAME = "coverage"


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    req_ids = [q.get("id") for q in (spec.get("requirements") or {}).get("functional") or [] if q.get("id")]
    blocks = (spec.get("architecture") or {}).get("blocks") or []
    if not blocks:
        r.error("ARCH", "architecture.blocks is empty")
        return r

    covered: dict[str, list[str]] = {rid: [] for rid in req_ids}
    for b in blocks:
        bid = b.get("id", "?")
        covers = b.get("covers") or []
        if not covers:
            r.warn("ARCH", f"block {bid!r} covers no requirement: is it needed?", f"architecture.blocks {bid}")
        for rid in covers:
            if rid in covered:
                covered[rid].append(bid)
            else:
                r.error("ARCH", f"block {bid!r} covers unknown requirement {rid!r}", f"architecture.blocks {bid}")

    for rid, by in covered.items():
        r.checked += 1
        if not by:
            r.error("ARCH", f"requirement {rid} is covered by no block", "architecture.blocks")
    return r


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
