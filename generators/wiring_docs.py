"""Write the modules-mode wiring package from spec.wiring (stage 5).

  electronics/harness.csv          one row per wire, the builder's cutting list
  electronics/wiring_diagram.svg   every module, every wire in its colour
  electronics/modules.md           what to buy and where each pinout comes from

All three come from spec.wiring.modules and spec.wiring.harness, so the
documents can't disagree with the wiring the gates checked.
"""
from __future__ import annotations

import csv
import io
import sys
from html import escape

from gates.common import SpecError, mcu_module_id
from generators.common import Outputs, main

NAME = "wiring_docs"

COLOURS = {
    "black": "#222222", "red": "#d62828", "blue": "#1d5fd1", "yellow": "#e0b000", "green": "#2a9d3c",
    "white": "#9a9a9a", "orange": "#ef7d00", "purple": "#7b3fbf", "brown": "#7a4a1f", "grey": "#777777",
    "gray": "#777777", "pink": "#e05a9c",
}


def ends(wire: dict) -> str:
    """The connector column: one plug for both ends, or how each end joins when they differ (WIRE-13)."""
    plug = wire.get("connector") or ""
    if not (wire.get("from_end") or wire.get("to_end")):
        return plug
    return ", ".join(f"{wire.get(f'{end}_end') or plug} at {(wire.get(end) or '').partition(':')[0]}" for end in ("from", "to"))


def harness_csv(wires: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["wire", "signal", "from", "to", "colour", "awg", "current_mA", "connector", "length_mm"])
    for i, h in enumerate(wires, 1):
        w.writerow([f"W{i}", h.get("signal", ""), h.get("from", ""), h.get("to", ""), h.get("colour", ""),
                    h.get("awg", ""), h.get("current_mA", ""), ends(h), h.get("length_mm", "")])
    return buf.getvalue()


def modules_md(spec: dict, modules: list[dict], wires: list[dict]) -> str:
    used: dict[str, list[str]] = {}
    for h in wires:
        for end in (h.get("from", ""), h.get("to", "")):
            mid, _, pin = end.partition(":")
            if pin and pin not in used.setdefault(mid, []):
                used[mid].append(pin)
    name = (spec.get("meta") or {}).get("name", "")
    lines = [f"# Modules: {name}", "",
             "Generated from design/design_spec.json (`python -m generators.wiring_docs`). Do not edit.", "",
             "| Module | Part | Qty | Supply | Listing | Pinout source |", "|---|---|---|---|---|---|"]
    for m in modules:
        sv = m.get("supply_v") or []
        supply = f"{sv[0]}–{sv[1]} V" if len(sv) == 2 else ""
        lines.append(f"| `{m.get('id')}` | {m.get('name', '')} | {m.get('qty', 1)} | {supply} | "
                     f"{m.get('url', '')} | {m.get('pinout_url', '')} |")
    lines += ["", "## Pins used", ""]
    for m in modules:
        pins = used.get(m.get("id"), [])
        lines.append(f"- `{m.get('id')}`: {', '.join(pins) if pins else 'none'}")
    lines += ["", f"Wires: {len(wires)}; the cutting list is `harness.csv`, the drawing `wiring_diagram.svg`.", ""]
    return "\n".join(lines)


BOX_W, HEAD, ROW, GAP_Y, LANE = 220, 44, 22, 28, 14
CLEAR = 6           # two lines closer than this read as one
LETTER = 0.56       # a letter's width over its font size, on the wide side


def fit(text: str, width: float, size: float) -> str:
    """The text, cut to fit: modules.md has it in full."""
    room = int(width / (LETTER * size))
    return text if len(text) <= room else text[:room - 1].rstrip(" ,") + "…"


def wire_label(numbers: list[int]) -> str:
    """The wires at one pin: 'W4', 'W1, W2', 'W8–W10'."""
    runs: list[list[int]] = []
    for n in sorted(numbers):
        if runs and runs[-1][-1] == n - 1:
            runs[-1].append(n)
        else:
            runs.append([n])
    return ", ".join(f"W{r[0]}–W{r[-1]}" if len(r) > 2 else ", ".join(f"W{n}" for n in r) for r in runs)


