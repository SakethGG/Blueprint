"""Draw a render for every assembly step from the fit model (stage 8, GUIDE-6).

    python -m generators.guide_renders --spec design/design_spec.json [--check]

Each step shows what is built so far: every part and module added by it and
the steps before, the rest hidden. A step's `show.hide` leaves more out (an
open lid), `show.isolate` draws only what it names (a part on the bench),
`show.camera` and `show.exploded` set the view. Names are part ids, module
ids, or raw refs of the fit model. Access boxes and the wiring blocks are
never drawn.

Renders go to guide/renders/<step>.png with a manifest of what each was drawn
from; --check compares the manifest with the spec and the part scripts
without running cad. Needs `cad` and its server to draw.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from gates import cad
from gates.common import SpecError, load_spec, project_dir_for, workflow
from generators import fit_check_py

NAME = "guide_renders"
DIR = "guide/renders"
MANIFEST = f"{DIR}/manifest.json"
SIZE = (800, 600)


def modules_in_model(spec: dict) -> list[dict]:
    """The modules the fit model holds: none when the electronics are a custom board."""
    if workflow(spec)["electronics_mode"] != "modules":
        return []
    return [m for m in (spec.get("wiring") or {}).get("modules") or [] if m.get("id")]


def always_hidden(spec: dict) -> list[str]:
    """Access boxes and wiring blocks, where the model has them: cad refuses a pattern that matches nothing."""
    modules = modules_in_model(spec)
    out = ["access.*"] if any(m.get("access") for m in modules) else []
    if any("header_wiring" in b.get("name", "") for m in modules for b in m.get("bodies") or []):
        out.append("*header_wiring*")
    return out


def refs_for(name: str, spec: dict) -> list[str]:
    parts = {p.get("id") for p in (spec.get("mechanical") or {}).get("parts") or []}
    modules = {m["id"] for m in modules_in_model(spec)}
    if name in parts:
        return [f"assembly/{name}"]
    if name in modules:
        return [f"{name}.*"]
    return [name]


def plan(spec: dict) -> dict[str, dict]:
    """step id -> {"display": ..., "camera": ...}, from the spec alone."""
    parts = [p["id"] for p in (spec.get("mechanical") or {}).get("parts") or [] if p.get("id")]
    modules = [m["id"] for m in modules_in_model(spec)]
    never = always_hidden(spec)
    added: set[str] = set()
    out: dict[str, dict] = {}
    for step in (spec.get("assembly") or {}).get("steps") or []:
        added |= set(step.get("adds") or [])
        show = step.get("show") or {}
        hidden = list(never)
        isolate = show.get("isolate") or []
        for name in parts + modules:
            if name not in added and name not in isolate:   # on the bench: drawn even before it goes in
                hidden += refs_for(name, spec)
        for name in show.get("hide") or []:
            hidden += refs_for(name, spec)
        display: dict = {"mode": "shaded", "hidden": sorted(set(hidden))}
        if show.get("isolate"):
            display["isolated"] = sorted({r for n in show["isolate"] for r in refs_for(n, spec)})
        if show.get("exploded"):
            display["exploded"] = {"enabled": True, "amount": show["exploded"]}
        out[step["id"]] = {"display": display, "camera": show.get("camera", "iso")}
    return out


def inputs_digest(project: Path) -> str:
    """A hash of every part script: a change to any of them means the renders are out of date."""
    h = hashlib.sha256()
    for f in sorted((project / "mechanical" / "src").glob("*.py")):
        h.update(f.name.encode() + b"\0" + f.read_bytes())
    return h.hexdigest()[:16]


def manifest(spec: dict, project: Path) -> dict:
    return {"inputs": inputs_digest(project), "size": list(SIZE), "steps": plan(spec)}


def check(spec: dict, project: Path) -> list[str]:
    """Problems with the renders: missing, or drawn from something that has changed since."""
    want = manifest(spec, project)
    f = project / MANIFEST
    if not f.exists():
        return [f"{MANIFEST} is missing: run `python -m generators.guide_renders --spec design/design_spec.json`"]
    have = json.loads(f.read_text())
    problems = []
    if have.get("inputs") != want["inputs"]:
        problems.append("the part scripts changed since the renders were drawn")
    for sid, entry in want["steps"].items():
        if (have.get("steps") or {}).get(sid) != entry:
            problems.append(f"{sid}'s render was drawn for a different step")
        if not (project / DIR / f"{sid}.png").exists():
            problems.append(f"{DIR}/{sid}.png is missing")
    for sid in set(have.get("steps") or {}) - set(want["steps"]):
        problems.append(f"{sid} has a render but no step")
    return problems


def draw(spec: dict, project: Path) -> list[str]:
    b = cad.build(fit_check_py.PATH, project)
    if b.exit != 0:
        raise SpecError(f"{fit_check_py.PATH} does not build:\n" + "\n".join(b.output.strip().splitlines()[-8:]))
    model_id = b.model_for("fit_check")
    if not model_id:
        raise SpecError(f"{fit_check_py.PATH} built no model named fit_check")
    out_dir = project / DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("S*.png"):
        old.unlink()
    m = manifest(spec, project)
    written = []
    for sid, entry in m["steps"].items():
        png = out_dir / f"{sid}.png"
        proc = cad._run(["model", "snapshot", model_id, str(png), "--width", str(SIZE[0]), "--height", str(SIZE[1]),
                         "--display", json.dumps(entry["display"]), "--camera", entry["camera"]], project)
        if proc.returncode != 0 or not png.exists():
            raise SpecError(f"{sid}: cad model snapshot failed: {(proc.stderr or proc.stdout).strip()[-500:]}")
        written.append(str(png.relative_to(project)))
    (project / MANIFEST).write_text(json.dumps(m, indent=2) + "\n")
    return written


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog=f"python -m generators.{NAME}", description=__doc__.split("\n\n")[0])
    ap.add_argument("--spec", required=True)
    ap.add_argument("--project")
    ap.add_argument("--check", action="store_true", help="draw nothing; exit 1 if a render is missing or out of date")
    args = ap.parse_args(argv)
    try:
        spec = load_spec(args.spec)
        project = Path(args.project).resolve() if args.project else project_dir_for(args.spec)
        if args.check:
            problems = check(spec, project)
            for p in problems:
                print(f"stale    {p}")
            print("current  renders" if not problems else "")
            return 1 if problems else 0
        for rel in draw(spec, project):
            print(f"wrote    {rel}")
        return 0
    except (SpecError, cad.CadUnavailable) as e:
        print(f"generators.{NAME}: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
