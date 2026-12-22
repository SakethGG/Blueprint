"""Stage 4b gate: the assembly fits requirements.constraints.max_size_mm (MECH-14).

Builds spec.mechanical.assembly with `cad run` and compares the bounds it
reports with the size limit, in any orientation (both sorted). Needs `cad`
and its server; without them the gate is NOT CHECKED.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from gates import cad
from gates.common import GateResult, main

NAME = "mech_envelope"
TOL_MM = 0.01


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    script = (spec.get("mechanical") or {}).get("assembly")
    limit = ((spec.get("requirements") or {}).get("constraints") or {}).get("max_size_mm") or []
    if not script:
        r.error("MECH-14", "mechanical.assembly is not set: name the assembly script", "mechanical.assembly")
        return r
    if len(limit) != 3 or not all(isinstance(v, (int, float)) and v > 0 for v in limit):
        r.info("MECH-14", "requirements.constraints.max_size_mm is not set: no size limit to check")
        return r
    if not (project / script).exists():
        r.error("MECH-14", f"{script} does not exist", "mechanical.assembly")
        return r
    try:
        b = cad.build(script, project)
    except cad.CadUnavailable as e:
        r.unverified("MECH-14", str(e))
        return r
    except subprocess.TimeoutExpired:
        r.unverified("MECH-14", f"building {script} ran past {cad.BUILD_TIMEOUT} s")
        return r
    if b.exit != 0:
        r.error("MECH-14", f"{script} does not build:\n" + "\n".join(b.output.strip().splitlines()[-8:]))
        return r
    name = Path(script).stem
    size = b.bounds_for(name)
    if not size:
        r.unverified("MECH-14", f"{script} built, but cad reported no bounds for a model named {name!r}")
        return r
    r.checked = 1
    have, allowed = sorted(size), sorted(float(v) for v in limit)
    over = [f"{h:g} > {a:g}" for h, a in zip(have, allowed) if h > a + TOL_MM]
    dims = " × ".join(f"{v:g}" for v in size)
    if over:
        r.error("MECH-14", f"the assembly is {dims} mm, over the {' × '.join(f'{v:g}' for v in limit)} mm limit "
                           f"({', '.join(over)})", "mechanical.assembly")
    else:
        r.info("MECH-14", f"the assembly is {dims} mm, within {' × '.join(f'{v:g}' for v in limit)} mm")
    return r


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
