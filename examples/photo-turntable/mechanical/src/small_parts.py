"""Shapes of the three small printed parts around the bearings. Each has its own script and part id."""
import build123d as bd

import layout as L


def retainer_shape():
    """Holds the top bearing's outer ring down; three screws into the base."""
    part = L.cyl(L.RETAINER_OD, L.TOP + 0.1, L.TOP + 0.1 + L.RETAINER_T) - L.cyl(L.RETAINER_ID, 0, 99)
    for x, y in L.ring(3, L.RETAINER_PCD, 30):
        part -= L.cyl(L.CLEAR_D, 0, 99, x, y) + L.cyl(L.HEAD_D, L.TOP + 0.1 + L.GRIP, 99, x, y)
    return part


def spacer_shape():
    """Keeps the two inner rings 13.1 mm apart, so the end cap's screws clamp them without loading the balls."""
    return L.cyl(L.LAND_D, L.LOW_SEAT + L.BRG_W, L.TOP_SEAT) - L.cyl(L.BRG_ID + 0.4, 0, 99)


def endcap_shape():
    """Clamps both inner rings to the spindle, so the platter can't be lifted out."""
    part = L.cyl(L.LAND_D, L.LOW_SEAT - 4.0, L.LOW_SEAT)
    for x, y in L.ring(3, L.CAP_PCD, 90):
        part -= L.cyl(L.CLEAR_D, 0, 99, x, y) + L.cyl(5.9, 0, L.LOW_SEAT - L.GRIP, x, y)
    return part