def diagram_svg(spec: dict, modules: list[dict], wires: list[dict]) -> str:
    """The MCU in a left column, the other modules in a right column.

    A wire between the columns runs through its own lane in the gap. A wire
    between two modules of one column (a daisy chain) runs on that column's
    outer side, so it never looks like a branch of another wire. A module
    moves down half a row when one of its wires would run along another's.
    Each wire is labelled with its harness.csv number at both ends.
    """
    mcu = mcu_module_id(spec)
    pins_used: dict[str, list[str]] = {m["id"]: [] for m in modules}
    for h in wires:
        for end in (h.get("from", ""), h.get("to", "")):
            mid, _, pin = end.partition(":")
            if mid in pins_used and pin and pin not in pins_used[mid]:
                pins_used[mid].append(pin)

    left = [m for m in modules if m["id"] == mcu] or modules[:1]
    right = [m for m in modules if m not in left]
    column = {m["id"]: 0 for m in left} | {m["id"]: 1 for m in right}

    # ---- which side of its box each wire end leaves from, and the label it shares there
    drawn: list[tuple[int, str, str, str, str]] = []  # wire, from, side, to, side
    outer: dict[int, list[int]] = {0: [], 1: []}
    cross: list[int] = []
    at: dict[tuple[str, str], list[int]] = {}         # (pin, side) -> the wires there
    for i, w in enumerate(wires):
        a, b = w.get("from", ""), w.get("to", "")
        ca, cb = (column.get(e.partition(":")[0]) if e.partition(":")[2] else None for e in (a, b))
        if ca is None or cb is None:
            continue
        (cross if ca != cb else outer[ca]).append(i)
        sides = ("r", "l") if ca < cb else ("l", "r") if ca > cb else ("r", "r") if ca else ("l", "l")
        drawn.append((i, a, sides[0], b, sides[1]))
        for ref, side in zip((a, b), sides):
            at.setdefault((ref, side), []).append(i)

    def room(col: int, side: str) -> float:
        """From a column's edge to the first lane: enough for the longest label on that side."""
        return 14 + max((LETTER * 10 * len(wire_label([i + 1 for i in found])) for (ref, s), found in at.items()
                         if s == side and column[ref.partition(":")[0]] == col), default=0)

    left_x = 40 + (room(0, "l") + len(outer[0]) * LANE if outer[0] else 0)
    lanes = {i: left_x - room(0, "l") - n * LANE for n, i in enumerate(outer[0])}
    gap_x0 = left_x + BOX_W + max(40, room(0, "r"))
    lanes |= {i: gap_x0 + n * LANE for n, i in enumerate(cross)}
    right_x = gap_x0 + max(len(cross), 1) * LANE + max(40, room(1, "l")) - LANE
    lanes |= {i: right_x + BOX_W + room(1, "r") + n * LANE for n, i in enumerate(outer[1])}

    # ---- the boxes
    anchors: dict[str, tuple[float, float, float]] = {}  # "mid:pin" -> (left edge x, right edge x, y)
    parts: list[str] = []

    def pin_y(top: float, n: int) -> float:
        return top + HEAD + n * ROW + ROW / 2 + 4

    def runs_along(m: dict, top: float) -> bool:
        """Whether a wire into this module would lie on the line of another one, on its way out of the MCU."""
        for n, pin in enumerate(pins_used[m["id"]]):
            for ref, (_, _, y) in anchors.items():
                if column[ref.partition(":")[0]] == 0 and abs(y - pin_y(top, n)) < CLEAR and any(
                        i != j and lanes[i] > lanes[j]
                        for i in at.get((ref, "r"), []) for j in at.get((f"{m['id']}:{pin}", "l"), [])):
                    return True
        return False

    def draw_column(mods: list[dict], x: float, labels_right: bool) -> float:
        y = 60.0
        for m in mods:
            pins = pins_used.get(m["id"]) or []
            if not labels_right and runs_along(m, y):
                y += ROW / 2
            h = HEAD + max(len(pins), 1) * ROW + 8
            parts.append(f'<rect x="{x:g}" y="{y:g}" width="{BOX_W}" height="{h}" rx="6" fill="#f6f7f9" stroke="#333"/>')
            heading = escape(fit(m["id"], BOX_W - 20, 13))
            parts.append(f'<text x="{x + 10:g}" y="{y + 19:g}" font-weight="bold">{heading}</text>')
            parts.append(f'<text x="{x + 10:g}" y="{y + 35:g}" fill="#666" font-size="11">'
                         f'{escape(fit(m.get("name", ""), BOX_W - 20, 11))}</text>')
            for n, pin in enumerate(pins):
                tx, anchor = (x + BOX_W - 12, "end") if labels_right else (x + 12, "start")
                parts.append(f'<text x="{tx:g}" y="{pin_y(y, n) + 4:g}" text-anchor="{anchor}">{escape(pin)}</text>')
                anchors[f"{m['id']}:{pin}"] = (x, x + BOX_W, pin_y(y, n))
            y += h + GAP_Y
        return y

    height = max(draw_column(left, left_x, True), draw_column(right, right_x, False)) + 20

    # ---- the wires, then the dots and numbers on top of them
    for i, a, sa, b, sb in drawn:
        w, lane = wires[i], lanes[i]
        ax, ay, bx, by = anchors[a][sa == "r"], anchors[a][2], anchors[b][sb == "r"], anchors[b][2]
        colour = COLOURS.get(str(w.get("colour", "")).lower(), "#777777")
        tip = f'W{i + 1} {w.get("signal", "")} · {w.get("awg", "")} AWG'
        parts.append(f'<polyline points="{ax:g},{ay:g} {lane:g},{ay:g} {lane:g},{by:g} {bx:g},{by:g}" fill="none" '
                     f'stroke="{colour}" stroke-width="2.5"><title>{escape(tip)}</title></polyline>')
    for (ref, side), found in at.items():
        x, y = anchors[ref][side == "r"], anchors[ref][2]
        lx, anchor = (x + 6, "start") if side == "r" else (x - 6, "end")
        parts.append(f'<circle cx="{x:g}" cy="{y:g}" r="3" fill="#333"/>')
        parts.append(f'<text x="{lx:g}" y="{y - 5:g}" text-anchor="{anchor}" font-size="10" fill="#444" paint-order="stroke" '
                     f'stroke="white" stroke-width="3">{wire_label([i + 1 for i in found])}</text>')

    width = right_x + BOX_W + 40 + (room(1, "r") + len(outer[1]) * LANE if outer[1] else 0)
    title = escape(f"Wiring: {(spec.get('meta') or {}).get('name', '')}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" height="{height + 20:g}" '
            f'viewBox="0 0 {width:g} {height + 20:g}" font-family="Helvetica, Arial, sans-serif" font-size="13">\n'
            f'<rect width="100%" height="100%" fill="white"/>\n'
            f'<text x="{left_x:g}" y="34" font-size="16" font-weight="bold">{title}</text>\n'
            + "\n".join(parts) +
            f'\n<text x="{left_x:g}" y="{height + 8:g}" fill="#666" font-size="11">Generated from design_spec.json. '
            f'W numbers are the rows of harness.csv: each is one physical wire.</text>\n</svg>\n')


def generate(spec: dict) -> Outputs:
    wiring = spec.get("wiring") or {}
    modules = [m for m in wiring.get("modules") or [] if m.get("id")]
    wires = wiring.get("harness") or []
    if not modules or not wires:
        raise SpecError("wiring.modules and wiring.harness are needed: nothing to draw")
    return {
        "electronics/harness.csv": harness_csv(wires),
        "electronics/wiring_diagram.svg": diagram_svg(spec, modules, wires),
        "electronics/modules.md": modules_md(spec, modules, wires),
    }


if __name__ == "__main__":
    sys.exit(main(generate, NAME, __doc__))
