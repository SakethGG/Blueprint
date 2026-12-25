"""Pack the builder's kit: package/<name>-kit.zip (stage 9).

Holds what package_complete checks for, what the README links to or shows, and
the gate log as evidence. Leaves out build output and the orchestrator's
working files (logs/, .pio/, briefs, handover files), and the board tools'
backups.

    python -m generators.kit_zip --spec design/design_spec.json
"""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

from gates.common import SpecError, load_spec, project_dir_for
from gates.package_complete import expected, readme_files

NAME = "kit_zip"
SKIP_PARTS = {".pio", "__pycache__", "logs", "package", "briefs", "external"}
EXTRA = ["design/gate_log.json"]


def files(spec: dict, project: Path) -> list[Path]:
    out: list[Path] = []
    for rel in expected(spec) + EXTRA + readme_files(project):
        f = project / rel
        if f.is_dir():
            out += [p for p in sorted(f.rglob("*")) if p.is_file()]
        elif f.is_file():
            out.append(f)
    fw = project / ((spec.get("firmware") or {}).get("dir") or "firmware")
    out += [p for p in sorted(fw.rglob("*")) if p.is_file()]
    out += [p for p in sorted((project / "mechanical" / "src").glob("*.py"))]
    out += [p for p in sorted((project / "guide").rglob("*")) if p.is_file()]
    seen, kept = set(), []
    for p in out:
        rel = p.relative_to(project)
        if rel in seen or SKIP_PARTS & set(rel.parts) or any(part.endswith("-backups") for part in rel.parts):
            continue
        seen.add(rel)
        kept.append(p)
    return kept


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog=f"python -m generators.{NAME}", description=__doc__.split("\n\n")[0])
    ap.add_argument("--spec", required=True)
    ap.add_argument("--project")
    args = ap.parse_args(argv)
    try:
        spec = load_spec(args.spec)
        project = Path(args.project).resolve() if args.project else project_dir_for(args.spec)
        name = (spec.get("meta") or {}).get("name") or project.name
        out = project / "package" / f"{name}-kit.zip"
        out.parent.mkdir(exist_ok=True)
        kept = files(spec, project)
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for p in kept:
                z.write(p, f"{name}/{p.relative_to(project)}")
    except SpecError as e:
        print(f"generators.{NAME}: {e}", file=sys.stderr)
        return 2
    print(f"wrote    {out.relative_to(project)} ({len(kept)} files, {out.stat().st_size / 1024:.0f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
