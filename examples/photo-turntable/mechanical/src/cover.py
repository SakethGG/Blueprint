"""The bottom plate. It carries the controller board, so board and sockets go in together.

Printed as modelled, outside on the bed.
"""
import build123d as bd
from bd_materials import plastics
from bd_materials.processes import fdm
from cad import model

import layout as L

LIP_GAP = model.param("lip_gap", 0.3, min=0.15, max=0.6, unit="mm")     # to the walls: the lip locates the cover (FAST-5)
POST_D = model.param("board_post", 8.5, min=8, max=10, unit="mm")


@model
def cover():
    part = L.rounded(L.X, L.Y, L.CORNER_R, 0, L.COVER_T)
    part = bd.chamfer(part.faces().sort_by(bd.Axis.Z)[0].edges(), 0.8)
    half = L.X / 2 - L.WALL - LIP_GAP
    for x0, x1 in ((-62, -47), (45, 60)):                       # short lips, clear of screws, sockets and display
        part += L.block(x0, x1, -half, -half + 2.4, L.COVER_T - 0.5, L.COVER_T + 3)
        for s in (-1, 1):
            a, b = sorted((s * half, s * (half - 2.4)))
            part += L.block(a, b, x0, x1, L.COVER_T - 0.5, L.COVER_T + 3)
    part += L.block(-66, -51, half - 2.4, half, L.COVER_T - 0.5, L.COVER_T + 3)
    inside = L.rounded(2 * half, 2 * half, L.CORNER_R - L.WALL - LIP_GAP, 0, 20)
    for x, y in L.cover_screws():
        part += L.cyl(L.BOSS_D, L.COVER_T - 0.5, L.COVER_T + L.PAD_T, x, y) & inside
        part -= L.cyl(L.CLEAR_D, -1, 20, x, y) + L.cyl(L.HEAD_D, -1, L.COVER_T + L.PAD_T - L.GRIP, x, y)
    for x, y in L.board_holes():
        part += L.cyl(POST_D, L.COVER_T - 0.5, L.BOARD_Z, x, y)
        part -= L.insert_hole(x, y, L.BOARD_Z, L.DEEP, up=False)
    part += L.cyl(L.GUARD_ID + 2 * L.GUARD_T, L.COVER_T - 0.5, L.COVER_T + L.GUARD_H) - L.cyl(L.GUARD_ID, 0, 99)   # keeps the wires off the end cap
    front = -L.Y / 2 + L.WALL
    part += L.block(-6, 6, front + 0.6, front + L.OLED_T, L.COVER_T - 0.5, L.OLED_Z0 - 0.3)   # holds the display up in its pocket
    for ref, (w, _, z) in L.NOTCHES.items():                                                   # tabs close the notches under the board
        x = L.socket_x(ref)
        part += L.block(x - w / 2 + L.NOTCH_GAP, x + w / 2 - L.NOTCH_GAP, L.Y / 2 - 2.6, L.Y / 2 - 0.2, L.COVER_T - 0.5, z)
    part.label = "cover"
    part.material = plastics.petg(process=fdm(layer_height_mm=0.2))
    return part


if __name__ == "__main__":
    cover()
