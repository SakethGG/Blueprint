---
name: electronics-design
description: Where to start with any electronics design, and what to base each decision on. Read first at stage 4a, and at stage 2 before choosing blocks, rails and an MCU. Covers design inputs, the order of work, margins, first-guess values, how to read a datasheet, modules against a custom PCB, and which other electronics skill answers which question.
---

# Electronics design: start here

## Design thinking

A circuit rarely fails because someone got Ohm's law wrong. It fails at the edges: at power-on, at an empty battery, when the motor stalls, when a finger with 8 kV on it touches the USB socket, on the hottest day. So design each block for its **worst moment**, not for its normal one.

Work from the loads back to the source. The loads say what current is needed, and that decides the rails, the regulators, the battery and the copper. People who start by choosing a battery end up with the wrong one.

And copy. Every chip's datasheet has a circuit that its maker built and tested. Yours should differ from it only where you can say why.

## Rules

- **EE-1. Loads first, supplies second.** List every load with its voltage, average current and peak current before choosing any supply (ELEC-2).
- **EE-2. Every value has a source:** a datasheet page, a calculation or a measurement (ELEC-7). "Usually 10k" is a first guess, marked as one.
- **EE-3. Start from the maker's reference circuit** (PCB-2). Change it only for a reason you can write down.
- **EE-4. Design at the corners.** Lowest and highest supply, hottest day, worst tolerance, peak load, all at once (PROOF-5).
- **EE-5. Keep the margins of PROOF-2:** voltage at most 80% of rating, current at most 70%, ceramic capacitors at most 50% of their voltage rating, junctions 25 °C under their maximum.
- **EE-6. As few rails as possible.** Each one costs a regulator, capacitors, copper and a way to fail. Choose parts that share a voltage.
- **EE-7. Outputs are safe before the firmware runs.** From power-on until the code starts, and after every crash, motors are off, heaters are off, valves are shut. A resistor does this, not software.
- **EE-8. Whatever leaves the box gets abused.** Every connector sees static, short circuits, reversed plugs and hot-plugging. See [protection](../protection/SKILL.md).
- **EE-9. Heat is a design input.** For any part that turns more than 0.25 W into heat (*Blueprint default*), work out its temperature before you choose its package.
- **EE-10. Design the test with the circuit.** For each block, say what you'd measure to know it works, and leave a place to measure it.
- **EE-11. Repeat values.** Use the same 10 kΩ, the same 100 nF and the same MOSFET everywhere they'll do. Fewer reels, fewer mistakes, cheaper assembly.
- **EE-12. Fail in a known direction.** For each block, ask what happens when it's open, shorted, frozen or unpowered. If the answer is dangerous, add a second line of defence.

## What to base a decision on

Use the highest line that applies.

| | Basis | Example |
|---|---|---|
| 1 | Safety, and the hard rules R1–R17 | No mains (R9), a protected lithium cell (R10) |
| 2 | The requirement and its number | "Runs 30 days on a charge" |
| 3 | Absolute maximum ratings: never reached, even for a microsecond | 6.5 V on a regulator's input |
| 4 | Recommended operating conditions: where you design | 2.5–6.0 V on the same pin |
| 5 | A calculation at the worst corner | 134 °C at 40 °C ambient: choose another part |
| 6 | The maker's reference circuit and layout | Two 1 µF capacitors, X5R or X7R |
| 7 | What's in stock, cheap and second-sourced | SRC-4, PCB-4 |
| 8 | A *Blueprint default* | 100 nF at each supply pin |

## Design inputs

Get these before drawing anything. Take what's missing from the default and record it as an assumption.

| Input | Ask | Default |
|---|---|---|
| Power source | What plugs in, or which battery? | USB-C, 5 V |
| Loads | Voltage, average, peak, stall? | From each datasheet's maximum column |
| Run time | How long between charges, and doing what? | One day of normal use |
| Environment | Temperature, water, dust? | 0–40 °C indoors |
| Distance | How far is each sensor or motor from the board? | Under 300 mm |
| Radio | Wi-Fi, Bluetooth, none? | A module that's already certified |
| Accuracy | Of what, over which range? | Whatever the user can notice |
| Quantity and builder | One or a hundred? Can they solder 0603? | One, headers only (R5) |

## The order of work

1. **Blocks.** Power entry, conversion, compute, sensing, driving, interface. One box each, with arrows for signals.
2. **Loads table.** Per rail: average, peak, inrush.
3. **Power tree.** Source → protection → converters → rails → loads. See [power](../power/SKILL.md).
4. **MCU and pin map.** Pins with special jobs first ([microcontrollers](../microcontrollers/SKILL.md)).
5. **Interfaces.** Levels, speeds and distances ([digital-interfaces](../digital-interfaces/SKILL.md)).
6. **Sensors and analogue.** With an error budget ([analog-and-sensors](../analog-and-sensors/SKILL.md)).
7. **Loads and drivers.** Worst case is stall or a short ([loads-and-drivers](../loads-and-drivers/SKILL.md)).
8. **Protection,** connector by connector ([protection](../protection/SKILL.md)).
9. **Parts,** with derating and stock ([components](../components/SKILL.md)).
10. **Proofs** for everything PROOF-1 lists at 4a.
11. **Draw it** ([schematics](../schematics/SKILL.md)) or wire it ([wiring](../wiring/SKILL.md)).
12. **Review it** ([electronics-review](../electronics-review/SKILL.md)). Then the board.

## Modules or a custom board?

[`common.md`](../../rules/electronics/common.md) has the table for choosing. The skills serve both:

