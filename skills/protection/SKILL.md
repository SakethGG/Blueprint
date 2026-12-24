---
name: protection
description: How to keep a circuit alive when people and the world mistreat it. Read at stage 4a for every connector, battery and power input, and at stage 5 to place its parts. Covers static discharge, reverse polarity, over-voltage, surges, fuses and PTCs, inrush, hot-plugging, short circuits, miswiring and safe failure, and the order in which protection parts sit.
---

# Protection: survive the real world

## Design thinking

Walk along the outside of the box. At each connector, button and bare screw, ask four questions. What if 8 kV of static lands here? What if it's plugged in backwards? What if someone feeds it 12 V instead of 5? What if the cable is shorted? Each one happens to somebody. Protection is cheap when it's designed in: most of it costs a few rupees per connector.

Protection only works if it acts **before** the thing it protects is damaged. So always compare its limit with the absolute maximum of the part behind it.

## Rules

- **PROT-1. A fault table for every connector** (below). Each cell is an answer or "can't happen, because…".
- **PROT-2. Energy goes from the connector to ground by the shortest way,** through the protection part, before it meets anything else.
- **PROT-3. Clamping voltage is under the protected part's absolute maximum.** Compare the clamping figure, not the standoff.
- **PROT-4. Power input has over-current and reverse protection** (ELEC-5, R10).
- **PROT-5. The fuse protects the wire.** Its rating is under what the thinnest wire and connector behind it can carry.
- **PROT-6. ESD parts on every line a person can touch** (PCB-3): USB, buttons on cables, sensor sockets, antennas, metal knobs.
- **PROT-7. Keyed and different.** Two connectors with different voltages can't be swapped, because they're different types or sizes (HW-11).
- **PROT-8. Outputs survive a short.** Any supply that leaves the box has a limit of its own.
- **PROT-9. Nothing lives on firmware alone** if a fault could burn, flood or crush (LOAD-10).
- **PROT-10. After a fault it recovers, or it tells you.** Resettable where a user can cause it. A lit LED where they can't see why.

## The fault table

*Example, the plant waterer from [electronics-design](../electronics-design/SKILL.md).*

| Connector | Static | Reversed | Over-voltage | Short | Hot-plug |
|---|---|---|---|---|---|
| USB-C | ESD chip on D+, D−, CC. TVS on 5 V | Can't: keyed | Charger fault: parts behind rated over the TVS clamp | PTC 1.5 A | 10 µF at the socket. The pump's bulk sits behind a soft-start switch |
| Pump, 2-pin JST-XH | Diode clamps it | Pump runs backwards: harmless | None | Driver limit 1 A | Fine |
| Soil sensor, 3-pin JST-PH | 1 kΩ and an ESD diode | Different size from the pump's plug | 3.3 V only | 100 Ω in its supply | Fine |

## Order at a power input

> connector → fuse or PTC → TVS → reverse protection → bulk capacitor → converter

- The fuse is first, so that a shorted TVS blows it and nothing burns.
- With a reversed supply, a one-way TVS conducts like a diode and blows the fuse. That's a fair way to protect if the fuse is easy to change. If not, use a two-way TVS, or put reverse protection ahead of it.

## Reverse polarity

| Way | Loss at 2 A | Use when |
|---|---|---|
| **Keyed connector** | 0 | Always, as the first defence |
| **Series Schottky** | 0.4 V, 0.8 W | Under 0.5 A, cheap |
| **P-channel MOSFET** in the + line | 50 mΩ: 0.1 V, 0.2 W | The usual answer |
| **N-channel** in the ground line | Less still | Ground isn't shared elsewhere |
| **Ideal-diode chip** | Least | Over 5 A, or two supplies |

**P-channel:** its **drain goes to the input** and its source to the load, so that the body diode points the way current flows. Gate to ground through 10–100 kΩ. Above about 12 V, a zener from gate to source keeps V_GS in range. It blocks a reversed supply. It doesn't stop current flowing back out of the board.

## Fuses and PTCs

| | Fuse | PTC (resettable) |
|---|---|---|
| Acts | Fast, once | Slowly, in tenths of a second to seconds |
| After | Replace | Cools and resets |
| Resistance | Low | 50–500 mΩ: check the voltage drop |
| Heat | Little change | Holds much less when warm, roughly 70% at 60 °C |
| Use for | Batteries, motors, anything that could burn | USB, sensors, small boxes |

