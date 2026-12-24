"""The bottom half of the sensor-node case: a printed tray holding the dev board and the sensor.

Printed as modelled, floor on the bed (FDM-1). Every module position comes from
interfaces.py (MECH-3).
"""
import build123d as bd
from bd_materials import plastics
from bd_materials.processes import fdm
from cad import model

from interfaces import ENCLOSURE, MODULES
from layout import (BOSS_D, BOSS_INSET, CORNER_R, FLOOR, H_BOTTOM, INSERT_D, INSERT_DEPTH, WALL, boss_positions,
                    hole_positions)

LEDGE = model.param("ledge", 3.0, min=2, max=6, unit="mm")          # how far the dev board rests on each support
SUPPORT_W = model.param("support_width", 16.0, min=8, max=20, unit="mm")  # between the header rows
FIT = model.param("fit", 0.3, min=0.1, max=0.6, unit="mm")          # FDM-10
USB_W = model.param("usb_slot_width", 12.0, min=9, max=16, unit="mm")
POST_D = model.param("sensor_post", 5.0, min=4, max=8, unit="mm")
PILOT_D = model.param("sensor_pilot", 1.6, min=1.2, max=2.6, unit="mm")  # M2 self-tapping, closed once (FDM-12, MECH-8)
VENT_W = model.param("vent_width", 2.0, min=1.5, max=3, unit="mm")  # under the 5 mm bridge limit (FDM-3)

BOTTOM_ALIGN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


def block(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * bd.Box(x1 - x0, y1 - y0, z1 - z0, align=BOTTOM_ALIGN)


@model
def case_bottom():
    X, Y = ENCLOSURE["x"], ENCLOSURE["y"]
    ix, iy = X / 2 - WALL, Y / 2 - WALL
    part = bd.extrude(bd.RectangleRounded(X, Y, CORNER_R), H_BOTTOM)
    part -= bd.Pos(0, 0, FLOOR) * bd.extrude(bd.RectangleRounded(X - 2 * WALL, Y - 2 * WALL, CORNER_R - WALL), H_BOTTOM)

    # corner bosses with M3 heat-set insert holes for the lid screws
    for bx, by in boss_positions():
        part += bd.Pos(bx, by, 0) * bd.Cylinder(BOSS_D / 2, H_BOTTOM, align=BOTTOM_ALIGN)
        part -= bd.Pos(bx, by, H_BOTTOM - INSERT_DEPTH) * bd.Cylinder(INSERT_D / 2, INSERT_DEPTH + 0.1, align=BOTTOM_ALIGN)

    # dev board: it has no holes, so it rests on two end supports between its header rows;
    # the wall beside the USB slot stops the USB end, a lip locates the far end (MOD-9 cannot apply: A3)
    mcu = MODULES["mcu"]
    (L, W), p = mcu["outline"], mcu["placement"]
    top = p["z"]                       # the board's underside, from the outer bottom
    y0, y1 = p["y"] - SUPPORT_W / 2, p["y"] + SUPPORT_W / 2
    usb_end, far_end = p["x"] - L / 2, p["x"] + L / 2
    part += block(usb_end, usb_end + LEDGE, y0, y1, FLOOR - 0.5, top)   # clear of the USB plug's path
    part += block(far_end - LEDGE, far_end + FIT + 2.0, y0, y1, FLOOR - 0.5, top)
    part += block(far_end + FIT, far_end + FIT + 2.0, y0, y1, FLOOR - 0.5, top + 3.0)

    # USB slot, open to the rim so it needs no bridge; the lid closes it
    part -= block(-X / 2 - 1, -ix + 0.01, p["y"] - USB_W / 2, p["y"] + USB_W / 2, top - 1.0, H_BOTTOM + 1)

    # sensor: a post at each of its own holes (MOD-9), a rest pad at the far end, and a wall along the far
    # edge that stops the board turning on its one screw (FAST-5)
    bme = MODULES["bme"]
    (bl, bw), bp = bme["outline"], bme["placement"]
    for hx, hy, _d in hole_positions(bme):
        part += bd.Pos(hx, hy, FLOOR - 0.5) * bd.Cylinder(POST_D / 2, bp["z"] - FLOOR + 0.5, align=BOTTOM_ALIGN)
        part -= bd.Pos(hx, hy, bp["z"] - 8.0) * bd.Cylinder(PILOT_D / 2, 8.1, align=BOTTOM_ALIGN)
    bx1 = bp["x"] + bl / 2
    part += block(bx1 - 3.0, bx1 + FIT + 1.0, bp["y"] - bw / 4, bp["y"] + bw / 4, FLOOR - 0.5, bp["z"])
    part += block(bx1 + FIT, bx1 + FIT + 2.0, bp["y"] - bw / 2, bp["y"] + bw / 2, FLOOR - 0.5, bp["z"] + 2.0)

    # vents in the right wall beside the sensor, away from the dev board's heat,
    # kept clear of the corner bosses so no slot cuts into a rounded corner
    pitch = VENT_W + 2.5
    clear = Y / 2 - BOSS_INSET - BOSS_D / 2 - 2.0 - VENT_W / 2
    centre = min(max(bp["y"], -clear + 2 * pitch), clear - 2 * pitch)
    for i in range(5):
        vy = centre + (i - 2) * pitch
        part -= block(ix - 0.01, X / 2 + 1, vy - VENT_W / 2, vy + VENT_W / 2, FLOOR + 6, FLOOR + 20)

    part.label = "case_bottom"
    part.material = plastics.pla(process=fdm(layer_height_mm=0.2))  # MECH-6; matches the spec
    return part


if __name__ == "__main__":
    case_bottom()
