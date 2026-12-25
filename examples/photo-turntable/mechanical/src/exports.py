"""Write the print and CAD files: an STL, a 3MF and a STEP for each printed part, and the assembly's STEP.

    cad run src/exports.py      (from mechanical/)

Parts are exported as modelled, which is how they print (FDM-1).
"""
from pathlib import Path

from cad import model

from assembly import assembly
from base import base
from cover import cover
from endcap import endcap
from knob import knob
from platter import platter
from retainer import retainer
from spacer import spacer
from spindle import spindle

ROOT = Path(__file__).resolve().parent.parent   # mechanical/
PARTS = (base, cover, platter, spindle, retainer, spacer, endcap, knob)

if __name__ == "__main__":
    for part in PARTS:
        name = part.__name__
        model.export(part, ROOT / f"stl/{name}.stl", ROOT / f"3mf/{name}.3mf")
        model.export(part, ROOT / f"step/{name}.step")
    model.export(assembly(), ROOT / "step/assembly.step")
