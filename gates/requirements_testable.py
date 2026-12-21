"""Stage 1 gate: the requirements are testable and the workflow is valid.

Pass when every functional requirement has a unique id, text and a
"verify_by" (how a builder tests it), the workflow choices are known options,
and every assumption has a reason (R2).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gates.common import ELEC_MODES, MECH_PROCESSES, GateResult, main, part_process

NAME = "requirements_testable"


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)

    wf = (spec.get("meta") or {}).get("workflow")
    if not wf:
        r.error("R15", "meta.workflow is missing: intake must record the mechanical process and electronics mode")
    else:
        r.checked += 1
        if wf.get("mechanical_process") not in MECH_PROCESSES:
            r.error("R15", f"unknown mechanical_process {wf.get('mechanical_process')!r}; options: {', '.join(MECH_PROCESSES)}", "meta.workflow")
        if wf.get("electronics_mode") not in ELEC_MODES:
            r.error("R15", f"unknown electronics_mode {wf.get('electronics_mode')!r}; options: {', '.join(ELEC_MODES)}", "meta.workflow")

    for part in (spec.get("mechanical") or {}).get("parts") or []:
        if part.get("process") and part_process(spec, part) not in MECH_PROCESSES:
            r.error("MECH-6", f"part {part.get('id')!r} has unknown process {part.get('process')!r}", "mechanical.parts")

    reqs = (spec.get("requirements") or {}).get("functional") or []
    if not reqs:
        r.error("R12", "no functional requirements", "requirements.functional")
    seen: set[str] = set()
    for i, req in enumerate(reqs):
        rid = (req.get("id") or "").strip()
        where = f"requirements.functional[{i}]" + (f" {rid}" if rid else "")
        r.checked += 1
        if not rid:
            r.error("R12", "requirement has no id", where)
        elif rid in seen:
            r.error("R12", f"duplicate requirement id {rid}", where)
        seen.add(rid)
        if not (req.get("text") or "").strip():
            r.error("R12", "requirement has no text", where)
        if not (req.get("verify_by") or "").strip():
            r.error("R12", "requirement has no verify_by: say how a builder tests it after assembly", where)

    if not (spec.get("requirements") or {}).get("user_capabilities"):
        r.error("R5", "requirements.user_capabilities is missing: the build must match the builder", "requirements")

    for i, a in enumerate(spec.get("assumptions") or []):
        if (a.get("text") or "").strip() and not (a.get("reason") or "").strip():
            r.error("R2", f"assumption {a.get('id', i)} has no reason", "assumptions")
    return r


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
