"""Stage 9 gate: the package holds everything the builder needs for this workflow.

The outputs workflows.yaml lists for each mechanical process in use and for
the electronics mode, plus what every kit has: the README with its known
limitations, the assembly guide, the BOM and shopping list, and the firmware
with its flashing guide. A folder must hold at least one file, and every file
of the project that the README links to or shows must exist. Needs PyYAML (for
workflows.yaml).
"""
from __future__ import annotations

import argparse
import os.path
import re
import sys
from pathlib import Path
from urllib.parse import unquote

from gates.common import GateResult, SpecError, main, part_process, workflow

NAME = "package_complete"
REPO = Path(__file__).resolve().parent.parent
ALWAYS = ["README.md", "guide/assembly_guide.md", "guide/assembly_guide.html", "sourcing/BOM.csv",
          "sourcing/shopping_list.md", "design/design_spec.json"]
README_SECTIONS = ["known limitations"]
LINK = re.compile(r"""\]\(\s*<?([^)\s>]+)|\b(?:src|href)=["']([^"']+)["']""")


def expected(spec: dict) -> list[str]:
    try:
        import yaml  # type: ignore
    except ImportError as e:
        raise SpecError("package_complete needs PyYAML to read workflows.yaml: pip install pyyaml") from e
    wf_file = yaml.safe_load((REPO / "workflows" / "workflows.yaml").read_text())
    wf = workflow(spec)
    out = list(ALWAYS)
    procs = {wf["mechanical_process"]} | {part_process(spec, p) for p in (spec.get("mechanical") or {}).get("parts") or []}
    for proc in sorted(procs):
        out += ((wf_file.get("mechanical_process") or {}).get(proc) or {}).get("outputs") or []
    out += ((wf_file.get("electronics_mode") or {}).get(wf["electronics_mode"]) or {}).get("outputs") or []
    fw_dir = (spec.get("firmware") or {}).get("dir") or "firmware"
    out += [f"{fw_dir}/platformio.ini", f"{fw_dir}/FLASHING.md"]
    return list(dict.fromkeys(out))


def readme_files(project: Path) -> list[str]:
    """The project's own files that README.md links to or shows, as project-relative paths."""
    readme, out = project / "README.md", []
    if not readme.is_file():
        return out
    for m in LINK.finditer(readme.read_text()):
        target = unquote((m.group(1) or m.group(2)).split("#")[0])
        if not target or re.match(r"[a-z][a-z0-9+.-]*:|/", target, re.I):   # a heading, or a web or mail address
            continue
        rel = os.path.normpath(target)
        if not rel.startswith(".."):                                        # Blueprint's own files aren't the kit's
            out.append(rel)
    return list(dict.fromkeys(out))


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    for rel in expected(spec):
        r.checked += 1
        f = project / rel
        if rel.endswith("/"):
            if not f.is_dir() or not any(p.is_file() for p in f.rglob("*")):
                r.error("PKG", f"{rel} is missing or empty", rel)
        elif not f.is_file():
            r.error("PKG", f"{rel} is missing", rel)
    readme = project / "README.md"
    if readme.is_file():
        headings = [h.strip().lower() for h in re.findall(r"^#+\s+(.+)$", readme.read_text(), re.M)]
        for section in README_SECTIONS:
            if not any(section in h for h in headings):
                r.error("PKG", f"README.md has no '{section.title()}' section", "README.md")
        for rel in readme_files(project):
            r.checked += 1
            if not (project / rel).exists():
                r.error("PKG", f"README.md links to {rel}, which isn't there", "README.md")
    return r


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
