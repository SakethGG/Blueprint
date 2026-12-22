"""Stage 8 gate: the assembly guide builds the whole product, safely, and matches the spec (GUIDE-1 to GUIDE-8).

  GUIDE-1  each step has a title and at most two sentences, 40 words
  GUIDE-2  every part and module is added, a module not before its mounting part
  GUIDE-3  every BOM line is used, every step's parts are BOM lines, and each
           hardware item is used as many times as mechanical.hardware says
  GUIDE-4  modules: every harness wire is connected in exactly one step,
           once both its modules are in or handled (shown on their own) in
           that step or before
  GUIDE-5  a step with a hot or sharp tool carries the warning; CNC parts warn
           of sharp edges when first handled
  GUIDE-6  every step has a current render (generators.guide_renders)
  GUIDE-7  the guide ends with flashing, then the self-test
  GUIDE-8  guide/assembly_guide.md and .html match the spec
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from gates.common import GateResult, main, part_process, workflow
from gates.generated import check as check_generated
from generators import guide_docs, guide_renders

NAME = "guide_complete"
MAX_WORDS = 40
TOOL_HAZARDS = {"soldering iron": "hot", "hot glue": "hot", "heat gun": "hot", "craft knife": "sharp",
                "hobby knife": "sharp", "deburring": "sharp", "file": "sharp"}


def sentences(text: str) -> int:
    return len([s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s])


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    steps = (spec.get("assembly") or {}).get("steps") or []
    if not steps:
        r.error("GUIDE-1", "assembly.steps is empty")
        return r
    bom = {line.get("ref"): line for line in spec.get("bom") or []}
    parts = [p for p in (spec.get("mechanical") or {}).get("parts") or [] if p.get("id")]
    modules = [m["id"] for m in (spec.get("wiring") or {}).get("modules") or [] if m.get("id")]
    if workflow(spec)["electronics_mode"] != "modules":
        modules = []
    placements = (spec.get("interfaces") or {}).get("placements") or {}
    harness = (spec.get("wiring") or {}).get("harness") or []

    ids = [s.get("id") for s in steps]
    for dup in {i for i in ids if ids.count(i) > 1}:
        r.error("GUIDE-1", f"step id {dup} is used twice")

    added_at: dict[str, int] = {}
    used: dict[str, float] = {}
    wired: dict[str, int] = {}
    first_handled: dict[str, int] = {}
    for n, step in enumerate(steps):
        sid, where = step.get("id", f"#{n + 1}"), f"assembly.steps {step.get('id', n + 1)}"
        r.checked += 1
        text = step.get("text", "")
        if not step.get("title"):
            r.error("GUIDE-1", f"{sid} has no title", where)
        if text and (sentences(text) > 2 or len(text.split()) > MAX_WORDS):
            r.error("GUIDE-1", f"{sid} says too much ({sentences(text)} sentences, {len(text.split())} words): "
                               "split it into two steps", where)
        for name in step.get("adds") or []:
            if name in added_at:
                r.error("GUIDE-2", f"{sid} adds {name}, already added in {steps[added_at[name]]['id']}", where)
            added_at.setdefault(name, n)
        for name in (step.get("adds") or []) + (step.get("show") or {}).get("isolate", []):
            first_handled.setdefault(name, n)
        for p in step.get("parts") or []:
            if p.get("bom") not in bom:
                r.error("GUIDE-3", f"{sid} uses {p.get('bom')!r}, which is not a BOM line", where)
            else:
                used[p["bom"]] = used.get(p["bom"], 0) + float(p.get("qty", 0))
        for w in step.get("wires") or []:
            if w in wired:
                r.error("GUIDE-4", f"{w} is connected twice ({steps[wired[w]]['id']} and {sid})", where)
            wired.setdefault(w, n)
        tools = [t.lower() for t in step.get("tools") or []]
        hazards = set(step.get("hazards") or [])
        for tool in tools:
            for key, hazard in TOOL_HAZARDS.items():
                if key in tool and hazard not in hazards:
                    r.error("GUIDE-5", f"{sid} uses a {tool} but carries no '{hazard}' warning (R11)", where)

    # GUIDE-2: everything goes in, in an order that can be built
    for p in parts:
        if p["id"] not in added_at:
            r.error("GUIDE-2", f"no step adds part {p['id']}", "assembly.steps")
    for mid in modules:
        if mid not in added_at:
            r.error("GUIDE-2", f"no step adds module {mid}", "assembly.steps")
            continue
        base = (placements.get(mid) or {}).get("part")
        if base and base in added_at and added_at[base] > added_at[mid]:
            r.error("GUIDE-2", f"{mid} is added in {steps[added_at[mid]]['id']}, before {base} "
                               f"({steps[added_at[base]]['id']}), which it mounts on", "assembly.steps")

    # GUIDE-3: the BOM and the guide agree
    for ref, line in bom.items():
        if ref not in used:
            r.error("GUIDE-3", f"BOM line {ref} ({line.get('item', '')}) is used in no step", "bom")
        elif used[ref] > float(line.get("qty", 0)) * float(line.get("pack_qty", 1)):
            r.error("GUIDE-3", f"the steps use {used[ref]:g} of {ref}, more than the BOM buys", "bom")
    for h in (spec.get("mechanical") or {}).get("hardware") or []:
        lines = [ref for ref, line in bom.items() if f"hardware:{h.get('item')}" in (line.get("covers") or [])]
        n_used = sum(used.get(ref, 0) for ref in lines)
        if lines and n_used != float(h.get("qty", 0)):
            r.error("GUIDE-3", f"{h.get('item')}: the steps use {n_used:g}, the design needs {h.get('qty'):g}",
                    "mechanical.hardware")

    # GUIDE-4: one step per wire, after both its modules
    if modules:
        for i, w in enumerate(harness, 1):
            wid = f"W{i}"
            if wid not in wired:
                r.error("GUIDE-4", f"{wid} ({w.get('from')} → {w.get('to')}) is connected in no step", "assembly.steps")
                continue
            for end in (w.get("from", ""), w.get("to", "")):
                mid = end.partition(":")[0]
                if first_handled.get(mid, len(steps)) > wired[wid]:
                    r.error("GUIDE-4", f"{wid} is connected in {steps[wired[wid]]['id']}, before {mid} is in or "
                                       "on the bench", "assembly.steps")
        for wid in wired:
            if not re.fullmatch(r"W\d+", wid) or not 1 <= int(wid[1:]) <= len(harness):
                r.error("GUIDE-4", f"{wid} is not a harness wire", "assembly.steps")

    # GUIDE-5: CNC parts are sharp when first handled
    for p in parts:
        if part_process(spec, p) == "cnc" and p["id"] in first_handled:
            step = steps[first_handled[p["id"]]]
            if "sharp" not in (step.get("hazards") or []):
                r.error("GUIDE-5", f"{step['id']} first handles machined part {p['id']} without a 'sharp' warning",
                        f"assembly.steps {step['id']}")

    # GUIDE-6: renders
    for problem in guide_renders.check(spec, project):
        hint = "" if "run `" in problem else ": run `python -m generators.guide_renders --spec design/design_spec.json`"
        r.error("GUIDE-6", problem + hint, guide_renders.DIR)

    # GUIDE-7: ends with flashing and the self-test
    kinds = [s.get("kind") for s in steps]
    if kinds[-1] != "test":
        r.error("GUIDE-7", "the last step is not the self-test (kind: test)", "assembly.steps")
    if "flash" not in kinds or ("test" in kinds and kinds.index("flash") > kinds.index("test")):
        r.error("GUIDE-7", "the firmware is not flashed (kind: flash) before the self-test", "assembly.steps")

    # GUIDE-8: the documents
    docs = check_generated(NAME, project, spec, guide_docs.generate, "GUIDE-8",
                           "python -m generators.guide_docs --spec design/design_spec.json")
    r.findings += docs.findings
    return r


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
