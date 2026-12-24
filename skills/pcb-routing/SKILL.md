---
name: pcb-routing
description: How to route a PCB once the parts are placed. Read at stage 5 before the first track. Covers the order of routing, track width for current with tables, voltage drop, vias, clearance for voltage, ground planes and return paths, buck converter loops, decoupling, crystals, antennas, USB and other differential pairs, impedance, thermal copper and vias, current sensing, copper pours and stitching.
---

# PCB routing: tracks, planes and vias

## Design thinking

A track is half a circuit. The other half is the current coming back, and at any speed above a few kilohertz it flows **in the plane directly under the track**. Route both. Whenever a track crosses a gap in the plane, changes layer or leaves the board, ask where its return goes.

Width is for current. Shortness is for speed. Closeness to ground is for quiet. Few tracks need all three. Know which ones do, and route those first, by hand.

## Rules

- **ROUTE-1. Order:** converter loops, power, crystal, antenna, USB and pairs, analogue, buses, the rest (PCB-9). Autoroute only the rest.
- **ROUTE-2. Width from the peak current** and the tables here. Use areas of copper, not tracks, over 2 A.
- **ROUTE-3. Never cross a gap in the plane** with anything faster than a button.
- **ROUTE-4. A signal that changes layer takes its return along:** a ground via within 2 mm of its via.
- **ROUTE-5. Two vias at least on every power connection,** and one for each 0.5 A.
- **ROUTE-6. Signals: 0.25 mm wide, 0.2 mm apart** (*Blueprint default*). Go narrower only to get out of a fine-pitch chip.
- **ROUTE-7. Power is a tree, not a chain.** Big currents don't pass by small loads on the way.
- **ROUTE-8. Switching nodes are short and small.** Everything else keeps away from them.
- **ROUTE-9. Capacitor before pin.** Current reaches the decoupling capacitor first, then the chip.
- **ROUTE-10. Corners at 45° or curved.** No acute angles.
- **ROUTE-11. Ground on every free area,** stitched to the plane every 10 mm or less. No floating islands: connect or delete them.
- **ROUTE-12. Thermal relief on pads that are soldered by hand,** solid copper on pads that carry heat or over 3 A.
- **ROUTE-13. Look at each layer alone** at the end. The ground layer should be boring.

## How wide?

An outer track of 1 oz copper that warms by 10 °C (IPC-2152):

| Current | No plane near | Ground plane on the other side (2 layers) | Ground plane on the next layer (4 layers) |
|---|---|---|---|
| 1 A | 0.28 mm | 0.25 mm (0.15 is enough) | 0.25 mm |
| 2 A | 0.93 | 0.52 | 0.38 |
| 3 A | 1.9 | 1.04 | 0.77 |
| 4 A | 3.1 | 1.7 | 1.27 |
| 5 A | 4.6 | 2.5 | 1.9 |
| 8 A | 10.3 | 5.8 | 4.2 |
| 10 A | 15.2 | 8.5 | 6.2 |

> rise = 215.3 × I² ÷ (W^1.15 × t), in °C, amps and mils. 1 oz copper is t = 1.378 mil.

- PROOF-2 allows **10 °C** at continuous current and 20 °C at peak. For 20 °C, or in 2 oz copper, take **0.55 ×** the width.
- **Count on the plane only where it's unbroken** under the whole track and wider than it. One slot, or a pour that other tracks cut up, and you're back in the first column.
- **Inner layers run about as cool as outer ones:** the board carries heat away better than air does. But inner copper is usually 0.5 oz, and that costs you: 1 A needs 0.44 mm there, 2 A 1.5 mm.
- The curves stop at 5 mm. Wider numbers are an estimate. Over 5 A, use an area on both sides with many vias, 2 oz copper, a bus bar or a wire.
- They were measured on polyimide. In the same paper's simulation, a cheap, loosely woven FR4 ran 1.3 × hotter. Leave some margin.
- One narrow neck decides the whole path. Check at pads, between holes and round connector pins.

**Voltage drop:** 1 oz copper is 0.49 mΩ for each square. A track 50 mm long and 1 mm wide is 50 squares: 25 mΩ. At 2 A it loses 49 mV, 1% of 5 V. The limit is 2% (PROOF-2).

