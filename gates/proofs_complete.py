"""Gate for every designing stage: its decisions are proved (PROOF-1 to PROOF-10).

Reads spec.proofs.<stage>, the proofs that stage wrote for its own decisions
(rules/proofs/common.md). Pass when:

  every decision PROOF-1 lists for the stage has a proof: each power rail at
  stage 2, and a multirotor's flight numbers (MR-2 to MR-7); at stage 4a the
  heat of each regulator the design adds; at stage 4b each part that carries
  something, and every part says what it carries (PROOF-6); at stage 5 with a
  custom PCB the copper of each rail that peaks at 0.5 A or more
  each proof says its kind, and its required margin is at least PROOF-2's
  minimum for that kind; its margin meets its required margin
  each FEA or SPICE proof has a hand-calculation cross-check whose margin
  agrees within 25% (PROOF-3)
  each evidence file exists (PROOF-4), and an id names one proof in the whole
  spec; each decision is something in the spec, and the proof used the numbers
  that stand there now: a power rail's margin matches the power budget, and an
  input that the record has too is the same (PROOF-9)
  each high-risk proof names the bench test that will confirm it (PROOF-8)

Without --stage it judges every stage, as the final review does. A stage with
no proofs and nothing that needs one is NOT CHECKED.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

from calc.mechanical import is_plastic, material_of
from gates.common import GateResult, domain, main, number, total_peak_mA, workflow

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
SHOWS_IT_HOLDS = {"strength_critical", "strength", "brittle", "fatigue", "buckling"}  # for a part that carries something
LISTED = ("2", "4a", "4b", "5")  # the stages whose decisions required() and judge_parts() know
COPPER_MA = 500  # a rail that peaks lower is fine on any track: a fab's narrowest, 0.127 mm of 1 oz, warms by 6 °C
HEAT_BY = {"ldo": "calc ldo", "charger": "calc charger"}  # what proves a regulator's heat, when it isn't a switching one
OTHER_MEANING = {"kind", "shaft", "length_mm"}  # names that a calculator and a record of the spec use for different things
PROOF_ID = re.compile(r"^(P-[A-Z]+-)(\d+)")
FLIGHT_KINDS = ("thrust_to_weight", "hover_throttle", "flight_time", "battery_current", "esc_current",
                "motor_current", "tip_speed")


def spec_path(spec: dict, dotted: str) -> Any:
    node: Any = spec
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def required(spec: dict, stage: str) -> list[tuple[str, dict[str, str], str]]:
    """(what, the fields its proof has, what prints it) for each proof PROOF-1 asks of this stage."""
    out: list[tuple[str, dict[str, str], str]] = []
    if stage == "2":
        for rail in rails(spec):
            name = rail.get("rail") or "?"
            out.append((f"power rail {name}", {"decision": f"architecture.power_budget#{name}", "kind": "power_rail"},
                        "calc rail"))
        if domain(spec) == "multirotor":
            out += [(f"flight: {k}", {"kind": k}, "") for k in FLIGHT_KINDS]
    if stage == "4a":
        for reg in regulators(spec) or []:
            if reg.get("theta_ja_C_W"):  # a ready-made module has none: stage 2 proved the rail it feeds
                name = reg.get("id") or "?"
                out.append((f"the heat of regulator {name}",
                            {"decision": f"electronics.regulators#{name}", "kind": "junction_temp"},
                            HEAT_BY.get(reg.get("kind"), "calc junction")))
    if stage == "5" and has_board(spec):
        for rail in rails(spec):
            if (total_peak_mA(rail) or 0) >= COPPER_MA:
                name = rail.get("rail") or "?"
                out.append((f"the copper of rail {name}, which peaks at {total_peak_mA(rail) / 1000:g} A",
                            {"decision": f"architecture.power_budget#{name}", "kind": "pcb_copper"}, "calc trace or wire"))
    return out


def rails(spec: dict) -> list[dict]:
    return (spec.get("architecture") or {}).get("power_budget") or []


def has_board(spec: dict) -> bool:
    return workflow(spec)["electronics_mode"] == "custom_pcb"


def regulators(spec: dict) -> list[dict] | None:
    """The regulators the design adds. [] says it adds none, and None that nobody has said."""
    return (spec.get("electronics") or {}).get("regulators")


def all_proofs(spec: dict) -> dict[str, dict]:
    return {p.get("id"): p for ps in (spec.get("proofs") or {}).values() for p in ps or [] if isinstance(p, dict)}


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    stage = getattr(args, "stage", None)
    proofs_by_stage = {st: [p for p in ps or [] if isinstance(p, dict)] for st, ps in (spec.get("proofs") or {}).items()}
    stages = [stage] if stage else sorted({*LISTED, *proofs_by_stage})
    by_id = all_proofs(spec)

    for st in stages:
        proofs = proofs_by_stage.get(st) or []
        for what, fields, tool in required(spec, st):
            r.checked += 1
            if not any(all(p.get(k) == v for k, v in fields.items()) for p in proofs):
                wanted = " and ".join(f"{k} {v!r}" for k, v in fields.items())
                r.error("PROOF-1", f"stage {st}: no proof for {what} (a proof with {wanted}"
                                   f"{f'; python -m {tool} --proof prints one' if tool else ''})", f"proofs.{st}")
        if st == "4a" and regulators(spec) is not None:
            r.checked += 1  # the list says which regulators the design adds, even when that's none
        if st == "4b":
            judge_parts(r, spec, proofs)
        if st == "5" and has_board(spec):
            r.checked += len(rails(spec))  # each one's current was looked at, even when it's too low to need a proof
        for p in proofs:
            r.checked += 1
            judge(r, spec, project, st, p, by_id)
    judge_ids(r, proofs_by_stage, stages)
    return r


def judge_parts(r: GateResult, spec: dict, proofs: list[dict]) -> None:
    """Every part says what it carries, and one that carries something is proved to hold it."""
    for part in (spec.get("mechanical") or {}).get("parts") or []:
        pid, load = part.get("id") or "?", str(part.get("load") or "").strip()
        where, decision = f"mechanical.parts {pid}", f"mechanical.parts#{pid}"
        if not load:
            r.unverified("PROOF-6", f"{pid} doesn't say what it carries: write its load with the force (\"the lamp, 10 N at "
                                    f"the tip\"), or \"none\"", where)
            continue
        r.checked += 1
        if re.match(r"none\b", load, re.I):
            continue
        kinds = {p.get("kind") for p in proofs if p.get("decision") == decision} & SHOWS_IT_HOLDS
        if not kinds:
            r.error("PROOF-1", f"{pid} carries {load}, and nothing in proofs.4b shows that it holds: write a proof with "
                               f"decision {decision!r} (python -m calc beam, shaft or strut --proof prints one)", where)
        elif is_plastic(part.get("material") or "") and kinds & {"strength", "strength_critical"}:
            r.error("PROOF-2", f"{pid} is {part.get('material')}: plastic counts as brittle, so its proof is kind brittle, "
                               f"with a margin of {MIN_MARGIN['brittle']:g}", where)


def judge_ids(r: GateResult, proofs_by_stage: dict[str, list[dict]], stages: list[str]) -> None:
    """An id names one proof: a cross-check finds its proof by it. The first stage to use one keeps it."""
    taken: dict[str, str] = {}
    numbers: dict[str, int] = {}
    ids = [(st, str(p.get("id"))) for st in sorted(proofs_by_stage) for p in proofs_by_stage[st]]
    for _, pid in ids:
        if m := PROOF_ID.match(pid):
            numbers[m[1]] = max(numbers.get(m[1], 0), int(m[2]))
    for st, pid in ids:
        if pid not in taken:
            taken[pid] = st
        elif st in stages:
            m = PROOF_ID.match(pid)
            free = f": number this one on from {m[1]}{numbers[m[1]] + 1}" if m else ""
            r.error("PROOF-9", f"{pid} is already a proof of stage {taken[pid]}{free}", f"proofs.{st} {pid}")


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

    check_decision(r, spec, p, pid, where)

    if kind in HIGH_RISK and not (p.get("test") or "").strip():
        r.error("PROOF-8", f"{pid}: a {kind} proof needs the bench test that will confirm it, with a pass criterion "
                           f"(test)", where)


def check_decision(r: GateResult, spec: dict, p: dict, pid: str, where: str) -> None:
    """PROOF-9: the decision is something in the spec, and the proof used the numbers that stand there now."""
    decision = p.get("decision") or ""
    base, _, name = decision.partition("#")
    record = spec_path(spec, base)
    if record is None:
        r.error("PROOF-9", f"{pid}: decision {decision!r} isn't a path in the spec", where)
        return
    if base == "architecture.power_budget" and name:
        check_rail(r, record, name, p, pid, where)
        return
    records = [record]
    if name:
        entries = list(record.items()) if isinstance(record, dict) else \
            [(x["id"], x) for x in record if isinstance(x, dict) and x.get("id")]
        if not entries:
            return  # a list whose entries have no id
        records = [x for key, x in entries if key == name]  # a board that charges and boosts has an entry for each job
        if not records:
            r.error("PROOF-9", f"{pid}: {base} has no {name!r}", where)
            return
    for used, now in min((differences(p.get("inputs") or {}, x) for x in records), key=len):
        r.error("PROOF-9", f"{pid} is stale: it used {used}, and {decision} now says {now}: redo it from the spec's numbers",
                where)


def differences(inputs: dict, record: Any) -> list[tuple[str, str]]:
    """(what the proof used, what the record says now) for each input that the record has too and that isn't the same."""
    if not isinstance(record, dict):
        return []
    out = [(f"{key} {used}", str(record[key])) for key, used in inputs.items()
           if key in record and key not in OTHER_MEANING and not agrees(key, used, record[key])]
    average = number(record, "i_avg_mA")
    for key in ("load_A", "charge_A"):  # a regulator's current, in a calculator's words. Proved for more is fine
        used = number(inputs, key)
        if used and average and used < 0.98 * average / 1000:
            out.append((f"{key} {used:g}", f"i_avg_mA {average:g}"))
    return out


