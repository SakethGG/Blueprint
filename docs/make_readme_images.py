"""Generate the README illustrations in docs/images/.

    python3 docs/make_readme_images.py

Writes hero.svg, workflows.svg and gates.svg. They use the website's look
(blueprint blue, white line work, a yellow accent) and embed the site's fonts,
so they render the same on GitHub as in a browser.
"""
import base64
import math
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "site" / "fonts"
OUT = ROOT / "docs" / "images"

ACCENT = "#ffde59"
WHITE = "#ffffff"
SOFT = "#e0f1ff"
DIM = "#a9c6f5"
FAIL = "#ff9b8a"
PASS = "#8ef0b4"
SANS = "Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
HEAD = "Space, Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "Plex, ui-monospace, SFMono-Regular, Menlo, monospace"


def font_face():
    faces = []
    for family, name, weight in (("Inter", "inter", "100 900"),
                                 ("Space", "space-grotesk", "300 700"),
                                 ("Plex", "mono", "500")):
        data = base64.b64encode((FONTS / f"{name}.woff2").read_bytes()).decode()
        faces.append(f"@font-face{{font-family:{family};font-weight:{weight};"
                     f"src:url(data:font/woff2;base64,{data}) format('woff2')}}")
    return "".join(faces)


class Svg:
    def __init__(self, w, h, title):
        self.w, self.h, self.title = w, h, title
        self.parts = []

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, size=16, fill=WHITE, weight=400, family=SANS,
             anchor="start", spacing=0, opacity=1):
        op = f' opacity="{opacity}"' if opacity != 1 else ""
        ls = f' letter-spacing="{spacing}"' if spacing else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" '
                 f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{ls}{op}>'
                 f'{escape(s)}</text>')

    def label(self, x, y, s, fill=SOFT, size=13, anchor="start"):
        self.text(x, y, s.upper(), size=size, fill=fill, weight=500, family=MONO,
                  anchor=anchor, spacing=1.3)

    def poly(self, pts, fill="none", stroke=WHITE, sw=2, extra=""):
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        self.add(f'<polygon points="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" '
                 f'stroke-linejoin="round"{extra}/>')

    def path(self, d, stroke=WHITE, sw=2, fill="none", dash=None, marker=None, opacity=1):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        mk = f' marker-end="url(#{marker})"' if marker else ""
        op = f' opacity="{opacity}"' if opacity != 1 else ""
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" '
                 f'stroke-linecap="round" stroke-linejoin="round"{da}{mk}{op}/>')

    def rect(self, x, y, w, h, rx=10, fill="none", stroke=WHITE, sw=2, dash=None):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
                 f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{da}/>')

    def circle(self, cx, cy, r, fill="none", stroke=WHITE, sw=2):
        self.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{fill}" '
                 f'stroke="{stroke}" stroke-width="{sw}"/>')

    def render(self, desc):
        w, h = self.w, self.h
        defs = f"""<defs>
<style>{font_face()}</style>
<radialGradient id="bg" cx="70%" cy="40%" r="85%">
  <stop offset="0" stop-color="#1d60d6"/><stop offset=".55" stop-color="#114cbe"/>
  <stop offset="1" stop-color="#0d3c9e"/>
</radialGradient>
<pattern id="fine" width="32" height="32" patternUnits="userSpaceOnUse">
  <path d="M32 0H0V32" fill="none" stroke="#d2edff" stroke-opacity=".07" stroke-width="1"/>
</pattern>
<pattern id="coarse" width="128" height="128" patternUnits="userSpaceOnUse">
  <path d="M128 0H0V128" fill="none" stroke="#d2edff" stroke-opacity=".13" stroke-width="1"/>
</pattern>
<marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
  <path d="M1 1 9 5 1 9" fill="none" stroke="{WHITE}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
</marker>
<marker id="arrow-y" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
  <path d="M1 1 9 5 1 9" fill="none" stroke="{ACCENT}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
</marker>
<marker id="arrow-f" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
  <path d="M1 1 9 5 1 9" fill="none" stroke="{FAIL}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
</marker>
<marker id="arrow-p" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
  <path d="M1 1 9 5 1 9" fill="none" stroke="{PASS}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
</marker>
</defs>"""
        body = "\n".join(self.parts)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" '
                f'height="{h}" role="img" aria-labelledby="t d">\n'
                f'<title id="t">{escape(self.title)}</title><desc id="d">{escape(desc)}</desc>\n'
                f'{defs}\n'
                f'<rect width="{w}" height="{h}" rx="18" fill="url(#bg)"/>\n'
                f'<rect width="{w}" height="{h}" rx="18" fill="url(#fine)"/>\n'
                f'<rect width="{w}" height="{h}" rx="18" fill="url(#coarse)"/>\n'
                f'{body}\n</svg>\n')


