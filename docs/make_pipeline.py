"""Generate docs/pipeline.svg for the Blueprint README."""
import sys
from xml.sax.saxutils import escape

W, H = 1040, 1790
FONT = "Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"

PHASE = {
    "define":    {"fill": "#EEF2FF", "stroke": "#4F46E5", "badge": "#4F46E5"},
    "human":     {"fill": "#FEF3C7", "stroke": "#D97706", "badge": "#D97706"},
    "design":    {"fill": "#ECFDF5", "stroke": "#059669", "badge": "#059669"},
    "integrate": {"fill": "#F5F3FF", "stroke": "#7C3AED", "badge": "#7C3AED"},
}
GATE_FILL, GATE_TEXT = "#DCFCE7", "#166534"
FAIL = "#DC2626"
INK, MUTED, LINE = "#111827", "#6B7280", "#374151"

out = []
a = out.append


def box(cx, y, w, h, num, title, sub, phase, tag=None):
    p = PHASE[phase]
    x = cx - w / 2
    a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{p["fill"]}" '
      f'stroke="{p["stroke"]}" stroke-width="2"/>')
    bx, by = x + 34, y + h / 2
    a(f'<circle cx="{bx}" cy="{by}" r="18" fill="{p["badge"]}"/>')
    fs = 15 if len(num) == 1 else 12
    a(f'<text x="{bx}" y="{by + fs * 0.35}" text-anchor="middle" font-size="{fs}" '
      f'font-weight="700" fill="#fff">{escape(num)}</text>')
    tx = x + 64
    a(f'<text x="{tx}" y="{y + h / 2 - 4}" font-size="17" font-weight="700" fill="{INK}">{escape(title)}</text>')
    a(f'<text x="{tx}" y="{y + h / 2 + 17}" font-size="13" fill="{MUTED}">{escape(sub)}</text>')
    if tag:
        tw = len(tag) * 7.5 + 16
        a(f'<rect x="{x + w - tw - 10}" y="{y + 10}" width="{tw}" height="20" rx="10" fill="{p["badge"]}"/>')
        a(f'<text x="{x + w - tw / 2 - 10}" y="{y + 24}" text-anchor="middle" font-size="11" '
          f'font-weight="700" fill="#fff" letter-spacing="0.6">{escape(tag)}</text>')


def pill(cx, y, w, h, text, fill, stroke, color, size=16, bold=True):
    a(f'<rect x="{cx - w / 2}" y="{y}" width="{w}" height="{h}" rx="{h / 2}" fill="{fill}" '
      f'stroke="{stroke}" stroke-width="2"/>')
    a(f'<text x="{cx}" y="{y + h / 2 + size * 0.35}" text-anchor="middle" font-size="{size}" '
      f'font-weight="{700 if bold else 400}" fill="{color}">{escape(text)}</text>')


def gate(cx, cy, text):
    label = "\u2713 " + text
    w = len(label) * 6.6 + 22
    a(f'<rect x="{cx - w / 2}" y="{cy - 12}" width="{w}" height="24" rx="12" fill="{GATE_FILL}" '
      f'stroke="#86EFAC" stroke-width="1"/>')
    a(f'<text x="{cx}" y="{cy + 4.2}" text-anchor="middle" font-size="12" font-weight="600" '
      f'fill="{GATE_TEXT}">{escape(label)}</text>')


def path(d, dashed=False, color=LINE, marker="arrow"):
    dash = ' stroke-dasharray="7 6"' if dashed else ""
    a(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2"{dash} '
      f'stroke-linejoin="round" marker-end="url(#{marker})"/>')


def fail_label(x, y, text, anchor="middle", rotate=None):
    rot = f' transform="rotate({rotate} {x} {y})"' if rotate is not None else ""
    a(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="12" font-weight="600" '
      f'fill="{FAIL}"{rot}>{escape(text)}</text>')


a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
  f'font-family="{FONT}">')
a('<defs>'
  f'<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
  f'<path d="M0,0 L10,5 L0,10 z" fill="{LINE}"/></marker>'
  f'<marker id="fail" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
  f'<path d="M0,0 L10,5 L0,10 z" fill="{FAIL}"/></marker>'
  '</defs>')
a(f'<rect width="{W}" height="{H}" rx="20" fill="#FFFFFF"/>')

# Title
a(f'<text x="500" y="52" text-anchor="middle" font-size="28" font-weight="800" fill="{INK}">Blueprint pipeline</text>')
a(f'<text x="500" y="80" text-anchor="middle" font-size="14" fill="{MUTED}">'
  'From a plain-language idea to a kit you can order, build and flash. Every arrow is a gate.</text>')

BW, BH = 300, 80
# Define phase
pill(500, 110, 320, 60, "Your idea + constraints", "#F9FAFB", "#9CA3AF", INK)
# Workflow choices made at intake
def choice(cx, title, a_opt, b_opt):
    x = cx - 135
    a(f'<rect x="{x}" y="104" width="270" height="72" rx="12" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.5" stroke-dasharray="5 4"/>')
    a(f'<text x="{cx}" y="126" text-anchor="middle" font-size="11" font-weight="700" fill="{MUTED}" letter-spacing="1.2">{escape(title)}</text>')
    for i, (label, fill, stroke, color) in enumerate([a_opt, b_opt]):
        px = x + 12 + i * 126
        a(f'<rect x="{px}" y="138" width="120" height="26" rx="13" fill="{fill}" stroke="{stroke}"/>')
        a(f'<text x="{px + 60}" y="155.5" text-anchor="middle" font-size="12" font-weight="600" fill="{color}">{escape(label)}</text>')
