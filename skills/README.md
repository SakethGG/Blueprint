# Design skills

How to design hardware and electronics: on what basis to decide, which part to choose, what size, how many, and where to put it. They're written for the coding agent that does the design work, and they read just as well for a person.

**Rule packs and skills are different things.** A [rule pack](../rules/README.md) says what must be true of the finished design, and it goes into every brief in full. A skill teaches how to reach a good design, and the agent opens it when the design needs it. There are 29 of them, 13 mechanical and 16 for electronics, so nobody has to read about lead screws to design a sensor case.

## Mechanical skills

| Skill | Rule IDs | Open it when |
|---|---|---|
| [hardware-design](hardware-design/SKILL.md) | HW | **Always first.** What to base decisions on, the order of work, default loads, first-guess sizes |
| [layout](layout/SKILL.md) | LAY | Deciding where anything goes: boards, battery, motors, sensors, screws, wires |
| [structure](structure/SKILL.md) | STR | Something carries load: bracket, arm, plate, frame, rib, gusset |
| [materials](materials/SKILL.md) | MAT | Choosing what to make it from, or it gets hot, wet, worn or sunlit |
| [joints](joints/SKILL.md) | JOIN | Two parts meet: screw, clip, pin, press fit, glue, hinge, slide |
| [fasteners](fasteners/SKILL.md) | FAST | A screw: which size, how many, how long, where, what it bites into, how tight |
| [bearings](bearings/SKILL.md) | BRG | Anything turns or slides |
| [shafts-and-drives](shafts-and-drives/SKILL.md) | DRV | Anything is driven: motor, belt, gear, lead screw, coupling, spring |
| [tolerances-and-fits](tolerances-and-fits/SKILL.md) | TOL | Parts must fit, slide, press or line up |
| [enclosures](enclosures/SKILL.md) | ENC | A box, lid, button, display, port or vent |
| [environment](environment/SKILL.md) | ENV | Over 1 W in a closed box, or outdoors, wet, dusty, shaking or noisy |
| [edges](edges/SKILL.md) | EDGE | The shape is settled: where to fillet, where to chamfer, how big |
| [design-review](design-review/SKILL.md) | REV | **Always last.** The questions a reviewer asks about a mechanical design |

## Electronics skills

| Skill | Rule IDs | Open it when |
|---|---|---|
| [electronics-design](electronics-design/SKILL.md) | EE | **Always first.** Loads, margins, the order of work, first-guess values, how to read a datasheet |
| [power](power/SKILL.md) | PSU | The power budget, any regulator, battery, charger or USB-C input. Heat, run time |
| [components](components/SKILL.md) | CMP | Choosing a resistor, capacitor, inductor, diode, MOSFET, crystal, chip or package |
| [microcontrollers](microcontrollers/SKILL.md) | MCU | The MCU, its pins, reset, boot, programming access, sleep |
| [digital-interfaces](digital-interfaces/SKILL.md) | BUS | I²C, SPI, UART, USB, RS-485, CAN, or two different logic voltages |
| [analog-and-sensors](analog-and-sensors/SKILL.md) | ANA | Anything is measured, or a requirement states an accuracy |
| [loads-and-drivers](loads-and-drivers/SKILL.md) | LOAD | A motor, stepper, pump, servo, relay, heater, LED strip or speaker |
| [protection](protection/SKILL.md) | PROT | Every connector, battery and power input |
| [wiring](wiring/SKILL.md) | WIRE | Modules, sensors or motors are joined by wires, or a cable leaves the board |
| [schematics](schematics/SKILL.md) | SCH | Before you draw a schematic, and to check the drawing |
| [pcb-placement](pcb-placement/SKILL.md) | PLACE | A board's size, layers and planes, and where each part goes |
| [pcb-routing](pcb-routing/SKILL.md) | ROUTE | Track widths, vias, converter loops, USB, antenna, heat |
| [pcb-manufacturing](pcb-manufacturing/SKILL.md) | FAB | Fab limits, footprints, assembly, files, checks before you order |
| [emc](emc/SKILL.md) | EMI | A radio, switching converter, motor, long cable or sensitive sensor |
| [bring-up](bring-up/SKILL.md) | BRING | Test points, the self-test, the first power-on, the test plan |
| [electronics-review](electronics-review/SKILL.md) | CHECK | **Always last.** The questions a reviewer asks about a circuit and a board |

