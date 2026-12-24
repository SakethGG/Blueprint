"""Write guide/assembly_guide.md and guide/assembly_guide.html from the spec (stage 8, GUIDE-8).

The guide is: what you need (every BOM line and tool, counted), the safety
notes the build carries, one section per step with its render, parts, tools,
wires and warnings, then troubleshooting. The HTML is the same guide laid
out for printing (one step per block, never split across pages).
"""
from __future__ import annotations

import sys
from html import escape

from gates.common import SpecError
from generators.common import Outputs, main

NAME = "guide_docs"
MD = "guide/assembly_guide.md"
HTML = "guide/assembly_guide.html"

HAZARD_TEXT = {
    "hot": "Hot: a soldering iron is around 300 °C. Hold the part, never the tip, and put the iron back in its stand.",
    "sharp": "Sharp: hold the part by its faces and cut away from your hand.",
    "pinch": "Pinch point: keep fingers clear when the parts close.",
    "battery": "Battery: never short its wires; check the polarity before you connect it.",
    "electrical": "Unplug the USB cable before you touch the wiring.",
}


def blocks(spec: dict) -> list[tuple]:
    """The guide as ('h1'|'h2'|'h3'|'p'|'img'|'list'|'warn'|'table', ...) blocks."""
    asm = spec.get("assembly") or {}
    steps = asm.get("steps") or []
    if not steps:
        raise SpecError("assembly.steps is empty: nothing to write")
    meta, req = spec.get("meta") or {}, spec.get("requirements") or {}
    bom = {line.get("ref"): line for line in spec.get("bom") or []}
    wires = (spec.get("wiring") or {}).get("harness") or []
    out: list[tuple] = [("h1", f"Assembly guide: {meta.get('name', '')}")]
    if req.get("summary"):
        out.append(("p", req["summary"]))
    facts = [f"{len(steps)} steps"]
    if asm.get("est_time_min"):
        facts.append(f"about {asm['est_time_min']:g} minutes")
    out.append(("p", ", ".join(facts) + ". Each step is one thing to do; the picture shows the build after it."))

    out.append(("h2", "What you need"))
    rows = [("Part", "Qty", "BOM ref")]
    for line in spec.get("bom") or []:
        pack = line.get("pack_qty", 1)
        qty = f"{line.get('qty', 1):g}" + (f" pack of {pack:g}" if pack != 1 else "")
        rows.append((line.get("item") or line.get("ref", ""), qty, line.get("ref", "")))
    out.append(("table", rows))
    if asm.get("tools"):
        out.append(("p", "Tools: " + ", ".join(asm["tools"]) + "."))

    hazards = sorted({h for s in steps for h in s.get("hazards") or []})
    if hazards:
        out.append(("h2", "Safety"))
        out += [("warn", HAZARD_TEXT[h]) for h in hazards]

    out.append(("h2", "Steps"))
    for n, step in enumerate(steps, 1):
        out.append(("h3", f"Step {n}: {step['title']}"))
        out.append(("img", f"renders/{step['id']}.png", f"Step {n}"))
        if step.get("text"):
            out.append(("p", step["text"]))
        items = []
        for p in step.get("parts") or []:
            line = bom.get(p["bom"]) or {}
            items.append(f"{p['qty']:g} × {line.get('item', p['bom'])} ({p['bom']})")
        if items:
            out.append(("list", "Parts", items))
        if step.get("wires"):
            wl = []
            for w in step["wires"]:
                i = int(w[1:]) - 1
                h = wires[i] if 0 <= i < len(wires) else {}
                joined = "".join(f"; {h[f'{end}_end']} at {h.get(end)}" for end in ("from", "to") if h.get(f"{end}_end"))
                wl.append(f"{w}: {h.get('from', '?')} → {h.get('to', '?')}, {h.get('colour', '')} wire, "
                          f"{h.get('signal', '')}{joined}")
            out.append(("list", "Wires", wl))
        if step.get("tools"):
            out.append(("list", "Tools", step["tools"]))
        out += [("warn", HAZARD_TEXT[h]) for h in step.get("hazards") or []]

    trouble = asm.get("troubleshooting") or []
    if trouble:
        out.append(("h2", "Troubleshooting"))
        out.append(("table", [("Problem", "What to do")] + [(t["problem"], t["fix"]) for t in trouble]))
    return out


