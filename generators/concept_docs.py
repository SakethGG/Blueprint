"""Write the concept the user approves at stage 3: design/concept.md, concept.html and block_diagram.svg.

Everything the user needs to say yes or no: what it does, how it's built and
why, the block diagram, the power budget, the cost band against the budget,
lead time and build time, the alternatives weighed, and the open
assumptions. `orchestrator approve` refuses while this is missing or stale.
Needs PyYAML (lead times and labels come from workflows.yaml).
"""
from __future__ import annotations

import sys
from html import escape
from pathlib import Path

from gates.common import SpecError, part_process, workflow
from generators.common import Outputs, main
from generators.guide_docs import to_html, to_md

NAME = "concept_docs"
REPO = Path(__file__).resolve().parent.parent
MD, HTML, SVG = "design/concept.md", "design/concept.html", "design/block_diagram.svg"


def load_workflows() -> dict:
    try:
        import yaml  # type: ignore
    except ImportError as e:
        raise SpecError("concept_docs needs PyYAML to read workflows.yaml: pip install pyyaml") from e
    return yaml.safe_load((REPO / "workflows" / "workflows.yaml").read_text())


def money(r: dict | None) -> str:
    return f"₹{r['low']:,.0f}–{r['high']:,.0f}" if r else "not estimated"


def wrap(text: str, width: int = 32) -> list[str]:
    words, lines, line = text.split(), [], ""
    for w in words:
        if line and len(line) + 1 + len(w) > width:
            lines.append(line)
            line = w
        else:
            line = f"{line} {w}".strip()
    return (lines + [line])[:2] if line else lines[:2]


def diagram(spec: dict) -> str:
    """Blocks in columns by their distance from the MCU: the MCU, what it connects to, what those connect to."""
    arch = spec.get("architecture") or {}
    blocks = {b["id"]: b for b in arch.get("blocks") or [] if b.get("id")}
    links = [l for l in arch.get("links") or [] if l.get("from") in blocks and l.get("to") in blocks]
    hub = next((b for b in blocks if b in ("mcu", "compute")), next(iter(blocks), None))
    layer = {hub: 0} if hub else {}
    frontier = [hub] if hub else []
    while frontier:
        nxt = []
        for a in frontier:
            for l in links:
                for x, y in ((l["from"], l["to"]), (l["to"], l["from"])):
                    if x == a and y not in layer:
                        layer[y] = layer[a] + 1
                        nxt.append(y)
        frontier = nxt
    last = max(layer.values(), default=0) + 1
    for b in blocks:
        layer.setdefault(b, last)
    cols: dict[int, list[str]] = {}
    for b in blocks:
        cols.setdefault(layer[b], []).append(b)
    w, h, gap, step = 250, 62, 22, 330
    tallest = max(len(v) for v in cols.values())
    pos = {}
    for c, ids in cols.items():
        top = 60 + (tallest - len(ids)) * (h + gap) / 2
        for i, bid in enumerate(ids):
            pos[bid] = (30 + c * step, top + i * (h + gap))
    parts = []
    for l in links:
        (ax, ay), (bx, by) = pos[l["from"]], pos[l["to"]]
        if ax == bx:   # same column: between the edges that face each other
            if ay > by:
                (ax, ay), (bx, by) = (bx, by), (ax, ay)
            x1, y1, x2, y2 = ax + w / 2, ay + h, bx + w / 2, by
        else:
            if ax > bx:
                (ax, ay), (bx, by) = (bx, by), (ax, ay)
            x1, y1, x2, y2 = ax + w, ay + h / 2, bx, by + h / 2
        parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#555" stroke-width="2"/>')
        if l.get("signal"):
            lx, ly = x1 + 0.62 * (x2 - x1), y1 + 0.62 * (y2 - y1)   # near the far end, so a fan of lines stays readable
            parts.append(f'<text x="{lx}" y="{ly - 6}" text-anchor="middle" font-size="11" '
                         f'fill="#444" paint-order="stroke" stroke="white" stroke-width="4">{escape(l["signal"])}</text>')
    for bid, (x, y) in pos.items():
        fill = "#e8f1fb" if bid == hub else "#f6f7f9"
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="#333"/>')
        parts.append(f'<text x="{x + 10}" y="{y + 21}" font-weight="bold">{escape(bid)}</text>')
        for i, line in enumerate(wrap(blocks[bid].get("choice", ""))):
            parts.append(f'<text x="{x + 10}" y="{y + 39 + i * 14}" font-size="11" fill="#555">{escape(line)}</text>')
    width = 30 + (max(cols) + 1) * step - (step - w) + 30
    height = 60 + tallest * (h + gap) + 20
    name = escape((spec.get("meta") or {}).get("name", ""))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
            f'font-family="Helvetica, Arial, sans-serif" font-size="13">\n<rect width="100%" height="100%" fill="white"/>\n'
            f'<text x="30" y="34" font-size="16" font-weight="bold">Blocks: {name}</text>\n' + "\n".join(parts) + "\n</svg>\n")


