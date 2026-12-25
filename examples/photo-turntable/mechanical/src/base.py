"""The shell: top plate, walls, the tube that holds both bearings, and the motor's mount.

Printed upside down, top plate on the bed (FDM-1): the tube, ribs and bosses all grow upwards without support.
"""
import build123d as bd
from bd_materials import plastics
from bd_materials.processes import fdm
from cad import model

import layout as L
from interfaces import BOARD

FIT = model.param("bearing_fit", 0.1, min=0.0, max=0.3, unit="mm")      # a light push fit in PETG for the top bearing (TOL-4)
SLIDE = model.param("bearing_slide", 0.2, min=0.1, max=0.4, unit="mm")  # the low one slides
TRAVEL = model.param("belt_travel", 3.0, min=2, max=5, unit="mm")       # how far the motor slides to tension the belt
VENT_W = model.param("vent_width", 2.0, min=1.5, max=3, unit="mm")


@model
def base():
    inner = L.X - 2 * L.WALL
    part = L.rounded(L.X, L.Y, L.CORNER_R, L.COVER_T, L.TOP)
    part = bd.chamfer(part.faces().sort_by(bd.Axis.Z)[-1].edges(), 1.0)          # on the bed: a chamfer, not a fillet (EDGE-3)
    part -= L.rounded(inner, inner, L.CORNER_R - L.WALL, L.COVER_T - 1, L.TOP - L.PLATE_T)

    # ribs carry the platter's weight from the tube to the walls
    under, h = L.TOP - L.PLATE_T, inner / 2 + 0.5
    for s in (-1, 1):
        x, y = s * L.RIBS_X, s * L.RIBS_Y
        part += L.block(x - L.RIB_T / 2, x + L.RIB_T / 2, -h, h, under - L.RIB_H, under + 0.5)
        part += L.block(-h, h, y - L.RIB_T / 2, y + L.RIB_T / 2, under - L.RIB_H, under + 0.5)

    # bearing tube, wider at the top for the retainer's inserts; the cone starts low enough to take the ribs in whole
    part += L.cyl(L.TUBE_OD, L.LOW_SEAT, L.TOP - 1)
    part += L.cone(L.TUBE_OD, L.RETAINER_OD, 19.5, 36.0) + L.cyl(L.RETAINER_OD, 36.0, L.TOP - 1)
    part -= L.cyl(L.SHOULDER_D, 0, L.TOP + 1)
    top, low = L.BRG_OD + FIT, L.BRG_OD + SLIDE
    part -= L.cyl(top, L.TOP_SEAT, L.TOP + 1) + L.cyl(low, L.LOW_SEAT - 1, L.LOW_SEAT + L.BRG_W + L.FLOAT)
    part -= L.cone(top, top + 1.2, L.TOP - 0.6, L.TOP) + L.cone(low + 1.2, low, L.LOW_SEAT, L.LOW_SEAT + 0.6)      # lead-ins
    for x, y in L.ring(3, L.RETAINER_PCD, 30):
        part -= L.insert_hole(x, y, L.TOP, up=False)

    # motor under the plate, on slots along the belt
    part -= bd.Pos(L.MOTOR_X, 0, L.TOP - L.PLATE_T - 1) * bd.extrude(bd.SlotOverall(23.0 + TRAVEL, 23.0), L.PLATE_T + 2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            slot = bd.extrude(bd.SlotOverall(L.CLEAR_D + TRAVEL, L.CLEAR_D), L.PLATE_T + 2)
            part -= bd.Pos(L.MOTOR_X + sx * L.MOTOR_HOLES / 2, sy * L.MOTOR_HOLES / 2, L.TOP - L.PLATE_T - 1) * slot

    # bosses for the cover's screws
    for x, y in L.cover_screws():
        foot = L.COVER_T + L.PAD_T
        part += L.cyl(L.BOSS_D, foot, L.TOP - 1, x, y) & L.rounded(L.X - 2, L.Y - 2, L.CORNER_R - 1, foot, L.TOP)
        part -= L.insert_hole(x, y, foot)

    # sockets at the back: notches open to the cover, so the board slides in with it
    face, top = L.Y / 2, L.BOARD_Z + BOARD["thickness"]
    for ref, (w, rise, _) in L.NOTCHES.items():
        x = L.socket_x(ref)
        part -= L.block(x - w / 2, x + w / 2, face - L.WALL - 0.5, face + 1, L.COVER_T - 1, top + rise)

    # display: a window, and a pocket it slides into from below (no screws)
    front = -L.Y / 2 + L.WALL
    window = L.block(-12.5, 12.5, -L.Y / 2 - 1, front + 1, L.OLED_VIEW_Z - 7, L.OLED_VIEW_Z + 7)
    part -= window
    z0, z1, gap = L.OLED_Z0, L.OLED_Z0 + L.OLED_H + 0.3, L.OLED_W / 2 + 0.3
    for s in (-1, 1):
        a, b = sorted((s * gap, s * (gap + 2.4)))
        part += L.block(a, b, front - 0.5, front + L.OLED_T + 2.3, z0, L.TOP - 1)
        a, b = sorted((s * (gap - 1.6), s * (gap + 2.4)))
        part += L.block(a, b, front + L.OLED_T + 0.3, front + L.OLED_T + 2.3, z0, L.TOP - 1)
    part += L.block(-gap - 1, gap + 1, front - 0.5, front + 2.0, z1, L.TOP - 1)
    part -= bd.Pos(L.KNOB_X, front + 1, L.KNOB_Z) * bd.Rot(90, 0, 0) * bd.Cylinder(7.3 / 2, 10)     # the encoder's bushing

    # vents beside the board
    for i in range(6):
        y = 40 + 5 * i
        part -= L.block(L.X / 2 - L.WALL - 0.5, L.X / 2 + 1, y - VENT_W / 2, y + VENT_W / 2, 12, 32)
    part = L.flipped(part, L.TOP)
    part.label = "base"
    part.material = plastics.petg(process=fdm(layer_height_mm=0.2))
    return part


if __name__ == "__main__":
    base()