choice(175, "MECHANICAL PROCESS", ("3D printed", "#ECFDF5", "#6EE7B7", "#047857"), ("CNC machined", "#ECFDF5", "#6EE7B7", "#047857"))
choice(825, "ELECTRONICS MODE", ("Custom PCB", "#ECFDF5", "#6EE7B7", "#047857"), ("Modules", "#ECFDF5", "#6EE7B7", "#047857"))
a(f'<text x="175" y="196" text-anchor="middle" font-size="11" fill="{MUTED}">chosen at intake</text>')
a(f'<text x="825" y="196" text-anchor="middle" font-size="11" fill="{MUTED}">chosen at intake</text>')
path("M500,170 V218")
box(500, 220, BW, BH, "1", "Intake & requirements", "Testable requirements, PRD.md", "define")
path("M500,300 V368")
gate(500, 334, "every requirement testable")
box(500, 370, BW, BH, "2", "System architect", "Blocks, power budget, interfaces", "define")
path("M500,450 V518")
gate(500, 484, "coverage + 30% power margin")
box(500, 520, BW, BH, "3", "Concept approval", "You approve before build work", "human", tag="HUMAN")
# change loop 3 -> 2
path("M350,560 H300 V410 H348", color="#D97706")
a(f'<text x="290" y="490" text-anchor="end" font-size="12" font-weight="600" fill="#B45309">change</text>')

# Parallel design group
a(f'<rect x="40" y="660" width="920" height="140" rx="16" fill="#F0FDF4" stroke="#6EE7B7" '
  f'stroke-width="1.5" stroke-dasharray="6 5"/>')
a(f'<text x="215" y="686" font-size="12" font-weight="700" fill="#047857" letter-spacing="1.2">PARALLEL DESIGN WORK</text>')
path("M500,600 V698")
path("M500,640 H190 V698")
path("M500,640 H810 V698")
a(f'<rect x="623" y="628" width="66" height="24" rx="12" fill="#FEF3C7" stroke="#FCD34D"/>')
a(f'<text x="656" y="644" text-anchor="middle" font-size="12" font-weight="600" fill="#92400E">approve</text>')

PW = 270
box(190, 700, PW, BH, "4a", "Electronics", "Schematic or module pick", "design")
box(500, 700, PW, BH, "4b", "Mechanical CAD", "build123d, FDM or CNC rules", "design")
box(810, 700, PW, BH, "4c", "Firmware", "PlatformIO + self-test", "design")

# 4a -> 5
path("M190,780 V868")
gate(190, 825, "ERC / pins + levels OK")
box(190, 870, PW, BH, "5", "PCB or wiring", "KiCad board, or harness", "design")

# 4b -> 6
path("M500,780 V1018")
gate(500, 900, "DFM check OK")
# 5 -> 6
path("M190,950 V1060 H348")
gate(190, 1012, "DRC clean / wiring complete")
box(500, 1020, BW, BH, "6", "Fit check", "Board or modules inside case", "integrate")
# 6 -> 5 change request
path("M400,1020 V978 H300 V954", dashed=True, color=FAIL, marker="fail")
fail_label(372, 970, "change request")
# 6 -> 4b change request
path("M610,1020 V784", dashed=True, color=FAIL, marker="fail")
fail_label(620, 905, "change request", anchor="start")

# 4c -> 7
path("M810,780 V1210 H652")
gate(810, 990, "builds, self-test passes")
# 6 -> 7
path("M500,1100 V1168")
gate(500, 1134, "zero interference")
box(500, 1170, BW, BH, "7", "Sourcing & BOM", "Live stock, grouped orders", "integrate")
path("M500,1250 V1318")
gate(500, 1284, "every line orderable")
box(500, 1320, BW, BH, "8", "Assembly guide", "IKEA-style steps + renders", "integrate")
path("M500,1400 V1468")
gate(500, 1434, "BOM and steps match")
box(500, 1470, BW, BH, "9", "Package & review", "Sceptical chief-engineer review", "integrate")
path("M500,1550 V1618")
gate(500, 1584, "every requirement traced")
pill(500, 1620, 360, 60, "Design package (zip)", "#111827", "#111827", "#FFFFFF")

# 9 -> orchestrator re-route
path("M650,1510 H995 V260 H652", dashed=True, color=FAIL, marker="fail")
fail_label(1013, 885, "gaps found: orchestrator re-routes", rotate=-90)

# Legend
ly = 1730
a(f'<line x1="150" y1="{ly}" x2="200" y2="{ly}" stroke="{LINE}" stroke-width="2" marker-end="url(#arrow)"/>')
a(f'<text x="210" y="{ly + 4}" font-size="13" fill="{INK}">gate passed, hand over</text>')
a(f'<line x1="400" y1="{ly}" x2="450" y2="{ly}" stroke="{FAIL}" stroke-width="2" stroke-dasharray="7 6" marker-end="url(#fail)"/>')
a(f'<text x="460" y="{ly + 4}" font-size="13" fill="{INK}">failure or change request</text>')
a(f'<rect x="660" y="{ly - 11}" width="22" height="22" rx="5" fill="#F3F4F6" stroke="#9CA3AF"/>')
a(f'<text x="671" y="{ly + 4}" text-anchor="middle" font-size="11" font-weight="700" fill="{INK}">{{}}</text>')
a(f'<text x="692" y="{ly + 4}" font-size="13" fill="{INK}">all stages share design_spec.json</text>')

a('</svg>')

with open(sys.argv[1], "w") as f:
    f.write("\n".join(out))