# ---------- isometric helpers ----------

C30, S30 = math.cos(math.radians(30)), 0.5


def iso(ox, oy, s):
    def p(x, y, z):
        return (ox + (x - y) * C30 * s, oy + (x + y) * S30 * s - z * s)
    return p


def iso_box(svg, p, x, y, z, dx, dy, dz, stroke=WHITE, sw=2, shade=(0.16, 0.08, 0.03)):
    x1, y1, z1 = x + dx, y + dy, z + dz
    top = [p(x, y, z1), p(x1, y, z1), p(x1, y1, z1), p(x, y1, z1)]
    right = [p(x1, y, z), p(x1, y1, z), p(x1, y1, z1), p(x1, y, z1)]
    front = [p(x, y1, z), p(x1, y1, z), p(x1, y1, z1), p(x, y1, z1)]
    for face, a in ((right, shade[1]), (front, shade[2]), (top, shade[0])):
        svg.poly(face, fill=f"rgba(255,255,255,{a})", stroke=stroke, sw=sw)


def iso_quad(svg, p, pts, fill="none", stroke=WHITE, sw=2):
    svg.poly([p(*q) for q in pts], fill=fill, stroke=stroke, sw=sw)


def draw_case(svg, ox, oy, s, lift=0.6):
    """An open printed case with its lid lifted above it (exploded view)."""
    p = iso(ox, oy, s)
    L, Wd, H, t = 1.6, 1.0, 0.75, 0.1
    iso_box(svg, p, 0, 0, 0, L, Wd, H)
    # cavity on the top face
    iso_quad(svg, p, [(t, t, H), (L - t, t, H), (L - t, Wd - t, H), (t, Wd - t, H)],
             fill="rgba(8,40,110,.45)", sw=1.6)
    # inner far walls
    svg.path("M{:.1f} {:.1f} L{:.1f} {:.1f} L{:.1f} {:.1f}".format(
        *p(t, Wd - t, H - 0.45), *p(t, t, H - 0.45), *p(L - t, t, H - 0.45)), sw=1.2, opacity=.6)
    svg.path("M{:.1f} {:.1f} L{:.1f} {:.1f}".format(*p(t, t, H), *p(t, t, H - 0.45)), sw=1.2, opacity=.6)
    # vent slots on the front face
    for i in range(4):
        x = 1.0 + i * 0.12
        svg.path("M{:.1f} {:.1f} L{:.1f} {:.1f}".format(*p(x, Wd, 0.2), *p(x, Wd, 0.5)), sw=2.4)
    # lid
    z = H + lift
    iso_box(svg, p, 0, 0, z, L, Wd, 0.08, shade=(0.2, 0.1, 0.05))
    iso_quad(svg, p, [(1.0, 0.3, z + 0.08), (1.35, 0.3, z + 0.08), (1.35, 0.6, z + 0.08), (1.0, 0.6, z + 0.08)],
             fill="rgba(8,40,110,.55)", stroke=ACCENT, sw=1.8)
    # explode guides
    for (x, y) in ((0, Wd), (L, Wd), (L, 0)):
        a, b = p(x, y, H + 0.05), p(x, y, z - 0.05)
        svg.path(f"M{a[0]:.1f} {a[1]:.1f} L{b[0]:.1f} {b[1]:.1f}", sw=1.2, dash="3 5", opacity=.7)


