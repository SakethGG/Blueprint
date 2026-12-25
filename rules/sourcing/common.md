# Sourcing rules

Applies to stage 7 (Sourcing and BOM) in every workflow.

## Design thinking

The builder orders from this list and nothing else. Every line must be something they can buy today, in their region, at a known price, with a second place to buy it if the first runs out. A BOM that's 95% right fails the definition of done: the missing 5% is the screw that stops the build.

## Rules

- **SRC-1. Everything the build needs is on the BOM.** Every module (`module:<id>`), every item in `mechanical.hardware` (`hardware:<item>`), the filament for printed parts (`filament:<material>`), a machining quote for each CNC part (`machining:<part>`), the harness (`harness`), and the PCB order (`pcb`) when there is one. Each BOM line lists what it covers in `covers`; its `qty` × `pack_qty` covers the quantity needed.
- **SRC-2. A live listing per line.** Every line has a `supplier` and a `url` that opens. A shop that blocks automated reads is checked by a person (`orchestrator confirm`).
- **SRC-3. Price and stock from the listing, dated.** `unit_price_inr` (per pack, including tax), `stock` and `checked_at` come from the live page, never from memory or a search snippet. Stock covers `qty`. Where the page says only that it's in stock, record the quantity you need and say so in the line's `note`.
- **SRC-4. A second source.** Every line has an `alt_url` at another shop (R4), so one shop running out doesn't stop the build.
- **SRC-5. Within budget.** The total of `qty` × `unit_price_inr` is within `meta.budget_inr`, or the overrun is shown to the user, who raises the budget or asks for a cheaper design.
- **SRC-6. Shops in the builder's region.** Prefer shops that ship to `meta.region`; group lines into as few orders as possible to cut shipping.
- **SRC-7. The order documents are generated.** `sourcing/BOM.csv` and `sourcing/shopping_list.md` come from `spec.bom` through `python -m generators.bom_docs`. A line's `note` is printed under its order: put there what the buyer must know, such as a price that's an estimate until the fab quotes.

## Gates (stage 7)

| Check | Tool | Pass when |
|---|---|---|
| BOM complete | `gates/bom_complete.py` | SRC-1 to SRC-5 hold. A missing price fails (the budget needs it); missing stock or a blocked link is NOT CHECKED until a person confirms it |
| Documents | `gates/bom_docs.py` | `BOM.csv` and `shopping_list.md` match `spec.bom` (SRC-7) |

## Your rules

<!-- Add your own sourcing rules here, e.g.
- **SRC-U1.** Preferred shops: Robu.in, Robocraze; Amazon.in as a fallback.
-->
