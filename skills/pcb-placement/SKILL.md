---
name: pcb-placement
description: How to plan a PCB before routing it. Read at stage 2 for a custom board's size and layer count and at stage 5 before placing any part. Covers layer count and stack-up, ground planes, dividing the board into areas, connector and antenna positions, the order of placement, heat, mounting holes, test access, and what to check before the first track.
---

# PCB placement: where everything goes

## Design thinking

**Placement is 80% of a layout.** If parts sit where their currents want them, tracks are short and routing is easy. If routing is a fight, don't fight: go back and move parts.

Look at the board as currents, not as connections. Every current leaves its source and comes back. High currents and fast currents make noise in proportion to the **area of the loop** they flow round. Good placement makes each important loop tiny, and keeps the big loops away from the quiet ones.

## Rules

- **PLACE-1. The case decides first.** Outline, holes, connectors and their edges, tall and low zones come from `spec.interfaces` (PCB-6) and don't move.
- **PLACE-2. One solid ground plane,** next to the layer that has the parts and tracks. No tracks in it, no splits (exceptions below).
- **PLACE-3. Four layers** when a switching converter, radio, USB or motor driver shares the board with an MCU. Two layers for simple boards (*Blueprint default*; PCB-10 sets two as the general one, so record why).
- **PLACE-4. Areas by noise:** power and motors at one end, by their connector. MCU in the middle. Analogue and antenna at the far end.
- **PLACE-5. Connectors on as few edges as possible,** best on one. Cables on opposite sides make the board the middle of an antenna.
- **PLACE-6. Current flows one way:** in at the connector, through protection, converter and driver, out at the load, never doubling back past the MCU.
- **PLACE-7. Each converter is placed as a unit** with its input capacitor first ([pcb-routing](../pcb-routing/SKILL.md#the-buck-converter)).
- **PLACE-8. Each decoupling capacitor is at its pin,** under 3 mm (*Blueprint default*; TI's limit for motor drivers is 5 mm), on the same side.
- **PLACE-9. Antenna at an edge or corner,** hanging over the edge if it can, with nothing near it in any direction for 15 mm: copper, battery, screws, cables, display.
- **PLACE-10. Hot parts have copper round them** and sit away from electrolytics, sensors and batteries.
- **PLACE-11. Nothing by the edge:** parts 3 mm in, ceramic capacitors 5 mm from edges, holes and break-off tabs. They crack.
- **PLACE-12. Mounting holes in the corners, with room for the screw's head:** M3 needs a clear circle of 7 mm on both sides, more with a washer.
- **PLACE-13. All parts on one side** if they fit. It halves the assembly cost. On two sides, the back takes only small ones.
- **PLACE-14. People can reach it.** Test points, programming pads and buttons on the open side, clear of tall parts.

## How many layers?

| Board | Layers |
|---|---|
| Buttons, LEDs, breakout, carrier for bought modules | 2 |
| MCU at low speed, linear regulator, no radio layout | 2, with an almost untouched ground on the back |
| MCU with buck converter, USB, radio module or motor driver | **4** |
| BGA, DDR memory, gigabit | 6, and an expert |

Four layers cost a little more at the fab and save days of routing, noise and guesswork. When in doubt, four.

**Why the extra layers work.** On JLCPCB's standard four-layer board, the ground plane is **0.21 mm** under the tracks. On a two-layer 1.6 mm board it's 1.5 mm away: seven times further, so each track's loop is about seven times larger.

## Stack-ups

**Four layers:**

| Layer | Use |
|---|---|
| 1, top | Parts, signals, short power |
| 2 | **Ground. Whole. No tracks** |
| 3 | Power areas, a few slow signals, ground in the rest |
| 4, bottom | Slow signals, ground in the rest |

Signals that matter stay on layer 1, over the ground of layer 2. A signal on layer 4 has layer 3 as its neighbour: keep ground under it there. If the board is dense or noisy, use layer 3 for ground too and run power as wide tracks.

**Two layers:** everything on top, ground on the bottom. When a track must cross under, make it a short jump (under 10 mm), at right angles to the currents above, and stitch the ground round it. Don't fill the back with tracks and call what's left a ground plane.

**Should analogue and digital ground be separate?** Almost never. A split makes signals that cross it take a long way round, and radiates. Keep one plane, and separate by **placement**. Split only when a converter chip's datasheet insists, or for real isolation.

## The order of placement

1. **Fixed things:** outline, holes, connectors, display, buttons, LEDs, antenna.
2. **Keep-outs:** screw heads, antenna, tall zones, the tool's path to screws.
3. **Rough areas:** draw a box for each block (PLACE-4).
4. **Power path,** from the entry outwards. Each converter complete.
5. **MCU,** turned so that its buses face their parts. Decoupling at each pin. Crystal within 5 mm, but not beside the USB or converter.
6. **Drivers** by their connectors, bulk capacitor beside them.
7. **Interfaces:** ESD chip right behind each connector.
8. **Analogue:** by its sensor's connector, away from 4 and 6.
9. **The rest.**
10. **Turn parts** to shorten and uncross the airwires. Rotate the MCU by 90° and look again: it's the cheapest improvement there is.
11. **Heat, access, labels.**

Then stop and check the list at the end, before the first track.

## How big should the board be?

First guess: total footprint area × 2.5 for four layers with parts on one side, × 3.5 for two (*Blueprint defaults*). Then heat: a board with copper on both sides needs about **15 cm² for each watt**, for 40 °C of rise in still air (TI). In a closed case it needs more.

Keep to 100 × 100 mm or less: small sizes are the cheapest at most fabs. Rectangles pack best. Round corners by 2–3 mm, for the hands and the case.

## Distances to start with

| Between | At least |
|---|---|
| Small parts | 0.5 mm, 1 mm if soldered by hand |
| Parts and a chip you may have to rework | 2 mm |
| Part and board edge | 3 mm (connectors excepted) |
| Converter's inductor and crystal, antenna or analogue input | 20 mm |
| Crystal and unrelated parts | 10 mm. TI suggests 25 |
| Temperature sensor and anything warm | 30 mm, with a slot milled round it |
| Compass and any wire over 1 A | 50 mm or more, better off the board |
| USB socket and its ESD chip | 5 mm at most |

Those without a source named are *Blueprint defaults*.

## Worked example: a motor board, 70 × 50 mm

12 V in, buck to 5 V, LDO to 3.3 V, ESP32-S3 module, two motor outputs, one I²C sensor.

```
        left edge                                   right edge
  ┌───────────────────────────────────────────────────────┐
  │ (o)  12 V in   fuse  TVS  P-FET            ANTENNA →  ║ overhangs
  │      ───────────────►  buck                 ESP32-S3  ║
  │ motor A ◄── driver ◄── 470 µF   5 V ► LDO ► 3V3       │
  │ motor B ◄── driver ◄─┘                      crystal in│
  │ (o)                        USB-C (bottom)   module    │
  │                                 I²C sensor plug (o)   │
  └───────────────────────────────────────────────────────┘
```

- **Four layers** (PLACE-3): converter, radio and motors together.
- The 12 V and motor currents, 6 A at worst, go round the **left third** and never pass the MCU (PLACE-6).
- Antenna over the right edge, 40 mm from the buck's inductor (PLACE-9). The enclosure keeps 15 mm clear there: file it in `interfaces.keepouts` for stage 4b.
- The I²C plug sits on the quiet side.
- **The conflict:** connectors on three edges, against PLACE-5. The case wants USB below and motors on the left. Accepted, with a filter on the motor leads. Written down (HW-12).
- Heat: buck 1.1 W and drivers 1 W make 2.1 W. At 15 cm² per watt that's 32 cm². The board has 35. Tight: add thermal vias, and tell stage 4b to vent (ENV-2).

## Before the first track

- [ ] Fixed parts match `spec.interfaces`
- [ ] Airwires inside each block are short, and few cross
- [ ] Every critical loop can be closed on layer 1
- [ ] I can point to the return path of the largest and the fastest current
- [ ] Nothing in the antenna's space, under screw heads or in the tool's way
- [ ] 3D view: heights against the case, plugs clear each other
- [ ] Hot parts, and where their heat goes

## Common mistakes

| Mistake | Fix |
|---|---|
| Autoplacer, or neat rows by part number | Place by current |
| Decoupling capacitors placed last, "where there's room" | With the chip |
| Radio module in the middle of the board | PLACE-9 |
| USB on the left, power on the right, sensors on top | PLACE-5 |
| Ground plane cut in half by one long track on the back | Reroute it on top |

## Sources

Read directly: Espressif's *Hardware Design Guidelines* (layer use, two-layer advice, 15 mm antenna clearance, module at the edge, crystal placement), TI SCAA082 (planes, splits), TI SNVA419 (15.3 cm² per watt), TI SLVA959 (decoupling under 5 mm, bulk placement), TI SZZA009 (1 inch round the crystal, zoning), JLCPCB's impedance page (0.2104 mm prepreg), read 2026-12-24. The rest are *Blueprint defaults*.

## Your rules

<!-- Add your own placement rules here, e.g.
- **PLACE-U1.** Always four layers.
-->
