---
name: components
description: How to choose each electronic part. Read at stage 4a when picking resistors, capacitors, inductors, diodes, MOSFETs, transistors, crystals, chips or packages for a custom PCB, or judging the parts on a module, and at stage 7 when a part needs a second source. Covers types, values, derating, effective capacitance under voltage, logic-level MOSFETs, packages a builder can solder, stock and second sources.
---

# Components: choose each part

## Design thinking

A part is more than its value. A "10 µF capacitor" can be 9 µF or 2 µF depending on its package and the voltage on it. A "30 V, 5.7 A MOSFET" may barely switch 2 A from a 3.3 V pin. For each type of part, two or three numbers decide whether it works. This skill names them.

Choose in this order: does it work at the worst corner, can this builder or fab fit it, is it in stock at two places, and only then, what does it cost.

## Rules

- **CMP-1. Read the deciding numbers** in the tables below, at **your** voltage, current and temperature, from the min or max column.
- **CMP-2. Derate** as PROOF-2 says: ≤ 80% of voltage, ≤ 70% of current, ≤ 50% of voltage on X5R and X7R ceramics. Resistors: ≤ 50% of their power rating (*Blueprint default*).
- **CMP-3. MOSFETs are chosen by R_DS(on) at your gate voltage,** never by the threshold voltage. Driven from 3.3 V, the datasheet must state R_DS(on) at 2.5 V or 3.3 V.
- **CMP-4. Capacitance is what's left** after voltage, tolerance and temperature.
- **CMP-5. Packages match the builder** (R5, PCB-11). Hand soldering: 0805 and SOIC. Never a part with hidden pads for a beginner.
- **CMP-6. One family per job.** One general MOSFET, one diode, one capacitor size per value. Try the E12 series first: 10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82.
- **CMP-7. In stock, twice.** Live stock over the order quantity (R3), and a second part that fits the same pads or another shop (SRC-4). Not marked end-of-life or "not for new designs".
- **CMP-8. The symbol, the footprint and the datasheet agree on pin 1.** Check it for every part, every time.
- **CMP-9. Buy from known sellers.** Cheap marketplace chips are often relabelled. For MOSFETs, regulators, lithium cells and protection parts, use a distributor.

## Resistors

| Package | Usual power rating | Design for at most |
|---|---|---|
| 0402 | 0.063 W | 0.03 W |
| 0603 | 0.1 W | 0.05 W |
| 0805 | 0.125 W | 0.06 W |
| 1206 | 0.25 W | 0.12 W |
| 2512 | 1 W | 0.5 W |

- P = I²R = V²/R. An LED resistor dropping 3 V at 10 mA: 0.03 W, any size. A 10 mΩ shunt at 5 A: 0.25 W, so a 1206 is at its limit and a 2512 is right.
- **1% thick film** for everything. It costs nothing extra. 0.1% and 25 ppm only where the error budget says so.
- Between 1 kΩ and 100 kΩ by default. Lower wastes power. Higher picks up noise and is disturbed by leakage and dirt.
- 0 Ω resistors are for options and for measuring current. A 0603 one carries about 1 A.

## Capacitors

| Type | Good for | Deciding numbers |
|---|---|---|
| **C0G / NP0** ceramic | Timing, filters, crystals, radio. Under 10 nF | Stable. No trap |
| **X7R / X5R** ceramic | Decoupling, converters | Voltage rating, package, DC-bias curve |
| **Y5V / Z5U** ceramic | Nothing | Loses 80% |
| **Aluminium electrolytic** | Bulk, damping, motors | Ripple current, life at temperature, ESR, height |
| **Polymer** | Converters with large ripple | Voltage at 80% or less |
| **Tantalum** | Avoid | Burns when over-voltaged. 50% derating if you must |

**What a 10 µF X5R really gives under DC voltage** (approximate, one published table):

| 0402 | 0603 | 0805 | 1206 |
|---|---|---|---|
| 1–2 µF | 2–4 µF | 4–7 µF | 7–9 µF |

So for bulk ceramics: **larger package, higher voltage rating, and look at the maker's curve.** A 25 V part on 5 V keeps far more than a 6.3 V one.

