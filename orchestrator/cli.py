"""python -m orchestrator <command> --project <dir>

  init <dir> --idea TEXT     start a project: design/idea.md and a blank spec
  status                     every stage's status and what can move next
  brief --stage S            write the stage's brief and mark it running
  check --stage S            run the stage's gates and record the result
  answer [Q TEXT]            answer intake's questions (no arguments: list them)
  approve --note TEXT        the user approves the concept (stage 3), after reading design/concept.md
  change --note TEXT         the user asks for changes at stage 3 (reopens stage 2)
  set-workflow               change mechanical_process / electronics_mode
  cr list|accept|reject      resolve change requests
  confirm --stage S --gate G record that you checked a NOT CHECKED gate by hand
  reset --stage S            allow 3 more attempts after a person has looked
  run                        optional: run stage agents with the Claude Agent SDK
                             until a person is needed

Blueprint runs no model itself. Your own coding agent (or you) does each stage:
see AGENTS.md for the loop an agent follows.

Exit codes: 0 done, 1 the stage failed, 2 usage error, 3 not proven yet.
"""
from __future__ import annotations

import argparse
import asyncio
import contextlib
import json
import subprocess
import sys
from pathlib import Path

from gates.common import ELEC_MODES, FAIL, MECH_PROCESSES, PASS, UNDECIDED, USAGE, SpecError, load_spec, workflow
from gates.run import DEFAULT_WORKFLOWS, load_workflows
from orchestrator import brief as briefs
from orchestrator import pipeline
from orchestrator.state import MAX_ATTEMPTS, RunState, now

REPO = Path(__file__).resolve().parent.parent
PRESETS = REPO / "presets"

STATUS_MARK = {"passed": "✓", "stale": "↻", "ready": "·", "running": "▶", "repair": "✗", "unproven": "?",
               "needs_user": "!", "awaiting_approval": "!", "waiting": " "}


class UsageError(Exception):
    pass


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def spec_path(project: Path) -> Path:
    return project / "design" / "design_spec.json"


def read_spec(project: Path) -> dict:
    try:
        return load_spec(spec_path(project))
    except SpecError as e:
        raise UsageError(str(e)) from e


def write_spec(project: Path, spec: dict) -> None:
    spec_path(project).write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n")


def blank_spec(name: str, mech: str, elec: str) -> dict:
    return {
        "meta": {"name": name, "version": 1, "region": "IN", "budget_inr": 0,
                 "workflow": {"mechanical_process": mech, "electronics_mode": elec}},
        "requirements": {"summary": "", "functional": [],
                         "constraints": {"max_size_mm": [0, 0, 0], "power": "", "environment": ""},
                         "user_capabilities": {"fdm_printer": True, "soldering": True, "smd_soldering": False,
                                               "cnc_service": False}},
        "assumptions": [],
        "gates": [],
        "change_requests": [],
    }


def append_gate_log(project: Path, entry: dict) -> None:
    log = project / "design" / "gate_log.json"
    existing = json.loads(log.read_text()) if log.exists() else []
    log.write_text(json.dumps(existing + [entry], indent=2) + "\n")


def print_status(project: Path, st: RunState, spec: dict) -> None:
    wf = workflow(spec)
    print(f"{spec.get('meta', {}).get('name') or project.name} · {wf['mechanical_process']} + {wf['electronics_mode']}")
    statuses = st.statuses(spec)
    for s in pipeline.STAGES:
        status = statuses[s.id]
        rec = st.data["stages"].get(s.id, {})
        extra = ""
        if status in ("repair", "needs_user", "running", "unproven") and rec.get("attempts"):
            extra = f"  ({rec['attempts']}/{MAX_ATTEMPTS} failed checks)"
        print(f"  {STATUS_MARK.get(status, ' ')} {s.id:<3} {s.name:<28} {status}{extra}")
    open_crs = [(i, c) for i, c in enumerate(spec.get("change_requests") or []) if c.get("status") == "open"]
    for i, c in open_crs:
        print(f"  change request #{i} [open] {c.get('field')} from stage {c.get('from', '?')}: {c.get('reason', '')}")
    cost = st.total_cost()
    if cost:
        print(f"  agent cost so far: ${cost}")
    print_next(st, spec)


