"""The platter: a 190 mm disc with twelve ribs, and a skirt that hides the belt.

Printed top face down: the ribs, the skirt and the boss grow upwards.
"""
import build123d as bd
from bd_materials import plastics
from bd_materials.processes import fdm
from cad import model

import layout as L

RIB_T = model.param("rib_thickness", 3.5, min=2, max=5, unit="mm")
RIBS = model.param("ribs", 12, min=8, max=16)
SKIRT_T = model.param("skirt_thickness", 2.4, min=1.6, max=4, unit="mm")


@model
def platter():
    r, z, hub = L.PLATTER_D / 2, L.PLATE_Z, L.FLANGE_TOP
    part = L.cyl(L.PLATTER_D, z, L.PLATTER_TOP)
    part = bd.chamfer(part.faces().sort_by(bd.Axis.Z)[-1].edges(), 1.0)
    skirt = L.cyl(L.PLATTER_D, L.TOP + L.SKIRT_GAP, z + 0.5) - L.cyl(L.PLATTER_D - 2 * SKIRT_T, 0, z + 1)
    part += skirt
    root = L.FLANGE_D / 2 + 1.5
    for i in range(int(RIBS)):
        rib = L.block(root, r - 1, -RIB_T / 2, RIB_T / 2, z - L.PLATTER_RIB_OUT, z + 0.5)
        rib += L.block(root, L.PLATTER_RIB_STEP, -RIB_T / 2, RIB_T / 2, z - L.PLATTER_RIB_H, z + 0.5)
        part += bd.Rot(0, 0, 15 + 360 * i / int(RIBS)) * rib
    part += L.cyl(L.FLANGE_D + 8, z - L.PLATTER_RIB_H, z + 0.5) - L.cyl(L.FLANGE_D + 2, 0, z + 1)     # ties the ribs' roots together
    part += L.cyl(L.FLANGE_D, hub, z + 0.5) + L.cyl(20.0, hub - 3.0, z + 0.5)     # the pad, and the boss that centres it
    for x, y in L.ring(4, L.PLATTER_PCD, 45):
        part -= L.cyl(L.CLEAR_D, hub - 1, L.PLATTER_TOP + 1, x, y) + L.cyl(L.HEAD_D, hub + L.PLATTER_GRIP, L.PLATTER_TOP + 1, x, y)
    part = L.flipped(part, L.PLATTER_TOP)
    part.label = "platter"
    part.material = plastics.pla(process=fdm(layer_height_mm=0.2))
    return part


if __name__ == "__main__":
    platter()
