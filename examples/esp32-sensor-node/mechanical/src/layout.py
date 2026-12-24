"""Layout shared by the case parts: numbers both halves must agree on.

Plain numbers and functions only (no kernel objects at module level). The
module positions themselves come from interfaces.py, generated from the spec
(MECH-3); this file holds the enclosure's own design choices.
"""
from interfaces import ENCLOSURE

LID_T = 2.5                    # lid plate thickness
CORNER_R = 4.0                 # outer vertical corner radius
FLOOR = 2.0                    # bottom floor thickness
WALL = 2.0                     # outer walls (FDM-6's default for an enclosure)
H_BOTTOM = ENCLOSURE["z"] - LID_T   # height of the bottom half; the lid sits on it

# M3 lid screws into heat-set inserts in four corner bosses (FDM-12, MECH-8)
BOSS_D = 8.0
INSERT_D = 4.0                 # M3 insert hole; check your insert's datasheet (FDM-12)
INSERT_DEPTH = 6.7             # a 5.7 mm insert, and 1 mm for the plastic it pushes down (FDM-12)
SCREW_CLEAR_D = 3.6            # M3 loose clearance in the lid: more play than the lip, so the lip locates (FAST-4)
BOSS_INSET = WALL + BOSS_D / 2 - 1.0   # wall + radius, overlapping the wall by 1 mm


def boss_positions():
    bx = ENCLOSURE["x"] / 2 - BOSS_INSET
    by = ENCLOSURE["y"] / 2 - BOSS_INSET
    return [(sx * bx, sy * by) for sx in (-1, 1) for sy in (-1, 1)]


def hole_positions(module):
    """A module's hole centres in enclosure coordinates (rotation 0 only)."""
    p, (ox, oy) = module["placement"], module["outline"]
    if p.get("rot_deg", 0):
        raise ValueError("layout.hole_positions handles rot_deg 0 only")
    x0, y0 = p["x"] - ox / 2, p["y"] - oy / 2
    return [(x0 + h["x"], y0 + h["y"], h["d"]) for h in module["holes"]]
