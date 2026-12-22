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


def harness_csv(wires: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["wire", "signal", "from", "to", "colour", "awg", "current_mA", "connector", "length_mm"])
    for i, h in enumerate(wires, 1):
        w.writerow([f"W{i}", h.get("signal", ""), h.get("from", ""), h.get("to", ""), h.get("colour", ""),
                    h.get("awg", ""), h.get("current_mA", ""), h.get("connector", ""), h.get("length_mm", "")])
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


def diagram_svg(spec: dict, modules: list[dict], wires: list[dict]) -> str:
    """The MCU in a left column, the other modules in a right column.

    A wire between the columns runs through its own lane in the gap. A wire
    between two modules of one column (a daisy chain) runs on that column's
    outer side, so it never looks like a branch of another wire. Each wire is
    labelled with its harness.csv number at both ends.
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

    def col_of(end: str) -> int | None:
        return column.get(end.partition(":")[0])

    cross = [i for i, w in enumerate(wires) if col_of(w.get("from", "")) != col_of(w.get("to", ""))]
    outer = {0: [i for i, w in enumerate(wires) if col_of(w.get("from", "")) == col_of(w.get("to", "")) == 0],
             1: [i for i, w in enumerate(wires) if col_of(w.get("from", "")) == col_of(w.get("to", "")) == 1]}
    box_w, row, head, gap_y, step = 200, 22, 30, 28, 14
    margin = 40 + len(outer[0]) * step + (20 if outer[0] else 0)
    left_x = margin
    gap_x0 = left_x + box_w + 40
    right_x = gap_x0 + max(len(cross), 1) * step + 40
    anchors: dict[str, tuple[float, float, float]] = {}  # "mid:pin" -> (left edge x, right edge x, y)
    parts: list[str] = []

    def draw_column(mods: list[dict], x: float, labels_right: bool) -> float:
        y = 60
        for m in mods:
            pins = pins_used.get(m["id"]) or []
            h = head + max(len(pins), 1) * row + 8
            parts.append(f'<rect x="{x}" y="{y}" width="{box_w}" height="{h}" rx="6" fill="#f6f7f9" stroke="#333"/>')
            parts.append(f'<text x="{x + 10}" y="{y + 20}" font-weight="bold">{escape(m["id"])}</text>')
            parts.append(f'<text x="{x + box_w - 10}" y="{y + 20}" text-anchor="end" fill="#666" font-size="11">'
                         f'{escape(m.get("name", ""))[:28]}</text>')
            for i, pin in enumerate(pins):
                py = y + head + i * row + row / 2 + 4
                tx, anchor = (x + box_w - 12, "end") if labels_right else (x + 12, "start")
                parts.append(f'<text x="{tx}" y="{py + 4}" text-anchor="{anchor}">{escape(pin)}</text>')
                anchors[f"{m['id']}:{pin}"] = (x, x + box_w, py)
            y += h + gap_y
        return y

    h_left = draw_column(left, left_x, True)
    h_right = draw_column(right, right_x, False)

    def lane_for(i: int) -> tuple[float, str, str]:
        """(lane x, side of the from-pin, side of the to-pin): 'l' or 'r' edge."""
        a_col = col_of(wires[i].get("from", ""))
        if i in cross:
            x = gap_x0 + cross.index(i) * step
            return (x, "r", "l") if a_col == 0 else (x, "l", "r")
        if a_col == 1:
            return right_x + box_w + 20 + outer[1].index(i) * step, "r", "r"
        return margin - 20 - outer[0].index(i) * step, "l", "l"

    dots: set[tuple[float, float]] = set()
    for i, w in enumerate(wires):
        a, b = anchors.get(w.get("from", "")), anchors.get(w.get("to", ""))
        if not a or not b:
            continue
        lane, sa, sb = lane_for(i)
        ax, bx = (a[1] if sa == "r" else a[0]), (b[1] if sb == "r" else b[0])
        colour = COLOURS.get(str(w.get("colour", "")).lower(), "#777777")
        tip = f'W{i + 1} {w.get("signal", "")} · {w.get("awg", "")} AWG'
        parts.append(f'<polyline points="{ax},{a[2]} {lane},{a[2]} {lane},{b[2]} {bx},{b[2]}" fill="none" '
                     f'stroke="{colour}" stroke-width="2.5"><title>{escape(tip)}</title></polyline>')
        for x, y, side in ((ax, a[2], sa), (bx, b[2], sb)):
            dots.add((x, y))
            lx, anchor = (x + 6, "start") if side == "r" else (x - 6, "end")
            parts.append(f'<text x="{lx}" y="{y - 5}" text-anchor="{anchor}" font-size="10" fill="#444">W{i + 1}</text>')
    parts += [f'<circle cx="{x}" cy="{y}" r="3" fill="#333"/>' for x, y in sorted(dots)]
    height = max(h_left, h_right) + 20
    width = right_x + box_w + 40 + len(outer[1]) * step + (20 if outer[1] else 0)
    title = escape(f"Wiring: {(spec.get('meta') or {}).get('name', '')}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height + 20}" '
            f'viewBox="0 0 {width} {height + 20}" font-family="Helvetica, Arial, sans-serif" font-size="13">\n'
            f'<rect width="100%" height="100%" fill="white"/>\n'
            f'<text x="{left_x}" y="34" font-size="16" font-weight="bold">{title}</text>\n'
            + "\n".join(parts) +
            f'\n<text x="{left_x}" y="{height + 8}" fill="#666" font-size="11">Generated from design_spec.json. '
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
