---
name: wiring
description: How to connect modules, sensors, motors and batteries with wires. Read at stage 4a when choosing connectors and at stage 5 for the harness of a module build, or for cables that leave a custom board. Covers wire gauge, voltage drop, connector families and their ratings, pin order, grounds and returns, twisting and shielding, lengths, crimping, colours, strain relief and labels.
---

# Wiring: harnesses and connectors

## Design thinking

In a module build, the harness **is** the circuit board, made by hand by the builder. Every wire is a chance to get it wrong. So: few wires, short wires, plugs that only fit one way, and colours that mean something. When a finished device fails later, it's nearly always a connection.

## Rules

- **WIRE-1. Gauge by current and by voltage drop,** whichever asks for more (MOD-6).
- **WIRE-2. The drop is under 2% on power paths** (PROOF-2), counted there **and back**.
- **WIRE-3. Connector contacts run at 70% of their rating or less** (PROOF-2). Double the pins for more.
- **WIRE-4. Locking, keyed connectors** for everything that stays (MOD-5).
- **WIRE-5. One type per voltage and purpose.** A 12 V plug can't enter a 3.3 V socket (PROT-7).
- **WIRE-6. Every signal has a ground wire beside it.** One ground for each four signals at least, and one per signal for fast or long ones.
- **WIRE-7. Power wires and signal wires run apart,** 20 mm or more beside motor leads, and cross at right angles.
- **WIRE-8. Grounds meet at one point,** at the power entry. Motor grounds don't pass through a logic module.
- **WIRE-9. Both ends are held.** No wire pulls on a solder joint. A clamp or a clip within 20 mm of each end (LAY-19).
- **WIRE-10. Colours have meaning,** the same all through the product (table below).
- **WIRE-11. Length: route + slack.** Enough to open the lid (LAY-20), never enough to reach a fan.
- **WIRE-12. The builder can make it** (R5, MOD-10). Pre-crimped leads unless they own a crimper.
- **WIRE-13. One plug per pin.** A header pin holds one plug, and a crimp one wire. Where a net goes on to a second module, the next wire is soldered to the pad or the pin's other side, spliced, or taken from a distribution board.

## Which wire?

| AWG | Copper mm² | Resistance mΩ/m | Limit | 2% of 5 V is reached at | 2% of 12 V is reached at |
|---|---|---|---|---|---|
| 28 | 0.08 | 212 | 0.25 A | 0.94 m at 0.25 A | 2.3 m at 0.25 A |
| 26 | 0.13 | 134 | 0.5 A | 0.75 m at 0.5 A | 1.8 m at 0.5 A |
| 24 | 0.20 | 84 | 1 A | 0.60 m at 1 A | 1.4 m at 1 A |
| 22 | 0.33 | 53 | 2 A | 0.47 m at 2 A | 1.1 m at 2 A |
| 20 | 0.52 | 33 | 3 A | 0.50 m at 3 A | 1.2 m at 3 A |
| 18 | 0.82 | 21 | 5 A | 0.48 m at 5 A | 1.1 m at 5 A |
| 16 | 1.31 | 13 | 8 A | 0.48 m at 8 A | 1.1 m at 8 A |
| 14 | 2.08 | 8.3 | 12 A | 0.50 m at 12 A | 1.2 m at 12 A |
| 12 | 3.31 | 5.2 | 20 A | 0.48 m at 20 A | 1.2 m at 20 A |

The distance is one way, with the return counted. The `wiring_complete` gate uses these limits (MOD-6, *Blueprint defaults*), unless you put your own table in `wiring.gauge_table_mA`. It also adds up the voltage drop along each power net (WIRE-2), checks each connector (WIRE-3) and counts the plugs on each pin (WIRE-13), so give every wire its `current_mA`, `length_mm` and `connector`.

> drop = 2 × length × current × resistance per metre

*Example.* A servo 0.5 m away on 22 AWG at 2 A: 2 × 0.5 × 2 × 0.053 = **0.11 V**, 2.1% of 5 V. Slightly over: use 20 AWG, or move the supply closer.

