"""Fit check: the case assembly with every module's bodies and access space. Generated: do not edit.

Made by `python -m generators.fit_check_py --spec design/design_spec.json` from
spec.mechanical.assembly; the numbers come from interfaces.py. Labels:
<module>.<body> for what a module occupies, access.<module>.<name> for space
that must stay clear of the case.
"""
import build123d as bd
from cad import model

from assembly import assembly
from interfaces import MODULES


def _box(module, box, label):
    p, (ox, oy) = module["placement"], module["outline"]
    grow = box.get("grow", 0.0)
    w, d, h = box["w"] + 2 * grow, box["d"] + 2 * grow, box["z1"] - box["z0"]
    cx, cy = box["x"] + box["w"] / 2 - ox / 2, box["y"] + box["d"] / 2 - oy / 2   # from the module's centre
    solid = bd.Box(w, d, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    placed = (bd.Pos(p["x"], p["y"], p["z"] + box["z0"]) * bd.Rot(0, 0, p.get("rot_deg", 0.0))
              * bd.Pos(cx, cy, 0) * solid)
    placed.label = label
    return placed


@model
def fit_check():
    children = [assembly().shape]
    for mid, module in sorted(MODULES.items()):
        for box in module.get("bodies", []):
            children.append(_box(module, box, f"{mid}.{box['name']}"))
        for box in module.get("access", []):
            children.append(_box(module, box, f"access.{mid}.{box['name']}"))
    return bd.Compound(children=children, label="fit_check")


if __name__ == "__main__":
    fit_check()
