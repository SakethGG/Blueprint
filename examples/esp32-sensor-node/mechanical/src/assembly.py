"""The closed sensor-node case: the bottom with the lid flipped onto it.

Labels equal the part ids in the spec (MECH-4); this tree drives the assembly guide.
"""
import build123d as bd
from cad import model

from case_bottom import case_bottom
from case_top import case_top
from interfaces import ENCLOSURE


@model
def assembly():
    bottom = case_bottom().shape
    lid = bd.Pos(0, 0, ENCLOSURE["z"]) * bd.Rot(180, 0, 0) * case_top().shape
    bottom.label, lid.label = "case_bottom", "case_top"
    return bd.Compound(children=[bottom, lid], label="assembly")


if __name__ == "__main__":
    assembly()