def print_next(st: RunState, spec: dict) -> None:
    acts = st.next_actions(spec)
    if not acts:
        statuses = st.statuses(spec)
        print("next: nothing; every stage passed" if all(v == "passed" for v in statuses.values()) else "next: nothing can move")
        return
    if any(s == "1" and a == "check" for s, a in acts) and (spec.get("intake") or {}).get("questions"):
        if unanswered(spec):
            print("next: answer intake's questions: answer (to list them), answer Q1 \"...\", or answer --accept-recommended")
        else:
            print("next: brief --stage 1 (intake finishes with your answers), then check --stage 1")
        acts = [(s, a) for s, a in acts if not (s == "1" and a == "check")]
    hints = {"brief": "brief --stage {s}", "check": "check --stage {s}",
             "approve": "approve --note ... (or change --note ...)",
             "user": "stage {s} failed " + str(MAX_ATTEMPTS) + " checks: fix by hand and check, or reset --stage {s}"}
    for sid, act in acts:
        print(f"next: {hints[act].format(s=sid)}")


def require_status(st: RunState, spec: dict, sid: str, allowed: tuple[str, ...], verb: str) -> str:
    status = st.statuses(spec)[sid]
    if status not in allowed:
        raise UsageError(f"cannot {verb} stage {sid}: it is {status}")
    return status


# --------------------------------------------------------------------------
# Core steps (used by the commands and by `run`)
# --------------------------------------------------------------------------
def do_brief(project: Path, st: RunState, wf_file: dict, sid: str, headless: bool = False) -> Path:
    spec = read_spec(project)
    if pipeline.stage(sid).human:
        raise UsageError(f"stage {sid} is the user's: use approve or change")
    status = require_status(st, spec, sid, ("ready", "repair", "stale", "running", "unproven"), "brief")
    fresh = status in ("ready", "stale")
    rec = st.start(sid, spec, fresh=fresh)
    text = briefs.build(project, spec, wf_file, sid, rec.get("attempts", 0) + 1, rec.get("feedback"), headless)
    out = project / "design" / "briefs" / f"{sid}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    st.save()
    return out


def externals(project: Path, sid: str, cli: list[str]) -> list[str]:
    """--external arguments from design/external/<sid>.json and the command line."""
    out: list[str] = []
    f = project / briefs.EXTERNAL_DIR / f"{sid}.json"
    if f.exists():
        try:
            data = json.loads(f.read_text())
        except json.JSONDecodeError as e:
            raise UsageError(f"{f} is not valid JSON: {e}") from e
        for gid, res in data.items():
            code = res.get("exit") if isinstance(res, dict) else None
            if not isinstance(code, int):
                raise UsageError(f"{f}: {gid} needs an integer 'exit'")
            log = res.get("log")
            out.append(f"{gid}={code}" + (f":{(project / log).resolve()}" if log else ""))
    return out + list(cli)


