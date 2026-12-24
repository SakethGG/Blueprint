---
name: tolerances-and-fits
description: How much gap to leave between parts, how accurately to make them, and how to stop errors adding up. Read at stage 4b wherever two parts meet, slide, press or align, when writing a CNC drawing, and at stage 6 when parts clash or rattle. Covers clearances for printed parts, ISO hole and shaft fits, general tolerances, datums, tolerance stack-ups, locating features, geometric tolerances and thermal growth.
---

# Tolerances and fits

## Design thinking

Nothing is ever made to size. Every dimension is a **range**, and a design works only if it works at both ends of every range at once. A fit isn't a number. It's a decision about what must happen at the tightest and the loosest combination: must it always slide, or must it never rattle?

The cheap way to handle error isn't tighter tolerances. It's a design that doesn't care: a slot, a gap that hides the mismatch, one datum everything is measured from, a screw that adjusts. Spend precision only where function needs it.

## Rules

- **TOL-1. Name the function of every fit** before choosing a number: free, sliding, locating, or pressed.
- **TOL-2. Printed fits start at 0.3 mm per side** (FDM-10), then follow the [printed table](#printed-fits). Test, and record your printer's number in Your rules.
- **TOL-3. Metal fits use ISO hole-basis fits.** The hole is H7, the shaft sets the fit. Pick from the [short list](#metal-fits).
- **TOL-4. Everything else gets the general tolerance:** ISO 2768-m for machined parts (CNC-12), ±0.2 mm or ±0.2%, whichever is larger, for prints (*Blueprint default*).
- **TOL-5. One datum per part.** Choose the face or hole the part is mounted by. Dimension everything that matters from it, not in a chain from feature to feature.
- **TOL-6. Constrain each direction once.** Three points on the main face, two on the next, one on the last. A fourth foot or a second tight pin is a fight (HW-6).
- **TOL-7. Any chain of three or more parts gets a stack-up** where the gap matters: connectors in openings, buttons, displays in windows, bearings, gear centres.
- **TOL-8. Clearance is measured at its worst.** The smallest hole with the largest shaft, still assembling. The largest hole with the smallest shaft, still working.
- **TOL-9. Long parts of different materials get one fixed end and one free end.** Slot the free end by the growth, plus 0.2 mm.
- **TOL-10. Critical features are made in one go:** same side, same setup, same print. Two bores in line are bored through together.
- **TOL-11. The case follows the board.** Openings are cut for the connector's position with its own tolerance, not for its nominal outline.
- **TOL-12. If it must be exact, make it adjustable** or finish it by hand: ream it, tap it, shim it. The guide says how.

## Printed fits

Gap **per side**, for a tuned 0.4 mm nozzle printer. *Blueprint defaults.* Double them for the difference in diameter.

| Fit | Gap per side | Use |
|---|---|---|
| Press, with crush ribs | Ribs 0.1–0.15 into the part | Bearings, magnets, pins |
| Snug, by hand, stays put | 0.1 | Locating bosses, plugs |
| Sliding | 0.2 | Drawers, lips, sliding covers |
| Free, always assembles | 0.3 | The default for separate parts |
| Loose, rough or long parts over 150 mm | 0.4–0.5 | Large lids |
| Printed in place | 0.76 at least | FDM-11 |
| Round a board or module | 0.3–0.5 | FDM-10 |

What printers do wrong, and what to do about it:

- **Small vertical holes come out 0.1–0.3 mm small.** Add 0.2 mm to the diameter, or drill them.
- **Holes on their side sag** at the top. Use a teardrop, or add 0.3 mm.
- **The first layer spreads** by 0.1–0.3 mm. Chamfer the bed edge (EDGE-6).
- **Heights come in whole layers.** Make important heights a multiple of the layer height.
- **Plastic shrinks:** about 0.2–0.5% for PLA and PETG, 0.5–1% for ABS and ASA. On a 200 mm ABS lid that's over 1 mm.
- **Flat and wide things warp** at their corners. Round them, and don't rely on a corner as a datum.

**Test coupon.** Print a block with pins and holes at 0.1, 0.2, 0.3 and 0.4 mm gaps, and a bearing seat. Thirty minutes, once per printer and material. Then replace the table with your own numbers.

## Metal fits

| Fit | ISO | Feels like | Use |
|---|---|---|---|
| Running | H8/f7 | Turns freely, with oil | Plain bearings, slow shafts |
| Sliding | H7/g6 | Slides, no rattle | Slides, bearings on a fixed axle |
| Locating, comes apart | H7/h6 | Goes together by hand, just | Spigots, bought ground rod |
| Transition | H7/k6 | A tap with a soft hammer | Hubs with a key, dowels you remove |
| Light press | H7/p6 | An arbor press | Dowels, bushes |

Limits in µm from nominal. A shaft of 8 mm g6 is between 7.995 and 7.986 mm.

| Size mm | H7 hole | g6 | h6 | k6 | p6 |
|---|---|---|---|---|---|
| 3–6 | 0 / +12 | −4 / −12 | 0 / −8 | +9 / +1 | +20 / +12 |
| 6–10 | 0 / +15 | −5 / −14 | 0 / −9 | +10 / +1 | +24 / +15 |
| 10–18 | 0 / +18 | −6 / −17 | 0 / −11 | +12 / +1 | +29 / +18 |
| 18–30 | 0 / +21 | −7 / −20 | 0 / −13 | +15 / +2 | +35 / +22 |
| 30–50 | 0 / +25 | −9 / −25 | 0 / −16 | +18 / +2 | +42 / +26 |

So an 8 mm H7/g6 fit has 5 to 29 µm of clearance. H7/p6 has between nothing and 24 µm of interference. For another size, or a printed fit: `python3 -m calc fit --size 8 --shaft g6`, `python3 -m calc fit --size 8 --printed sliding`.

**What tolerances cost.** ±0.1 mm is free on any mill. ±0.05 costs a little. ±0.02 costs a careful operation and a measurement. ±0.01 and IT7 bores mean reaming, boring or grinding, and a higher quote. Put them on two or three features per part.

### General tolerances, ISO 2768-m

| Length mm | 0.5–3 | 3–6 | 6–30 | 30–120 | 120–400 | 400–1000 |
|---|---|---|---|---|---|---|
| ± mm | 0.1 | 0.1 | 0.2 | 0.3 | 0.5 | 0.8 |

## Stack-ups

1. Write what must not happen as a gap: "the plug must not touch the opening". Gap ≥ 0.
2. Start at one side of the gap and walk through every part to the other side. List each dimension with its sign and ±.
3. Nominal gap = the signed sum. **Worst case** = the plain sum of the ±s. **Likely** = the root of the sum of their squares.
4. Use **worst case** for anything with four links or fewer, for safety, and for one-off builds. Use the likely figure for long chains where the odd misfit is acceptable.
5. If it doesn't fit: shorten the chain, change the datum, add a slot. Tighten a tolerance last.

*Example: a USB socket in a printed wall.*

| Link | ± mm |
|---|---|
| Socket on its board | 0.2 |
| Board's holes to its screws (play) | 0.2 |
| Standoff to the wall, printed | 0.2 |
| Opening in the wall | 0.1 |
| **Worst case** | **0.7** |
| Likely | 0.36 |

So the opening is the plug's overmould plus 0.7 mm **per side**, not 0.3. If that looks too wide, don't chase tolerances: put the board's stop on the same wall as the opening. Two links disappear.

Run it: `python3 -m calc stack --tolerances 0.2 0.2 0.2 0.1 --gap 0.7`.

## Locating parts

- **3-2-1.** Rest on three small pads, push against two, stop on one. Pads beat full faces: a printed or sawn face is never flat, so choose where it touches.
- **One round hole, one slot** (JOIN-3).
- **Kinematic** for parts that must come off and go back exactly (cameras, sensors): three balls in three V-grooves repeats within a few µm in metal.
- Locating features are short: 2–4 mm of engagement. Long ones jam.
- **Clearance on what doesn't locate.** If the lip locates, the screws have play, and the faces beside the lip don't touch.
- Locate the parts that matter **directly to each other**, not through the case: the motor's plate holds both the motor and the bearing.

## Geometric tolerances, only the useful ones

| Symbol | Say it when | Typical |
|---|---|---|
| Flatness | A face seals or carries a rail | 0.05 mm |
| Perpendicularity | A bore must be square to its mounting face | 0.05 mm |
| Position | A screw or dowel pattern must match another part | Ø 0.2 mm for clearance holes, Ø 0.05 for dowels |
| Concentricity (use runout) | Two bearing seats on one line, a pulley on its shaft | 0.02–0.05 mm |
| Parallelism | Two rails, two faces of a spacer | 0.05 mm |

Always with a datum letter (TOL-5). If you can't say what breaks without it, leave it off (CNC-12).

## Growth with heat

Growth = expansion × length × temperature change. PLA about 68, aluminium 23.6, steel 12 (in µm per metre per °C).

A 200 mm aluminium rail screwed to a PLA base, 20 °C warmer than when it was built: PLA grows 0.27 mm, aluminium 0.09. The difference, 0.18 mm, bends the base unless one end slides. One round hole at the fixed end, slots along the rest (TOL-9).

## Record it

- Fits are named parameters: `FIT_SLIDE = 0.2`, not `0.2` in the geometry (MECH-2).
- Stack-ups that matter are proofs of kind `clearance`, with every link in `inputs`.
- On drawings: the datum, the two or three tight features, and the general tolerance in the title block.

## Common mistakes

| Mistake | Fix |
|---|---|
| Same size on the pin and the hole | They never fit. Choose a gap |
| "±0.01 all over", to be safe | Triple the price, and no better |
| Dimensions chained hole to hole | From one datum |
| Four rigid feet on a desk device | Three, or four rubber ones |
| Two bearing bores in two separately printed halves | One part, or a locating pin between the halves |
| Clearance added on both parts | Put it all on one, by habit the hole, so that it isn't counted twice |

## Sources

Read directly: SKF's catalogue for ISO tolerance grades IT5–IT8 and the g6, h6 and k6 shaft limits. Prusa and text-to-cad's printing reference for prints, through [`fdm.md`](../../rules/mechanical/fdm.md). Textbook values to confirm before you cite them: the p6 limits (ISO 286-2) and the ISO 2768-1 table. Printed gaps, shrinkage and coupon values are *Blueprint defaults*.

## Your rules

<!-- Add your own fit rules here, e.g.
- **TOL-U1.** My printer: snug 0.08, sliding 0.15, free 0.2 per side.
-->
