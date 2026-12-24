---
name: emc
description: How to keep a circuit from making noise and from being upset by it. Read at stage 4a for filters and stage 5 for layout when a design has a radio, switching converter, motor, USB, long cables or sensitive sensors. Covers return paths, loops, rise time and critical length, termination, stack-up, cables, filters, ferrites, shielding, motors, static, and what approval a product needs.
---

# EMC: quiet circuits, and circuits that cope with noise

## Design thinking

Three things make every noise problem: a **source** that switches fast, a **path**, and a **victim**. Break any one. Breaking the source is cheapest, the path next, the victim last.

The source isn't the clock's frequency. It's the **edge**. A signal that toggles once a second with a 1 ns edge contains hundreds of megahertz. And the antenna is almost always a loop or a cable. So: slow the edges, shrink the loops, and filter the cables. That's nine tenths of EMC.

## Rules

- **EMI-1. Every signal has an unbroken return** right beside or under it (ROUTE-3, WIRE-6).
- **EMI-2. Slow each edge** as far as the function allows: series resistors, the MCU's drive-strength setting, gate resistors.
- **EMI-3. Small loops for large, fast currents:** converters, motor drivers, gate drives (ROUTE-8).
- **EMI-4. Treat lines longer than the critical length as transmission lines.** Table below.
- **EMI-5. Every cable that leaves the box is filtered at its connector** or carries only slow, quiet signals.
- **EMI-6. All cables meet at one side of the board** (PLACE-5), over one solid piece of ground.
- **EMI-7. No clock or switching track near a connector, the board's edge or an I/O line.**
- **EMI-8. Noise in time.** Read sensitive sensors when motors, converters and radio are quiet.
- **EMI-9. Firmware copes.** Watchdog, retry on every bus, checksums on long links, inputs read twice.
- **EMI-10. Say only what was measured.** Without a lab, the evidence is the layout's numbers (PROOF-7). Never "EMC compliant".

## When is a line long?

A track is "long" when a signal's edge takes more than a sixth of its rise time to travel it. Signals move at about 6 ps per mm on an outer layer.

| Rise time | Typical source | Long above |
|---|---|---|
| 0.5 ns | Fast SPI, SD card, USB 480 | 14 mm |
| 1 ns | MCU pin at high drive | 28 mm |
| 2 ns | MCU pin at medium drive | 55 mm |
| 5 ns | MCU pin at low drive, 74HC logic | 140 mm |
| 10 ns | Slow RS-485 | 280 mm |

For a long line: constant width over solid ground, and a **33 Ω resistor in series at the driver**. That's enough for nearly everything at this level. End termination is for RS-485, CAN and very fast buses.

A 1 MHz SPI clock over 15 cm of ribbon can fail through ringing, although 1 MHz sounds slow. The edge is 1–2 ns. The 33 Ω cures it.

## Where noise comes from, and the cure

| Source | Cure, in order |
|---|---|
| Buck or boost converter | Hot loop layout, shielded inductor, input filter, a resistor in the bootstrap line (4.7–22 Ω), RC snubber |
| Brushed motor | 100 nF at its terminals, twisted leads, ferrite, metal can grounded |
| PWM on a long lead | Slower edges, or move the driver to the motor |
| Relay, solenoid | Diode at the coil |
| Clock or SPI line | Series resistor, inner layer or over ground, ground wires in the ribbon |
| Radio bursts | Bulk capacitor at the module (MCU-4) |
| Display ribbon | Shorter, ground wires between the signals |
| Cheap USB charger | Input filter. Try another charger first |

## Filters at connectors

Filter in this order of need (TI): signals that leave the box, then those to other boards, then the rest.

- **Slow signal:** 100 Ω–1 kΩ and 1 nF to ground, at the connector.
- **Power input:** ferrite bead or 1–10 µH, with ceramic capacitors on both sides. An LC filter rings: add an electrolytic of 4 × the ceramic's value to damp it.
- **Fast pair:** a common-mode choke. Only if tests ask for it.
- The filter's ground is the ground **at that connector**. Tracks before and after it don't run side by side.
- A **snap-on ferrite** on the cable is the quickest experiment.

## Cables

- A cable is the best antenna you have. At 100 MHz, 75 cm is a quarter wave.
- One ground wire for each signal is best, one for four at least when over 30 cm, never fewer than one for nine.
- Shields join the metal case or the ground at the entry point, all the way round if possible. A long thin "pigtail" ruins it.

## Ground, metal and shields

- A metal case connects to the board's ground at the connectors, by a short, wide path.
- Plastic case: the ground plane is all you have. Keep it whole.
- A shield can over a noisy or sensitive block needs solid ground below and vias all round. Leave its pads as an option (SCH-9).
- No unconnected metal: heatsinks, brackets and shields are grounded, or they radiate. A thermal pad between a switch node's tab and a grounded heatsink is a capacitor. Mind which tab it is.

## Sensors near noise

- **Compass:** 100 mA at 20 mm gives 1 µT. The earth's field is 25–65 µT. A 5 A lead at 50 mm gives 20 µT: useless. Distance, twisted leads, or a mast.
- **Gyro and accelerometer:** mechanical noise matters more. Mount away from motors and board edges.
- **Microphone:** its supply through a ferrite, its track over solid ground.
- **Touch pads:** no switching tracks beneath, hatched ground, series resistor of about 500 Ω near the chip.
- **Antenna:** displays, cameras and USB 3 cause deaf receivers. Distance, then shields.

## What approval does a product need?

One device for yourself, none. Anything sold does, and rules differ by country:

| Where | For radio and electronics |
|---|---|
| EU | CE: Radio Equipment Directive or EMC Directive, plus RoHS |
| USA | FCC Part 15 |
| India | WPC equipment type approval for radio, BIS registration for some products |

A **certified radio module**, used exactly as its maker says and with its antenna, covers much of the radio part, not the rest. Tell the user early that a lab is needed, and that this isn't legal advice (EMI-10).

## Checking without a lab

- Measure the layout: loop areas, distances, slots, vias (PROOF-1 at stage 5).
- **AM radio** near the board: buzzing shows a noisy converter.
- A loop of wire on an oscilloscope probe finds the loudest spot.
- **Try to upset it:** a phone call beside it, a drill on the same socket, the motor stalling, a static spark to the case.
- Range test: distance with motors off, then on. A difference is your noise.

## Common mistakes

| Mistake | Fix |
|---|---|
| Splitting the ground "to keep noise out" | One plane, placed well (PLACE-2) |
| Ferrites sprinkled everywhere | Find the source |
| Drive strength left at maximum | Lowest that works |
| Filter in the middle of the board | At the connector |
| Testing only with short wires and an open box | Test as it will be used |

## Sources

Read directly: TI SZZA009 (loops, filter priority, returns per signal, trace length), TI SCAA082 (return paths, harmonics and rise time), Espressif's guidelines (touch resistor). The critical-length table is calculated from 6.1 ps/mm. Compass figures are from B = μ₀I ÷ 2πr. The list of approvals is a pointer, not advice: check each authority's own pages.

## Your rules

<!-- Add your own noise rules here, e.g.
- **EMI-U1.** Lowest drive strength on every ESP32 pin.
-->
