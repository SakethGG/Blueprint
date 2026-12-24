---
name: pcb-manufacturing
description: How to make a PCB that a fab can build and assemble without trouble. Read at stage 4a before choosing packages, at stage 5 before setting design rules, choosing footprints or exporting files, and at stage 7 before ordering. Covers fab limits and safe defaults, drill and annular ring, solder mask, silkscreen, footprints, surface finish, thickness and copper weight, assembly limits, fiducials, panels, test points, output files, what costs extra, and checks on the order page.
---

# PCB manufacturing: make it easy to build

## Design thinking

A fab's minimum is what it can do on a good day. Design at **twice the minimum** wherever there's room, and every fab can build it, cheaply, with nearly every board good. Use the minimum in the one place that needs it.

The files are the only thing the fab sees. It won't notice that a connector faces inwards, or that a transistor's pads are mirrored. Whatever you don't check before ordering, you'll find in two weeks, five times over.

## Rules

- **FAB-1. Set the design rules first** (PCB-7), to the "use" column below.
- **FAB-2. Every new footprint is checked against the maker's drawing:** pad size, pitch, pin 1, body, and which side you're looking from.
- **FAB-3. Print it at 1:1** on paper, or check the 3D model from below, for every connector and module. Place the real part on it if you have it.
- **FAB-4. Standard options only:** FR-4, 1.6 mm, 1 oz, green, standard drill (PCB-10), unless a calculation asks for more.
- **FAB-5. Pin 1 and polarity are visible after assembly,** next to the part and not under it.
- **FAB-6. The board says what it is:** name, version, date, and at each connector its function, voltage and polarity.
- **FAB-7. Parts of one kind face one way.** All diodes, all electrolytics. Mistakes stand out.
- **FAB-8. Test points: 1.5 mm round pads** on every rail and critical signal, on one side, labelled (SCH-10).
- **FAB-9. The builder's skill sets the footprints** (PCB-11): longer pads for hand soldering, no hidden pads.
- **FAB-10. Look at the exported Gerbers,** in a viewer, layer by layer. They're the product. The KiCad file isn't.
- **FAB-11. Order few first.** Five boards, two assembled. Then test. Then more.

## Fab limits and what to use

JLCPCB's page as read on 2026-12-24. Check it again when you order: limits and prices change.

| | Minimum, 2 layers | Minimum, 4+ layers | **Use** |
|---|---|---|---|
| Track / gap, 1 oz | 0.10 / 0.10 mm | 0.09 / 0.09 | **0.25 / 0.2.** 0.15 at fine chips |
| Track / gap, 2 oz | 0.16 / 0.16 | 0.15 / 0.15 | **0.3 / 0.25** |
| Via drill / pad | 0.15 / 0.25. Costs extra under 0.3 mm, or 0.2–0.25 with a pad under 0.45 | same | **0.3 / 0.6** |
| Ring round plated part holes | 0.18, 0.25 advised | 0.15, 0.20 advised | **0.3** |
| Hole to hole, vias / pads | 0.2 / 0.45 | same | **0.5** |
| Copper to a routed edge | 0.2 | same | **0.5** |
| Copper to a V-cut edge | 0.4 | same | **0.8** |
| Solder mask web between pads | 0.10 (0.13 in black or white) | same | **0.15** |
| Silkscreen line / text height | 0.15 / 1.0 | same | **0.15 / 1.0** |
| Silkscreen to pad | 0.15 | same | **0.2** |
| Unplated hole / slot | 0.5 / 1.0 | same | |
| Plated slot | 0.5 | 0.35 | **0.6** |

**Tolerances:** drilled holes +0.13/−0.08 mm, outline ±0.2 mm, hole position ±0.075 mm, thickness ±10%.

So for the case: a board drawn 50.0 mm wide may be 50.2. The case allows for it (TOL-11). A 1.0 mm pin needs a 1.2 mm hole or more: lead + 0.2–0.3 mm.

**Costs extra or takes longer:** vias under 0.3 mm (or small pads), 2 oz, more than 100 × 100 mm, colours at some fabs, ENIG, impedance control, filled vias, castellated edges, more than one design on a panel.

## Choosing options

| Option | Choose |
|---|---|
| Thickness | 1.6 mm. 0.8–1.0 only for size, and then support it |
| Copper | 1 oz. 2 oz over about 5 A in tracks (and then wider gaps) |
| Finish | Lead-free HASL for ordinary boards. **ENIG** for pitches of 0.5 mm and below, QFN, edge or key contacts |
| Colour | Green: finest mask web, fastest |
| Vias | Covered with mask, except thermal vias in pads. Plugged when under a chip |
| In-pad vias | Filled and capped, or not at all |

