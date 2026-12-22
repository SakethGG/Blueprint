"""Stage 2 gate: the architecture can work before anyone designs it in detail.

  ARCH-1  the enclosure (interfaces.enclosure_mm) fits requirements.constraints.max_size_mm
  ARCH-2  the blocks fit inside it: each block fits the inner space, and their
          volumes together fill at most 50% of it (room for wiring, walls, air)
  ARCH-3  the concept is complete: a cost band, build time and skill, and the
          block links for the diagram; a cost band over budget is a warning
          for the user to weigh at concept approval
  R10     anything with a lithium cell has a charger block and a protection block

Blocks without a size (size_mm) are left out of ARCH-2 with a warning.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from gates.common import GateResult, main, workflow

NAME = "feasibility"
WALL_MM = 2.0
FILL = 0.5
LITHIUM = r"\blithium\b|\bli-?ion\b|\bli-?po\b|\blipo\b|\b18650\b|\b14500\b|\bli-?polymer\b"


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    arch = spec.get("architecture") or {}
    blocks = arch.get("blocks") or []
    limit = ((spec.get("requirements") or {}).get("constraints") or {}).get("max_size_mm") or []
    enc = (spec.get("interfaces") or {}).get("enclosure_mm") or {}
    size = [enc.get(k) for k in ("x", "y", "z")]

    if not all(isinstance(v, (int, float)) and v > 0 for v in size):
        r.error("ARCH-1", "interfaces.enclosure_mm is not set: the architect fixes the enclosure size", "interfaces.enclosure_mm")
        size = None
    else:
        r.checked += 1
        if len(limit) == 3 and all(isinstance(v, (int, float)) and v > 0 for v in limit):
            if any(a > b + 0.01 for a, b in zip(sorted(size), sorted(limit))):
                r.error("ARCH-1", f"the enclosure {' × '.join(f'{v:g}' for v in size)} mm is over the "
                                  f"{' × '.join(f'{v:g}' for v in limit)} mm limit", "interfaces.enclosure_mm")

    if size:
        inner = [v - 2 * WALL_MM for v in size]
        volume, total = inner[0] * inner[1] * inner[2], 0.0
        for b in blocks:
            s = b.get("size_mm")
            if b.get("id") == "structure" or "enclosure" in (b.get("function", "") + b.get("choice", "")).lower():
                continue
            if not s:
                r.warn("ARCH-2", f"block {b.get('id')} has no size_mm: left out of the fit estimate", f"architecture.blocks {b.get('id')}")
                continue
            r.checked += 1
            if any(a > c for a, c in zip(sorted(s), sorted(inner))):
                r.error("ARCH-2", f"block {b.get('id')} ({' × '.join(f'{v:g}' for v in s)} mm) doesn't fit inside the "
                                  f"enclosure's {' × '.join(f'{v:g}' for v in inner)} mm", f"architecture.blocks {b.get('id')}")
            total += s[0] * s[1] * s[2]
        if total > FILL * volume:
            r.error("ARCH-2", f"the blocks fill {100 * total / volume:.0f}% of the inside, over {100 * FILL:.0f}%: "
                              "a bigger enclosure or smaller parts", "architecture.blocks")
        elif total:
            r.info("ARCH-2", f"the blocks fill {100 * total / volume:.0f}% of the inside")

    cost, build = arch.get("cost_inr") or {}, arch.get("build") or {}
    if not cost:
        r.error("ARCH-3", "architecture.cost_inr (low, high) is missing: the user needs the cost at concept approval", "architecture")
    else:
        r.checked += 1
        budget = (spec.get("meta") or {}).get("budget_inr")
        if cost.get("low", 0) > cost.get("high", 0):
            r.error("ARCH-3", "architecture.cost_inr: low is above high", "architecture.cost_inr")
        if isinstance(budget, (int, float)) and budget > 0 and cost.get("high", 0) > budget:
            r.warn("ARCH-3", f"the cost band reaches ₹{cost['high']:,.0f}, over the ₹{budget:,.0f} budget: "
                             "the user decides at concept approval", "architecture.cost_inr")
    if not build.get("time_min") or not build.get("skill"):
        r.error("ARCH-3", "architecture.build needs time_min and skill: the user needs them at concept approval", "architecture.build")
    ids = {b.get("id") for b in blocks}
    links = arch.get("links") or []
    if not links and len(blocks) > 1:
        r.error("ARCH-3", "architecture.links is empty: the block diagram needs how the blocks connect", "architecture.links")
    for l in links:
        for end in (l.get("from"), l.get("to")):
            if end not in ids:
                r.error("ARCH-3", f"link {l.get('from')} → {l.get('to')} names unknown block {end!r}", "architecture.links")
    for alt in arch.get("alternatives") or []:
        if alt.get("workflow") == workflow(spec):
            r.warn("ARCH-3", "an alternative repeats the chosen workflow", "architecture.alternatives")

    text = " ".join([(spec.get("requirements") or {}).get("summary", "")]
                    + [f"{b.get('function', '')} {b.get('choice', '')}" for b in blocks]
                    + [q.get("text", "") for q in (spec.get("requirements") or {}).get("functional") or []]).lower()
    if re.search(LITHIUM, text):
        r.checked += 1
        has = lambda *words: any(any(w in f"{b.get('function', '')} {b.get('choice', '')}".lower() for w in words) for b in blocks)
        if not has("charg"):
            r.error("R10", "the design has a lithium cell but no charger block: a dedicated charger IC or module", "architecture.blocks")
        if not has("protect", "bms", "dw01"):
            r.error("R10", "the design has a lithium cell but no protection block: a protected cell or a protection "
                           "circuit, plus reverse-polarity protection and a fuse", "architecture.blocks")
    return r


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
