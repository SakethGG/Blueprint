"""The finished assembly taken apart along its axis, for the README's picture. Not for making.

    cad run src/pictures.py      (from mechanical/)
"""
import build123d as bd
from cad import model

import layout as L
from assembly import assembly

# how far each part moves, in mm: along the axis for what's on it, forwards for what's on the front panel.
# The first label that matches the start of a part's own label counts
APART = [("screw_platter", (0, 0, 185)), ("platter", (0, 0, 160)), ("spindle", (0, 0, 95)), ("belt", (0, 0, 95)), ("pulley", (0, 0, 95)),
         ("screw_retainer", (0, 0, 40)), ("retainer", (0, 0, 27)), ("bearing_top", (0, 0, 20)), ("screw_motor", (0, 0, 22)),
         ("base", (0, 0, 0)), ("display", (0, -60, 0)), ("encoder", (0, -45, 0)), ("knob", (0, -80, 0)),
         ("motor", (0, 0, -88)), ("spacer", (0, 0, -45)), ("bearing_low", (0, 0, -55)), ("screw_endcap", (0, 0, -88)), ("endcap", (0, 0, -68)),
         ("screw_board", (0, 0, -118)), ("board", (0, 0, -135)), ("cover", (0, 0, -160)), ("foot", (0, 0, -168)), ("screw_cover", (0, 0, -182))]


def moved(part, where):
    out = where * part
    out.label, out.color = part.label, part.color
    return out


@model
def exploded():
    parts = []
    for part in assembly().shape.children:
        if part.label.startswith("cable"):
            continue                                                    # their routes only make sense in the closed case
        by = next(offset for name, offset in APART if part.label.startswith(name))
        parts.append(moved(part, bd.Pos(*by)))
    return bd.Compound(children=parts, label="exploded")


if __name__ == "__main__":
    exploded()