def draw_board(svg, ox, oy, s):
    """A small circuit board with chips and a pin header."""
    p = iso(ox, oy, s)
    iso_box(svg, p, 0, 0, 0, 1.6, 1.0, 0.07, shade=(0.14, 0.08, 0.04))
    iso_box(svg, p, 0.25, 0.25, 0.07, 0.55, 0.5, 0.12, shade=(0.28, 0.12, 0.06))
    iso_box(svg, p, 1.0, 0.2, 0.07, 0.3, 0.25, 0.08, shade=(0.28, 0.12, 0.06))
    for i in range(8):
        x, y, z = 0.12 + i * 0.18, 0.88, 0.07
        cx, cy = p(x, y, z)
        svg.circle(cx, cy, 2.6, fill=ACCENT, stroke="none", sw=0)
    for (a, b) in (((0.8, 0.5), (1.0, 0.33)), ((0.55, 0.75), (0.55, 0.86))):
        pa, pb = p(a[0], a[1], 0.07), p(b[0], b[1], 0.07)
        svg.path(f"M{pa[0]:.1f} {pa[1]:.1f} L{pb[0]:.1f} {pb[1]:.1f}", sw=1.4, opacity=.8)


def draw_code(svg, x, y, w, h):
    svg.rect(x, y, w, h, rx=9, fill="rgba(255,255,255,.08)")
    svg.path(f"M{x} {y + 22} H{x + w}", sw=1.4, opacity=.7)
    for i, c in enumerate((FAIL, ACCENT, PASS)):
        svg.circle(x + 14 + i * 13, y + 11, 3.6, fill=c, stroke="none", sw=0)
    lines = [("void ", "setup() {"), ("  ", "selfTest();"), ("  ", "readSensor();"), ("", "}")]
    for i, (a, b) in enumerate(lines):
        ty = y + 44 + i * 18
        svg.text(x + 12, ty, a, size=12, fill=ACCENT, family=MONO, weight=500)
        svg.text(x + 12 + len(a) * 7.3, ty, b, size=12, fill=SOFT, family=MONO, weight=500)


def draw_bom(svg, x, y, w, h):
    svg.rect(x, y, w, h, rx=9, fill="rgba(255,255,255,.08)")
    for i in range(4):
        ty = y + 22 + i * 24
        svg.rect(x + 12, ty - 9, 13, 13, rx=3, stroke=PASS, sw=1.6)
        svg.path(f"M{x + 15} {ty - 2.5} l3 3 5 -6", stroke=PASS, sw=1.8)
        svg.path(f"M{x + 34} {ty - 2} H{x + w - 46}", sw=2.2, opacity=.85)
        svg.text(x + w - 12, ty + 2, ("₹420", "₹180", "₹95", "₹60")[i], size=11, fill=ACCENT,
                 family=MONO, weight=500, anchor="end")


def draw_guide(svg, x, y, w, h):
    # two pages of an open booklet
    half = w / 2
    svg.path(f"M{x} {y + 6} Q{x + half / 2} {y} {x + half} {y + 8} Q{x + 1.5 * half} {y} {x + w} {y + 6} "
             f"V{y + h} Q{x + 1.5 * half} {y + h - 6} {x + half} {y + h + 2} Q{x + half / 2} {y + h - 6} {x} {y + h} Z",
             fill="rgba(255,255,255,.08)")
    svg.path(f"M{x + half} {y + 8} V{y + h + 2}", sw=1.4, opacity=.8)
    for k, cx in enumerate((x + half / 2, x + 1.5 * half)):
        svg.circle(cx - 20, y + 26, 10, fill=ACCENT, stroke="none", sw=0)
        svg.text(cx - 20, y + 30.5, str(k + 1), size=12, fill="#102755", weight=700, anchor="middle")
        svg.path(f"M{cx - 4} {y + 23} H{cx + 22} M{cx - 4} {y + 31} H{cx + 12}", sw=1.6, opacity=.75)
        # small exploded part sketch
        svg.rect(cx - 24, y + 50, 46, 22, rx=3, sw=1.6)
        svg.path(f"M{cx - 1} {y + 44} V{y + 36}", sw=1.4, marker=None, dash="2 3")
        svg.rect(cx - 24, y + 80, 46, 8, rx=2, sw=1.4)


def draw_mark(svg, cx, cy, scale, stroke=WHITE, sw=2.6):
    d = "M22 2 42 13 22 24 2 13Z M2 13v20l20 11 20-11V13M22 24v20M2 23l20 11 20-11M12 18.5l20-11"
    svg.add(f'<g transform="translate({cx - 22 * scale:.1f} {cy - 23 * scale:.1f}) scale({scale})">'
            f'<path d="{d}" fill="rgba(255,255,255,.06)" stroke="{stroke}" stroke-width="{sw / scale:.2f}" '
            f'stroke-linejoin="round" stroke-linecap="round"/></g>')


