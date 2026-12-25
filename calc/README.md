# Calculators

The sums behind the [design skills](../skills/README.md), from the command line. An agent runs one before it decides a size or a value, instead of doing the sum in its head, and so can you. They need only Python 3.10 or later.

```bash
python3 -m calc                 # every calculator, by skill
python3 -m calc screw --help    # its inputs and an example
python3 -m calc screw --size M3 --grip 2.5 --into heat_set_insert --hole 6
```

The last one prints:

```
screw: M3x8, 5.5 mm of thread engaged
  screw length                              8 mm
  thread it must fill                       5.13 mm
  least hole depth                          6.7 mm
  clearance hole in the near part           3.4 mm
  hole for the insert (its datasheet wins)  4 mm
  boss outside diameter                     8 mm
  counterbore for a socket head             6.5 mm
  OK      FAST-10  thread engaged: 5.5 mm, at least 5.13 mm (margin 1.07)
  FAILED  FAST-11  room past the screw's tip: 0.5 mm, at least 1 mm (margin 0.50)
                    -> make the hole at least 6.5 mm deep
  FAILED  FAST-11  hole depth for the insert: 6 mm, at least 6.7 mm (margin 0.89)
                    -> make the hole 6.7 mm deep
```

- **First line:** the answer.
- **Numbers:** what to put in the design. The unit is in every flag's name too (`--grip-mm`), and a flag may be shortened (`--grip`).
- **Checks:** each one names the rule it comes from, the limit, the margin, and what to change when it fails. Give the value you have (`--hole`, `--edge`, `--isat`) and it's checked. Leave it out and you get the number to aim for.

| Exit code | Meaning |
|---|---|
| 0 | Every check holds |
| 1 | One doesn't |
| 2 | A usage error: a missing or impossible input |

## The calculators

| Calculator | What it works out | Skill |
|---|---|---|
| `screw` | Length, thread engagement, hole sizes, edge distance and spacing for one screwed joint | [fasteners](../skills/fasteners/SKILL.md) |
| `bolts` | Pull on the most loaded screw when a part is pulled or pried, against what it holds | [fasteners](../skills/fasteners/SKILL.md) |
| `snap` | Strain and force of a snap-fit hook | [joints](../skills/joints/SKILL.md) |
| `bearing` | Life, static margin and speed of a ball bearing, with its shoulder sizes | [bearings](../skills/bearings/SKILL.md) |
| `shaft` | Shaft diameter from bending and torque | [shafts-and-drives](../skills/shafts-and-drives/SKILL.md) |
| `leadscrew` | Torque to push with a lead screw, and whether it holds with the power off | [shafts-and-drives](../skills/shafts-and-drives/SKILL.md) |
| `belt` | Teeth engaged, pull and length of a toothed belt | [shafts-and-drives](../skills/shafts-and-drives/SKILL.md) |
| `gear` | Centre distance, ratio and tooth stress of a pair of spur gears | [shafts-and-drives](../skills/shafts-and-drives/SKILL.md) |
| `motor` | Motor torque needed through a drive, against the motor you have | [shafts-and-drives](../skills/shafts-and-drives/SKILL.md) |
| `spring` | Rate and force of a compression spring | [shafts-and-drives](../skills/shafts-and-drives/SKILL.md) |
| `beam` | Sag and stress of an arm or a beam, and the depth or the ribs it needs | [structure](../skills/structure/SKILL.md) |
| `strut` | Load at which a slender part in compression buckles | [structure](../skills/structure/SKILL.md) |
| `stack` | Worst-case and likely error of a chain of parts | [tolerances-and-fits](../skills/tolerances-and-fits/SKILL.md) |
| `fit` | Clearance or grip of a machined hole and shaft, or the gap of a printed fit | [tolerances-and-fits](../skills/tolerances-and-fits/SKILL.md) |
| `heat` | How hot a closed box gets, and the vents or fan that would cool it | [environment](../skills/environment/SKILL.md) |
| `seal` | O-ring groove, and how far the lid bows between screws | [environment](../skills/environment/SKILL.md) |
| `rail` | What a rail's loads draw, against what its source gives, and what it asks of the rail above | [power](../skills/power/SKILL.md) |
| `ldo` | Heat, dropout and voltage rating of a linear regulator | [power](../skills/power/SKILL.md) |
| `junction` | Temperature of a chip from the heat it makes | [power](../skills/power/SKILL.md) |
| `charger` | Charge current, heat and time of a lithium cell's charger | [power](../skills/power/SKILL.md) |
| `buck` | Inductor, capacitors, peak current and loss of a buck converter | [power](../skills/power/SKILL.md) |
| `battery` | Run time on a battery | [power](../skills/power/SKILL.md) |
| `i2c` | Whether an I²C bus's pull-ups are in range | [digital-interfaces](../skills/digital-interfaces/SKILL.md) |
| `wire` | Wire gauge for a current and a length, there and back | [wiring](../skills/wiring/SKILL.md) |
| `trace` | Width, warming, resistance and vias of a PCB track | [pcb-routing](../skills/pcb-routing/SKILL.md) |
| `divider` | Resistors that bring a voltage into an ADC's range | [analog-and-sensors](../skills/analog-and-sensors/SKILL.md) |
| `mosfet` | Heat and voltage margin of a MOSFET switch | [loads-and-drivers](../skills/loads-and-drivers/SKILL.md) |
| `stepper` | A stepper at a current limit: what it draws, its heat, its torque at speed, and the least its driver can hold | [loads-and-drivers](../skills/loads-and-drivers/SKILL.md) |
| `led` | Series resistor for an LED | [loads-and-drivers](../skills/loads-and-drivers/SKILL.md) |
| `pins` | An MCU's special pins, and whether the ones you picked are safe | [microcontrollers](../skills/microcontrollers/SKILL.md) |

