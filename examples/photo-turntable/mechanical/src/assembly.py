"""The whole turntable, assembled. Labels equal the part ids in the spec (MECH-4); this tree drives the assembly guide."""
import build123d as bd
from cad import model

import layout as L
import vendor as V
from base import base
from cover import cover
from endcap import endcap
from knob import knob
from platter import platter
from retainer import retainer
from spacer import spacer
from spindle import spindle

SHELL, DISC, ORANGE = bd.Color(0.20, 0.22, 0.25), bd.Color(0.93, 0.93, 0.91), bd.Color(0.95, 0.45, 0.12)

UPSIDE_DOWN = {"base": L.TOP, "platter": L.PLATTER_TOP, "spindle": L.FLANGE_TOP}   # how they print


@model
def assembly():
    printed = [(base, SHELL), (cover, SHELL), (spindle, ORANGE), (platter, DISC), (retainer, ORANGE), (spacer, ORANGE), (endcap, ORANGE)]
    parts = []
    for make, colour in printed:
        shape = make().shape
        if make.__name__ in UPSIDE_DOWN:
            shape = L.flipped(shape, UPSIDE_DOWN[make.__name__])
        shape.label, shape.color = make.__name__, colour
        parts.append(shape)
    turn = bd.Pos(L.KNOB_X, -L.Y / 2 - L.KNOB_GAP - L.KNOB_H, L.KNOB_Z) * bd.Rot(-90, 0, 0)     # its printed front faces the user
    grip = turn * knob().shape
    grip.label, grip.color = "knob", DISC
    parts.append(grip)
    parts += [V.motor(), V.bearing(L.TOP_SEAT, "bearing_top"), V.bearing(L.LOW_SEAT, "bearing_low"), V.pulley(), V.belt(), V.display(), V.encoder(), V.board()]
    parts += [V.cable(name) for name in V.CABLES]
    head = L.COVER_T + L.PAD_T - L.GRIP
    m = [(L.MOTOR_X + sx * L.MOTOR_HOLES / 2, sy * L.MOTOR_HOLES / 2) for sx in (-1, 1) for sy in (-1, 1)]
    parts += [V.screw(x, y, L.TOP + 0.5, label=f"screw_motor_{i}") for i, (x, y) in enumerate(m, 1)]
    parts += [V.screw(x, y, L.FLANGE_TOP + L.PLATTER_GRIP, label=f"screw_platter_{i}") for i, (x, y) in enumerate(L.ring(4, L.PLATTER_PCD, 45), 1)]
    parts += [V.screw(x, y, L.TOP + 0.1 + L.GRIP, label=f"screw_retainer_{i}") for i, (x, y) in enumerate(L.ring(3, L.RETAINER_PCD, 30), 1)]
    parts += [V.screw(x, y, L.LOW_SEAT - L.GRIP, down=False, label=f"screw_endcap_{i}") for i, (x, y) in enumerate(L.ring(3, L.CAP_PCD, 90), 1)]
    parts += [V.screw(x, y, head, down=False, label=f"screw_cover_{i}") for i, (x, y) in enumerate(L.cover_screws(), 1)]
    parts += [V.screw(x, y, L.BOARD_Z + 1.6, label=f"screw_board_{i}") for i, (x, y) in enumerate(L.board_holes(), 1)]
    parts += [V.foot(sx * L.FEET, sy * L.FEET, f"foot_{i}") for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1)), 1)]
    return bd.Compound(children=parts, label="assembly")


if __name__ == "__main__":
    assembly()