- With **modules**, someone else has done the layout. Your work is power, levels, wires and mounting. The skills on power, interfaces, loads, protection and wiring matter just as much, because a module's regulator burns out as easily as your own.
- With a **custom board**, use certified radio modules, integrated converters and parts the fab places. Your risk is in the layout.
- **Mix them.** A custom carrier board that holds a bought dev board and gives it proper connectors removes most of the wiring for little risk.

## How to read a datasheet

In this order. It takes ten minutes and prevents most mistakes.

1. **Title and features:** marketing. Look for the word *typical* and distrust it.
2. **Absolute maximum ratings.** Compare each with your worst case, including spikes.
3. **Recommended operating conditions.** Your design lives here, with margin.
4. **Electrical characteristics.** Use the **min** or **max** column, whichever hurts. Read the test conditions: an on-resistance given at a 10 V gate is no use at 3.3 V.
5. **Thermal table.** θJA for your package, on *their* board, which is bigger than yours.
6. **Pin table.** Every pin gets a decision, including the unused ones.
7. **Typical application and layout pages.** Copy these.
8. **Footnotes.** The bad news is here.
9. **Errata,** a separate document. Always look for it with MCUs.

## First-guess values

For the first draw. Replace each with the datasheet's number. All are *Blueprint defaults*.

| What | First guess |
|---|---|
| Decoupling | 100 nF at each supply pin, 10 µF per chip or per rail entry |
| Pull-up or pull-down for a logic line | 10 kΩ |
| I²C pull-ups at 3.3 V | 4.7 kΩ at 100 kHz, 2.2 kΩ at 400 kHz |
| MOSFET gate: series / pull-down | 100 Ω / 100 kΩ |
| Indicator LED | 1–2 mA: 1 kΩ at 3.3 V for red or green |
| Debounce | 10 kΩ and 100 nF, or 20 ms in firmware |
| Series resistor on a fast line | 33 Ω, at the driver |
| Reset delay | 10 kΩ and 1 µF |
| Signal track / power track | 0.25 mm / from the [routing table](../pcb-routing/SKILL.md#how-wide) |

## Which skill for which question

| Question | Skill |
|---|---|
| Which regulator, which battery, will it get hot? | [power](../power/SKILL.md) |
| Which capacitor, resistor, MOSFET, diode, package? | [components](../components/SKILL.md) |
| Which MCU, which pin, how long will the battery last? | [microcontrollers](../microcontrollers/SKILL.md) |
| How do these two chips talk, and how far apart? | [digital-interfaces](../digital-interfaces/SKILL.md) |
| How accurately can I measure this? | [analog-and-sensors](../analog-and-sensors/SKILL.md) |
| How do I switch a motor, relay, pump, heater or LED strip? | [loads-and-drivers](../loads-and-drivers/SKILL.md) |
| What happens when someone plugs it in backwards? | [protection](../protection/SKILL.md) |
| Which wire, which connector? | [wiring](../wiring/SKILL.md) |
| How do I draw it so that mistakes show? | [schematics](../schematics/SKILL.md) |
| How many layers, what goes where? | [pcb-placement](../pcb-placement/SKILL.md) |
| How wide, how far apart, which way? | [pcb-routing](../pcb-routing/SKILL.md) |
| Can the fab make and assemble it? | [pcb-manufacturing](../pcb-manufacturing/SKILL.md) |
| Why is it noisy, and will it pass? | [emc](../emc/SKILL.md) |
| How do I switch it on for the first time? | [bring-up](../bring-up/SKILL.md) |
| Is it finished? | [electronics-review](../electronics-review/SKILL.md) |

## Worked example: a plant waterer

*"Waters my plant when the soil is dry, tells my phone, runs from USB."*

1. **Loads.** ESP32 module: 3.3 V, 80 mA average, 500 mA supply capability asked for by its maker. Pump: 5 V, 300 mA running, about 1 A when it starts or jams. Soil sensor: 3.3 V, 5 mA.
2. **Rails.** 5 V from USB-C for the pump, 3.3 V for the rest. Two, no more (EE-6).
3. **Peak on 5 V:** 500 + 1000 = 1500 mA if the pump jams while Wi-Fi transmits. An old USB port promises 500 mA. So either the box asks for a 1.5 A charger, or the firmware never runs both at once and the pump has its own current limit. Choose the limit, and say in the guide which charger to use.
4. **Safe state (EE-7).** The pump's MOSFET has a 100 kΩ pull-down. While the ESP32 boots, or hangs, the pump is off. A maximum run time in firmware **and** a small water tank limit the flood (EE-12).
5. **Heat (EE-9).** The 3.3 V regulator drops 1.7 V at 80 mA: 0.14 W. Fine in a small package.
6. **Test (EE-10).** Test points on 5 V, 3.3 V and the pump's gate. The self-test pulses the pump for 0.2 s.

## Common mistakes

| Mistake | Fix |
|---|---|
| Average currents used for sizing | Peak, plus 30% (ELEC-2) |
| "Typical" column | Min or max, whichever hurts |
| Motor and MCU on one small regulator | Separate feeds from the entry point |
| Pins left for later | Pin map before the schematic (ELEC-1) |
| Safety left to firmware alone | EE-7 and EE-12 |

## Sources

The order of work, first guesses and thresholds are *Blueprint defaults*. The 500 mA supply figure is from Espressif's *Hardware Design Guidelines*. The regulator limits quoted are from the Diodes Inc. AP2112 datasheet. Each other skill lists its own sources.

## Your rules

<!-- Add your own electronics rules here, e.g.
- **EE-U1.** I always have ESP32-C3 SuperMini boards in the drawer. Prefer them.
-->