- **Decoupling:** 100 nF X7R 0402 or 0603 per supply pin. The value hardly matters. The distance does ([pcb-routing](../pcb-routing/SKILL.md#decoupling)).
- **Electrolytic life** halves for every 10 °C hotter. A 2000 h, 105 °C part at 65 °C lasts about 32 000 h, 3.6 years. Keep them away from regulators, and choose 5000 h parts for things that stay on.
- Large ceramics (1210 and up) crack when the board bends. Keep them 5 mm from edges, screws and break-off tabs.

## Inductors and ferrite beads

- **Converter inductor:** value, I_sat ≥ 1.3 × peak, I_rms ≥ load, low DC resistance, **shielded**. Read I_sat's definition: some makers mean 30% of the inductance is already gone.
- **Ferrite bead:** a resistor at high frequency. Chosen by impedance at 100 MHz (120–600 Ω) and rated current. It keeps noise off a quiet supply. It loses most of its effect near its rated current: use at most 30% of that. Never put one in a chip's **ground**.

## Diodes

| Type | Use | Deciding numbers |
|---|---|---|
| Schottky | Reverse protection, converters, flyback | Forward drop (0.3–0.5 V), reverse voltage, leakage when hot |
| Signal (1N4148) | Logic, small clamps | 0.7 V, 150 mA |
| Rectifier (1N4007 family) | Slow currents, relay coils | Too slow for converters |
| Zener | Small clamps, gate protection | Power. It isn't a surge part |
| TVS | Surges and static | Standoff, **clamping** voltage, capacitance ([protection](../protection/SKILL.md)) |

## MOSFETs

**Deciding numbers:** V_DS ≥ 1.25 × the highest supply and more with coils, R_DS(on) **at your gate voltage and hot**, V_GS(max), gate charge if you switch fast, θJA.

*Example.* AO3400A (30 V, "5.7 A", SOT-23) switching a 12 V, 2 A load from a 3.3 V pin:

- Its table gives 26.5 mΩ at 10 V, 32 at 4.5 V, 48 at 2.5 V. At 3.3 V, use the **2.5 V** figure: 48 mΩ.
- Hot, resistance rises 1.43 times (its own table: 26.5 → 38 at 125 °C): 69 mΩ.
- Heat: 2² × 0.069 = 0.27 W. At 125 °C/W, 34 °C of rise. Fine.
- At 3 A: 0.62 W, 77 °C of rise, 117 °C on a 40 °C day against a limit of 125. That's as far as it goes, not 5.7 A.
- Threshold "0.65–1.45 V" only says where it **starts** to conduct, at 0.25 mA.

- **N-channel** switches the low side: simple, cheap. **P-channel** switches the high side: its gate is pulled **down** to turn on, and to its source voltage to turn off. If the supply is above the MCU's voltage, a small N-channel drives it.
- Gate limit: often ±12 or ±20 V. On a 24 V supply, a P-channel gate needs a 12 V zener and a resistor.
- Small **bipolar** transistors (3904, 3906): fine under 100 mA. Base current = load ÷ 10.
- In SOT-23, most have 1 = gate, 2 = source, 3 = drain. Not all.

## Crystals and clocks

- Use an MCU with a built-in oscillator if you can. USB, CAN and radio usually need a crystal.
- Load capacitors: **C = 2 × (C_L − C_stray)**. For a 12 pF crystal with 4 pF of stray: 16 pF, fit 15.
- C0G only. Check the start-up margin: ST asks for a gain margin over 5.

## Chips and modules

- Prefer a chip with its key parts built in: converter with its FETs, charger with its power path, sensor with a digital output.
- **Radio: a certified module** with its antenna, not a bare chip. It saves the radio layout and most of the radio approval.
- Digital sensors with I²C or SPI beat analogue ones, unless the signal is fast or cheap matters most.
- Check the **default state** of every enable, mode and address pin.

## Packages

| Builder | Use | Avoid |
|---|---|---|
| Never soldered | Modules with fitted headers, or full factory assembly | Anything loose |
| Beginner | Through-hole, 0805–1206, SOIC, SOT-23 | 0.5 mm pitch, hidden pads |
| Confident | 0603, SOT, TSSOP at 0.65 mm | QFN, BGA |
| Hot plate or hot air | QFN, 0402 | BGA |
| Factory | 0402 up on the economy line at JLCPCB (01005 on the standard) | Below its limits: [pcb-manufacturing](../pcb-manufacturing/SKILL.md) |

## Common mistakes

| Mistake | Fix |
|---|---|
| IRF520 or IRFZ44N driven from 3.3 V | They need 10 V. Use a part specified at 2.5 V |
| Capacitor chosen by value alone | Value, voltage, package, type |
| Ferrite bead in a motor's supply | It saturates. Use an inductor or nothing |
| Zener used against static | TVS |
| SOT-23 pinout assumed | Read the drawing (CMP-8) |
| Last 40 pieces in the world | CMP-7 |

## Sources

Read directly: AO3400A datasheet (Alpha & Omega), ST AN2867 (load capacitors, gain margin), JLCPCB's assembly page of 2026-12-24. The 10 µF table is from an Altium article, seen in search results only, so use the maker's curve for a proof. Resistor ratings, electrolytic life and diode drops are textbook values to confirm in the part's datasheet. The rest are *Blueprint defaults*.

## Your rules

<!-- Add your own component rules here, e.g.
- **CMP-U1.** 0805 for everything I solder by hand.
-->