## By stage

Each brief lists its stage's skills, with paths that open from any folder. [`workflows.yaml`](../workflows/workflows.yaml) → `design_skills` decides which, and this table is a copy of it (a test compares the two).

| Stage | Read before starting | Open when the design has it | Go through last |
|---|---|---|---|
| 2 Architect | hardware-design, layout, electronics-design, power | structure, materials, bearings, shafts-and-drives, environment, microcontrollers, analog-and-sensors, loads-and-drivers | |
| 2 with a custom PCB, also | | pcb-placement | |
| 4a Electronics | electronics-design, power, protection | components, microcontrollers, digital-interfaces, analog-and-sensors, loads-and-drivers, wiring, emc, bring-up | electronics-review |
| 4a with a custom PCB, also | schematics | pcb-manufacturing | |
| 4b Mechanical CAD | hardware-design, joints, fasteners | layout, structure, materials, bearings, shafts-and-drives, tolerances-and-fits, enclosures, environment | edges, design-review |
| 4c Firmware | microcontrollers, bring-up | digital-interfaces, analog-and-sensors, loads-and-drivers | |
| 5 Layout or wiring | | protection, digital-interfaces, emc | electronics-review |
| 5 with a custom PCB, also | pcb-placement, pcb-routing, pcb-manufacturing | wiring | |
| 5 with modules, also | wiring | | |
| 6 Fit check | tolerances-and-fits | layout, fasteners | design-review |
| 7 Sourcing | | components, fasteners | |
| 7 with a custom PCB, also | | pcb-manufacturing | |
| 8 Guide | bring-up | fasteners | |
| 9 Review | design-review, electronics-review | bring-up | |

## Calculators

[`calc/`](../calc/README.md) does the sums the skills teach, and each skill shows the command for its own: `python3 -m calc screw` in fasteners, `python3 -m calc ldo` in power. A calculator prints the answer, checks it against the skill's rules, and with `--proof` writes the record for `spec.proofs`. The gates use the same tables and formulas, and a test compares them with the tables printed here.

A skill's **Record it** section says what to write in the spec. A gate checks these records again:

| Skill | Goes in | Checked by |
|---|---|---|
| [structure](structure/SKILL.md#record-it) | `load` in `mechanical.parts` | `proofs`, stage 4b |
| [fasteners](fasteners/SKILL.md#record-it) | `mechanical.joints` | `joints`, stage 4b |
| [bearings](bearings/SKILL.md#record-it) | `mechanical.bearings` | `bearings`, stage 4b |
| [layout](layout/SKILL.md#record-it) | `mechanical.turning`, `mechanical.cables` | `running_gaps`, stage 6 |
| [power](power/SKILL.md#record-it) | `electronics.regulators`, battery chargers too | `electronics_values` and `proofs`, stage 4a |
| [digital-interfaces](digital-interfaces/SKILL.md#record-it) | `electronics.i2c_buses` | `electronics_values`, stage 4a |
| [wiring](wiring/SKILL.md#record-it) | `wiring.modules`, `wiring.harness` | `pins_and_levels`, stage 4a; `wiring_complete`, stage 5 |
| [pcb-routing](pcb-routing/SKILL.md#prove-it) | `proofs.5` | `proofs`, stage 5 with a custom PCB |

## Precedence

The hard rules (R1–R17) win, then the rule packs, then these skills, then the upstream references in `thirdparty/`. Within a skill, **Your rules** wins over the text above it.

A skill's numbers come from three places, and each skill's **Sources** section says which is which: documents read directly, textbook values to confirm before they go into a proof (PROOF-4), and *Blueprint defaults*, which are sensible starting points to replace as soon as you have something better.

## Add your own

Each skill ends with **Your rules**. Your printer's clearances, your favourite insert's hole and your house radius go there, one line each, with a `U` in the ID: `FAST-U1`, `TOL-U1`.

To add a skill or change one of Blueprint's own numbers, follow the recipe in [`docs/dev-workflows/add-a-design-skill.md`](../docs/dev-workflows/add-a-design-skill.md).
