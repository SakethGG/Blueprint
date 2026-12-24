"""Shared pieces of the generators.

A generator turns the spec into project files that must never drift from it:
the mechanical interfaces module (MECH-3), the firmware pin header, the
harness list and wiring diagram. Agents run them instead of retyping numbers;
gates run them with check=True to prove the files are current.

    python -m generators.<name> --spec <project>/design/design_spec.json [--check]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Callable

from gates.common import SpecError, load_spec, project_dir_for, reading

Outputs = dict[str, str]  # project-relative path -> content
Generator = Callable[[dict], Outputs]


def compare(project: Path, outputs: Outputs) -> dict[str, str]:
    """path -> 'current', 'stale' or 'missing'."""
    out = {}
    for rel, content in outputs.items():
        f = project / rel
        if not f.exists():
            out[rel] = "missing"
        else:
            out[rel] = "current" if f.read_text() == content else "stale"
    return out


def write(project: Path, outputs: Outputs) -> list[str]:
    written = []
    for rel, content in outputs.items():
        f = project / rel
        if f.exists() and f.read_text() == content:
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(content)
        written.append(rel)
    return written


def main(gen: Generator, name: str, doc: str, argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog=f"python -m generators.{name}", description=doc.split("\n\n")[0])
    ap.add_argument("--spec", required=True)
    ap.add_argument("--project", help="project root (default: the folder above design/)")
    ap.add_argument("--check", action="store_true", help="write nothing; exit 1 if a file is missing or out of date")
    args = ap.parse_args(argv)
    try:
        spec = load_spec(args.spec)
        outputs = reading(spec, lambda: gen(spec))
    except SpecError as e:
        print(f"generators.{name}: {e}", file=sys.stderr)
        return 2
    project = Path(args.project).resolve() if args.project else project_dir_for(args.spec)
    if args.check:
        states = compare(project, outputs)
        for rel, state in states.items():
            print(f"{state:<8} {rel}")
        return 0 if all(s == "current" for s in states.values()) else 1
    written = write(project, outputs)
    for rel in outputs:
        print(f"{'wrote' if rel in written else 'current':<8} {rel}")
    return 0
