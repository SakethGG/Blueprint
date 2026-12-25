"""Stage 6 gate: what turns stays clear of everything around it, at every angle (MECH-17).

Reads spec.mechanical.turning, one entry per thing that turns or runs, and
spec.mechanical.cables, and measures the fit-check model with the real `cad`
(gates/running_gaps_probe.py). Pass when:

  - everything fixed stays 1 mm further from what turns than sag, tilt and play
    can shift it (shift_mm), all the way round
  - every cable stays 5 mm from it, or has a wall in between
  - each label in the two lists is in the model, so a cable that nobody drew
    fails, and the shift of what runs in bearings has a proof that agrees

A design where nothing turns says so with an empty list. A missing list, or an
empty one in a design with a bearing, a motor or a harness, is NOT CHECKED. So
is everything without `cad` and its server. The result is saved to
logs/6_running_gaps.txt.

It judges a full turn, or something like a belt that runs along itself. What
slides, or swings through part of a turn, is for the design review.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from fnmatch import fnmatchcase
from pathlib import Path

from calc import mechanical as me
from gates import cad
from gates.common import GateResult, SpecError, main, number
from generators import fit_check_py, interfaces_py
from generators.common import compare

NAME = "running_gaps"
RULE = "MECH-17"
PROBE = Path(__file__).with_name("running_gaps_probe.py")
MESH = 0.02          # mm: how near the probe's mesh is to a curved surface
_PROOF = re.compile(r"\bP-[A-Z]+-\d+\b")
_TURNS = re.compile(r"\b(\w*motor|stepper|servo|fan|pulley|gear|propeller|impeller|wheel|flywheel)s?\b", re.I)
_CABLE = re.compile(r"\b(cable|harness|ribbon|jumper wire)s?\b", re.I)


class Unmeasured(Exception):
    """The probe ran and gave no answer; the message is the end of what it printed."""


def measure(project: Path, asked: dict) -> dict:
    """What the probe found. Raises CadUnavailable without cad, and Unmeasured when the model doesn't open."""
    proc = cad._run(["run", str(PROBE), str(project.resolve()), json.dumps(asked)], project)
    line = next((ln for ln in proc.stdout.splitlines() if ln.startswith("RUNNING_GAPS ")), "")
    try:
        return json.loads(line.removeprefix("RUNNING_GAPS "))
    except json.JSONDecodeError as e:
        raise Unmeasured((proc.stdout + proc.stderr).strip()[-500:]) from e


def _names(spec: dict) -> list[str]:
    """What the design is made of, in the spec's own words."""
    mech = spec.get("mechanical") or {}
    return [str(n) for n in ([h.get("item") for h in mech.get("hardware") or []]
                             + [m.get("name") or m.get("id") for m in (spec.get("wiring") or {}).get("modules") or []]) if n]


def nothing_turns(r: GateResult, spec: dict) -> None:
    shafts = sorted({str(b.get("shaft")) for b in (spec.get("mechanical") or {}).get("bearings") or []})
    movers = [n for n in _names(spec) if _TURNS.search(n)]
    if shafts or movers:
        what = f"bearings carry {', '.join(shafts)}" if shafts else f"the design has {', '.join(movers)}"
        r.unverified(RULE, f"mechanical.turning is empty, but {what}: list what turns", "mechanical.turning")
    else:
        r.checked += 1
        r.info(RULE, "nothing in the design turns")


def judge_spec(r: GateResult, spec: dict) -> None:
    """The entries themselves: an axis, no pattern that excuses everything, and a shift that somebody worked out."""
    mech = spec["mechanical"]
    turning, bearings = mech["turning"], mech.get("bearings") or []
    proofs = {p.get("id"): p for p in (spec.get("proofs") or {}).get("4b") or []}
    for tid, n in Counter(t.get("id") for t in turning).items():
        if n > 1:
            r.error(RULE, f"{n} entries are called {tid}: give each its own id", "mechanical.turning")
    carried = set()
    for t in turning:
        where = f"mechanical.turning#{t.get('id')}"
        mine = {b.get("shaft") for b in bearings
                if b.get("shaft") == t.get("id") or any(fnmatchcase(str(b.get("shaft")), p) for p in t.get("parts") or [])}
        carried |= mine
        if t.get("motion") != "along_itself" and not t.get("axis"):
            r.error(RULE, "it turns, so it needs its axis: {\"dir\": \"z\", \"at\": [x, y]}", where)
        for p in [*(t.get("parts") or []), *(t.get("touches") or [])]:
            if not p.strip("*?"):
                r.error(RULE, f"the pattern {p!r} names everything, so nothing would be measured: name the parts", where)
        shift = number(t, "shift_mm")
        if shift is None:
            r.unverified(RULE, "shift_mm is missing: how far can sag, tilt and play move it?", where)
            continue
        ids = _PROOF.findall(t.get("source") or "")
        for pid in ids:
            proved = number((proofs.get(pid) or {}).get("limit") or {}, "gap_min_mm")
            if pid not in proofs:
                r.error(RULE, f"its shift comes from {pid}, which isn't in proofs.4b", where)
            elif proved is not None and shift < proved - 0.005:
                r.error(RULE, f"{pid} says it can shift {proved:g} mm, and shift_mm is {shift:g}", where)
        if mine and not ids:
            r.error(RULE, f"it runs in bearings, so its shift needs a proof (python3 -m calc stack --tolerances <each sag, "
                          f"tilt and play> --gap <the gap>): name it in source", where)
    lost = sorted({str(b.get("shaft")) for b in bearings} - {str(c) for c in carried})
    if lost:
        r.unverified(RULE, f"bearings carry {', '.join(lost)}, which no entry lists: add what turns on them", "mechanical.turning")


