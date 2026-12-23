"""Run every gate a stage has under the project's workflow, and log the results.

    python -m gates.run --spec <project>/design/design_spec.json --stage 4a

Reads workflows/workflows.yaml, picks the gates for the stage from the shared
section, the mechanical process of each part and the electronics mode, runs
the `script:` gates, and appends one entry per gate to
<project>/design/gate_log.json.

Gates that are KiCAD-MCP-Server tools or `cad` commands are run by the stage
agent. It hands their results in with --external, the exit code and the
tool's own output as evidence (R14):

    --external fdm_dfm=0:logs/case_bottom_dfm.txt

A required external gate with no result keeps the stage NOT CHECKED.

A script gate that came back NOT CHECKED because something has to be looked at
by a person (a shop page that blocks automated checks) can be confirmed by
the user with --confirmed ID=NOTE. It never overrides a FAILED gate, and the
log records it as the user's check, not the tool's.

Exit code: the worst gate (1 FAILED over 3 NOT CHECKED over 0).
Needs PyYAML (pip install pyyaml); the gates themselves need only Python.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

from gates.common import (FAIL, PASS, UNDECIDED, USAGE, VERDICT, SpecError, domain, load_spec, part_process,
                          project_dir_for, workflow)

REPO = Path(__file__).resolve().parent.parent
DEFAULT_WORKFLOWS = REPO / "workflows" / "workflows.yaml"
OFFLINE_GATES = {"module_listings", "bom_complete"}  # gates that open URLs take --offline


def load_workflows(path: Path) -> dict:
    try:
        import yaml  # type: ignore
    except ImportError as e:
        raise SpecError("the gate runner needs PyYAML: pip install pyyaml") from e
    return yaml.safe_load(path.read_text())


def _stage_gates(section: dict | None, stage: str) -> list[dict]:
    if not section:
        return []
    for key, gates in section.items():
        if str(key) == stage:
            return list(gates or [])
    return []


def gates_for(wf_file: dict, spec: dict, stage: str) -> list[tuple[str, dict]]:
    """(source, gate) pairs for the stage, in pipeline order: every-stage, shared, mechanical, electronics, domain.

    The every-stage gates (the schema check) are added only to a stage that has
    gates of its own: a valid spec alone never makes a stage pass.
    """
    out = _own_gates(wf_file, spec, stage)
    if not out:
        return []
    every = ((wf_file.get("shared") or {}).get("every_stage") or {}).get("gates") or []
    seen: set[tuple] = set()
    unique = []
    for source, g in [("shared", g) for g in every] + out:
        key = (g.get("id"), g.get("script") or g.get("tool") or g.get("run"))
        if key not in seen:  # a gate both processes list (mech_interfaces) runs once
            seen.add(key)
            unique.append((source, g))
    return unique


def _own_gates(wf_file: dict, spec: dict, stage: str) -> list[tuple[str, dict]]:
    out: list[tuple[str, dict]] = []
    for key, sec in (wf_file.get("shared") or {}).items():
        if str(key) == stage:
            out += [("shared", g) for g in (sec or {}).get("gates") or []]

    wf = workflow(spec)
    processes = {wf["mechanical_process"]}
    processes |= {part_process(spec, p) for p in (spec.get("mechanical") or {}).get("parts") or []}
    for proc in sorted(processes):
        entry = (wf_file.get("mechanical_process") or {}).get(proc) or {}
        out += [(f"mechanical:{proc}", g) for g in _stage_gates(entry.get("gates"), stage)]

    mode = (wf_file.get("electronics_mode") or {}).get(wf["electronics_mode"]) or {}
    for key, sec in (mode.get("stages") or {}).items():
        if str(key) == stage:
            out += [(f"electronics:{wf['electronics_mode']}", g) for g in (sec or {}).get("gates") or []]

    dom = (wf_file.get("domains") or {}).get(domain(spec)) or {}
    for key, sec in (dom.get("stages") or {}).items():
        if str(key) == stage:
            out += [(f"domain:{domain(spec)}", g) for g in (sec or {}).get("gates") or []]
    return out


def run_script(script: str, spec_path: Path, project: Path, extra: list[str]) -> dict:
    module = script.removesuffix(".py").replace("/", ".")
    cmd = [sys.executable, "-m", module, "--spec", str(spec_path), "--project", str(project), "--json", *extra]
    proc = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)
    try:
        result = json.loads(proc.stdout)
    except json.JSONDecodeError:
        result = {"gate": module, "verdict": VERDICT[USAGE], "error": (proc.stderr or proc.stdout).strip()[-2000:]}
    result["status"] = proc.returncode
    return result


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m gates.run", description=__doc__.split("\n\n")[0])
    ap.add_argument("--spec", required=True)
    ap.add_argument("--stage", required=True, help="stage id: 1, 2, 4a, 4b, 4c, 5, 6, 7, 8, 9")
    ap.add_argument("--project", help="project root (default: the folder above design/)")
    ap.add_argument("--workflows", default=str(DEFAULT_WORKFLOWS))
    ap.add_argument("--log", help="gate log (default: <project>/design/gate_log.json)")
    ap.add_argument("--offline", action="store_true", help="pass --offline to gates that open URLs")
    ap.add_argument("--no-log", action="store_true", help="do not write the gate log")
    ap.add_argument("--external", action="append", default=[], metavar="ID=EXIT[:LOG]",
                    help="result of an external gate: its exit code and the file holding the tool's output")
    ap.add_argument("--confirmed", action="append", default=[], metavar="ID=NOTE",
                    help="the user checked a NOT CHECKED script gate by hand; never overrides FAILED")
    args = ap.parse_args(argv)

    spec_path = Path(args.spec).resolve()
    try:
        spec = load_spec(spec_path)
        wf_file = load_workflows(Path(args.workflows))
    except SpecError as e:
        print(f"gates.run: {e}", file=sys.stderr)
        return USAGE
    project = Path(args.project).resolve() if args.project else project_dir_for(spec_path)

    external: dict[str, tuple[int, str]] = {}
    for item in args.external:
        gid, _, rest = item.partition("=")
        code, _, log_file = rest.partition(":")
        if not gid or not code.lstrip("-").isdigit():
            print(f"gates.run: --external {item!r}: expected ID=EXIT[:LOG]", file=sys.stderr)
            return USAGE
        evidence = ""
        if log_file:
            try:
                evidence = Path(log_file).read_text(errors="replace")[-20000:]
            except OSError as e:
                print(f"gates.run: --external {gid}: cannot read {log_file}: {e}", file=sys.stderr)
                return USAGE
        external[gid] = (int(code), evidence)

    confirmed = dict(item.partition("=")[::2] for item in args.confirmed)
    selected = gates_for(wf_file, spec, args.stage)
    if not selected:
        print(f"stage {args.stage}: no gates for workflow {workflow(spec)}")
        return UNDECIDED

    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    entries, worst = [], PASS
    print(f"stage {args.stage} · workflow {workflow(spec)['mechanical_process']} + {workflow(spec)['electronics_mode']}")
    for source, gate in selected:
        gid = gate.get("id", "?")
        if gate.get("script"):
            extra = ["--offline"] if args.offline and Path(gate["script"]).stem in OFFLINE_GATES else []
            extra += [str(a) for a in gate.get("args") or []]  # per-gate arguments from workflows.yaml
            res = run_script(gate["script"], spec_path, project, extra)
            status = res["status"]
            confirmation = None
            if gid in confirmed:
                if status == UNDECIDED:
                    confirmation = confirmed[gid]
                    status = PASS
                else:
                    print(f"      note: {gid} is {VERDICT.get(status, status)}; a confirmation only settles NOT CHECKED")
            optional = bool(gate.get("optional"))
            if not optional:
                worst = max(worst, status, key=lambda s: {PASS: 0, UNDECIDED: 1, FAIL: 2, USAGE: 3}.get(s, 3))
            label = "CONFIRMED" if confirmation else VERDICT.get(status, status)
            print(f"  {label:<12} {gid:<18} {gate['script']}"
                  f"{'  (optional)' if optional else ''}  {res.get('errors', 0)} error(s), {res.get('warnings', 0)} warning(s)")
            for f in res.get("findings", []):
                if f["severity"] in ("error", "unverified"):
                    print(f"      {f['severity']}: {f['rule']} {f['message']}")
            if res.get("error"):
                print(f"      {res['error']}")
            entry = {"time": now, "stage": args.stage, "gate": gid, "source": source, "script": gate["script"],
                     "status": status, "verdict": "CONFIRMED BY USER" if confirmation else VERDICT.get(status, str(status)),
                     "pass_when": gate.get("pass"), "result": res}
            if confirmation:
                entry["confirmed_by_user"] = confirmation
            entries.append(entry)
        else:
            how = gate.get("tool") or gate.get("run") or "?"
            optional = bool(gate.get("optional"))
            entry = {"time": now, "stage": args.stage, "gate": gid, "source": source, "external": how,
                     "pass_when": gate.get("pass")}
            if gid in external:
                status, evidence = external[gid]
                if not evidence:
                    print(f"      warning: {gid} was handed in without the tool's output (R14)")
                entry.update(status=status, verdict=VERDICT.get(status, str(status)), evidence=evidence)
                label = VERDICT.get(status, str(status))
            else:
                status = UNDECIDED
                entry.update(status=None, verdict="PENDING")
                label = "PENDING"
            if not optional:
                worst = max(worst, status, key=lambda s: {PASS: 0, UNDECIDED: 1, FAIL: 2, USAGE: 3}.get(s, 3))
            print(f"  {label:<12} {gid:<18} {how}{'  (optional)' if optional else ''}")
            if gid not in external:
                print(f"      run by the stage agent; hand in with --external {gid}=EXIT:LOG  (pass when: {gate.get('pass')})")
            entries.append(entry)

    if not args.no_log:
        log = Path(args.log) if args.log else project / "design" / "gate_log.json"
        log.parent.mkdir(parents=True, exist_ok=True)
        existing = json.loads(log.read_text()) if log.exists() else []
        log.write_text(json.dumps(existing + entries, indent=2) + "\n")
        print(f"logged {len(entries)} gate(s) to {log}")
    print(f"stage {args.stage}: {VERDICT.get(worst, worst)}")
    return worst


if __name__ == "__main__":
    sys.exit(main())