def to_md(bl: list[tuple], source: str = "guide_docs") -> str:
    lines = [f"<!-- Generated from design/design_spec.json by `python -m generators.{source}`. Do not edit. -->", ""]
    for b in bl:
        kind = b[0]
        if kind in ("h1", "h2", "h3"):
            lines += [f"{'#' * int(kind[1])} {b[1]}", ""]
        elif kind == "p":
            lines += [b[1], ""]
        elif kind == "img":
            lines += [f"![{b[2]}]({b[1]})", ""]
        elif kind == "list":
            lines += [f"**{b[1]}:**", ""] + [f"- {i}" for i in b[2]] + [""]
        elif kind == "warn":
            lines += [f"> **⚠ {b[1]}**", ""]
        elif kind == "table":
            head, *rows = b[1]
            lines += ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
            lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows] + [""]
    return "\n".join(lines)


CSS = """body{font-family:Helvetica,Arial,sans-serif;max-width:820px;margin:24px auto;color:#222;line-height:1.45}
h1{font-size:26px}h2{margin-top:32px;border-bottom:2px solid #222;padding-bottom:4px}
.step{page-break-inside:avoid;border:1px solid #ccc;border-radius:8px;padding:12px 16px;margin:16px 0}
.step h3{margin:0 0 8px}img{max-width:100%;border-radius:6px;background:#f0f3f7}
.warn{background:#fff3cd;border-left:5px solid #e0a800;padding:8px 12px;margin:8px 0;font-weight:bold}
table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:4px 8px;text-align:left}
@media print{body{margin:0}.step{break-inside:avoid}}"""


def to_html(bl: list[tuple], title: str, source: str = "guide_docs") -> str:
    out, open_step = [], False
    for b in bl:
        kind = b[0]
        if kind in ("h1", "h2") and open_step:
            out.append("</section>")
            open_step = False
        if kind == "h3":
            if open_step:
                out.append("</section>")
            out.append('<section class="step">')
            open_step = True
        if kind in ("h1", "h2", "h3"):
            out.append(f"<{kind}>{escape(b[1])}</{kind}>")
        elif kind == "p":
            out.append(f"<p>{escape(b[1])}</p>")
        elif kind == "img":
            out.append(f'<img src="{escape(b[1])}" alt="{escape(b[2])}">')
        elif kind == "list":
            out.append(f"<p><b>{escape(b[1])}:</b></p><ul>" + "".join(f"<li>{escape(i)}</li>" for i in b[2]) + "</ul>")
        elif kind == "warn":
            out.append(f'<div class="warn">⚠ {escape(b[1])}</div>')
        elif kind == "table":
            head, *rows = b[1]
            out.append("<table><tr>" + "".join(f"<th>{escape(h)}</th>" for h in head) + "</tr>"
                       + "".join("<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in r) + "</tr>" for r in rows)
                       + "</table>")
    if open_step:
        out.append("</section>")
    return (f'<!DOCTYPE html>\n<!-- Generated from design/design_spec.json by `python -m generators.{source}`. '
            f'Do not edit. -->\n<html lang="en"><head><meta charset="utf-8"><title>{escape(title)}</title>'
            f"<style>{CSS}</style></head><body>\n" + "\n".join(out) + "\n</body></html>\n")


def generate(spec: dict) -> Outputs:
    bl = blocks(spec)
    return {MD: to_md(bl), HTML: to_html(bl, bl[0][1])}


if __name__ == "__main__":
    sys.exit(main(generate, NAME, __doc__))