def underline(svg, x, y, w):
    svg.path(f"M{x} {y + 6} Q{x + w * .27} {y - 6} {x + w * .72} {y} Q{x + w * .89} {y + 2} {x + w} {y + 6}",
             stroke=ACCENT, sw=4)


# ---------- images ----------

def hero():
    W, H = 1280, 640
    s = Svg(W, H, "Blueprint: describe it, build it")
    # header
    draw_mark(s, 86, 74, 0.9)
    s.text(120, 86, "Blueprint", size=34, weight=700, family=HEAD, spacing=-1.4)
    s.label(W - 64, 82, "idea in  ·  kit out", anchor="end", fill=SOFT)
    s.path(f"M0 132 H{W}", stroke="#e0f1ff", sw=1, opacity=.3)

    # step 1: the idea
    s.label(64, 186, "1  you describe it", fill=ACCENT)
    bx, by, bw, bh = 64, 222, 300, 214
    s.path(f"M{bx + 16} {by} H{bx + bw - 16} Q{bx + bw} {by} {bx + bw} {by + 16} V{by + bh - 16} "
           f"Q{bx + bw} {by + bh} {bx + bw - 16} {by + bh} H{bx + 74} L{bx + 40} {by + bh + 32} "
           f"L{bx + 46} {by + bh} H{bx + 16} Q{bx} {by + bh} {bx} {by + bh - 16} V{by + 16} Q{bx} {by} {bx + 16} {by} Z",
           fill="rgba(255,255,255,.1)")
    quote = ["\u201cA little weather", "station for my desk", "that shows the", "temperature and", "humidity.\u201d"]
    for i, line in enumerate(quote):
        s.text(bx + 26, by + 50 + i * 33, line, size=25, weight=560, family=SANS, spacing=-0.5)
    s.text(bx + 26, by + bh + 64, "Plain words. No CAD,", size=16, fill=SOFT)
    s.text(bx + 26, by + bh + 88, "PCB or firmware skills.", size=16, fill=SOFT)

    # step 2: Blueprint
    s.label(442, 186, "2  your ai agent designs it", fill=ACCENT)
    cx, cy = 560, 345
    s.path(f"M384 {cy} H434", marker="arrow", sw=2.4)
    s.circle(cx, cy, 92, fill="rgba(255,255,255,.05)", stroke="#e0f1ff", sw=1.4)
    s.add(f'<circle cx="{cx}" cy="{cy}" r="116" fill="none" stroke="{ACCENT}" stroke-width="1.6" '
          f'stroke-dasharray="4 9" opacity=".8"/>')
    draw_mark(s, cx, cy - 8, 1.75)
    roles = ["architect", "mech", "electronics", "firmware", "sourcing", "guide"]
    for i, r in enumerate(roles):
        a = math.radians(-90 + i * 60)
        px, py = cx + 116 * math.cos(a), cy + 116 * math.sin(a)
        s.circle(px, py, 6, fill=ACCENT, stroke="none", sw=0)
        lx, ly = cx + 140 * math.cos(a), cy + 140 * math.sin(a) + 4
        anchor = "middle" if abs(math.cos(a)) < .3 else ("start" if math.cos(a) > 0 else "end")
        s.label(lx, ly, r, size=11, fill=SOFT, anchor=anchor)
    s.text(cx, cy + 70, "stages + gates", size=13, fill=SOFT, family=MONO, weight=500, anchor="middle")
    s.text(cx, 536, "Blueprint gives your agent each stage;", size=16, fill=SOFT, anchor="middle")
    s.text(cx, 560, "a real tool checks it before the next.", size=16, fill=SOFT, anchor="middle")

    # step 3: the kit
    s.label(780, 186, "3  you build it", fill=ACCENT)
    s.path(f"M686 {cy} H770", marker="arrow", sw=2.4)
    kx, ky = 780, 204
    s.rect(kx, ky, 436, 376, rx=16, fill="rgba(8,40,110,.25)", stroke="#e0f1ff", sw=1.4, dash="6 6")

    # tiles: case | board on top; code | bom | guide below
    draw_case(s, kx + 100, ky + 96, 50)
    s.label(kx + 112, ky + 172, "printed case", size=11, anchor="middle")
    draw_board(s, kx + 300, ky + 74, 60)
    s.label(kx + 316, ky + 172, "electronics", size=11, anchor="middle")
    s.path(f"M{kx + 20} {ky + 196} H{kx + 416}", stroke="#e0f1ff", sw=1, opacity=.3)
    draw_code(s, kx + 20, ky + 214, 128, 110)
    s.label(kx + 84, ky + 352, "firmware", size=11, anchor="middle")
    draw_bom(s, kx + 162, ky + 214, 120, 110)
    s.label(kx + 222, ky + 352, "parts list", size=11, anchor="middle")
    draw_guide(s, kx + 296, ky + 220, 120, 98)
    s.label(kx + 356, ky + 352, "build guide", size=11, anchor="middle")

    s.text(64, 612, "Order the parts, follow the guide, flash the firmware: it works at first power-on.",
           size=17, fill=WHITE, weight=520)
    return s.render("A plain-language idea goes to your own AI coding agent, which designs it by following "
                    "Blueprint's stages while real tools check every stage, and comes out as a kit: a printed case, electronics, "
                    "firmware, a parts list and a step-by-step build guide.")


