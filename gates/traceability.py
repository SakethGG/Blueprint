"""Stage 9 gate: every requirement is proven, and every stage before review stands passed (R14).

  every functional requirement lists its evidence in spec.traceability:
    gate:<id>   that gate's latest result in design/gate_log.json passed
                (or was confirmed by the user)
    step:<id>   that assembly step exists, so the builder can check it
    file:<path> that file exists in the project
  every stage 1-8 is passed and current in the orchestrator's record
  (design/run_state.json): passed, and nothing it depends on changed since

No run record means the stages were never run through the orchestrator: NOT
CHECKED, not passed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from gates.common import PASS, GateResult, main

NAME = "traceability"
REVIEWED = ["1", "2", "3", "4a", "4b", "4c", "5", "6", "7", "8"]


def latest_results(project: Path) -> dict[str, dict]:
    log = project / "design" / "gate_log.json"
    if not log.exists():
        return {}
    latest: dict[str, dict] = {}
    for entry in json.loads(log.read_text()):
        latest[entry.get("gate", "")] = entry
    return latest


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    reqs = (spec.get("requirements") or {}).get("functional") or []
    if not reqs:
        r.error("R14", "requirements.functional is empty: nothing to trace")
        return r
    latest = latest_results(project)
    trace = spec.get("traceability") or {}
    steps = {s.get("id") for s in (spec.get("assembly") or {}).get("steps") or []}
    for q in reqs:
        rid, where = q.get("id", "?"), f"requirements {q.get('id', '?')}"
        r.checked += 1
        evidence = trace.get(rid) or []
        if not evidence:
            r.error("R14", f"{rid} has no evidence in spec.traceability: name the gate, guide step or file "
                           "that proves it", where)
        for ev in evidence:
            kind, _, ref = ev.partition(":")
            if kind == "gate":
                entry = latest.get(ref)
                if not entry:
                    r.unverified("R14", f"{rid}: gate {ref} has no result in design/gate_log.json", where)
                elif entry.get("status") != PASS:
                    r.error("R14", f"{rid}: gate {ref}'s latest result is {entry.get('verdict')}", where)
            elif kind == "step" and ref not in steps:
                r.error("R14", f"{rid}: assembly step {ref} does not exist", where)
            elif kind == "file" and not (project / ref).exists():
                r.error("R14", f"{rid}: {ref} does not exist", where)

    state_file = project / "design" / "run_state.json"
    if not state_file.exists():
        r.unverified("R12", "no design/run_state.json: run the stages through the orchestrator so each is proven current")
        return r
    from orchestrator.state import RunState  # the orchestrator's own view of every stage
    statuses = RunState(project).statuses(spec)
    for sid in REVIEWED:
        r.checked += 1
        if statuses.get(sid) != "passed":
            r.error("R12", f"stage {sid} is {statuses.get(sid)}, not passed", f"stage {sid}")
    return r


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
