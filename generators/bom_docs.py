"""Write sourcing/BOM.csv and sourcing/shopping_list.md from spec.bom (stage 7, SRC-7).

The shopping list groups lines by shop (one order each) with each line's note
and a subtotal per order where every price is known, and says plainly which
prices and stock are still to be checked.
"""
from __future__ import annotations

import csv
import io
import sys
from urllib.parse import urlparse

from gates.common import SpecError
from generators.common import Outputs, main

NAME = "bom_docs"
FIELDS = ["ref", "item", "qty", "pack_qty", "unit_price_inr", "supplier", "url", "stock", "checked_at", "alt_url",
          "covers", "note"]


def shop(line: dict) -> str:
    return line.get("supplier") or urlparse(line.get("url", "")).netloc or "unknown shop"


def money(v) -> str:
    return f"₹{v:,.0f}" if isinstance(v, (int, float)) else "price to check"


def generate(spec: dict) -> Outputs:
    lines = spec.get("bom") or []
    if not lines:
        raise SpecError("spec.bom is empty: nothing to write")
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(FIELDS)
    for line in lines:
        w.writerow([";".join(line.get(f) or []) if f == "covers" else line.get(f, "") for f in FIELDS])

    meta = spec.get("meta") or {}
    md = [f"# Shopping list: {meta.get('name', '')}", "",
          "Generated from design/design_spec.json (`python -m generators.bom_docs`). Do not edit.", ""]
    orders: dict[str, list[dict]] = {}
    for line in lines:
        orders.setdefault(shop(line), []).append(line)
    grand, complete = 0.0, True
    for name, items in orders.items():
        md += [f"## {name}", "", "| Item | Qty | Price per pack | Line total | Stock | Link |", "|---|---|---|---|---|---|"]
        sub, known = 0.0, True
        for line in items:
            price, qty = line.get("unit_price_inr"), line.get("qty", 0)
            total = qty * price if isinstance(price, (int, float)) else None
            known &= total is not None
            sub += total or 0
            stock = line.get("stock")
            stock_text = f"{stock:g} ({line.get('checked_at', 'undated')})" if isinstance(stock, (int, float)) else "to check"
            pack = f" (pack of {line['pack_qty']:g})" if line.get("pack_qty", 1) != 1 else ""
            md.append(f"| {line.get('item') or line.get('ref')}{pack} | {qty:g} | {money(price)} | {money(total)} | "
                      f"{stock_text} | [{name}]({line.get('url', '')}) |")
        notes = [f"- {ln.get('item') or ln.get('ref')}: {ln['note'].rstrip('.')}." for ln in items if ln.get("note")]
        if notes:
            md += ["", "**Before you order**", "", *notes]
        priced = [ln for ln in items if isinstance(ln.get("unit_price_inr"), (int, float))]
        if known:
            subtotal = money(sub)
        elif priced:
            subtotal = f"{money(sub)} for {len(priced)} of {len(items)} lines; the rest still to check"
        else:
            subtotal = "prices still to check"
        md += ["", f"Order subtotal: {subtotal}", ""]
        grand += sub
        complete &= known
    budget = meta.get("budget_inr")
    any_price = any(isinstance(ln.get("unit_price_inr"), (int, float)) for ln in lines)
    md += ["## Total", "",
           (f"{money(grand)}" + ("" if complete else " for the lines with a price; the rest are still to check")
            if any_price else "Prices still to check")
           + (f", against a budget of {money(budget)}." if budget else "."), "",
           "Second sources (`alt_url`) are in `BOM.csv`.", ""]
    return {"sourcing/BOM.csv": buf.getvalue(), "sourcing/shopping_list.md": "\n".join(md)}


if __name__ == "__main__":
    sys.exit(main(generate, NAME, __doc__))
