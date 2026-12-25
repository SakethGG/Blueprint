"""Numbers that more than one part of the turntable must agree on, in mm.

Origin: the spindle's axis, z = 0 at the underside of the cover. Front is -y, the sockets are at the back (+y).
What the electronics fix (board, sockets) comes from interfaces.py (MECH-3).
"""
import math

import build123d as bd

from interfaces import BOARD, ENCLOSURE

X, Y = ENCLOSURE["x"], ENCLOSURE["y"]
CORNER_R = 24.0
WALL = 3.0
COVER_T = 4.0                    # lets its screws sit up to 140 mm apart (FAST-9)
TOP, PLATE_T = 50.0, 4.0         # the base's top face, and its thickness
RIB_T, RIB_H = 2.8, 18.0         # calc beam: 3 kg and a hand on one side, over 194 mm (P-MECH base)
RIBS_X, RIBS_Y = 30.0, 25.0      # rib pairs at x = +-30 and y = +-25: clear of the motor, beside the bearing tube

# M3 screws (R7): heat-set inserts 6 mm long and 4.2 mm wide in prints, heads in counterbores that leave 2.5 mm under them
INSERT_D, INSERT_DEPTH = 4.0, 7.0
DEEP = 7.4                       # where less than 2.5 mm is under the head, so the tip keeps 1 mm to spare (FAST-11)
CLEAR_D, HEAD_D, GRIP = 3.4, 6.4, 2.5
BOSS_D = 9.0
PAD_T = 1.7                      # the cover is this much thicker at its screws, so their heads sink in flush

# 6005 ZZ bearings, 25 x 47 x 12: the top one locates, the low one floats (BRG-3)
BRG_ID, BRG_OD, BRG_W = 25.0, 47.0, 12.0     # calc shaft: a printed journal needs 20.4 mm, and 25 is the next bore up
TOP_SEAT = TOP - BRG_W + 0.1     # the bearing stands 0.1 mm proud, so the retainer clamps it
LOW_SEAT = 13.0                  # 25 mm below the top one, centre to centre
FLOAT = 0.5                      # room for the low bearing's outer ring to slide, so a short spacer can't load the balls
SHOULDER_D = 43.8                # the largest that holds the outer ring (BRG-7): the narrower the step, the better it prints
LAND_D = 31.0                    # what touches the inner rings: over 28.2 mm (BRG-7), and clear of the shields
CAP_PCD = 14.0                   # the end cap's three screws, up into the spindle
TUBE_OD = BRG_OD + 10            # the tube that holds the bearings, at its low end
GUARD_ID, GUARD_T, GUARD_H = TUBE_OD + 3, 2.4, 12.0      # a ring on the cover around that end: no wire can reach the turning end cap
RETAINER_T, RETAINER_ID, RETAINER_OD, RETAINER_PCD = 4.0, 42.5, 69.0, 58.0

# GT2 belt, 6 mm wide, 200 mm closed, 20 and 60 teeth
TEETH, PITCH = 60, 2.0
MOTOR_X = -58.65                 # calc belt: the centre distance for 200 mm
BELT_Z = 62.5
GROOVE = 8.0                     # between the flanges
MOTOR_SQ, MOTOR_HOLES, MOTOR_H, SHAFT_L = 42.3, 31.0, 40.0, 24.0       # shafts are 20 to 24 mm long

FLANGE_D = 52.0
FLANGE_TOP = 82.0                # keeps the platter's ribs above the motor's shaft
PLATE_Z = 82.5                   # the platter's plate; a 0.5 mm pad at its hub hides the screw heads
PLATTER_D, PLATTER_T = 190.0, 5.0
PLATTER_RIB_H, PLATTER_RIB_STEP, PLATTER_RIB_OUT = 12.5, 48.0, 9.1     # past that radius the ribs are lower: they pass over the motor's shaft (P-MECH-26)
PLATTER_TOP = PLATE_Z + PLATTER_T
PLATTER_GRIP = 2.2               # M3x8: the whole insert is used, and the head ends 0.3 mm below the top
PLATTER_PCD = 42.0
SKIRT_GAP = 3.4                  # with 3 kg on it and a 50 N lean the rim can drop 2.33 mm (P-MECH-26), plus 1 mm to spare. Fingers need 4 mm to get in

