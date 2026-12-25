"""Simple solids of the bought parts, at the sizes their drawings give. They're for the assembly and the guide's pictures, not for making."""
import math
from pathlib import Path

import build123d as bd

import layout as L
from interfaces import BOARD

STEEL, BLACK, BRASS = bd.Color(0.72, 0.74, 0.76), bd.Color(0.10, 0.10, 0.11), bd.Color(0.80, 0.62, 0.25)
BOARD_STEP = Path(__file__).resolve().parents[2] / "pcb" / "board.step"


def named(shape, label, colour):
    shape.label, shape.color = label, colour
    return shape


def motor():
    z = L.TOP - L.PLATE_T
    body = bd.Pos(L.MOTOR_X, 0, z - L.MOTOR_H) * bd.extrude(bd.RectangleRounded(L.MOTOR_SQ, L.MOTOR_SQ, 4), L.MOTOR_H)
    body += L.cyl(22, z - 0.1, z + 2, L.MOTOR_X) + L.cyl(5, z, z + L.SHAFT_L, L.MOTOR_X)
    for sx in (-1, 1):
        for sy in (-1, 1):
            body -= L.cyl(3.0, z - 4.5, z + 1, L.MOTOR_X + sx * L.MOTOR_HOLES / 2, sy * L.MOTOR_HOLES / 2)
    face, low = L.MOTOR_SQ / 2, z - L.MOTOR_H
    plug = L.block(L.MOTOR_X - 8, L.MOTOR_X + 8, face, face + 5, low + 1, low + 10)      # its cable leaves here, towards the back
    return bd.Compound(children=[named(body, "motor_body", BLACK), named(plug, "motor_plug", bd.Color(0.93, 0.92, 0.86))], label="motor")


def bearing(z, label):
    r = L.cyl(L.BRG_OD, z, z + L.BRG_W) - L.cyl(L.BRG_ID, 0, 99)
    inner, outer = 32.0, 42.2                # the rings' edges; the shields sit back between them
    r -= (L.cyl(outer, z + L.BRG_W - 0.5, z + L.BRG_W + 1) - L.cyl(inner, 0, 99)) + (L.cyl(outer, z - 1, z + 0.5) - L.cyl(inner, -9, 99))
    return named(r, label, STEEL)


def pulley():
    b, od = L.BELT_Z, 20 * L.PITCH / math.pi - 0.508
    p = L.cyl(16, b - 11.5, b - 3.5, L.MOTOR_X) + L.cyl(od, b - 3.5, b + 3.5, L.MOTOR_X) + L.cyl(16, b + 3.5, b + 4.5, L.MOTOR_X)
    return named(p - L.cyl(5, 0, 99, L.MOTOR_X), "pulley", STEEL)


def belt():
    r1, r2 = L.TEETH * L.PITCH / math.pi / 2 - 0.254, 20 * L.PITCH / math.pi / 2 - 0.254

    def loop(off):
        big, small, d = r1 + off, r2 + off, -L.MOTOR_X
        a = math.acos((big - small) / d)
        pts = [(big * math.cos(math.pi - a), big * math.sin(math.pi - a)), (L.MOTOR_X + small * math.cos(math.pi - a), small * math.sin(math.pi - a))]
        quad = bd.make_face(bd.Polyline(pts[0], pts[1], (pts[1][0], -pts[1][1]), (pts[0][0], -pts[0][1]), close=True))
        return bd.Circle(big) + bd.Pos(L.MOTOR_X, 0) * bd.Circle(small) + quad

    return named(bd.Pos(0, 0, L.BELT_Z - 3) * bd.extrude(loop(0.68) - loop(0.05), 6), "belt", BLACK)