Run it: `python3 -m calc wire --load 1.5 --length 500 --supply 5 --connector JST-XH`. It picks the thinnest gauge that passes both checks.

**Stranded** wire for anything that moves or is handled. Solid wire only on a breadboard. For joints that flex for ever, silicone wire with many fine strands, in a large loop.

## Which connector?

| Family | Pitch | Rated | Use at most (70%) | For |
|---|---|---|---|---|
| Dupont / pin header | 2.54 mm | 1–3 A, varies | 0.5 A, signals only | Inside, held in place (MOD-5) |
| JST-SH (Qwiic, STEMMA QT) | 1.0 mm | 1 A | 0.7 A | I²C sensors, no soldering |
| JST-PH | 2.0 mm | 2 A at 24 AWG, 100 V | 1.4 A | Small batteries, sensors |
| JST-XH | 2.5 mm | 3 A at 22 AWG, 250 V | 2.1 A | The default for power and motors |
| Screw or spring terminal | 3.5–5.08 mm | 8–15 A | By its datasheet | The builder's own wires |
| USB-C | | 3 A | 3 A by its standard | Power in |
| XT30 / XT60 | | 30 / 60 A class | 15 / 30 A | Battery packs, motors |
| M12, or a cable gland | | | | Outdoors |

- JST-XH takes 22–30 AWG. A thicker wire doesn't fit its crimp. For more current or less drop, use two pins and two wires.
- XH is 2.5 mm, not 2.54. Longer ones don't fit a 0.1-inch grid.
- **Pin order:** power and ground never next to each other on hand-made plugs if there's a spare pin. On a 3-pin sensor plug, put **power in the middle**: a reversed plug then swaps ground and signal, and usually nothing dies.
- **Sockets carry the live side.** The side that has voltage while unplugged has its metal hidden.
- Standards help: Qwiic is GND, 3V3, SDA, SCL. Servo plugs are ground, power, signal.

## Returns, twisting and shields

- Current that goes out comes back. If its return isn't beside it, the loop between them is an antenna, and picks up noise as well as it sends.
- **Twist:** motor leads together, sensor signal with its ground, RS-485 and CAN pairs. One turn every 10–20 mm.
- **Never twist SDA with SCL.** Each with ground.
- **Shield** when a sensitive sensor runs past motors or over 1 m. Connect it at the electronics end.
- A clip-on ferrite, with two or three turns through it, is the quickest cure for a noisy cable.

## Colours

| Red | Orange | Black | Blue | Yellow | Green, white |
|---|---|---|---|---|---|
| The main supply | A second supply, such as 5 V beside 12 V | Ground | SDA | SCL | Other signals |

*Blueprint defaults.* On an I²C lead these match Qwiic: black ground, red 3.3 V, blue SDA, yellow SCL. Black is **only** ever ground. If pre-made cables come in other colours, the harness list says so.

## Joints

- **Crimp** for connectors: right tool, right gauge, tug test at 20 N for 22 AWG.
- **Solder** for wire to pad, with heat-shrink, and a clamp so that it never bends at the joint.
- **Never tin a wire** that goes under a screw. The solder creeps and the joint loosens. Use a ferrule.
- No twisted-and-taped joints.

## Module builds, step by step

1. Place the modules (stage 2) so that the pins that connect face each other.
2. List every wire: from, to, signal, current. That's `spec.wiring.harness` ([record it](#record-it)).
3. **Branching** is the messy part: 3.3 V, ground, SDA and SCL each go to several modules, and a pin takes one plug (WIRE-13). For two modules, solder the second module's wires to the first one's pads. For three or more, use a small distribution board, lever connectors or a carrier board. Or choose modules with two sockets each, such as Qwiic. In `harness`, `connector` is the plug at both ends, and `"from_end": "soldered"` or `"to_end": "splice"` says where an end differs. A board with three GND pins has `"count": 3` on that pin.
4. Choose the gauge, then the connector, then the length from the CAD (MOD-8).
5. Check the largest current through each module's small pins. A dev board's 5 V pin often passes through a thin track and a diode.
6. Label both ends with the harness number.

