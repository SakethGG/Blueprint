"""The lid of the sensor-node case: holds the OLED behind a window and presses the dev board down.

Modelled as it prints: top face on the bed, features rising from it (FDM-1). In
the assembly it is flipped, so an enclosure point (x, y) is at (x, -y) here.
Every module position comes from interfaces.py (MECH-3).
"""
import math

import build123d as bd
from bd_materials import plastics
from bd_materials.processes import fdm
from cad import model

from interfaces import ENCLOSURE, MODULES
from layout import BOSS_D, CORNER_R, H_BOTTOM, LID_T, SCREW_CLEAR_D, WALL, boss_positions, hole_positions

WINDOW_W = model.param("window_width", 25.0, min=20, max=27, unit="mm")
WINDOW_H = model.param("window_height", 14.0, min=10, max=20, unit="mm")
WINDOW_OFFSET = model.param("window_offset", 2.5, min=-5, max=5, unit="mm")  # glass sits off the board's centre (A5)
STANDOFF_D = model.param("oled_standoff", 4.5, min=3.5, max=6, unit="mm")
OLED_PILOT_D = model.param("oled_pilot", 1.6, min=1.2, max=2.0, unit="mm")  # M2 self-tapping, closed once (FDM-12)
SKIN = model.param("window_skin", 0.8, min=0.6, max=1.5, unit="mm")  # plastic left over each screw tip
PCB_T = model.param("pcb_thickness", 1.6, min=0.8, max=2.0, unit="mm")
MODULE_H = model.param("dev_board_module_height", 3.2, min=2, max=5, unit="mm")  # ESP32 module above the board
PRESS_GAP = model.param("press_gap", 0.3, min=0.1, max=1.0, unit="mm")
POST_D = model.param("press_post", 6.0, min=4, max=10, unit="mm")
LIP_T = model.param("lip_thickness", 1.2, min=1.0, max=1.6, unit="mm")    # ENC-7: it locates the lid, the screws only hold it
LIP_H = model.param("lip_height", 2.0, min=1.5, max=2.5, unit="mm")
LIP_GAP = model.param("lip_gap", 0.25, min=0.15, max=0.3, unit="mm")      # per side, under the screws' 0.3 mm of play
LEAD_IN = model.param("lip_lead_in", 0.4, min=0.2, max=0.6, unit="mm")    # JOIN-12, over the lip's last millimetre

BOTTOM_ALIGN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


def lid_xy(x, y):
    return x, -y


@model
def case_top():
    X, Y = ENCLOSURE["x"], ENCLOSURE["y"]
    part = bd.extrude(bd.RectangleRounded(X, Y, CORNER_R), LID_T)
    for bx, by in boss_positions():
        part -= bd.Pos(*lid_xy(bx, by), -0.1) * bd.Cylinder(SCREW_CLEAR_D / 2, LID_T + 0.2, align=BOTTOM_ALIGN)

    # OLED: window over the glass, standoffs at its own holes reaching the board's top face
    oled = MODULES["oled"]
    op = oled["placement"]
    wx, wy = lid_xy(op["x"], op["y"] + WINDOW_OFFSET)
    part -= bd.Pos(wx, wy, -0.1) * bd.Box(WINDOW_W, WINDOW_H, LID_T + 0.2, align=BOTTOM_ALIGN)
    standoff = H_BOTTOM - (op["z"] + PCB_T)
    for hx, hy, _d in hole_positions(oled):
        lx, ly = lid_xy(hx, hy)
        part += bd.Pos(lx, ly, LID_T - 0.5) * bd.Cylinder(STANDOFF_D / 2, standoff + 0.5, align=BOTTOM_ALIGN)
        part -= bd.Pos(lx, ly, SKIN) * bd.Cylinder(OLED_PILOT_D / 2, LID_T - SKIN + standoff + 0.1, align=BOTTOM_ALIGN)

    # a post that keeps the dev board on its supports, over its far end
    mcu = MODULES["mcu"]
    (L, _W), mp = mcu["outline"], mcu["placement"]
    press = H_BOTTOM - (mp["z"] + PCB_T + MODULE_H) - PRESS_GAP
    px, py = lid_xy(mp["x"] + L / 2 - 4.0, mp["y"])
    part += bd.Pos(px, py, LID_T - 0.5) * bd.Cylinder(POST_D / 2, press + 0.5, align=BOTTOM_ALIGN)

    # the lip: one run inside each long wall, ending short of the corner bosses, so it locates both ways
    outer = Y / 2 - WALL - LIP_GAP
    inner = outer - LIP_T
    bx, by = max(boss_positions())
    end = bx - math.sqrt((BOSS_D / 2) ** 2 - (inner - by) ** 2) - LIP_GAP
    top = LID_T + LIP_H
    profile = [(inner, LID_T - 0.5), (outer, LID_T - 0.5), (outer, top - 1.0), (outer - LEAD_IN, top), (inner, top)]
    for side in (-1, 1):
        face = bd.make_face(bd.Polyline(*[(-end, side * y, z) for y, z in profile], close=True))
        part += bd.extrude(face, 2 * end, dir=(1, 0, 0))

    part.label = "case_top"
    part.material = plastics.pla(process=fdm(layer_height_mm=0.2))  # MECH-6; matches the spec
    return part


if __name__ == "__main__":
    case_top()
