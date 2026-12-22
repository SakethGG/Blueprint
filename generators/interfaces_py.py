"""Write mechanical/src/interfaces.py: the spec's interfaces as Python constants (MECH-3).

Part scripts import their numbers from here (module outlines, holes, where
each module sits, the board outline and connectors) instead of retyping them.
When the spec changes, run this again and rebuild.
"""
from __future__ import annotations

import pprint
import sys

from gates.common import workflow
from generators.common import Outputs, main

NAME = "interfaces_py"
PATH = "mechanical/src/interfaces.py"


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else v


def _holes(holes) -> list[dict]:
    return [{"x": _num(h.get("x", 0)), "y": _num(h.get("y", 0)), "d": _num(h.get("d", 0))} for h in holes or []]


def _box(b: dict) -> dict:
    return {k: (_num(v) if k != "name" else v) for k, v in sorted(b.items())}


def generate(spec: dict) -> Outputs:
    iface = spec.get("interfaces") or {}
    wf = workflow(spec)
    modules = {}
    for m in (spec.get("wiring") or {}).get("modules") or []:
        if wf["electronics_mode"] != "modules":
            break
        outline = m.get("outline_mm") or []
        modules[m["id"]] = {
            "name": m.get("name", ""),
            "outline": tuple(_num(v) for v in outline),
            "holes": _holes(m.get("holes")),
            "placement": {k: _num(v) for k, v in sorted(((iface.get("placements") or {}).get(m["id"]) or {}).items())},
            "bodies": [_box(b) for b in m.get("bodies") or []],
            "access": [_box(b) for b in m.get("access") or []],
        }
    board = None
    if wf["electronics_mode"] == "custom_pcb" and iface.get("board_outline_mm"):
        o = iface["board_outline_mm"]
        board = {
            "w": _num(o.get("w", 0)), "h": _num(o.get("h", 0)), "thickness": _num(o.get("thickness", 1.6)),
            "holes": _holes(iface.get("mounting_holes")),
            "connectors": [{"ref": c.get("ref"), "type": c.get("type", ""), "edge": c.get("edge"),
                            "pos_mm": _num(c.get("pos_mm", 0))} for c in iface.get("connectors") or []],
        }
    enc = iface.get("enclosure_mm") or {}
    max_size = (spec.get("requirements") or {}).get("constraints", {}).get("max_size_mm") or []

    def block(name: str, value, comment: str) -> str:
        return f"# {comment}\n{name} = {pprint.pformat(value, width=100, sort_dicts=True)}\n"

    text = (
        '"""Interfaces from design/design_spec.json. Generated: do not edit.\n\n'
        "Change the spec and run `python -m generators.interfaces_py --spec design/design_spec.json`\n"
        '(MECH-3). Lengths in mm.\n"""\n\n'
        + block("WORKFLOW", dict(sorted(wf.items())), "the project's workflow") + "\n"
        + block("ENCLOSURE", {k: _num(enc[k]) for k in sorted(enc)} or None,
                "outer size of the closed enclosure (interfaces.enclosure_mm)") + "\n"
        + block("MAX_SIZE", tuple(_num(v) for v in max_size) or None, "requirements.constraints.max_size_mm") + "\n"
        + block("MODULES", modules,
                "modules mode: outline (x, y), holes from the module's bottom-left corner, and its placement:\n"
                "# x, y of the module's centre from the enclosure's centre, z its underside above the\n"
                "# enclosure's outer bottom, rot_deg about z") + "\n"
        + block("BOARD", board, "custom PCB: outline, mounting holes, edge connectors (from the outline's bottom-left)") + "\n"
        + block("KEEPOUTS", iface.get("keepouts") or [], "interfaces.keepouts")
    )
    return {PATH: text}


if __name__ == "__main__":
    sys.exit(main(generate, NAME, __doc__))