## Proof records

`--proof` prints the check as records for `spec.proofs.<stage>`, with the claim, inputs, limit, margin and the least margin PROOF-2 allows:

```bash
python3 -m calc screw --size M3 --grip 2.5 --hole 6.7 --proof P-MECH-3 --decision "mechanical.joints#lid"
```

There's one record per check, numbered on from the id you give: the next free one, because an id names one proof in the whole spec. Its inputs have the names of the spec's own fields, so the `proofs` gate can tell when one has changed since (PROOF-9). A design that fails a check gets no record: change the design (PROOF-2). `--test "..."` adds the bench test a high-risk proof needs (PROOF-8), and `--json` prints everything as data.

## Why the skills, the calculators and the gates agree

Each table and formula is in one place:

| File | What it holds |
|---|---|
| [`mechanical.py`](mechanical.py) | Screws, inserts, bearings, materials, fits, beams, springs |
| [`electrical.py`](electrical.py) | Wire, connectors, tracks, regulators, I²C, resistor sizes |
| [`mcu_pins.py`](mcu_pins.py) | Boot, memory, input-only, USB and ADC pins of the ESP32 family and the Pico |
| [`calculators.py`](calculators.py) | One function per calculator, over the three files above |
| [`core.py`](core.py) | A result: its numbers, checks, margins and proof records |

The gates [`joints`, `bearings`, `electronics_values`, `wiring_complete` and `running_gaps`](../gates/README.md) import the same files, and [`tests/test_skills.py`](../tests/test_skills.py) compares the tables the skills print with them. So a number that passes here passes in the gate.

## What they can't tell you

- They're hand calculations for ordinary shapes and steady loads. A part whose failure could hurt someone also needs an FEA run, and the two must agree within 25% (PROOF-3).
- They take your word for the inputs. The load case, the hottest air and the datasheet's figures are yours to get right (PROOF-4, PROOF-5).
- A part that isn't in a table (another bearing, another MCU) needs its ratings from its datasheet. The calculator says which.

## Add a calculator

1. **Test first**, in [`tests/test_calc.py`](../tests/test_calc.py): the skill's worked example with its answer, one input that fails a check, and one that can't work (`ValueError`).
2. **The formula or table** goes in `mechanical.py` or `electrical.py`, with its source in a comment. If a skill prints the table, add a comparison to `tests/test_skills.py`.
3. **The function** goes in `calculators.py` under `@calculator(summary, skill, example, help)`. Its keyword arguments become flags, so end each name with its unit. Return a `Result`, with `r.number(...)` for what to put in the design and `r.check(...)` for each limit, with its rule ID and a `fix`.
4. **Show it in its skill** (`python3 -m calc <name> ...`) and add its row above. A test fails until both are done, and runs every command the skills show.
