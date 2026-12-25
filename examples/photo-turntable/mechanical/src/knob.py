"""The knob: it pushes onto the encoder's 6 mm knurled shaft, and its hollow back hides the encoder's nut.

Printed front face down.
"""
import build123d as bd
from bd_materials import plastics
from bd_materials.processes import fdm
from cad import model

import layout as L

BORE = model.param("bore", 6.1, min=5.8, max=6.4, unit="mm")      # a small printed hole comes out about 0.1 mm tight, so this one grips
GRIPS = model.param("grips", 20, min=12, max=30)


@model
def knob():
    out = L.ENC_SHAFT - L.WALL                       # how far the shaft and its bush reach past the wall
    bush = L.BUSH_L - L.WALL
    hollow = L.KNOB_H - (bush + 1.0 - L.KNOB_GAP)    # from the back: 1 mm clear of the bush, so the knob can be pushed
    part = L.cyl(L.KNOB_D, 0, L.KNOB_H)
    part = bd.chamfer(part.faces().sort_by(bd.Axis.Z)[0].edges(), 1.2)
    part = bd.chamfer(part.faces().sort_by(bd.Axis.Z)[-1].edges(), 0.6)
    for x, y in L.ring(int(GRIPS), L.KNOB_D + 0.6):
        part -= L.cyl(2.0, -1, L.KNOB_H + 1, x, y)
    part -= L.cyl(13.5, hollow, L.KNOB_H + 1)
    part -= L.cyl(BORE, L.KNOB_H + L.KNOB_GAP - out, L.KNOB_H + 1)      # blind: the shaft's end stops the knob
    part.label = "knob"
    part.material = plastics.pla(process=fdm(layer_height_mm=0.2))
    return part


if __name__ == "__main__":
    knob()
