"""The spacer (see small_parts.py)."""
from bd_materials import plastics
from bd_materials.processes import fdm
from cad import model

from small_parts import spacer_shape


@model
def spacer():
    part = spacer_shape()
    part.label = "spacer"
    part.material = plastics.petg(process=fdm(layer_height_mm=0.2))
    return part


if __name__ == "__main__":
    spacer()