Run it: `python3 -m calc trace --load 2 --length 50 --width 1.0 --supply 5`. Leave the width out and it gives the least one. Add `--plane other_side` or `--plane next_layer` when there is one.

## Vias

| Drill | Carries, 10 °C rise |
|---|---|
| 0.2 mm (8 mil) | 0.55 A |
| 0.25 mm (10 mil) | 0.81 A |
| 0.3 mm (12 mil) | 0.84 A |
| 0.4 mm (16 mil) | 1.1 A |

Standard via here: **0.3 mm drill, 0.6 mm pad** (*Blueprint default*). It's cheap at every fab. Use 0.2 / 0.45 only where there's no room. Count on 0.5 A each. Put vias where the current enters and leaves the area, not all in one far corner.

A row of close vias cuts a slot in the plane. Leave copper between their holes in the plane.

## Clearance for voltage

| Peak voltage between them | Under solder mask | Bare |
|---|---|---|
| Up to 15 V | 0.05 mm | 0.1 mm |
| 16–30 V | 0.05 | 0.1 |
| 31–50 V | 0.13 | 0.6 |
| 51–100 V | 0.13 | 0.6 |
| 101–150 V | 0.4 | 0.6 |

From IPC-2221B, as commonly reproduced: confirm before a proof. The fab's own minimum is often larger than the first rows. Battery and motor nets get at least 0.3 mm anyway (*Blueprint default*): dust and moisture don't read standards.

## The buck converter

The one layout that has to be right. Two loops, two jobs:

- **The hot loop:** input capacitor → upper switch → lower switch or diode → back to the capacitor. Its current jumps from zero to full in nanoseconds. Each 25 mm of track is about 20 nH: 3 A in 10 ns across that makes a **6 V spike**. Make this loop as small as the parts allow.
- **The inductor loop:** inductor → output capacitor → ground. Smooth current. Only ordinary care.

Do it in this order:

1. **Input capacitor** right against the chip's V_in and GND pins, same side, no vias in the loop. The 100 nF closest, the 10 µF next to it.
2. **Diode** (if external) likewise.
3. **Inductor** beside the switch pin. The switch node is a short, wide patch, just big enough for the current. **It isn't a heatsink:** it's an antenna.
4. **Output capacitor** so that its ground lands near the input capacitor's ground.
5. **Bootstrap capacitor** at its pins.
6. **Feedback:** resistors at the chip's feedback pin, short. The sensing track runs from the **output capacitor**, away from inductor and switch node, on the other side of the plane if need be.
7. **Ground:** solid plane on layer 2 under it all, and several vias at the capacitors' ground pads. Nothing else routed there.
8. **Heat:** exposed pad with vias, copper on input, output and ground.

If the datasheet has a layout picture, copy it. Literally.

## Decoupling

- The capacitor's loop is pin → capacitor → via → plane → pin. Short and wide beats value.
- Same side as the chip. No via between capacitor and pin. Two vias at its ground pad if there's room.
- Tracks at most three times as long as they're wide.
- Smallest value nearest.

## Crystal and antenna

**Crystal:** within 5 mm of its pins, tracks equal and short, no vias, no other track under or beside it, solid ground beneath. Its capacitors' grounds meet. Espressif asks for at least 2 mm from the chip's clock pins, and no inductors nearby.

**Module antennas:** no copper on **any** layer under or beside it. Ground with many vias right up to the edge of that keep-out. Best with the antenna outside the board's edge.

**A 50 Ω track** to an antenna socket: width from the fab's calculator, constant, no vias, no branches, ground vias along both sides, bends curved.

| Stack-up | 50 Ω | 90 Ω pair, 0.15 mm gap |
|---|---|---|
| JLCPCB four layers, 1.6 mm (0.21 mm prepreg) | 0.37 mm | 0.26 mm |
| Two layers, 1.6 mm | 2.8 mm | 1.1 mm: impractical |

Calculated with standard microstrip formulas, good to about 10%. Use the fab's own calculator for the final width, and order with impedance control if it matters.

## USB and other pairs