def do_check(project: Path, st: RunState, sid: str, external: list[str] | None = None, offline: bool = False,
             workflows: Path = DEFAULT_WORKFLOWS) -> int:
    """Judge a stage by its gates and the interfaces contract. Records and returns 0, 1 or 3."""
    try:
        spec = load_spec(spec_path(project))
    except SpecError as e:
        st.failed(sid, f"The spec cannot be read: {e}", verdict="FAILED")
        st.save()
        print(f"stage {sid}: FAILED: {e}")
        return FAIL
    require_status(st, spec, sid, ("running", "unproven"), "check")

    rec = st.record(sid)
    violations: list[str] = []
    if rec.get("snapshot") is not None:
        allowed = st.running_writes(spec, sid)
        violations = [p for p in pipeline.changed_paths(rec["snapshot"], spec) if not pipeline.covered_by(p, allowed)]

    cmd = [sys.executable, "-m", "gates.run", "--spec", str(spec_path(project)), "--project", str(project),
           "--stage", sid, "--workflows", str(workflows)]
    for e in externals(project, sid, external or []):
        cmd += ["--external", e]
    for gid, note in (rec.get("confirmations") or {}).items():
        cmd += ["--confirmed", f"{gid}={note}"]
    if offline:
        cmd.append("--offline")
    proc = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)
    output = "gates:\n" + "\n".join("  " + line for line in (proc.stdout + proc.stderr).strip().splitlines())
    code = proc.returncode

    if violations:
        msg = ("contract: these fields changed, and no running stage may write them. Revert them and file a "
               "change request instead:\n" + "\n".join(f"  - {v}" for v in violations))
        output = msg + "\n" + output
        code = FAIL
    print(output)

    if code == PASS:
        st.passed(sid, spec, verdict="PASSED")
        print(f"stage {sid}: PASSED")
    elif code == UNDECIDED:
        st.unproven(sid, output, verdict="NOT CHECKED")
        print(f"stage {sid}: NOT CHECKED: hand in the pending results, or resolve what could not be judged")
    else:
        st.failed(sid, output, spec, verdict="FAILED" if code == FAIL else "USAGE ERROR", exit=code)
        left = MAX_ATTEMPTS - st.record(sid)["attempts"]
        print(f"stage {sid}: FAILED ({left} attempt(s) left)" if left > 0
              else f"stage {sid}: FAILED {MAX_ATTEMPTS} times: a person needs to decide")
        code = FAIL
    st.save()
    return code


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------
def cmd_init(args: argparse.Namespace) -> int:
    project = Path(args.dir).resolve()
    if spec_path(project).exists():
        raise UsageError(f"{spec_path(project)} already exists")
    (project / "design").mkdir(parents=True, exist_ok=True)
    if args.preset:
        return init_from_preset(project, args)
    idea = Path(args.idea_file).read_text() if args.idea_file else args.idea
    if not idea or not idea.strip():
        raise UsageError("give the idea with --idea or --idea-file, or start from a --preset")
    (project / "design" / "idea.md").write_text(idea.strip() + "\n")
    write_spec(project, blank_spec(args.name or project.name, args.mechanical, args.electronics))
    st = RunState(project)
    st.log("0", "init", workflow=f"{args.mechanical}+{args.electronics}")
    st.save()
    print(f"created {project}")
    print_next(st, read_spec(project))
    return PASS


def init_from_preset(project: Path, args: argparse.Namespace) -> int:
    """Copy a preset's stage 1-2 output, then check stages 1 and 2 with their gates (nothing is trusted)."""
    src = PRESETS / args.preset
    if not (src / "design_spec.json").exists():
        known = sorted(p.name for p in PRESETS.iterdir() if (p / "design_spec.json").exists())
        raise UsageError(f"no preset {args.preset!r}; presets: {', '.join(known)}")
    spec = json.loads((src / "design_spec.json").read_text())
    if args.name:
        spec["meta"]["name"] = args.name
    (project / "design" / "idea.md").write_text((src / "idea.md").read_text())
    st = RunState(project)
    st.log("0", "init", preset=args.preset, workflow=f"{workflow(spec)['mechanical_process']}+"
                                                     f"{workflow(spec)['electronics_mode']}")
    # each stage is briefed against the spec as it stood before its own fields arrived,
    # so the contract check sees the preset write only the stage's fields
    stage1 = {k: spec[k] for k in ("meta", "requirements", "assumptions", "intake", "gates", "change_requests") if k in spec}
    write_spec(project, blank_spec(spec["meta"]["name"], *workflow(spec).values()))
    for sid, content in (("1", stage1), ("2", spec)):
        st.start(sid, read_spec(project), fresh=True)
        st.log(sid, "preset", preset=args.preset)
        write_spec(project, content)
        if sid == "2":   # the concept is generated from the preset's architecture, as the architect would
            from generators import concept_docs
            from generators.common import write
            write(project, concept_docs.generate(content))
        st.save()
        if do_check(project, st, sid) != PASS:
            print(f"preset {args.preset}: stage {sid} did not pass its gates; fix it and run check --stage {sid}")
            return FAIL
    print(f"created {project} from preset {args.preset}")
    print_next(st, read_spec(project))
    return PASS


