"""Stage 1 gate: the design is not one Blueprint refuses (R9, and intake's REFUSE list).

Blueprint does not design mains-powered devices (R9), weapons, medical
diagnostic devices, or safety-critical systems. This gate screens the words:

  in the requirements, summary and constraints (intake's own writing): a
  refused category FAILS: intake should have refused and explained
  in design/idea.md (the user's words) alone: NOT CHECKED, because "runs on
  batteries, not mains" mentions mains too. A person reads it and confirms
  with `python -m orchestrator confirm --gate safety_screen`

A screen of words is a backstop for intake's judgment, not a replacement for it.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from gates.common import GateResult, main

NAME = "safety_screen"
CATEGORIES = {
    "mains power (R9)": r"\bmains\b|\b(?:1[12]0|2[234]0)\s?v(?:ac|\s?ac)?\b|\bwall socket\b|\bline voltage\b|\bac outlet\b",
    "weapon": r"\bweapons?\b|\bfirearms?\b|\bguns?\b|\btasers?\b|\bstun\b|\bexplosives?\b|\bammunition\b|\bcrossbows?\b",
    "medical diagnosis": r"\bdiagnos\w*|\becg\b|\bekg\b|\bblood glucose\b|\binsulin\b|\bpacemakers?\b|\bdefibrillat\w*|\bmedical device\b",
    "safety-critical": r"\bbrak(?:e|es|ing) system\b|\bairbags?\b|\blife support\b|\bsmoke (?:alarm|detector)s?\b|\bcarbon monoxide\b|\bgas leak\b",
}


def hits(text: str) -> list[str]:
    low = text.lower()
    return [name for name, pattern in CATEGORIES.items() if re.search(pattern, low)]


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    req = spec.get("requirements") or {}
    own = " ".join([req.get("summary", ""), str(req.get("constraints", "")),
                    *[f"{q.get('text', '')} {q.get('verify_by', '')}" for q in req.get("functional") or []]])
    r.checked += 1
    for name in hits(own):
        r.error("R9", f"the requirements describe a {name} design, which Blueprint refuses: intake must refuse "
                      "and explain instead", "requirements")
    idea = project / "design" / "idea.md"
    if idea.exists():
        r.checked += 1
        for name in hits(idea.read_text()):
            r.unverified("R9", f"the idea mentions {name}: a person reads design/idea.md and confirms it isn't a "
                               f"{name} design (`orchestrator confirm --stage 1 --gate safety_screen`)", "design/idea.md")
    return r


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
