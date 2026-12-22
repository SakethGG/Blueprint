"""Judge every part of one process with text-to-cad's manufacturing check.

Shared by fdm_dfm (stage 4b, printed parts) and cnc_dfm (stage 4b, machined
parts). For each part of the process: build its script with `cad run`, find
the model named like the part, and run `cad model dfm --json` with the part's
material and the builder's printer or the shop's tools. The check's own
status decides: ok passes, failed fails, not_checked is NOT CHECKED. Each
part's result is saved under logs/ as evidence.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from gates import cad
from gates.common import GateResult, part_process


def process_args(process: str, spec: dict, part: dict, project: Path) -> list[str]:
    mech = spec.get("mechanical") or {}
    args = ["--process", "printing", "--technology", "fdm"] if process == "fdm" else ["--process", "cnc", "--axes", "3"]
    material = cad.material_name(part.get("material"))
    if material:
        args += ["--material", material]
    if process == "fdm":
        if mech.get("printer"):
            args += ["--printer", str((project / mech["printer"]).resolve())]
        elif mech.get("build_volume_mm"):
            args += ["--build-volume", "x".join(f"{v:g}" for v in mech["build_volume_mm"])]
        if mech.get("nozzle_mm"):
            args += ["--nozzle", f"{mech['nozzle_mm']:g}"]
    elif mech.get("shop_tools_mm"):
        args += ["--tools", ",".join(f"{v:g}" for v in mech["shop_tools_mm"])]
    return args


def summarize(result: dict) -> str:
    lines = [result.get("summary") or result.get("error") or json.dumps(result)[:500]]
    for f in result.get("findings") or []:
        if f.get("severity") in ("error", "warning"):
            refs = f.get("refs") or []
            lines.append(f"{f['severity']}: {f.get('rule') or f.get('code')}: {f.get('message', '')}"
                         + (f" ({len(refs)} place(s))" if refs else ""))
    return "\n".join(lines)


def run_process(name: str, process: str, rule: str, spec: dict, project: Path) -> GateResult:
    r = GateResult(name)
    parts = [p for p in (spec.get("mechanical") or {}).get("parts") or [] if part_process(spec, p) == process]
    if not parts:
        r.info(rule, f"no {process} parts")
        return r
    for part in parts:
        pid = part.get("id", "?")
        where = f"mechanical.parts {pid}"
        script = part.get("script")
        if not script:
            r.error("MECH-1", f"{pid} has no script: every part is a build123d script in mechanical/src/", where)
            continue
        if not (project / script).exists():
            r.error("MECH-1", f"{pid}: {script} does not exist", where)
            continue
        if not cad.material_name(part.get("material")):
            r.warn(rule, f"{pid}: material {part.get('material')!r} unknown to the check; judged without one", where)
        try:
            b = cad.build(script, project)
            if b.exit != 0:
                tail = "\n".join(b.output.strip().splitlines()[-8:])
                r.error("MECH-1", f"{pid}: {script} does not build:\n{tail}", where)
                continue
            model_id = b.model_for(pid)
            if not model_id:
                r.error("MECH-4", f"{pid}: {script} built {sorted(b.models) or 'no model'}; name the part's model "
                                  f"function {pid!r}", where)
                continue
            code, result = cad.dfm(model_id, project, process_args(process, spec, part, project))
        except cad.CadUnavailable as e:
            r.unverified(rule, f"{pid}: {e}", where)
            continue
        except subprocess.TimeoutExpired:
            r.unverified(rule, f"{pid}: the check ran past {cad.BUILD_TIMEOUT} s", where)
            continue
        text = summarize(result)
        log = cad.save_log(project, f"4b_{name}_{pid}.txt", text + "\n")
        status = result.get("status")
        if status == "ok" and code == 0:
            r.checked += 1
            warnings = [f for f in result.get("findings") or [] if f.get("severity") == "warning"]
            if warnings:
                r.warn(rule, f"{pid}: OK with {len(warnings)} warning(s); see {log}", where)
        elif status == "failed":
            r.checked += 1
            failed = sorted({f.get("rule") or f.get("code") for f in result.get("findings") or []
                             if f.get("severity") == "error"})
            r.error(rule, f"{pid}: {', '.join(failed)}. {result.get('summary', '')} (details: {log})", where)
        elif status == "usage":
            r.error(rule, f"{pid}: the check refused the command: {result.get('error', '')}", where)
        else:
            r.unverified(rule, f"{pid}: NOT CHECKED ({result.get('reason', '?')}): {result.get('summary') or result.get('error', '')}", where)
    return r