def cmd_status(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    st, spec = RunState(project), read_spec(project)
    if args.json:
        print(json.dumps({"stages": st.statuses(spec), "next": st.next_actions(spec), "cost_usd": st.total_cost()}, indent=2))
    else:
        print_status(project, st, spec)
    return PASS


def cmd_brief(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    st = RunState(project)
    out = do_brief(project, st, load_workflows(Path(args.workflows)), args.stage)
    if args.print:
        print(out.read_text())
    else:
        print(f"wrote {out}\nhand it to the stage agent, then: python -m orchestrator check --project {project} --stage {args.stage}")
    return PASS


def cmd_check(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    st = RunState(project)
    code = do_check(project, st, args.stage, args.external, args.offline, Path(args.workflows))
    with contextlib.suppress(UsageError):  # a broken spec was just recorded as the failure
        print_next(st, read_spec(project))
    return code


def concept_problems(project: Path, spec: dict) -> list[str]:
    from generators import concept_docs
    from generators.common import compare
    try:
        states = compare(project, concept_docs.generate(spec))
    except SpecError as e:
        return [str(e)]
    return [f"{rel} is {state}" for rel, state in states.items() if state != "current"]


def cmd_approve(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    st, spec = RunState(project), read_spec(project)
    require_status(st, spec, "3", ("awaiting_approval",), "approve")
    problems = concept_problems(project, spec)
    if problems:
        raise UsageError("read the concept before approving it, and it must match the spec: " + "; ".join(problems)
                         + ". Run `python -m generators.concept_docs --spec design/design_spec.json`")
    st.passed("3", spec, verdict="APPROVED", by="user", note=args.note)
    spec.setdefault("gates", []).append({"stage": "3", "check": "concept_approval", "passed": True, "log": args.note})
    write_spec(project, spec)
    append_gate_log(project, {"time": now(), "stage": "3", "gate": "concept_approval", "source": "user",
                              "status": PASS, "verdict": "APPROVED", "evidence": args.note,
                              "workflow": workflow(spec)})
    st.save()
    print("stage 3: APPROVED")
    print_next(st, spec)
    return PASS


def unanswered(spec: dict) -> list[dict]:
    return [q for q in (spec.get("intake") or {}).get("questions") or [] if q.get("answer") in (None, "")]


def cmd_answer(args: argparse.Namespace) -> int:
    """The user answers intake's questions: one round (R13), then intake runs again with the answers."""
    project = Path(args.project).resolve()
    st, spec = RunState(project), read_spec(project)
    qs = (spec.get("intake") or {}).get("questions") or []
    if not qs:
        raise UsageError("intake has asked no questions yet: run stage 1 first")
    if args.question is None and not args.accept_recommended:
        for q in qs:
            state = f"answered ({q.get('answered_by', 'user')}): {q['answer']}" if q.get("answer") not in (None, "") else "UNANSWERED"
            print(f"{q['id']} [{q.get('topic', '')}] {q.get('question', '')}\n    why: {q.get('why', '')}\n"
                  f"    recommended: {q.get('recommended', '')}\n    {state}")
        return PASS
    if args.question is not None:
        q = next((q for q in qs if q.get("id") == args.question), None)
        if q is None:
            raise UsageError(f"no question {args.question}; questions: {', '.join(x['id'] for x in qs)}")
        if not args.text:
            raise UsageError("give the answer: answer Q1 \"your answer\"")
        q.update(answer=args.text, answered_by="user")
        st.log("1", "answered", question=q["id"], answer=args.text)
    if args.accept_recommended:
        for q in unanswered(spec):
            q.update(answer=q.get("recommended", ""), answered_by="recommendation")
            st.log("1", "answered", question=q["id"], answer=q["answer"], by="recommendation")
    write_spec(project, spec)
    st.save()
    left = unanswered(spec)
    if left:
        print(f"{len(left)} question(s) still open: {', '.join(q['id'] for q in left)}")
    else:
        print("every question is answered: brief stage 1 again so intake finishes with your answers")
    print_next(st, spec)
    return PASS


def cmd_change(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    st, spec = RunState(project), read_spec(project)
    require_status(st, spec, "3", ("awaiting_approval",), "ask for changes at")
    if args.to not in ("1", "2"):
        raise UsageError("--to is 1 (requirements) or 2 (architecture)")
    st.reopen(args.to, f"The user reviewed the concept and asked for changes:\n{args.note}", by="user", spec=spec)
    spec.setdefault("gates", []).append({"stage": "3", "check": "concept_approval", "passed": False, "log": args.note})
    write_spec(project, spec)
    st.save()
    print(f"stage {args.to} reopened with the user's changes")
    print_next(st, spec)
    return PASS


def cmd_set_workflow(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    st, spec = RunState(project), read_spec(project)
    before = st.statuses(spec)
    wf = spec.setdefault("meta", {}).setdefault("workflow", dict(workflow(spec)))
    if args.mechanical:
        wf["mechanical_process"] = args.mechanical
    if args.electronics:
        wf["electronics_mode"] = args.electronics
    write_spec(project, spec)
    st.log("0", "workflow_changed", by="user", workflow=dict(wf))
    st.save()
    after = st.statuses(spec)
    redo = [s for s in pipeline.ORDER if before[s] == "passed" and after[s] != "passed"]
    print(f"workflow: {wf['mechanical_process']} + {wf['electronics_mode']}")
    if redo:
        print(f"must run again: stages {', '.join(redo)}")
    print_next(st, spec)
    return PASS


def cmd_cr(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    st, spec = RunState(project), read_spec(project)
    crs = spec.setdefault("change_requests", [])
    if args.action == "list":
        if not crs:
            print("no change requests")
        for i, c in enumerate(crs):
            print(f"#{i} [{c.get('status')}] {c.get('field')} -> {json.dumps(c.get('proposed'))} "
                  f"from stage {c.get('from', '?')}, owner stage {pipeline.owner_of(c.get('field', '')) or '?'}: "
                  f"{c.get('reason', '')}" + (f"  ({c['resolution']})" if c.get("resolution") else ""))
        return PASS
    if args.number is None or not (0 <= args.number < len(crs)):
        raise UsageError(f"give a change request number from 0 to {len(crs) - 1}")
    if not args.note:
        raise UsageError("give the reason with --note")
    c = crs[args.number]
    if c.get("status") != "open":
        raise UsageError(f"change request #{args.number} is {c.get('status')}, not open")
    if args.action == "reject":
        c.update(status="rejected", resolution=args.note)
        st.log("0", "change_request_rejected", number=args.number, field=c.get("field"), note=args.note)
    else:
        owner = pipeline.owner_of(c.get("field", ""))
        if not owner:
            raise UsageError(f"no stage owns {c.get('field')!r}; reject it or fix the field path")
        c.update(status="accepted", resolution=args.note)
        st.reopen(owner, f"Accepted change request #{args.number}: set {c.get('field')} to "
                         f"{json.dumps(c.get('proposed'))} ({c.get('reason', '')}). {args.note}", by="orchestrator", spec=spec)
        print(f"stage {owner} reopened to make the change; stages after it re-run if what they depend on changes")
    write_spec(project, spec)
    st.save()
    print_next(st, spec)
    return PASS


def cmd_confirm(args: argparse.Namespace) -> int:
    """The user checked by hand what a gate could not (R14: recorded as theirs, never the tool's)."""
    project = Path(args.project).resolve()
    st, spec = RunState(project), read_spec(project)
    require_status(st, spec, args.stage, ("unproven",), "confirm a gate of")
    rec = st.record(args.stage)
    if args.gate not in (rec.get("feedback") or ""):
        raise UsageError(f"gate {args.gate!r} is not in stage {args.stage}'s last check")
    rec.setdefault("confirmations", {})[args.gate] = args.note
    st.log(args.stage, "confirmed_by_user", gate=args.gate, note=args.note)
    st.save()
    print(f"recorded: you checked {args.gate} by hand. Run check --stage {args.stage}: it passes only if every "
          "other gate does, and a FAILED gate stays failed.")
    return PASS


def cmd_reset(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    st, spec = RunState(project), read_spec(project)
    require_status(st, spec, args.stage, ("needs_user", "repair", "unproven", "running"), "reset")
    st.reset(args.stage, spec)
    st.save()
    print_next(st, spec)
    return PASS


def cmd_run(args: argparse.Namespace) -> int:
    from orchestrator import agent_sdk

    try:
        import claude_agent_sdk  # noqa: F401  (check before any stage is marked running)
    except ImportError as e:
        raise UsageError("`run` needs the Claude Agent SDK: pip install claude-agent-sdk. Without it, use "
                         "brief and check and run each stage's agent yourself.") from e
    project = Path(args.project).resolve()
    wf_file = load_workflows(Path(args.workflows))
    st = RunState(project)
    worst = PASS
    while True:
        spec = read_spec(project)
        statuses = st.statuses(spec)
        if args.until and statuses.get(args.until) == "passed":
            print(f"stage {args.until} passed: stopping as asked")
            break
        acts = st.next_actions(spec)
        stop = [(s, a) for s, a in acts if a in ("approve", "user")]
        pending = [s for s, a in acts if a == "check"]
        todo = [s for s, a in acts if a == "brief"]
        if "1" in pending:
            if unanswered(spec):
                print("intake is waiting for your answers: python -m orchestrator answer --project "
                      f"{project} (to list them), then run again")
                worst = UNDECIDED
                break
            pending.remove("1")
            todo.insert(0, "1")   # answered: intake runs again to finish with the answers
        if pending:
            print(f"stages {', '.join(pending)} are waiting for `check` (external results?): stopping")
            worst = UNDECIDED
            break
        if not todo:
            for s, a in stop:
                print(f"stage {s} needs a person: " + ("approve or change the concept" if a == "approve"
                                                       else "it failed 3 checks"))
            if not stop:
                print("every stage passed" if all(v == "passed" for v in statuses.values()) else "nothing can move")
            break
        batch = todo if args.parallel else todo[:1]
        for sid in batch:
            do_brief(project, st, wf_file, sid, headless=True)
            print(f"stage {sid}: agent running")

        async def go() -> list:
            jobs = []
            for sid in batch:
                text = (project / "design" / "briefs" / f"{sid}.md").read_text()
                kc = briefs.kicad_config(wf_file, read_spec(project), sid)
                jobs.append(agent_sdk.run_stage(project, sid, text, kc, args.model, args.max_turns))
            return await asyncio.gather(*jobs, return_exceptions=True)

        results = asyncio.run(go())
        for sid, res in zip(batch, results):
            if isinstance(res, agent_sdk.RunnerError):
                raise UsageError(str(res))
            if isinstance(res, BaseException):
                st.log(sid, "agent_error", error=repr(res))
                st.save()
                raise res
            st.log(sid, "agent_finished", cost_usd=res.get("cost_usd"), turns=res.get("turns"),
                   subtype=res.get("subtype"), is_error=res.get("is_error"))
            st.save()
            print(f"stage {sid}: agent finished ({res.get('subtype')}, {res.get('turns')} turns, ${res.get('cost_usd')})")
            code = do_check(project, st, sid, offline=args.offline, workflows=Path(args.workflows))
            if code == UNDECIDED:
                worst = UNDECIDED
    print_status(project, st, read_spec(project))
    return worst


# --------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="python -m orchestrator", description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)

    def project_cmd(name: str, help_: str) -> argparse.ArgumentParser:
        p = sub.add_parser(name, help=help_)
        p.add_argument("--project", required=True, help="the project folder (holds design/)")
        p.add_argument("--workflows", default=str(DEFAULT_WORKFLOWS), help=argparse.SUPPRESS)
        return p

    p = sub.add_parser("init", help="start a project")
    p.add_argument("dir")
    p.add_argument("--idea", help="the idea in plain language")
    p.add_argument("--idea-file")
    p.add_argument("--preset", help="start from a fixed architecture in presets/ (stages 1-2 done)")
    p.add_argument("--name")
    p.add_argument("--mechanical", choices=MECH_PROCESSES, default="fdm")
    p.add_argument("--electronics", choices=ELEC_MODES, default="modules")
    p.set_defaults(fn=cmd_init)

    p = project_cmd("status", "show every stage")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_status)

    p = project_cmd("brief", "write a stage's brief and mark it running")
    p.add_argument("--stage", required=True, choices=pipeline.ORDER)
    p.add_argument("--print", action="store_true", help="print the brief")
    p.set_defaults(fn=cmd_brief)

    p = project_cmd("check", "run a stage's gates and record the result")
    p.add_argument("--stage", required=True, choices=pipeline.ORDER)
    p.add_argument("--external", action="append", default=[], metavar="ID=EXIT[:LOG]")
    p.add_argument("--offline", action="store_true")
    p.set_defaults(fn=cmd_check)

    p = project_cmd("approve", "approve the concept (stage 3)")
    p.add_argument("--note", required=True, help="what the user approved, in their words")
    p.set_defaults(fn=cmd_approve)

    p = project_cmd("answer", "answer intake's questions (no arguments: list them)")
    p.add_argument("question", nargs="?", help="the question id, e.g. Q1")
    p.add_argument("text", nargs="?", help="your answer")
    p.add_argument("--accept-recommended", action="store_true", help="take the recommendation for every open question")
    p.set_defaults(fn=cmd_answer)

    p = project_cmd("change", "ask for changes at concept approval")
    p.add_argument("--note", required=True)
    p.add_argument("--to", default="2", help="the stage to reopen: 1 or 2 (default 2)")
    p.set_defaults(fn=cmd_change)

    p = project_cmd("set-workflow", "change the workflow; stages that depend on it run again")
    p.add_argument("--mechanical", choices=MECH_PROCESSES)
    p.add_argument("--electronics", choices=ELEC_MODES)
    p.set_defaults(fn=cmd_set_workflow)

    p = project_cmd("cr", "list or resolve change requests")
    p.add_argument("action", choices=["list", "accept", "reject"])
    p.add_argument("number", nargs="?", type=int)
    p.add_argument("--note")
    p.set_defaults(fn=cmd_cr)

    p = project_cmd("confirm", "record that you checked a NOT CHECKED gate by hand")
    p.add_argument("--stage", required=True, choices=pipeline.ORDER)
    p.add_argument("--gate", required=True, help="the gate id, e.g. modules_real")
    p.add_argument("--note", required=True, help="what you checked, e.g. 'robu.in listings open, all in stock, 22 Dec'")
    p.set_defaults(fn=cmd_confirm)

    p = project_cmd("reset", "allow more attempts at a stage")
    p.add_argument("--stage", required=True, choices=pipeline.ORDER)
    p.set_defaults(fn=cmd_reset)

    p = project_cmd("run", "optional: run stage agents with the Claude Agent SDK")
    p.add_argument("--until", choices=pipeline.ORDER, help="stop once this stage passes")
    p.add_argument("--parallel", action="store_true", help="run 4a, 4b and 4c at the same time")
    p.add_argument("--model", default="claude-opus-5-6")
    p.add_argument("--max-turns", type=int, default=200)
    p.add_argument("--offline", action="store_true")
    p.set_defaults(fn=cmd_run)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except (UsageError, SpecError, KeyError) as e:
        print(f"orchestrator: {e.args[0] if e.args else e}", file=sys.stderr)
        return USAGE
