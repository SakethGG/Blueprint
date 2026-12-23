"""Gate for every designing stage: its decisions are proved (PROOF-1 to PROOF-10).

Reads spec.proofs.<stage>, the proofs that stage wrote for its own decisions
(rules/proofs/common.md). Pass when:

  every decision PROOF-1 lists for the stage has a proof: each power rail at
  stage 2, and a multirotor's flight numbers (MR-2 to MR-7)
  each proof says its kind, and its required margin is at least PROOF-2's
  minimum for that kind; its margin meets its required margin
  each FEA or SPICE proof has a hand-calculation cross-check whose margin
  agrees within 25% (PROOF-3)
  each evidence file exists (PROOF-4), each decision is a real spec path and a
  power rail's proof matches the power budget (PROOF-9)
  each high-risk proof names the bench test that will confirm it (PROOF-8)

A stage with no proofs and nothing that needs one is NOT CHECKED.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from gates.common import GateResult, domain, main

NAME = "proofs_complete"

# PROOF-2: the least margin (capacity / demand) each kind of proof may claim
MIN_MARGIN = {
    "strength_critical": 2.0, "strength": 1.5, "brittle": 3.0, "fatigue": 1.5, "buckling": 3.0, "fastener": 2.0,
    "frequency": 1.2, "deflection": 1.0, "voltage": 1.25, "voltage_ceramic": 2.0, "current": 1.43,
    "junction_temp": 1.0, "power_rail": 1.3, "pcb_copper": 1.0, "clearance": 1.0, "emc": 1.0, "requirement": 1.0,
    # multirotor domain (MR-2 to MR-7): margin is T/W itself, then limit / actual or actual / required
    "thrust_to_weight": 2.0, "hover_throttle": 1.0, "flight_time": 1.0, "battery_current": 1.5, "esc_current": 1.3,
    "motor_current": 1.0, "tip_speed": 1.0,
}
HIGH_RISK = {"strength_critical", "brittle", "thrust_to_weight", "junction_temp"}  # PROOF-8: need a bench test
SIMULATED = {"fea", "spice"}  # PROOF-3: need a hand-calculation cross-check
AGREE = 0.25
FLIGHT_KINDS = ("thrust_to_weight", "hover_throttle", "flight_time", "battery_current", "esc_current",
                "motor_current", "tip_speed")


def spec_path(spec: dict, dotted: str) -> Any:
    node: Any = spec
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def peak_mA(load) -> float | None:
    if isinstance(load, (int, float)):
        return float(load)
    if isinstance(load, dict) and isinstance(load.get("peak"), (int, float)):
        return float(load["peak"])
    return None


def required(spec: dict, stage: str) -> list[tuple[str, str, str]]:
    """(what, how to match: 'decision' or 'kind', value) for each proof PROOF-1 asks of this stage."""
    out: list[tuple[str, str, str]] = []
    if stage == "2":
        for rail in (spec.get("architecture") or {}).get("power_budget") or []:
            name = rail.get("rail") or "?"
            out.append((f"power rail {name}", "decision", f"architecture.power_budget#{name}"))
        if domain(spec) == "multirotor":
            out += [(f"flight: {k}", "kind", k) for k in FLIGHT_KINDS]
    return out


def all_proofs(spec: dict) -> dict[str, dict]:
    return {p.get("id"): p for ps in (spec.get("proofs") or {}).values() for p in ps or [] if isinstance(p, dict)}


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    stage = getattr(args, "stage", None)
    proofs_by_stage = spec.get("proofs") or {}
    stages = [stage] if stage else list(proofs_by_stage)
    by_id = all_proofs(spec)

    for st in stages:
        proofs = [p for p in proofs_by_stage.get(st) or [] if isinstance(p, dict)]
        for what, field, value in required(spec, st):
            r.checked += 1
            if not any(p.get(field) == value for p in proofs):
                r.error("PROOF-1", f"stage {st}: no proof for {what} (a proof with {field} {value!r})",
                        f"proofs.{st}")
        for p in proofs:
            r.checked += 1
            judge(r, spec, project, st, p, by_id)
    return r


def judge(r: GateResult, spec: dict, project: Path, st: str, p: dict, by_id: dict[str, dict]) -> None:
    pid = p.get("id", "?")
    where = f"proofs.{st} {pid}"
    kind, margin, need = p.get("kind"), p.get("margin"), p.get("required_margin")

    if kind not in MIN_MARGIN:
        r.error("PROOF-2", f"{pid}: say its kind ({', '.join(sorted(MIN_MARGIN))}) so its least margin is known", where)
    elif isinstance(need, (int, float)) and need < MIN_MARGIN[kind] - 1e-9:
        r.error("PROOF-2", f"{pid}: required_margin {need:g} is under PROOF-2's {MIN_MARGIN[kind]:g} for {kind}", where)
    if isinstance(margin, (int, float)) and isinstance(need, (int, float)) and margin < need - 1e-9:
        r.error("PROOF-2", f"{pid}: margin {margin:.2f} is under its required {need:g}: change the design, "
                           f"not the proof ({p.get('claim', '')})", where)

    if p.get("method") in SIMULATED:
        other = by_id.get(p.get("cross_check") or "")
        if not other:
            r.error("PROOF-3", f"{pid}: a {p.get('method')} proof needs a hand-calculation cross-check "
                               f"(cross_check: the id of that proof)", where)
        elif isinstance(margin, (int, float)) and isinstance(other.get("margin"), (int, float)):
            a, b = float(margin), float(other["margin"])
            gap = abs(a - b) / max(abs(a), abs(b), 1e-9)
            if gap > AGREE:
                r.error("PROOF-3", f"{pid}: margin {a:.2f} and its cross-check {other.get('id')}'s {b:.2f} differ by "
                                   f"{gap:.0%}, more than {AGREE:.0%}: find out why before going on", where)

    ev = p.get("evidence")
    if ev and not (project / ev).exists():
        r.error("PROOF-4", f"{pid}: evidence {ev} doesn't exist in the project", where)
    elif not ev and p.get("method") in SIMULATED | {"erc", "drc", "layout_measure"}:
        r.error("PROOF-4", f"{pid}: a {p.get('method')} proof needs its evidence file (the tool's result or log)", where)

    decision = p.get("decision") or ""
    base, _, selector = decision.partition("#")
    node = spec_path(spec, base)
    if node is None:
        r.error("PROOF-9", f"{pid}: decision {decision!r} isn't a path in the spec", where)
    elif base == "architecture.power_budget" and selector:
        check_rail(r, node, selector, p, pid, where)

    if kind in HIGH_RISK and not (p.get("test") or "").strip():
        r.error("PROOF-8", f"{pid}: a {kind} proof needs the bench test that will confirm it, with a pass criterion "
                           f"(test)", where)


def check_rail(r: GateResult, rails: list, name: str, p: dict, pid: str, where: str) -> None:
    rail = next((x for x in rails if isinstance(x, dict) and x.get("rail") == name), None)
    if rail is None:
        r.error("PROOF-9", f"{pid}: architecture.power_budget has no rail {name!r}", where)
        return
    peaks = [peak_mA(v) for v in (rail.get("loads_mA") or {}).values()]
    cap = rail.get("capacity_mA")
    if not peaks or None in peaks or not isinstance(cap, (int, float)) or not sum(peaks):
        return  # power_budget judges an incomplete rail
    actual = cap / sum(peaks)
    margin = p.get("margin")
    if isinstance(margin, (int, float)) and abs(margin - actual) / actual > 0.02:
        r.error("PROOF-9", f"{pid}: margin {margin:.2f} doesn't match the power budget's {cap:g} mA over "
                           f"{sum(peaks):g} mA peak = {actual:.2f}: redo the proof from the spec's numbers", where)


def _args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--stage", help="the stage whose proofs to judge (default: every stage that has proofs)")


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__, _args))
