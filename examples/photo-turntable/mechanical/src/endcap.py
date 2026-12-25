"""The endcap (see small_parts.py)."""
from bd_materials import plastics
from bd_materials.processes import fdm
from cad import model

from small_parts import endcap_shape


@model
def endcap():
    part = endcap_shape()
    part.label = "endcap"
    part.material = plastics.petg(process=fdm(layer_height_mm=0.2))
    return part


if __name__ == "__main__":
    endcap()