## Footprints

- KiCad's libraries follow IPC and are good. Marketplace footprints are often wrong: check each one.
- **Exposed pads:** divide the paste into windows covering 50–70% of the pad, or the chip floats.
- **Connectors:** add the outline of the mated plug, so that you can see it clear its neighbours.
- **Through-hole for stress.** USB sockets with through-hole legs. JST plugs that get pulled, too.
- Two pads of a small part have equal copper. If one sits in a plane without relief, the part stands up on end in the oven (tombstoning).
- **Modules:** land patterns from the module's own datasheet.

## Assembly

| JLCPCB | Economic | Standard |
|---|---|---|
| Sides | One | Both |
| Smallest part | 0402 | 01005 |
| Finest pitch, pins / BGA | 0.4 / 0.5 mm | 0.35 / 0.3 mm |
| Board size | 10 × 10 to 470 × 500 mm | 70 × 70 to 460 × 500 mm |
| Layers | 2, 4, 6 | up to 32 |
| Edge rails and fiducials | Not needed | Needed |
| Quantity | 2–50 | 2–80 000 |
| Setup + stencil | $8.18 + $1.53 | $25.56 + $8.21 a side |

- **Basic parts first** (PCB-4). Each extended type adds a loading fee.
- Through-hole parts cost by the joint. Give them to the builder if they can solder, and to the fab if they can't (R5).
- **Rotation errors are the commonest assembly fault.** In the order page's preview, check pin 1 of **every** chip, diode and connector.
- **Fiducials,** where needed: three 1 mm copper dots in a 2 mm mask opening, in three corners.
- Moisture: QFN and LED reels opened long ago need baking. Leave that to the fab.

## Panels

- The fab can panel simple rectangles for you. Do it yourself only for odd shapes.
- **V-cut** for straight edges: 0.4 mm of copper-free edge at least, tolerance ±0.4 mm. **Tabs with mouse bites** for shapes: 5 mm tabs, 0.5–0.8 mm holes, 2 mm gaps.
- Rails of 5 mm for assembly.
- Keep ceramic capacitors 5 mm from any break line, lying parallel to it (PLACE-11).

## Testing in small runs

- Test points on one side at a 2.54 mm pitch allow a printed jig with spring pins.
- A 6-pad programming header without a connector (pogo clip) costs nothing.
- The self-test firmware (FW-4) is the test. Print a "pass" on the serial line.

## Files to hand over

| File | From | Check |
|---|---|---|
| Gerbers: copper, mask, paste, silkscreen, outline | `export_gerbers` | Outline closed, in one layer |
| Drill, plated and unplated | `export_drill` | Holes land in their pads |
| BOM: reference, value, MPN, footprint, supplier part number | `export_bom` | Quantities, DNP parts left out |
| Positions (CPL) | `export_position_file` | Rotation, side, origin |
| Assembly drawing, schematic PDF | `export_schematic_pdf` | Version matches the board |
| Board STEP | `export_3d` | Goes to stage 6 |

## Before you order

- [ ] DRC run with the fab's numbers, no exceptions
- [ ] Version on the board, the files and the BOM all agree
- [ ] Each connector: right way round, right pin 1, plug fits, legend correct
- [ ] Mounting holes against the case (PCB-6, stage 6's fit check)
- [ ] Parts in stock **today**, at one and a half times the quantity
- [ ] Gerbers looked at in a viewer
- [ ] Fab's preview checked: outline, holes, rotations
- [ ] A person says yes: it costs money. The agent never places an order

## Common mistakes

| Mistake | Fix |
|---|---|
| Connector mirrored | FAB-3 |
| Silkscreen over pads | Clip it. FAB-1's 0.2 mm |
| Reference designators under parts | Beside them |
| 0.1 mm gaps everywhere "because they can" | The "use" column |
| QFN's centre pad with one big paste opening | Windows |
| Test points under the display | FAB-8, PLACE-14 |

## Sources

Read on 2026-12-24: JLCPCB's PCB capabilities, assembly capabilities, price guide and impedance pages. Fiducials, paste coverage and tombstoning are common practice, to be confirmed with your fab. The "use" column is a *Blueprint default*.

## Your rules

<!-- Add your own fab rules here, e.g.
- **FAB-U1.** Fab: PCBPower (India). Minimum 0.15 / 0.15 mm.
-->
