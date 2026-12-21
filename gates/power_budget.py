"""Power budget gate (stage 2; stage 4a for module builds): every rail has margin.

Each entry of architecture.power_budget names a rail, the current its source
can supply (capacity_mA) and its loads. A load is a number (peak mA) or
{"peak": mA, "avg": mA}. Pass when capacity >= peak x (1 + margin), with a
30% margin by default (ELEC-2).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gates.common import GateResult, main

NAME = "power_budget"
DEFAULT_MARGIN_PCT = 30.0


def _peak(load) -> float | None:
    if isinstance(load, (int, float)):
        return float(load)
    if isinstance(load, dict) and isinstance(load.get("peak"), (int, float)):
        return float(load["peak"])
    return None


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    min_margin = getattr(args, "min_margin", None) or DEFAULT_MARGIN_PCT
    rails = (spec.get("architecture") or {}).get("power_budget") or []
    if not rails:
        r.unverified("ELEC-2", "architecture.power_budget is empty: no rail to judge")
        return r

    for rail in rails:
        name = rail.get("rail") or "?"
        where = f"power_budget {name}"
        capacity = rail.get("capacity_mA")
        loads = rail.get("loads_mA") or {}
        if not isinstance(capacity, (int, float)) or capacity <= 0:
            r.unverified("ELEC-2", f"rail {name}: no capacity_mA for its source {rail.get('source', '')!r}", where)
            continue
        if not loads:
            r.warn("ELEC-2", f"rail {name}: no loads listed", where)
        peaks = {}
        for load_name, load in loads.items():
            p = _peak(load)
            if p is None:
                r.unverified("ELEC-2", f"rail {name}: load {load_name!r} has no peak current", where)
            else:
                peaks[load_name] = p
        if len(peaks) != len(loads):
            continue
        r.checked += 1
        total = sum(peaks.values())
        margin = float("inf") if total == 0 else (capacity / total - 1) * 100
        if margin < min_margin:
            r.error("ELEC-2", f"rail {name}: peak {total:g} mA against {capacity:g} mA is {margin:.0f}% margin, "
                              f"under {min_margin:g}% (needs {total * (1 + min_margin / 100):.0f} mA)", where)
        recorded = rail.get("margin_pct")
        if isinstance(recorded, (int, float)) and total and abs(recorded - margin) > 1:
            r.warn("ELEC-2", f"rail {name}: margin_pct says {recorded:g}% but the loads give {margin:.0f}%: update the spec", where)
    return r


def _args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--min-margin", type=float, help=f"required margin in percent (default {DEFAULT_MARGIN_PCT:g})")


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__, _args))
