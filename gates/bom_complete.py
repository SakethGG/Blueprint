"""Stage 7 gate: the BOM covers the whole build, every line is orderable, and it fits the budget (SRC-1 to SRC-5).

  SRC-1  every module, hardware item, filament, CNC part, the harness and the
         PCB order is covered by some line's `covers`, in enough quantity
         (qty x pack_qty)
  SRC-2  every line has a supplier and a url that opens (dead: FAILED;
         blocked by the shop: NOT CHECKED, check it by hand)
  SRC-3  every line has a price (missing: FAILED, the budget needs it) and a
         stock figure covering its qty (missing: NOT CHECKED, a person can
         confirm it), dated with checked_at
  SRC-4  every line has a second source (alt_url): a warning when missing
  SRC-5  the total is within meta.budget_inr (needs every price)

--offline skips opening the links (they are NOT CHECKED).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gates.common import GateResult, main, part_process, workflow
from gates.module_listings import check_url

NAME = "bom_complete"


def required(spec: dict) -> dict[str, float]:
    """covers key -> quantity the build needs."""
    need: dict[str, float] = {}
    for m in (spec.get("wiring") or {}).get("modules") or []:
        if workflow(spec)["electronics_mode"] == "modules" and m.get("id"):
            need[f"module:{m['id']}"] = float(m.get("qty", 1))
    for h in (spec.get("mechanical") or {}).get("hardware") or []:
        if h.get("item"):
            need[f"hardware:{h['item']}"] = need.get(f"hardware:{h['item']}", 0) + float(h.get("qty", 1))
    for p in (spec.get("mechanical") or {}).get("parts") or []:
        if part_process(spec, p) == "fdm":
            need.setdefault(f"filament:{p.get('material', 'PLA')}", 0)
        else:
            need[f"machining:{p.get('id')}"] = 1
    if (spec.get("wiring") or {}).get("harness"):
        need["harness"] = 0
    if workflow(spec)["electronics_mode"] == "custom_pcb":
        need["pcb"] = 1
    return need


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    offline = bool(getattr(args, "offline", False))
    lines = spec.get("bom") or []
    if not lines:
        r.error("SRC-1", "spec.bom is empty")
        return r

    have: dict[str, float] = {}
    for line in lines:
        for key in line.get("covers") or []:
            have[key] = have.get(key, 0) + float(line.get("qty", 0)) * float(line.get("pack_qty", 1))
    for key, qty in required(spec).items():
        r.checked += 1
        if key not in have:
            r.error("SRC-1", f"nothing on the BOM covers {key}", "bom")
        elif qty and have[key] < qty:
            r.error("SRC-1", f"{key}: the BOM covers {have[key]:g}, the build needs {qty:g}", "bom")

    total, priced = 0.0, True
    for i, line in enumerate(lines):
        ref = line.get("ref") or line.get("item") or f"line {i}"
        where = f"bom[{i}] {ref}"
        qty = line.get("qty")
        if not isinstance(qty, (int, float)) or qty <= 0:
            r.error("SRC-1", f"{ref}: qty must be above 0", where)
            qty = 0
        if not line.get("supplier") or not line.get("url"):
            r.error("SRC-2", f"{ref}: needs a supplier and a listing url", where)
        price, stock = line.get("unit_price_inr"), line.get("stock")
        if isinstance(price, (int, float)) and price > 0:
            total += qty * price
        else:
            priced = False
            r.error("SRC-3", f"{ref}: no price: record unit_price_inr and checked_at from the listing", where)
        if not isinstance(stock, (int, float)):
            r.unverified("SRC-3", f"{ref}: no stock recorded from the listing", where)
        elif stock < qty:
            r.error("SRC-3", f"{ref}: stock {stock:g} is under the {qty:g} to order", where)
        if (isinstance(price, (int, float)) or isinstance(stock, (int, float))) and not line.get("checked_at"):
            r.warn("SRC-3", f"{ref}: price or stock has no checked_at date", where)
        if not line.get("alt_url"):
            r.warn("SRC-4", f"{ref}: no second source (alt_url)", where)
        for field in ("url", "alt_url"):
            url = line.get(field)
            if not url:
                continue
            if offline:
                r.unverified("SRC-2", f"{ref}: {field} not opened (--offline)", where)
                continue
            state, detail = check_url(url)
            if state == "dead":
                r.error("SRC-2", f"{ref}: {field} is dead ({detail}): {url}", where)
            elif state == "blocked":
                r.unverified("SRC-2", f"{ref}: {field} could not be checked automatically ({detail}); open it by hand: {url}", where)

    budget = (spec.get("meta") or {}).get("budget_inr")
    if priced:
        r.checked += 1
        if isinstance(budget, (int, float)) and budget > 0 and total > budget:
            r.error("SRC-5", f"the BOM totals ₹{total:,.0f}, over the ₹{budget:,.0f} budget by ₹{total - budget:,.0f}: "
                             "raise meta.budget_inr or ask for a cheaper design", "meta.budget_inr")
        else:
            r.info("SRC-5", f"the BOM totals ₹{total:,.0f}" + (f" of a ₹{budget:,.0f} budget" if budget else ""))
    else:
        r.info("SRC-5", "the budget is checked once every line has a price")
    return r


def _args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--offline", action="store_true", help="don't open the links")


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__, _args))
