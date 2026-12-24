# Electronics rules: all modes

Applies to stages 4a (Electronics) and 5 (PCB layout or wiring plan) in both electronics modes, together with [custom_pcb.md](custom_pcb.md) or [modules.md](modules.md).

This pack says what must be true of the design. The [design skills](../../skills/README.md) teach how to get there: which part, what value, how many, where. The brief lists the ones for the stage, with their paths ([`workflows.yaml`](../../workflows/workflows.yaml) → `design_skills`). When a skill and a rule pack disagree, the pack wins (R16).

## Choosing the mode

The user picks the mode at intake; the architect (stage 2) may recommend a change, and the user decides at concept approval.

| Prefer **modules** when | Prefer a **custom PCB** when |
|---|---|
| One to a few units | Ten or more units, or a kit others will order |
| The builder is new to soldering | The product must be small or thin |
| Every function exists as a common module | A function has no module, or modules would need many wires |
| Lowest cost and fastest first build matter most | A clean, robust build matters more than first-build speed |

## Rules

- **ELEC-1. The pin map is the contract.** Every signal in `spec.interfaces.pin_map` is assigned once. Changing it requires a change request (R1).
- **ELEC-2. Power budget.** Every rail lists peak and average current per load, with at least 30% margin. A regulator or module that can't supply the peak with margin is replaced, never hoped for.
- **ELEC-3. Logic levels match.** No 5 V output drives a 3.3 V-only input. Use a level shifter or a divider, checked against both datasheets.
- **ELEC-4. Every part is real.** Every part comes from a live distributor lookup with stock (R3). For modules, a live listing with a published pinout.
- **ELEC-5. Protected power input.** One power entry point with reverse-polarity protection and a fuse or PTC (R10). USB-C entry is preferred.
- **ELEC-6. Strapping and boot pins.** Check the MCU's boot and strapping pins against its datasheet before assigning them; on the classic ESP32, GPIO0, 2, 5, 12 and 15 are strapping pins (other ESP32 variants differ). A boot pin used as an input must not be driven at reset.
- **ELEC-7. Datasheet values, not memory.** Required capacitors, pull-ups and limits come from the part's datasheet, with the page cited in the stage report.
- **ELEC-8. Regulators, chargers, buses and the MCU are in the spec.** Every regulator and battery charger the design adds is an entry in `electronics.regulators`, every I²C bus one in `electronics.i2c_buses`, and the MCU's full part name is `electronics.mcu_part`. Then the `electronics_values` gate can do the sums again: heat, dropout, the cell's charge current, pull-ups, addresses, boot pins. The power, digital-interfaces and microcontrollers skills list the fields. A design with no regulator of its own, or no I²C, says so with an empty list. The gate asks about each rail in the power budget whose `source` isn't from outside, isn't a bought board's own regulator, and has no entry.

## Your rules

<!-- Add your own electronics rules here, e.g.
- **ELEC-U1.** ...
-->
