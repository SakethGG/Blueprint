"""The spindle: a flange for the platter, a 60-tooth GT2 pulley and the journal for both bearings, in one piece.

Printed flange down, so the journal's layers stack along the axis (the sums allow for that: P-MECH spindle).
"""
import math

import build123d as bd
from bd_materials import plastics
from bd_materials.processes import fdm
from cad import model

import layout as L

FIT = model.param("journal_fit", 0.05, min=0.0, max=0.2, unit="mm")     # under the bearing's bore (TOL-4)
TOOTH_R = model.param("tooth_radius", 0.57, min=0.55, max=0.6, unit="mm")  # GT2 is 0.555; more leaves the crests under 0.8 mm (FDM-6)


@model
def spindle():
    z0, z1 = L.BELT_Z - L.GROOVE / 2, L.BELT_Z + L.GROOVE / 2
    outer = L.TEETH * L.PITCH / math.pi - 0.508
    part = L.cyl(L.BRG_ID - FIT, L.LOW_SEAT + 0.2, L.TOP + 1)
    part = bd.chamfer(part.faces().sort_by(bd.Axis.Z)[0].edges(), 0.6)
    part += L.cyl(L.LAND_D, L.TOP + 0.1, z0 - 1)                                 # the land on the top bearing's inner ring
    part += L.cyl(40.5, z0 - 2.0, z0 - 1.5) + L.cone(40.5, outer, z0 - 1.5, z0)      # the low flange, sloped so it prints without support
    teeth = bd.Pos(0, 0, z0) * bd.extrude(
        bd.Circle(outer / 2) - [bd.Rot(0, 0, 360 * i / L.TEETH) * bd.Pos(outer / 2 - 0.19, 0) * bd.Circle(TOOTH_R) for i in range(L.TEETH)], L.GROOVE)
    part += teeth
    part += L.cyl(L.FLANGE_D, z1, L.FLANGE_TOP)
    part = bd.chamfer(part.faces().sort_by(bd.Axis.Z)[-1].edges(), 0.6)
    # a socket for the platter's boss, with a 45 degree roof so it prints without support
    part -= L.cyl(20.2, L.FLANGE_TOP - 3.4, L.FLANGE_TOP + 1) + L.cone(0.4, 20.2, L.FLANGE_TOP - 13.3, L.FLANGE_TOP - 3.4)
    for x, y in L.ring(4, L.PLATTER_PCD, 45):
        part -= L.insert_hole(x, y, L.FLANGE_TOP, L.DEEP, up=False)
    for x, y in L.ring(3, L.CAP_PCD, 90):
        part -= L.insert_hole(x, y, L.LOW_SEAT + 0.2)
    part = L.flipped(part, L.FLANGE_TOP)
    part.label = "spindle"
    part.material = plastics.petg(process=fdm(layer_height_mm=0.2))
    return part


if __name__ == "__main__":
    spindle()