- D+ and D− run side by side, same length within 2 mm at 12 Mbit/s and within 0.15 mm at 480 (TI: 5 mils), over unbroken ground.
- 90 Ω ±10–15%. No stubs: the ESD chip sits **on** the pair.
- Keep other tracks five widths away. TI wants 0.75 mm to other signals and 1.25 mm to clocks.
- If they must change layer: both together, with two ground vias next to them.
- On two layers at 12 Mbit/s: under 50 mm, tight together, ground beside and below. It works, although it isn't 90 Ω.
- **Length matching:** needed for fast parallel buses and pairs. I²C, UART and SPI under 20 MHz don't need it.

## Heat

From TI's AN-2020, in still air:

- A board with copper on both sides needs **15 cm² per watt** for 40 °C of rise.
- One 0.3 mm via conducts 261 °C/W through 1.6 mm. Nine in the pad: 29 °C/W. Sixteen: 16.
- Put them **under** the exposed pad, 1–1.2 mm apart, 0.2–0.3 mm drill, so that they don't suck in the solder. Direct connection, no spokes.
- Heat spreads about 25 mm in 1 oz copper. A larger patch round one part gains little. More layers and 2 oz copper gain more.
- Cutting the copper round a hot part traps the heat. Widen it.

Then: T_junction = T_air + P × θJA, with the θJA for **your** copper, not the headline. The inside of a closed box isn't at room temperature ([environment](../environment/SKILL.md)).

## Sensing current

The two sense tracks start **inside** the shunt's pads, run side by side to the amplifier, and carry nothing else. A 10 mΩ shunt with 2 mm of 2.5 mm wide track counted in reads 4% high (0.4 mΩ).

## Copper pours

- Ground on the outer layers, tied down with vias every 10 mm, along edges, and beside noisy or fast tracks.
- No pour in the antenna's area, between crystal pads, or as a thin peninsula.
- 0.3 mm from other copper (*Blueprint default*). It's easier to solder without bridges.
- Fill both sides about equally, or the board warps in the oven.

## Finishing

- [ ] DRC clean against the fab's rules, zero unrouted (PCB-7)
- [ ] Ground layer viewed alone: one piece, no long slots
- [ ] Power layer viewed alone: necks wide enough
- [ ] Each critical net traced with a finger, there and back
- [ ] Vias counted on every power hop
- [ ] No track under the converter's inductor or the crystal
- [ ] Teardrops on small pads and vias
- [ ] Silkscreen ([pcb-manufacturing](../pcb-manufacturing/SKILL.md))

## Common mistakes

| Mistake | Fix |
|---|---|
| Autorouting everything | ROUTE-1 |
| Feedback track beside the inductor | Other side of the plane |
| Thermal relief spokes on a MOSFET's drain | Solid |
| One via for 3 A | ROUTE-5 |
| "The ground pour connects it" through a 0.2 mm neck | Look at the layer |
| Switch node made huge to cool it | ROUTE-8 |

## Prove it

The `proofs` gate at stage 5 asks for the copper of **each rail that peaks at 0.5 A or more**, at that peak. Take the narrowest place on its way from the source to its biggest load, not the widest:

```bash
python3 -m calc trace --load 2 --width 1.0 --length 50 --supply 5 --proof P-ELEC-5 --decision "architecture.power_budget#5V"
```

Below 0.5 A any track will do: a fab's narrowest, 0.127 mm of 1 oz copper, warms by 6 °C. A rail that leaves the board on a wire is proved with `calc wire` instead.

PROOF-1 also wants clearance at each voltage (`clearance`), via current, the area of the critical loops and copper for hot parts (`junction_temp`).

## Sources

Read directly: TI SNVA054 (buck layout, 20 nH per inch, thermal vias, spreading), TI SLVA959 (via currents quoted from IPC-2152, decoupling, direct-connect vias), TI SNVA419 (board area and via resistance), TI SLLA414 (pair spacing and matching), TI SCAA082 (return paths, bends), Espressif's guidelines (crystal, antenna, USB). Track widths: Brooks and Adam, *Trace Currents and Temperatures Revisited* (2015), which fits equations to IPC-2152's curves and simulates planes and FR4. KiCad's calculator uses the same equations. The clearance table is a textbook copy. Impedance widths are calculated.

## Your rules

<!-- Add your own routing rules here, e.g.
- **ROUTE-U1.** 0.3 mm signals, always.
-->
