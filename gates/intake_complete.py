"""Stage 1 gate: intake asked one round of questions, and every one is settled (R13, R2).

  the idea is restated (intake.restated)
  1 to 5 questions, two of them the workflow choices (mechanical_process,
  electronics_mode), each with what it changes and a recommendation
  every question answered: by the user, by the user accepting the
  recommendation, or by an assumption recorded in spec.assumptions
  meta.workflow agrees with the answers to the two workflow questions

Unanswered questions are NOT CHECKED: the user answers them with
`python -m orchestrator answer`, then intake runs again with the answers.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gates.common import ELEC_MODES, MECH_PROCESSES, GateResult, main, workflow

NAME = "intake_complete"
WORKFLOW_TOPICS = {"mechanical_process": MECH_PROCESSES, "electronics_mode": ELEC_MODES}


def option_in(answer: str, options: tuple[str, ...]) -> str | None:
    """The workflow option an answer names ('CNC machined' -> 'cnc', 'modules please' -> 'modules')."""
    low = answer.lower().replace("-", "_").replace(" ", "_")
    hits = [o for o in options if o in low or o.replace("_", "") in low.replace("_", "")]
    if not hits:
        hits = [o for o, words in (("fdm", ("3d_print", "printed", "print")), ("custom_pcb", ("pcb",)),
                                   ("modules", ("module", "off_the_shelf")), ("cnc", ("machin",)))
                if o in options and any(w in low for w in words)]
    return hits[0] if len(hits) == 1 else None


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    intake = spec.get("intake") or {}
    if not (intake.get("restated") or "").strip():
        r.error("R13", "intake.restated is empty: restate the idea in two sentences", "intake.restated")
    qs = intake.get("questions") or []
    if not qs:
        r.error("R13", "intake asked no questions: the workflow choices are always asked", "intake.questions")
        return r
    if len(qs) > 5:
        r.error("R13", f"intake asked {len(qs)} questions; one round of at most 5", "intake.questions")
    topics = {q.get("topic") for q in qs}
    for t in WORKFLOW_TOPICS:
        if t not in topics:
            r.error("R13", f"no question asks the {t.replace('_', ' ')}", "intake.questions")
    assumed = " ".join((a.get("text", "") + " " + a.get("reason", "")) for a in spec.get("assumptions") or [])
    wf = workflow(spec)
    for q in qs:
        qid, where = q.get("id", "?"), f"intake.questions {q.get('id', '?')}"
        r.checked += 1
        if not (q.get("why") or "").strip():
            r.warn("R13", f"{qid} doesn't say what its answer changes", where)
        answer = q.get("answer")
        if answer in (None, ""):
            r.unverified("R13", f"{qid} is unanswered: {q.get('question')} (recommended: {q.get('recommended')}). "
                                "Answer with `python -m orchestrator answer`", where)
            continue
        if q.get("answered_by") == "assumption" and qid not in assumed:
            r.error("R2", f"{qid} was settled by an assumption, but no assumption names {qid}", where)
        options = WORKFLOW_TOPICS.get(q.get("topic", ""))
        if options:
            chosen = option_in(answer, options)
            if chosen is None:
                r.error("R15", f"{qid}'s answer {answer!r} doesn't name one of {', '.join(options)}", where)
            elif chosen != wf[q["topic"]]:
                r.error("R15", f"{qid} was answered {chosen}, but meta.workflow.{q['topic']} is {wf[q['topic']]}", where)
    return r


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