- **Rating:** normal current ≤ 75% of a fuse's rating, and ≤ 70% of a PTC's **hold** current at the box's temperature. A PTC trips at about twice its hold current.
- **It doesn't protect chips.** They die in microseconds. It stops fires.
- **Inrush:** the fuse's I²t is above the inrush's (PROOF-1). A slow type helps.
- **Breaking capacity:** a lithium pack can push hundreds of amps into a short. The fuse must be rated to break that at the pack's voltage.
- The battery's fuse sits at the battery, not at the board: the cable is what burns.

## Over-voltage and surges

**TVS diodes** have three numbers:

1. **Standoff:** at or above the highest normal voltage. 5 V supply: 5.0 V or a little more.
2. **Breakdown:** where it starts.
3. **Clamping:** what the circuit sees during the surge. Usually 1.5–2 × the standoff.

**The trap.** A common 5 V TVS (SMBJ5.0A) clamps at about 9.2 V at its full surge current. The regulator behind it (AP2112) dies above 6.5 V. The TVS alone doesn't protect it from a full surge. Choose a converter rated for 12–18 V or more at the input: that costs less than anything else you can do.

- **Wrong adapter** (12 V into 5 V): a TVS can't absorb that for long. An over-voltage protection chip, a P-channel MOSFET that switches off, or an input rated for it. On a barrel jack, assume it will happen.
- **24 V and vehicle supplies** need a real surge design: 60 V parts and a rated TVS.

## Static

A person carries up to 8 kV, and delivers up to 30 A in under a nanosecond. At that speed, a quarter of a nanohenry adds 10 V, and 1 mm of track is about 0.8 nH. So **placement is the protection:**

- The ESD part is the first thing after the connector pin. The track goes **through** its pad, not past it on a branch.
- Its ground pad has its own vias, two or three, straight into the plane.
- No via between connector and ESD part. No unprotected track beside the protected one.
- For slow lines: 100 Ω–1 kΩ in series after the ESD diode makes it much stronger.
- Data lines: check capacitance ([digital-interfaces](../digital-interfaces/SKILL.md#usb)).
- **The case helps.** 8 mm of path through a seam or round a button stops most of it. Metal parts that people touch connect to ground at the connector's edge, not in the middle of the board.

## Inrush and hot-plugging

- I = C × dV/dt. A load-switch chip with slow turn-on, an NTC, or a P-channel with a capacitor on its gate stretches the time.
- **Plug-in ringing** can double the voltage when a long lead meets only ceramic capacitors. Add an electrolytic (PSU's section 7), or a TVS.
- Ground pins should touch first. Use connectors with a longer ground pin for things that are plugged in live.

## Outputs and signals

- Supply to an outside sensor: a 100–200 mA PTC or a load switch with a limit.
- A signal pin that goes outside: 330 Ω–1 kΩ in series. It survives a short to ground, and to 5 V for a while.
- Inputs from 24 V machines: an optocoupler, not a divider.

## Common mistakes

| Mistake | Fix |
|---|---|
| TVS in the middle of the board | At the connector |
| P-channel MOSFET fitted "the normal way round" | Its body diode then feeds the reversed supply straight through |
| 5 A fuse in front of 26 AWG wire | PROT-5 |
| PTC with a 0.4 V drop on a USB supply | Lower resistance, larger hold current |
| 100 pF ESD diode on USB data | A low-capacitance type |

## Prove it

Per PROOF-1: fuse rating and I²t, and the TVS's clamp against the absolute maximum behind it, with both datasheet pages.

## Sources

Read directly: TI SLVA680 (static: 30 A in 0.8 ns, 0.25 nH adds 10 V, placement and vias), TI SLVA139 (reverse protection with MOSFETs), TI SLVA670 (inrush), TI SNVA054 (20 nH per inch), AP2112 datasheet. The SMBJ5.0A clamp, PTC derating and the fuse's 75% are textbook values to confirm in the part's datasheet, and so is USB's limit of about 10 µF, in the USB specification.

## Your rules

<!-- Add your own protection rules here, e.g.
- **PROT-U1.** Always a P-channel MOSFET, never a series diode.
-->