When there are over about 15 wires, price a carrier board (EE's section on modules). It usually wins on build time.

## Record it

**Modules and their pins** (stage 4a, `spec.wiring.modules`). A knob or a motor has no pinout page, but it needs its pins recorded too, or the gates can't check its wires. A pin's `kind` says which way a signal or a current goes, seen from the part itself:

```json
[
  {"id": "knob", "name": "10k potentiometer", "supply_v": [0, 5], "pins": [
    {"name": "HIGH", "kind": "power_in"}, {"name": "WIPER", "kind": "output", "v": 3.3}, {"name": "LOW", "kind": "gnd"}]},
  {"id": "button", "name": "Push button to ground", "pins": [
    {"name": "A", "kind": "output", "v": 3.3}, {"name": "B", "kind": "gnd"}]},
  {"id": "led", "name": "LED with its resistor", "pins": [
    {"name": "A", "kind": "input", "v": 3.3}, {"name": "K", "kind": "gnd"}]},
  {"id": "motor", "name": "Stepper motor, 1 A", "pins": [
    {"name": "A1", "kind": "input", "v": 12}, {"name": "A2", "kind": "input", "v": 12},
    {"name": "B1", "kind": "input", "v": 12}, {"name": "B2", "kind": "input", "v": 12}]},
  {"id": "pump", "name": "12 V pump, switched in its ground wire", "supply_v": [9, 13], "pins": [
    {"name": "+", "kind": "power_in"}, {"name": "-", "kind": "input", "v": 12}]}
]
```

- **A knob, or a thermistor with its resistor,** gives a voltage: its middle pin is an `output`, with `v` the most it can give. Feed it from 3.3 V, so that it can't give an ADC pin more.
- **A button or a switch** gives the pull-up's voltage: `output`, with `v` 3.3.
- **A motor, coil, heater or speaker on a driver** takes what the driver gives: each wire is an `input`, with `v` the motor's supply. The driver's pins are `output`, with the same `v`.
- **A load that's switched in its ground wire** has a `power_in` pin and an `input` pin. The MOSFET board's pin is an `output`, with `v` the load's supply, because that's what's on it while the load is off.

**Each wire** (stage 5, `spec.wiring.harness`):

```json
{"from": "driver:A1", "to": "motor:A1", "signal": "COIL_A1", "colour": "green", "awg": 24, "current_mA": 1000,
 "connector": "JST-XH", "from_end": "soldered", "length_mm": 300}
```

| Field | What to put |
|---|---|
| `from`, `to` | `module:pin`, with the names from `wiring.modules`. `signal` is the connection's name |
| `current_mA` | The most that ever flows in it. Needed on every supply and ground wire, and on every wire to a motor or another load: a stepper's coil carries its driver's current limit |
| `connector` | The plug at both ends |
| `from_end`, `to_end` | Only where that end isn't the plug: `soldered`, `splice`, `screw terminal` |
| `length_mm` | Along its route in the assembly, plus slack (WIRE-11) |

## Common mistakes

| Mistake | Fix |
|---|---|
| LED strip fed through a breadboard | Its own 18 AWG from the supply |
| Red and black swapped inside a bought cable | Meter every battery lead before plugging |
| Dupont jumpers in something that moves | JST-XH |
| Two jumpers drawn to one sensor pin | WIRE-13: solder one, or splice them |
| All grounds daisy-chained through the sensors | WIRE-8 |
| 200 mm of spare wire coiled on the antenna | WIRE-11 |

## Sources

Read directly: JST XH data sheet (3 A at 22 AWG, 250 V, 22–30 AWG), TI SZZA009 (returns per signal, twisting). JST-PH's 2 A at 24 AWG and 100 V is from its data sheet as quoted in search results. Resistances are calculated from copper's 1.72 × 10⁻⁸ Ωm. XT, Dupont and SH ratings are typical values to confirm in the listing.

## Your rules

<!-- Add your own wiring rules here, e.g.
- **WIRE-U1.** I only have 22 and 26 AWG silicone wire.
-->
