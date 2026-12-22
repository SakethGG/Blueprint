"""Write mechanical/src/fit_check.py: the assembly with every module's bodies and access space (stage 6).

The fit check places each module's bodies (board, parts, the wiring under its
headers) and access boxes (a plug's path, a display's view) from
interfaces.py next to the case assembly. `cad model interference` on it then
finds a board that collides with the case or sits closer than its clearance
(bodies with `grow`), modules that collide with each other, and an opening
the case blocks. Labels: `<module>.<body>` and `access.<module>.<name>`.
"""
from __future__ import annotations

import sys
from pathlib import Path

from gates.common import SpecError
from generators.common import Outputs, main

NAME = "fit_check_py"
PATH = "mechanical/src/fit_check.py"

TEMPLATE = '''"""Fit check: the case assembly with every module's bodies and access space. Generated: do not edit.

Made by `python -m generators.fit_check_py --spec design/design_spec.json` from
spec.mechanical.assembly; the numbers come from interfaces.py. Labels:
<module>.<body> for what a module occupies, access.<module>.<name> for space
that must stay clear of the case.
"""
import build123d as bd
from cad import model

from {module} import {function}
from interfaces import MODULES

# colours for the guide's renders: boards green, parts dark, glass black, wiring amber, access red
COLOURS = {{"pcb": "#1e6b3a", "components": "#3a3a3a", "glass": "#101820"}}


def _colour(name, access):
    if access:
        return "#e63946"
    if name.startswith("header_wiring"):
        return "#d4a017"
    return COLOURS.get(name, "#5a7d9a")


def _box(module, box, label, access=False):
    p, (ox, oy) = module["placement"], module["outline"]
    grow = box.get("grow", 0.0)
    w, d, h = box["w"] + 2 * grow, box["d"] + 2 * grow, box["z1"] - box["z0"]
    cx, cy = box["x"] + box["w"] / 2 - ox / 2, box["y"] + box["d"] / 2 - oy / 2   # from the module's centre
    solid = bd.Box(w, d, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    placed = (bd.Pos(p["x"], p["y"], p["z"] + box["z0"]) * bd.Rot(0, 0, p.get("rot_deg", 0.0))
              * bd.Pos(cx, cy, 0) * solid)
    placed.label = label
    placed.color = _colour(box["name"], access)
    return placed


@model
def fit_check():
    children = [{function}().shape]
    for mid, module in sorted(MODULES.items()):
        for box in module.get("bodies", []):
            children.append(_box(module, box, f"{{mid}}.{{box['name']}}"))
        for box in module.get("access", []):
            children.append(_box(module, box, f"access.{{mid}}.{{box['name']}}", access=True))
    return bd.Compound(children=children, label="fit_check")


if __name__ == "__main__":
    fit_check()
'''


def generate(spec: dict) -> Outputs:
    script = (spec.get("mechanical") or {}).get("assembly")
    if not script:
        raise SpecError("mechanical.assembly is not set: the fit check needs the assembly script")
    stem = Path(script).stem
    if Path(script).parent != Path(PATH).parent:
        raise SpecError(f"the assembly script must be in mechanical/src/ next to fit_check.py, not {script}")
    return {PATH: TEMPLATE.format(module=stem, function=stem)}


if __name__ == "__main__":
    sys.exit(main(generate, NAME, __doc__))