def judge_cables(r: GateResult, spec: dict) -> None:
    cables = spec["mechanical"].get("cables")
    if cables is None:
        r.unverified(RULE, "mechanical.cables is missing: draw each cable in the assembly along its route, and list its label. "
                           "Write [] when nothing inside is wired", "mechanical.cables")
    elif not cables:
        wires = len((spec.get("wiring") or {}).get("harness") or [])
        bought = [n for n in _names(spec) if _CABLE.search(n)]
        if wires or bought:
            r.unverified(RULE, f"mechanical.cables is empty, but the design has "
                               f"{f'a harness of {wires} wires' if wires else ', '.join(bought)}: draw them", "mechanical.cables")


def judge(r: GateResult, t: dict, found: dict) -> None:
    where, tid = f"mechanical.turning#{t['id']}", t["id"]
    how = "as it runs" if t.get("motion") == "along_itself" else "as it turns"
    for label in found.get("missing") or []:
        r.error(RULE, f"{label} names nothing in the model", where)
    if not found.get("parts"):
        return
    r.checked += 1
    need, clear = me.RUNNING_GAP + t["shift_mm"], []
    cable_need = max(me.CABLE_GAP, need)
    for row in found.get("near") or []:
        gap, label, at = row["gap_mm"], row["label"], ", ".join(f"{v:g}" for v in row.get("at") or [])
        if gap < need - MESH:
            r.error(RULE, f"{tid} comes within {gap:.3g} mm of {label} {how}, and needs {need:.3g} mm: {me.RUNNING_GAP:g} mm over "
                          f"the {t['shift_mm']:g} mm it can shift. Give it {need - gap:.3g} mm more", f"{where}, at {at}")
        elif row.get("cable") and row.get("open_mm") is not None and row["open_mm"] < cable_need - MESH:
            r.error(RULE, f"{label} is {row['open_mm']:.3g} mm from {tid} {how}, with no wall between. Keep a cable "
                          f"{cable_need:.3g} mm away, or put a wall on every side it could come from", f"{where}, at {at}")
        else:
            clear.append(f"{gap:.3g} mm from {label}" + (" (behind a wall)" if row.get("cable") and row.get("open_mm") is None else ""))
    r.info(RULE, f"{tid} {how}: " + (", ".join(clear[:3]) if clear else "nothing else is near it"), where)


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    mech = spec.get("mechanical") or {}
    turning = mech.get("turning")
    if turning is None:
        r.unverified(RULE, "mechanical.turning is missing: list everything that turns or runs (skills/layout/SKILL.md says "
                           "what goes in each entry), or write [] when nothing does")
        return r
    if not turning:
        nothing_turns(r, spec)
        return r
    judge_spec(r, spec)
    judge_cables(r, spec)
    try:
        outputs = {**interfaces_py.generate(spec), **fit_check_py.generate(spec)}
    except SpecError as e:
        r.error(RULE, str(e))
        return r
    for rel, state in compare(project, outputs).items():
        if state != "current":
            gen = "fit_check_py" if rel.endswith("fit_check.py") else "interfaces_py"
            r.error("MECH-3", f"{rel} is {state}: run `python -m generators.{gen} --spec design/design_spec.json`", rel)
    if r.count("error") or r.count("unverified"):
        return r

    asked = {"assembly": Path(mech["assembly"]).stem, "cables": mech["cables"], "turning": [
        {"id": t["id"], "parts": t["parts"], "touches": t["touches"], "axis": t.get("axis") if t["motion"] == "turns" else None,
         "need_mm": round(me.RUNNING_GAP + t["shift_mm"], 4),
         "cable_mm": max(me.CABLE_GAP, round(me.RUNNING_GAP + t["shift_mm"], 4))} for t in turning]}
    try:
        found = measure(project, asked)
    except cad.CadUnavailable as e:
        r.unverified(RULE, str(e))
        return r
    except Unmeasured as e:
        r.unverified(RULE, f"the model could not be measured: {e}")
        return r
    except subprocess.TimeoutExpired:
        r.unverified(RULE, f"measuring ran past {cad.BUILD_TIMEOUT} s")
        return r
    cad.save_log(project, "6_running_gaps.txt", json.dumps(found, indent=1) + "\n")
    for label in found.get("missing_cables") or []:
        r.error(RULE, f"{label} is in mechanical.cables, and not in the model: draw it along its route", "mechanical.cables")
    by_id = {t["id"]: t for t in found.get("turning") or []}
    for t in turning:
        if t["id"] in by_id:
            judge(r, t, by_id[t["id"]])
        else:
            r.unverified(RULE, "it was not measured", f"mechanical.turning#{t['id']}")
    return r


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