def workflows():
    W, H = 1280, 724
    s = Svg(W, H, "Blueprint workflows: two choices, four ways to build")
    s.label(64, 66, "chosen at intake", fill=ACCENT)
    s.text(64, 110, "Two choices, four ways to build", size=38, weight=700, family=HEAD, spacing=-1.2)
    underline(s, 64, 124, 180)

    gx, gy, cw, ch, hw, hh = 300, 272, 456, 190, 236, 112
    # column headers: electronics
    cols = [("custom pcb", "Your own board, factory assembled", "board"),
            ("off-the-shelf modules", "Plug-in boards, keyed wires", "modules")]
    for i, (name, sub, kind) in enumerate(cols):
        x = gx + i * (cw + 16)
        s.rect(x, gy - hh + 6, cw, hh - 28, rx=12, fill="rgba(255,255,255,.07)", stroke="#e0f1ff", sw=1.2)
        if kind == "board":
            draw_board(s, x + 78, gy - hh + 30, 38)
        else:
            p = iso(x + 60, gy - hh + 36, 30)
            iso_box(s, p, 0, 0, 0, 1.2, 0.7, 0.08)
            iso_box(s, p, 1.7, 0.2, 0, 0.7, 0.7, 0.08)
            a, b = p(1.2, 0.35, 0.08), p(1.7, 0.55, 0.08)
            s.path(f"M{a[0]:.1f} {a[1]:.1f} C{a[0] + 20:.1f} {a[1] + 26:.1f} {b[0] - 20:.1f} {b[1] + 26:.1f} {b[0]:.1f} {b[1]:.1f}",
                   stroke=ACCENT, sw=2.4)
        s.label(x + 168, gy - hh + 52, name, fill=ACCENT)
        s.text(x + 168, gy - hh + 76, sub, size=15, fill=SOFT)

    s.label(80, gy - hh + 34, "electronics →", fill=DIM, size=11)
    s.label(80, gy - hh + 58, "parts ↓", fill=DIM, size=11)
    # row headers: mechanical
    rows = [("3d printed", "FDM, home printer", "fdm"), ("cnc machined", "Metal or plastic, drawings", "cnc")]
    for j, (name, sub, kind) in enumerate(rows):
        y = gy + j * (ch + 16)
        s.rect(64, y, hw - 16, ch, rx=12, fill="rgba(255,255,255,.07)", stroke="#e0f1ff", sw=1.2)
        p = iso(64 + 100, y + 72, 40)
        if kind == "fdm":
            iso_box(s, p, 0, 0, 0, 1.4, 0.9, 0.8)
            for k in range(1, 6):
                z = k * 0.13
                a, b, c = p(0, 0.9, z), p(1.4, 0.9, z), p(1.4, 0, z)
                s.path(f"M{a[0]:.1f} {a[1]:.1f} L{b[0]:.1f} {b[1]:.1f} L{c[0]:.1f} {c[1]:.1f}", sw=1, opacity=.55)
            n = p(0.7, 0.45, 1.25)
            s.path(f"M{n[0]:.1f} {n[1] - 26:.1f} V{n[1] - 8:.1f} L{n[0] - 7:.1f} {n[1] - 16:.1f} H{n[0] + 7:.1f} Z",
                   stroke=ACCENT, fill="rgba(255,222,89,.25)", sw=1.8)
            tip = p(0.7, 0.45, 0.8)
            s.path(f"M{n[0]:.1f} {n[1] - 8:.1f} L{tip[0]:.1f} {tip[1]:.1f}", stroke=ACCENT, sw=1.2, dash="2 4")
        else:
            iso_box(s, p, 0, 0, 0, 1.4, 0.9, 0.55)
            for (hx, hy) in ((0.25, 0.22), (1.15, 0.22), (0.25, 0.68), (1.15, 0.68)):
                c = p(hx, hy, 0.55)
                s.add(f'<ellipse cx="{c[0]:.1f}" cy="{c[1]:.1f}" rx="6" ry="3.5" fill="rgba(8,40,110,.6)" '
                      f'stroke="{WHITE}" stroke-width="1.4"/>')
            pocket = [(0.5, 0.3, 0.55), (0.9, 0.3, 0.55), (0.9, 0.6, 0.55), (0.5, 0.6, 0.55)]
            iso_quad(s, p, pocket, fill="rgba(8,40,110,.6)", stroke=ACCENT, sw=1.8)
            m = p(0.7, 0.45, 1.3)
            s.path(f"M{m[0]:.1f} {m[1] - 22:.1f} V{m[1] + 8:.1f}", stroke=ACCENT, sw=5)
            s.path(f"M{m[0] - 9:.1f} {m[1] - 30:.1f} H{m[0] + 9:.1f}", stroke=ACCENT, sw=3)
        s.label(80, y + ch - 42, name, fill=ACCENT)
        s.text(80, y + ch - 18, sub, size=15, fill=SOFT)

    cells = {
        (0, 0): ("Printed case, custom board", "Small products and kits of ten or more", "Snap fits, heat-set inserts, board on bosses"),
        (0, 1): ("Printed case, modules", "The easiest first build, lowest cost", "Fewest wires, mount by the modules' holes"),
        (1, 0): ("Machined body, custom board", "Strong, precise, finished products", "Few setups, round inside corners, tolerances"),
        (1, 1): ("Machined body, modules", "Sturdy one-offs and test rigs", "Tapped holes, drawings, off-the-shelf boards"),
    }
    for (j, i), (title, best, how) in cells.items():
        x, y = gx + i * (cw + 16), gy + j * (ch + 16)
        ref = (j, i) == (0, 1)
        s.rect(x, y, cw, ch, rx=12, fill="rgba(255,222,89,.12)" if ref else "rgba(8,40,110,.28)",
               stroke=ACCENT if ref else "#e0f1ff", sw=2 if ref else 1.2)
        s.text(x + 28, y + 48, title, size=23, weight=650, spacing=-0.4)
        s.label(x + 28, y + 84, "best for", fill=DIM, size=11)
        s.text(x + 28, y + 106, best, size=16, fill=WHITE)
        s.label(x + 28, y + 136, "design thinking", fill=DIM, size=11)
        s.text(x + 28, y + 158, how, size=16, fill=SOFT)
        if ref:
            s.rect(x + cw - 186, y - 13, 164, 26, rx=13, fill=ACCENT, stroke="none", sw=0)
            s.text(x + cw - 104, y + 4.5, "REFERENCE BUILD", size=11, fill="#102755", weight=700,
                   family=MONO, anchor="middle", spacing=1)
    s.text(64, H - 24, "A project can also mix processes per part, such as a machined base with a printed lid.",
           size=15, fill=SOFT)
    return s.render("A two by two grid. Rows: 3D printed or CNC machined parts. Columns: a custom PCB "
                    "or off-the-shelf modules. Each cell says what that combination is best for. "
                    "The printed case with modules is the reference build.")