# the board: components up, on the cover, its top edge 1 mm from the back wall
BOARD_X0, BOARD_Y0 = -14.0, Y / 2 - WALL - 1.0 - BOARD["h"]
BOARD_Z = COVER_T + 5.0

# the sockets sit 4 mm in, so each notch in the back wall takes its plug's handle: 13 mm round the power plug's axis,
# 11 mm for the camera's. {ref: notch width, its top above the board, top of the cover's tab that closes it from below}
NOTCHES = {"J1": (13.5, 13.2, BOARD_Z - 0.4), "J2": (13.5, 5.5, BOARD_Z - 0.4), "J3": (11.5, 8.0, BOARD_Z - 1.6)}
NOTCH_GAP = 0.3

# front panel
OLED_W, OLED_H, OLED_T, OLED_Z0 = 27.3, 27.8, 3.2, 12.0
OLED_VIEW_Z = OLED_Z0 + 16.4     # the middle of its lit area
KNOB_X, KNOB_Z = 48.0, 28.4
BUSH_L, ENC_SHAFT = 7.0, 15.0    # an EC11 encoder's threaded bush and shaft, both from its mounting face
KNOB_D, KNOB_H, KNOB_GAP = 25.0, 13.0, 1.5       # the gap lets the knob be pushed
FEET = 80.0                      # +- in x and y: clear of the corner screws, and wide enough not to tip

LOW = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


def flipped(part, height):
    """Upside down on the bed, for printing. The same call turns it back for the assembly."""
    return bd.Pos(0, 0, height) * bd.Rot(180, 0, 0) * part


def corner_xy():
    c = X / 2 - CORNER_R + (CORNER_R - WALL - BOSS_D / 2 + 1.0) / math.sqrt(2)
    return c


def cover_screws():
    """Eight: the corners, and one along each side where nothing else is."""
    c, side = corner_xy(), X / 2 - WALL - BOSS_D / 2 + 1.0
    return [(sx * c, sy * c) for sx in (-1, 1) for sy in (-1, 1)] + [(-side, 0), (side, 0), (-27.0, side), (-40.0, -side)]


def ring(n, pcd, start=0.0):
    return [(pcd / 2 * math.cos(math.radians(start + 360 * i / n)), pcd / 2 * math.sin(math.radians(start + 360 * i / n))) for i in range(n)]


def cyl(d, z0, z1, x=0.0, y=0.0):
    return bd.Pos(x, y, z0) * bd.Cylinder(d / 2, z1 - z0, align=LOW)


def cone(d0, d1, z0, z1, x=0.0, y=0.0):
    return bd.Pos(x, y, z0) * bd.Cone(d0 / 2, d1 / 2, z1 - z0, align=LOW)


def insert_hole(x, y, face, depth=INSERT_DEPTH, up=True):
    """To cut for a heat-set insert pushed in at z = face. The 0.5 mm chamfer at its mouth guides it and catches the bulge."""
    a = 1 if up else -1
    lo, hi = sorted((face, face + a * depth))
    wide, mouth = INSERT_D + 1.0, sorted((face, face + a * 0.5))
    out = sorted((face, face - a))
    return cyl(INSERT_D, lo, hi, x, y) + cyl(wide, out[0], out[1], x, y) + cone(*((wide, INSERT_D) if up else (INSERT_D, wide)), *mouth, x, y)


def block(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * bd.Box(x1 - x0, y1 - y0, z1 - z0, align=LOW)


def rounded(x, y, r, z0, z1):
    return bd.Pos(0, 0, z0) * bd.extrude(bd.RectangleRounded(x, y, r), z1 - z0)


def board_holes():
    return [(BOARD_X0 + h["x"], BOARD_Y0 + h["y"]) for h in BOARD["holes"]]


def socket_x(ref):
    return BOARD_X0 + next(c["pos_mm"] for c in BOARD["connectors"] if c["ref"] == ref)
