---
name: schematics
description: How to draw a schematic that shows its own mistakes. Read at stage 4a before drawing in KiCad and when reviewing one. Covers sheet layout, net names, symbols and footprints, notes and values, power flags and ERC, optional parts, test points, block-by-block checks for power, MCU, USB, buses, FETs and connectors, and handing over to layout.
---

# Schematics: draw it so that mistakes show

## Design thinking

A schematic has two readers: the tool that turns it into a netlist, and the person or agent who checks it. The tool accepts anything. So draw for the reader. If a block **looks like its datasheet's circuit**, a missing part stands out. If it's a pile of net labels, nothing does.

Every hour spent checking the schematic saves a week of waiting for a second board.

## Rules

- **SCH-1. One block, one area.** Power entry, each converter, MCU, each interface, each driver: boxed, titled, one page or part of a page.
- **SCH-2. It flows.** Inputs left, outputs right. Higher voltage at the top, ground at the bottom.
- **SCH-3. Wires inside a block, labels between blocks.** A decoupling capacitor is drawn at the pin it serves.
- **SCH-4. Names say what and how much:** `VBUS`, `VBAT`, `3V3`, `5V_MOTOR`. Active-low signals end in `_N`. Names match `interfaces.pin_map` exactly (ELEC-1).
- **SCH-5. Every value is complete:** `10u 25V X5R 0805`, `10k 1%`, `5A 30V`. Each part has its MPN and footprint as fields (PCB-5).
- **SCH-6. The reason is written beside it.** "I_pk 2.3 A, see P-ELEC-4". "Boot: must be high at reset".
- **SCH-7. Every pin has a decision.** Connected, pulled, or marked no-connect with intent.
- **SCH-8. Every symbol is checked against the datasheet,** pin by pin, and every footprint against the package drawing. Above all: transistors, regulators, connectors, USB-C, modules.
- **SCH-9. Options are free now.** 0 Ω links, spare pads for a filter, unfitted pull-ups. Mark them `DNP`.
- **SCH-10. Test points on every rail, ground, reset, serial line and critical signal** (EE-10).
- **SCH-11. ERC is clean, honestly.** Fix the cause. Add a power flag only where power really enters. Each remaining warning is explained (PCB's gate).
- **SCH-12. It's reviewed after a pause,** with [electronics-review](../electronics-review/SKILL.md), before the first part is placed.

## The order to draw in

1. Connectors, from `interfaces`, with their pin numbers **as seen on the real part**.
2. Power entry and protection.
3. Converters, each copied from its datasheet, with values calculated.
4. MCU: supplies, reset, boot, clock, programming.
5. Interfaces, then sensors, then drivers.
6. Test points, mounting holes, fiducials, board name and version.
7. Values, MPNs, footprints. Notes.
8. ERC. Then the block checks below.

## Net classes

Give nets a class in the schematic, so that the layout gets its widths by itself:

| Class | Nets | Passes on to layout |
|---|---|---|
| `POWER_HI` | Battery, motor supply, switching nodes | Peak current |
| `POWER` | 5V, 3V3 | Peak current |
| `USB` | D+, D− | 90 Ω pair |
| `RF` | Antenna | 50 Ω |
| `ANALOG` | Sensor inputs, references, feedback | Keep away from switching |
| `DEFAULT` | The rest | |

Write the peak current of each power net on the sheet. The layout agent can't guess it.

## Block checks

Go through these after drawing. Each comes from a board that failed.

**Power entry**
- [ ] Fuse, TVS, reverse protection, in that order ([protection](../protection/SKILL.md))
- [ ] USB-C: two 5.1 kΩ, both pairs of D pins joined, all VBUS and GND pins used, shield decided
- [ ] P-channel MOSFET: drain to the input

**Each converter**
- [ ] Input and output voltage limits against PROOF-2
- [ ] Feedback divider recalculated with the chosen resistors: V = V_FB × (1 + R1/R2)
- [ ] Enable tied. Its voltage limit checked: some can't take V_in
- [ ] Bootstrap and soft-start capacitors present
- [ ] Capacitors at their effective value, inductor above peak current

**MCU**
- [ ] A 100 nF for each supply pin, and the bulk
- [ ] Every strapping pin's level at reset, with whatever's connected
- [ ] Reset and boot circuits as the datasheet shows
- [ ] Programming header, with ground and 3V3
- [ ] Exposed pad connected to ground

**Buses**
- [ ] TX to RX, both ways
- [ ] I²C pull-ups once, to the right rail. Addresses different
- [ ] Chip selects pulled up
- [ ] Levels match ([digital-interfaces](../digital-interfaces/SKILL.md#levels))

**Switches and loads**
- [ ] Gate resistor and pull-down. Right way up. Pinout checked
- [ ] Diode at each coil, band to +
- [ ] Bulk capacitor's voltage

**Connectors**
- [ ] Pin 1 is where the cable's pin 1 is. **Mirrored pin-outs are the commonest fatal mistake**: a socket seen from the front and from the board's side number opposite ways
- [ ] Each has ground, and enough of it (WIRE-6)
- [ ] Same type, same voltage

**Chips with spare parts**
- [ ] Unused gates and op-amps tied off

## Common parts, commonly wrong

| Part | What goes wrong |
|---|---|
| SOT-23 MOSFET | Gate, source and drain in the wrong order |
| SOT-223 regulator | Tab is the output, not ground, on many (1117 family) |
| Electrolytics, LEDs, diodes | Polarity on the footprint |
| Crystal, 4 pins | Two are the case, on a diagonal |
| USB-C socket | 16-pin and 24-pin symbols mixed |
| Module footprints | Seen from the wrong side |
| Buttons | Pins joined in pairs: choose diagonal ones |

## Handing over to layout

The stage report gives stage 5: each power net's peak current, the critical loops with their parts (the [buck converter's](../pcb-routing/SKILL.md#the-buck-converter)), which parts get hot, which must sit near which, what must stay apart, and each datasheet's layout page.

## Common mistakes

| Mistake | Fix |
|---|---|
| All decoupling capacitors in a row in a corner | SCH-3 |
| Net `VCC` on one page and `3V3` on another | One name |
| ERC warnings silenced with no-connect flags | SCH-11 |
| `R12 = 10k` with no idea why | SCH-6 |

## Sources

The checks collect the other skills' rules, so their sources are given there. Drawing conventions are common practice, set here as *Blueprint defaults*.

## Your rules

<!-- Add your own schematic rules here, e.g.
- **SCH-U1.** One A4 page per block.
-->