def display():
    y, z = -L.Y / 2 + L.WALL, L.OLED_Z0
    pcb = L.block(-L.OLED_W / 2, L.OLED_W / 2, y + 1.65, y + 3.25, z, z + L.OLED_H)
    for sx in (-1, 1):
        for sz in (2.0, L.OLED_H - 2.0):
            pcb -= bd.Pos(sx * (L.OLED_W / 2 - 2), y + 2, z + sz) * bd.Rot(90, 0, 0) * bd.Cylinder(1, 9)
    glass = L.block(-13.15, 13.15, y + 0.05, y + 1.65, z + 4.7, z + 23.1)
    lit = L.block(-10.87, 10.87, y - 0.02, y + 0.05, L.OLED_VIEW_Z - 5.43, L.OLED_VIEW_Z + 5.43)
    pins = [named(L.block(2.54 * i - 0.8, 2.54 * i + 0.8, y + 3.25, y + 3.45, z + L.OLED_H - 2.3, z + L.OLED_H - 0.7), f"display_pin_{n}", BRASS)
            for n, i in enumerate((-1.5, -0.5, 0.5, 1.5), 1)]                               # the four pads for its cable, along the top edge
    return bd.Compound(children=[named(pcb, "display_board", bd.Color(0.05, 0.12, 0.35)), named(glass, "display_glass", BLACK),
                                 named(lit, "display_lit", bd.Color(0.35, 0.85, 1.0)), *pins], label="display")


def encoder():
    y = -L.Y / 2 + L.WALL
    body = L.block(L.KNOB_X - 6, L.KNOB_X + 6, y, y + 6.5, L.KNOB_Z - 6.6, L.KNOB_Z + 6.6)
    out = bd.Pos(L.KNOB_X, y, L.KNOB_Z) * bd.Rot(90, 0, 0)
    body += out * (bd.Cylinder(3.5, L.BUSH_L, align=L.LOW) + bd.Cylinder(3, L.ENC_SHAFT, align=L.LOW))
    nut = out * bd.Pos(0, 0, L.WALL) * bd.extrude(bd.RegularPolygon(5.0, 6, major_radius=False), 2.0)
    pins = [named(L.block(L.KNOB_X + dx - 0.5, L.KNOB_X + dx + 0.5, y + 6.5, y + 10.0, L.KNOB_Z + dz - 0.2, L.KNOB_Z + dz + 0.2), f"encoder_pin_{n}", BRASS)
            for n, (dx, dz) in enumerate(((-2.5, -6.2), (0, -6.2), (2.5, -6.2), (-2.5, 6.2), (2.5, 6.2)), 1)]    # A, common, B; then the switch's two
    return bd.Compound(children=[named(body + nut, "encoder_body", STEEL), *pins], label="encoder")


BEND = 10.0                      # no cable bends tighter: 8 times the width of one of its wires (LAY-18 asks for 4)


def route(points):
    """Straight runs, with every corner rounded to BEND."""
    p = [bd.Vector(*q) for q in points]
    edges, here = [], p[0]
    for a, b, c in zip(p, p[1:], p[2:]):
        u, v = (a - b).normalized(), (c - b).normalized()
        half = math.radians(u.get_angle(v)) / 2
        start, end = b + u * (BEND / math.tan(half)), b + v * (BEND / math.tan(half))
        edges += [bd.Line(here, start), bd.ThreePointArc(start, b + (u + v).normalized() * (BEND / math.sin(half) - BEND), end)]
        here = end
    return bd.Wire([*edges, bd.Line(here, p[-1])])


def wires(points, d):
    path = route(points)
    return bd.sweep((path ^ 0) * bd.Circle(d / 2), path)


# Each cable's way through the case: up from its plug, down in front of the board, along the cover and round the guard ring, up to its part.
# {name: (its header's middle and top, on the board; its plug over that, w h up; the bundle's width; the corners on the way; its end)}
CABLES = {
    "motor": ((5.1, 16.5, 8.6), (5.8, 12.4, 2.8), 3.0, [(-8.9, 62.5, 32), (-26, 53, 32), (-31, 50.5, 6), (L.MOTOR_X, 50, 6), (L.MOTOR_X, 39, 11.5)], (L.MOTOR_X, 26.2, 11.5)),
    "display": ((34.05, 4.5, 7.6), (9.8, 4.5, 2.0), 3.0, [(20.05, 50.5, 32), (25, 33, 32), (32, 27, 6), (41, 6, 6), (38, -32, 6), (6, -76, 6), (0, -78, 38.3)], (0, -89.0, 38.3)),
    "knob": ((50.0, 4.5, 7.6), (11.8, 4.5, 2.0), 3.4, [(36, 50.5, 32), (43, 34, 32), (50, 28, 6), (54, 6, 6), (54, -38, 6), (50, -70, 6), (48, -71, 28.4)], (48, -82.0, 28.4)),
}


