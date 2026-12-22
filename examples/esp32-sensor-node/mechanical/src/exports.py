"""Write the print and CAD files: one STL and 3MF per printed part, STEP for each part and the assembly.

    cad run src/exports.py      (from mechanical/)

Parts are exported as modelled, which is their print orientation (FDM-1).
"""
from pathlib import Path

from cad import model

from assembly import assembly
from case_bottom import case_bottom
from case_top import case_top

ROOT = Path(__file__).resolve().parent.parent   # mechanical/

if __name__ == "__main__":
    for part in (case_bottom, case_top):
        name = part.__name__
        model.export(part, ROOT / f"stl/{name}.stl", ROOT / f"3mf/{name}.3mf")
        model.export(part, ROOT / f"step/{name}.step")
    model.export(assembly(), ROOT / "step/assembly.step")