def agrees(key: str, used: Any, now: Any) -> bool:
    """The same number within 2%, or the same word. Values of two different forms can't be compared, so they pass."""
    if isinstance(used, (int, float)) and isinstance(now, (int, float)):
        return abs(used - now) <= 0.02 * max(abs(used), abs(now))
    if not (isinstance(used, str) and isinstance(now, str)):
        return True
    if key.endswith("material"):
        try:
            return material_of(used) is material_of(now)
        except ValueError:
            return True  # calc has no data on one of them, so a stand-in was used
    a, b = used.strip().lower(), now.strip().lower()
    return a in b or b in a


def check_rail(r: GateResult, budget: list, name: str, p: dict, pid: str, where: str) -> None:
    rail = next((x for x in budget if isinstance(x, dict) and x.get("rail") == name), None)
    if rail is None:
        r.error("PROOF-9", f"{pid}: architecture.power_budget has no rail {name!r}", where)
        return
    peak, cap, margin = total_peak_mA(rail), rail.get("capacity_mA"), p.get("margin")
    if not peak:
        return  # power_budget judges an incomplete rail
    if p.get("kind") == "pcb_copper":  # any other kind, a battery's run time say, has a margin of its own
        used = (p.get("inputs") or {}).get("load_A")
        if isinstance(used, (int, float)) and used < 0.98 * peak / 1000:
            r.error("PROOF-9", f"{pid}: it took {used:g} A, and {name} peaks at {peak / 1000:g} A: redo it at the peak", where)
    elif p.get("kind") == "power_rail" and isinstance(cap, (int, float)) and isinstance(margin, (int, float)) \
            and abs(margin - cap / peak) > 0.02 * cap / peak:
        r.error("PROOF-9", f"{pid}: margin {margin:.2f} doesn't match the power budget's {cap:g} mA over "
                           f"{peak:g} mA peak = {cap / peak:.2f}: redo the proof from the spec's numbers", where)


def _args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--stage", help="the stage whose proofs to judge (default: every stage that has proofs)")


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__, _args))