def blocks_of(spec: dict) -> list[tuple]:
    meta, req, arch = spec.get("meta") or {}, spec.get("requirements") or {}, spec.get("architecture") or {}
    if not arch.get("blocks"):
        raise SpecError("architecture.blocks is empty: nothing to present")
    wf_file, wf = load_workflows(), workflow(spec)
    mech = (wf_file.get("mechanical_process") or {}).get(wf["mechanical_process"]) or {}
    elec = (wf_file.get("electronics_mode") or {}).get(wf["electronics_mode"]) or {}
    procs = sorted({wf["mechanical_process"]} | {part_process(spec, p) for p in (spec.get("mechanical") or {}).get("parts") or []})
    answers = {q.get("topic"): q for q in (spec.get("intake") or {}).get("questions") or []}
    out: list[tuple] = [("h1", f"Concept: {meta.get('name', '')}")]
    out.append(("p", (spec.get("intake") or {}).get("restated") or req.get("summary", "")))

    out.append(("h2", "What it does"))
    out.append(("table", [("Req", "What it does", "How you'll check it")] +
                [(q.get("id", ""), q.get("text", ""), q.get("verify_by", "")) for q in req.get("functional") or []]))

    out.append(("h2", "How it's built"))
    rows = [("Choice", "Option", "Why")]
    for topic, entry, label in (("mechanical_process", mech, "Case"), ("electronics_mode", elec, "Electronics")):
        q = answers.get(topic) or {}
        rows.append((label, entry.get("label", wf[topic]), q.get("recommended") or q.get("answer") or ""))
    out.append(("table", rows))
    build = arch.get("build") or {}
    if build:
        out.append(("p", f"Builder: {build.get('skill', '?')} skill, about {build.get('time_min', '?'):g} minutes of "
                         f"hands-on work, soldering: {build.get('soldering', 'not stated')}."))

    out.append(("h2", "Block diagram"))
    out.append(("img", "block_diagram.svg", "Block diagram"))
    out.append(("table", [("Block", "Does", "Choice", "Covers")] +
                [(b.get("id", ""), b.get("function", ""), b.get("choice", ""), ", ".join(b.get("covers") or []))
                 for b in arch["blocks"]]))

    budget_rows = [("Rail", "Source", "Capacity", "Peak load", "Margin")]
    for rail in arch.get("power_budget") or []:
        peak = sum((v or {}).get("peak", 0) for v in (rail.get("loads_mA") or {}).values())
        cap = rail.get("capacity_mA") or 0
        margin = f"{100 * (cap - peak) / peak:.0f}%" if peak else "–"
        budget_rows.append((rail.get("rail", ""), rail.get("source", ""), f"{cap:g} mA", f"{peak:g} mA", margin))
    if len(budget_rows) > 1:
        out.append(("h2", "Power"))
        out.append(("table", budget_rows))

    proofs = (spec.get("proofs") or {}).get("2") or []
    if proofs:
        out.append(("h2", "Engineering proofs"))
        out.append(("p", "Each decision that carries load, current or heat is proved (rules/proofs/common.md). Margin is "
                         "how many times over the design meets its limit; the rules set the least margin allowed."))
        rows = [("Proof", "Claim", "Margin", "Least allowed", "How")]
        for pr in proofs:
            m, need = pr.get("margin"), pr.get("required_margin")
            rows.append((pr.get("id", ""), pr.get("claim", ""), f"{m:.2f}" if isinstance(m, (int, float)) else "?",
                         f"{need:g}" if isinstance(need, (int, float)) else "?", pr.get("basis", "")))
        out.append(("table", rows))
        notes = [f"{pr.get('id')}: {pr['notes']}" for pr in proofs if pr.get("notes")]
        if notes:
            out.append(("list", "Notes on the proofs", notes))

    out.append(("h2", "Cost and time"))
    lead = [((wf_file.get("mechanical_process") or {}).get(p) or {}).get("lead_time_days") for p in procs]
    lead.append(elec.get("lead_time_days"))
    lead = [l for l in lead if l]
    days = f"{max(l[0] for l in lead)}–{max(l[1] for l in lead)} days" if lead else "not known"
    budget = meta.get("budget_inr")
    cost_line = f"Cost band {money(arch.get('cost_inr'))}" + (f", against a budget of ₹{budget:,.0f}" if budget else "")
    over = arch.get("cost_inr") and budget and arch["cost_inr"]["high"] > budget
    out.append(("p", cost_line + "." + (" The top of the band is over budget." if over else "")))
    out.append(("p", f"Lead time: {days} before you can build."))
    out.append(("list", "Where the cost goes", [f"Case: {mech.get('cost_note', '')}", f"Electronics: {elec.get('cost_note', '')}"]))
    if over:
        out.append(("warn", "Over budget at the top of the band: approve as is, raise the budget, or ask for a cheaper design."))

    alts = arch.get("alternatives") or []
    if alts:
        out.append(("h2", "Alternatives weighed"))
        rows = [("Workflow", "Cost band", "Why not chosen")]
        for a in alts:
            awf = a.get("workflow") or {}
            label = " + ".join(((wf_file.get(k) or {}).get(awf.get(k2)) or {}).get("label", awf.get(k2, "?"))
                               for k, k2 in (("mechanical_process", "mechanical_process"), ("electronics_mode", "electronics_mode")))
            rows.append((label, money(a.get("cost_inr")), a.get("why", "")))
        out.append(("table", rows))

    assumptions = spec.get("assumptions") or []
    if assumptions:
        out.append(("h2", "Open assumptions"))
        out.append(("list", "Check these", [f"{a.get('id')}: {a.get('text')} ({a.get('reason', '')})" for a in assumptions]))

    out.append(("h2", "Decide"))
    out.append(("p", "Approve: python -m orchestrator approve --project <dir> --note \"what you approve\". "
                     "Change: python -m orchestrator change --project <dir> --note \"what to change\"."))
    return out


def generate(spec: dict) -> Outputs:
    bl = blocks_of(spec)
    return {MD: to_md(bl, NAME), HTML: to_html(bl, bl[0][1], NAME), SVG: diagram(spec)}


if __name__ == "__main__":
    sys.exit(main(generate, NAME, __doc__))
