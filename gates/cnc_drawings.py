"""Stage 4b gate (CNC): every machined part has a complete drawing.

For each part whose process is cnc (its own, or the workflow default): a PDF
at part.drawing (default mechanical/drawings/<id>.pdf) whose text names the
part's material (CNC-11), its finish (CNC-13), a general tolerance (CNC-12)
and every thread callout in part.threads (CNC-8).

Text comes from pdftotext (poppler). Without it the drawings exist but are
NOT CHECKED.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

from gates.common import GateResult, main, part_process

NAME = "cnc_drawings"
TOLERANCE_WORDS = ("iso 2768", "general tolerance", "tolerance")


def pdf_text(path: Path) -> str | None:
    exe = shutil.which("pdftotext")
    if not exe:
        return None
    out = subprocess.run([exe, "-layout", str(path), "-"], capture_output=True, text=True, timeout=60)
    return out.stdout if out.returncode == 0 else None


def _squash(s: str) -> str:
    """Lower case, '×' as 'x', no spaces: 'M3 × 0.5' -> 'm3x0.5'."""
    return re.sub(r"\s+", "", s.lower().replace("×", "x"))


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    parts = [p for p in (spec.get("mechanical") or {}).get("parts") or [] if part_process(spec, p) == "cnc"]
    if not parts:
        r.info("CNC", "no CNC parts in this design")
        return r

    for part in parts:
        pid = part.get("id") or "?"
        where = f"part {pid}"
        r.checked += 1
        for key, rule in (("material", "CNC-11"), ("finish", "CNC-13")):
            if not part.get(key):
                r.error(rule, f"{pid}: no {key} in the spec", where)
        drawing = project / (part.get("drawing") or f"mechanical/drawings/{pid}.pdf")
        if not drawing.exists():
            r.error("CNC", f"{pid}: drawing not found at {drawing.relative_to(project) if drawing.is_relative_to(project) else drawing}", where)
            continue
        text = pdf_text(drawing)
        if text is None:
            r.unverified("CNC", f"{pid}: cannot read the drawing's text (is pdftotext installed?)", where)
            continue
        low, flat = text.lower(), _squash(text)
        if part.get("material") and _squash(part["material"]) not in flat:
            r.error("CNC-11", f"{pid}: the drawing does not name its material {part['material']!r}", where)
        if part.get("finish") and _squash(part["finish"]) not in flat:
            r.error("CNC-13", f"{pid}: the drawing does not name its finish {part['finish']!r}", where)
        if not any(w in low for w in TOLERANCE_WORDS):
            r.error("CNC-12", f"{pid}: the drawing gives no general tolerance (e.g. ISO 2768-m)", where)
        for thread in part.get("threads") or []:
            if _squash(thread) not in flat:
                r.error("CNC-8", f"{pid}: thread callout {thread!r} is not on the drawing", where)
    return r


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
