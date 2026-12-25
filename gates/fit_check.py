"""Stage 6 gate: the modules fit in the case, clear of each other, with their openings free (MECH-15, MECH-10).

Builds mechanical/src/fit_check.py (generated from the spec) with `cad run`
and runs `cad model interference --json` on it, with each module's access
boxes declared a fit with its own bodies. Each overlap is judged by what it is:

  case part  vs case part         MECH-11: the case collides with itself
  module body vs case part        MECH-15: collision, or closer than the board's clearance
  module body vs another module   MECH-15: modules collide
  access box vs a case part or another module   MECH-10: a plug or a view is blocked
  two boxes of one module                       nothing: one is drawn into the other

A custom board is one module too. The assembly imports pcb/board.step as
board.pcb, and everything under that label is the board's: a pin in its own
hole is no clash (DRC has checked the parts against each other), and a part
of the board in the case is.

A pair cad could not measure is NOT CHECKED. Needs `cad` and its server; the
result is saved to logs/6_fit_check.txt.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from gates import cad
from gates.common import GateResult, SpecError, main
from generators import fit_check_py, interfaces_py
from generators.common import compare

NAME = "fit_check"
BOARD = "board.pcb"   # the label pcb/board.step gets in the assembly (MECH-15)


def classify(path: str) -> tuple[str, str, str]:
    """('part' | 'body' | 'access', module or part id, name) from an occurrence path."""
    labels = path.split("/")
    label = labels[-1]
    if label.startswith("access."):
        _, mid, name = label.split(".", 2)
        return "access", mid, name
    if BOARD in labels:   # KiCad nests each part under the board, with a label of its own
        return "body", "board", label.removeprefix("board.")
    if "." in label:
        mid, name = label.split(".", 1)
        return "body", mid, name
    return "part", label, label


def judge(r: GateResult, a: str, b: str, volume: float, grown: set[str]) -> None:
    (ka, ia, na), (kb, ib, nb) = classify(a), classify(b)
    if ka == "part" and kb != "part":
        (ka, ia, na), (kb, ib, nb) = (kb, ib, nb), (ka, ia, na)   # put the module side first
    v = f"{volume:.2f} mm³"
    if ka == kb == "part":
        r.error("MECH-11", f"case parts {ia} and {ib} share {v}", f"{a} / {b}")
    elif ka == "access" and (kb == "part" or ib != ia):
        r.error("MECH-10", f"{ia}'s {na} is blocked by {ib if kb == 'part' else ib + '.' + nb} ({v})", f"{a} / {b}")
    elif kb == "access" and ia != ib:
        r.error("MECH-10", f"{ib}'s {nb} is blocked by {ia}.{na} ({v})", f"{a} / {b}")
    elif ka == "body" and kb == "part":
        why = "collides with it or sits closer than its clearance" if f"{ia}.{na}" in grown else "collides with it"
        r.error("MECH-15", f"{ia}.{na} and {ib}: the module {why} ({v})", f"{a} / {b}")
    elif ka == "body" and kb == "body" and ia != ib:
        r.error("MECH-15", f"modules collide: {ia}.{na} and {ib}.{nb} ({v})", f"{a} / {b}")
    elif ka != "part" and kb != "part":
        r.info("MECH-15", f"{ia}'s own boxes {na} and {nb} overlap, which is no clash", f"{a} / {b}")
    # a module's own bodies against its own access boxes are declared fits and never reach here


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    modules = (spec.get("wiring") or {}).get("modules") or []
    missing = [m["id"] for m in modules if not m.get("bodies")]
    for mid in missing:
        r.error("MECH-15", f"module {mid} has no bodies: the fit check can't place it", f"wiring.modules {mid}")
    try:
        outputs = {**interfaces_py.generate(spec), **fit_check_py.generate(spec)}
    except SpecError as e:
        r.error("MECH-15", str(e))
        return r
    for rel, state in compare(project, outputs).items():
        if state != "current":
            gen = "fit_check_py" if rel.endswith("fit_check.py") else "interfaces_py"
            r.error("MECH-3", f"{rel} is {state}: run `python -m generators.{gen} --spec design/design_spec.json`", rel)
    if r.count("error"):
        return r

    fits = []
    for m in modules:
        if m.get("access"):
            fits += ["--fit", f"{m['id']}.*", f"access.{m['id']}.*"]
    grown = {f"{m['id']}.{b['name']}" for m in modules for b in m.get("bodies") or [] if b.get("grow")}
    try:
        b = cad.build(fit_check_py.PATH, project)
        if b.exit != 0:
            r.error("MECH-15", f"{fit_check_py.PATH} does not build:\n" + "\n".join(b.output.strip().splitlines()[-8:]))
            return r
        model_id = b.model_for("fit_check")
        if not model_id:
            r.error("MECH-15", f"{fit_check_py.PATH} built no model named fit_check")
            return r
        proc = cad._run(["model", "interference", model_id, *fits, "--json"], project)
    except cad.CadUnavailable as e:
        r.unverified("MECH-15", str(e))
        return r
    except subprocess.TimeoutExpired:
        r.unverified("MECH-15", f"the fit check ran past {cad.BUILD_TIMEOUT} s")
        return r

    line = next((ln for ln in reversed(proc.stdout.splitlines()) if ln.strip().startswith("{")), "")
    try:
        result = json.loads(line)
    except json.JSONDecodeError:
        r.unverified("MECH-15", "cad model interference gave no result: " + (proc.stderr or proc.stdout).strip()[-500:])
        return r
    m = result.get("measurements") or {}
    cad.save_log(project, "6_fit_check.txt", (result.get("summary") or "") + "\n" + json.dumps(m.get("overlaps"), indent=1) + "\n")
    if result.get("status") == "usage":
        r.error("MECH-15", f"cad refused the check: {result.get('error') or result.get('summary')}")
        return r
    r.checked = int(m.get("parts") or 0) if isinstance(m.get("parts"), int) else len(m.get("parts") or []) or 1
    for row in m.get("overlaps") or []:
        a, b2 = row.get("between", ["?", "?"])
        judge(r, a, b2, float(row.get("volume_mm3") or 0), grown)
    for row in m.get("unmeasured") or []:
        r.unverified("MECH-15", f"pair not measured ({row.get('reason', '?')}): {' / '.join(row.get('between', []))}")
    if result.get("status") == "failed" and not r.findings:
        r.error("MECH-15", f"cad reports overlaps the gate could not place: {result.get('summary')}")
    if not r.findings:
        r.info("MECH-15", result.get("summary") or "no two parts share volume")
    return r


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