def gates():
    W, H = 1280, 560
    s = Svg(W, H, "Every arrow is a gate")
    s.label(64, 66, "how blueprint checks its work", fill=ACCENT)
    s.text(64, 110, "Every arrow is a gate", size=38, weight=700, family=HEAD, spacing=-1.2)
    underline(s, 64, 124, 150)
    s.text(W - 64, 102, "The model never grades its own work.", size=18, weight=600, anchor="end")
    s.text(W - 64, 126, "A real tool says pass or fail, with a log.", size=15, fill=SOFT, anchor="end")

    y0 = 220
    # stage card
    def stage(x, num, title, sub):
        s.rect(x, y0, 250, 120, rx=14, fill="rgba(255,255,255,.09)")
        s.circle(x + 36, y0 + 40, 17, fill=ACCENT, stroke="none", sw=0)
        s.text(x + 36, y0 + 46, num, size=16, fill="#102755", weight=700, anchor="middle")
        s.text(x + 64, y0 + 47, title, size=21, weight=650, spacing=-0.4)
        s.text(x + 24, y0 + 90, sub, size=14, fill=SOFT)

    stage(64, "4b", "Mechanical CAD", "case_bottom.py, case_top.py")
    stage(966, "6", "Fit check", "board and modules in the case")

    # the gate
    gx, gy = 640, y0 + 60
    s.path(f"M314 {gy} H{gx - 120}", sw=2.4, marker="arrow")
    s.path(f"M{gx + 120} {gy} H956", stroke=PASS, sw=2.6, marker="arrow-p")
    s.label((gx + 120 + 956) / 2, gy - 14, "pass", fill=PASS, anchor="middle")
    shield = (f"M{gx} {gy - 92} L{gx + 92} {gy - 58} V{gy + 4} C{gx + 92} {gy + 60} {gx + 46} {gy + 84} {gx} {gy + 100} "
              f"C{gx - 46} {gy + 84} {gx - 92} {gy + 60} {gx - 92} {gy + 4} V{gy - 58} Z")
    s.path(shield, fill="rgba(255,255,255,.1)", stroke=WHITE, sw=2.4)
    s.path(f"M{gx - 30} {gy - 14} l22 22 40 -46", stroke=PASS, sw=6)
    s.text(gx, gy + 44, "gate", size=14, fill=SOFT, family=MONO, weight=500, anchor="middle")
    tools = "cad model dfm  ·  interference  ·  ERC/DRC  ·  pio run"
    s.text(gx, y0 - 34, tools, size=13, fill=SOFT, family=MONO, weight=500, anchor="middle")
    s.path(f"M{gx} {y0 - 24} V{gy - 98}", sw=1.2, dash="3 5", opacity=.7)

    # failure loop
    fy = y0 + 196
    s.path(f"M{gx} {gy + 104} V{fy} H189 V{y0 + 128}", stroke=FAIL, sw=2.4, dash="8 7", marker="arrow-f")
    s.label(gx + 14, fy - 30, "fail", fill=FAIL)
    s.rect(300, fy - 22, 340 - 18, 44, rx=22, fill="#0f3e9e", stroke=FAIL, sw=1.6)
    s.text(300 + (322) / 2, fy + 5.5, "The log goes back. Fix only what it names.", size=14,
           fill=WHITE, weight=550, anchor="middle")
    for k in range(3):
        s.circle(gx + 60 + k * 30, fy, 9, fill="none", stroke=FAIL, sw=2)
        s.text(gx + 60 + k * 30, fy + 4.5, str(k + 1), size=11, fill=FAIL, weight=700, anchor="middle")
    s.label(gx + 160, fy + 4.5, "tries, then it asks you", fill=FAIL, size=12)

    s.text(64, H - 30, "Stage 3 is the one human step: you approve the concept before the expensive design work starts.",
           size=15, fill=SOFT)
    return s.render("A stage hands its work to a gate, a real tool such as a DFM check, an interference "
                    "check, ERC or DRC, or a firmware build. On pass the next stage starts. On fail the "
                    "log goes back to the stage, which fixes only what it names, for up to three tries "
                    "before the user is asked.")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in (("hero", hero), ("workflows", workflows), ("gates", gates)):
        (OUT / f"{name}.svg").write_text(fn(), encoding="utf-8")
        print(f"wrote docs/images/{name}.svg")


if __name__ == "__main__":
    main()
