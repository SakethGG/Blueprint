"""3D models of the two parts KiCad has a footprint for but no model: drawn from their datasheets, in millimetres.

Origin and directions are the footprint's: z = 0 is the top of the board, x to the right, y up.
- PJ-320D: Shou Han's drawing PJ-320D rev A/0 (body 12.10 x 6.10 x 5.00, nose 5.00 dia. x 2.00, bore 3.60, pegs 0.75 at 7.00).
- TMC2209-LA: Trinamic's datasheet, figure 22.1 (QFN28, 5 x 5 x 0.85, 0.5 pitch, exposed pad 3.7).

    python parts3d.py [FOLDER]      (needs build123d; writes to the KiCad project's own models by default)
"""
import sys
from pathlib import Path

from build123d import (Align, Axis, Box, Color, Compound, Cylinder, Pos, Rot, Vector, chamfer, export_step)

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "kicad" / "turntable.3dshapes"
BLACK, TIN, WHITE = Color(0.09, 0.09, 0.10), Color(0.78, 0.78, 0.76), Color(0.85, 0.85, 0.85)
LOW = (Align.CENTER, Align.CENTER, Align.MIN)


def part(shape, name, color):
    shape.label, shape.color = name, color
    return shape


def pj320d():
    front = -5.13                                   # the body's face; the pegs sit 1.63 and 8.63 behind it
    body = Pos(front + 12.1 / 2, 0, 0) * Box(12.1, 6.1, 5.0, align=LOW)
    body = chamfer(body.edges().group_by(Axis.Z)[-1], 0.25)
    nose = Pos(front - 1.0, 0, 2.5) * Rot(0, 90, 0) * Cylinder(2.5, 2.0)
    bore = Pos(front + 3.0, 0, 2.5) * Rot(0, 90, 0) * Cylinder(1.8, 10.2)
    pegs = [Pos(x, 0, -0.325) * Cylinder(0.375, 0.65) for x in (-3.5, 3.5)]
    shell = body + nose - bore + pegs[0] + pegs[1]
    feet = [part(Pos(front + d, side * 3.6, 0) * Box(1.1, 1.1, 0.2, align=LOW), name, TIN)
            for name, d, side in (("R2", 3.3, 1), ("R1", 6.3, 1), ("T", 10.3, 1), ("S", 11.4, -1))]
    return Compound(label="PJ-320D", children=[part(shell, "body", BLACK), *feet])


def tmc2209():
    body = chamfer((Pos(0, 0, 0.02) * Box(5.0, 5.0, 0.83, align=LOW)).edges().group_by(Axis.Z)[-1], 0.05)
    dot = part(Pos(-1.95, 1.95, 0.845) * Cylinder(0.25, 0.012), "pin 1", WHITE)
    leads = []
    for side in range(4):                           # 7 a side, pin 1 at the top of the left side, then anticlockwise
        for i in range(7):
            p = Vector(-2.31, 1.5 - 0.5 * i).rotate(Axis.Z, 90 * side)
            leads.append(part(Pos(p.X, p.Y, 0) * Rot(0, 0, 90 * side) * Box(0.42, 0.25, 0.2, align=LOW), str(7 * side + i + 1), TIN))
    pad = part(Box(3.7, 3.7, 0.2, align=LOW), "29", TIN)
    for metal in [*leads, pad]:
        body = body - metal
    return Compound(label="TMC2209-LA", children=[part(body, "body", BLACK), dot, pad, *leads])


for name, model in (("PJ-320D", pj320d()), ("VQFN-28-1EP_5x5mm_P0.5mm_EP3.7x3.7mm", tmc2209())):
    export_step(model, str(OUT / f"{name}.step"))
    box = model.bounding_box()
    print(name, [round(v, 2) for v in (*box.min, *box.max)])