def cable_points(name):
    (hx, hy, hz), (_, _, up), _, way, end = CABLES[name]
    return [(L.BOARD_X0 + hx, L.BOARD_Y0 + hy, L.BOARD_Z + hz + 0.05 + up), *way, end]


def cable(name):
    """A bought cable: its plug on the board's header, its wires, and where they fan out to be soldered."""
    (_, _, _), (w, h, up), d, _, end = CABLES[name]
    points = cable_points(name)
    x, y, z = points[0]
    colour = {"motor": bd.Color(0.85, 0.25, 0.15), "display": bd.Color(0.15, 0.45, 0.85), "knob": bd.Color(0.95, 0.70, 0.10)}[name]
    plug = L.block(x - w / 2, x + w / 2, y - h / 2, y + h / 2, z - up, z)
    bundle = wires(points, d)
    face = -L.Y / 2 + L.WALL
    pins = {"display": [(2.54 * i, face + 4.1, L.OLED_Z0 + L.OLED_H - 1.5) for i in (-1.5, -0.5, 0.5, 1.5)],
            "knob": [(L.KNOB_X + dx, face + 10.6, L.KNOB_Z + dz) for dx, dz in ((-2.5, -6.2), (0, -6.2), (2.5, -6.2), (-2.5, 6.2), (2.5, 6.2))]}
    for pin in pins.get(name, ()):
        line = bd.Line(end, pin)
        bundle += bd.sweep((line ^ 0) * bd.Circle(0.6), line)
    return bd.Compound(children=[named(plug, f"cable_{name}_plug", bd.Color(0.93, 0.92, 0.86)), named(bundle, f"cable_{name}_wires", colour)], label=f"cable_{name}")


def foot(x, y, label):
    return named(L.cyl(8, -2.5, 0, x, y), label, BLACK)


def board():
    """KiCad's own STEP of the board once stage 5 has exported it; until then its outline and the sockets' boxes."""
    at = bd.Pos(L.BOARD_X0, L.BOARD_Y0, L.BOARD_Z)
    if BOARD_STEP.exists():
        b = at * bd.import_step(BOARD_STEP)
        b.label = "board.pcb"                # the fit check counts everything under this label as the board (MECH-15)
        return b
    t = BOARD["thickness"]
    pcb = bd.Box(BOARD["w"], BOARD["h"], t, align=(bd.Align.MIN,) * 3)
    for h in BOARD["holes"]:
        pcb -= L.cyl(h["d"], -1, t + 1, h["x"], h["y"])
    return named(at * pcb, "board.pcb", bd.Color(0.05, 0.35, 0.18))


def screw(x, y, under_head, down=True, length=8.0, label="screw"):
    s = L.cyl(5.5, 0, 3) + L.cyl(2.9, -length, 0.1) - L.cyl(2.5, 1.2, 4)
    s = bd.Pos(x, y, under_head) * (s if down else bd.Rot(180, 0, 0) * s)
    return named(s, label, STEEL)


def plugs():
    """The space each plug needs outside its socket: the handle's width and height, and its axis above the board (MECH-10)."""
    top, out = L.BOARD_Z + BOARD["thickness"], []
    for ref, face, w, h, axis in (("J1", 0.1, 13.0, 13.0, 6.5),      # barrel plug: handles are 10 to 12 mm thick
                                  ("J2", 0.1, 12.4, 6.5, 1.63),      # USB-C: the largest moulding the standard allows
                                  ("J3", 2.1, 10.5, 10.5, 2.5)):     # 3.5 mm plug: slim ones are 8 to 10 mm thick
        x, y = L.socket_x(ref), L.BOARD_Y0 + BOARD["h"] + face
        body = bd.Pos(x, y, top + axis) * bd.Rot(-90, 0, 0) * (bd.extrude(bd.RectangleRounded(w, h, 3.2), 30) if ref == "J2" else bd.Cylinder(w / 2, 30, align=L.LOW))
        out.append(named(body, f"access.board.{ref}_plug", bd.Color(0.9, 0.22, 0.27)))
    return out
