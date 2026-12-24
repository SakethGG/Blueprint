---
name: electronics-review
description: How to review an electronics design before handing it in. Read at the end of stage 4a for the schematic or modules, at the end of stage 5 for the board or harness, and at stage 9 as the reviewer. Questions with the evidence each needs, a failure analysis, and the mistakes that ERC, DRC and the gates can't see.
---

# Electronics review: is it finished?

## Design thinking

ERC knows that a pin is connected. It doesn't know that it's connected to the **wrong thing**. DRC knows that a track is wide enough to make. It doesn't know what current flows in it. This review is for what the tools can't know.

Read the design as someone who wants to break it. For each net, ask: who drives it, who listens, what is it at power-on, and where does its current return?

## Rules

- **CHECK-1. Every answer has evidence:** a datasheet page, a calculation, a proof id, a picture (REV-1). Never a bare "yes".
- **CHECK-2. Go pin by pin** through each chip with its datasheet open. It takes an hour and finds the fatal ones.
- **CHECK-3. Look at the board as pictures:** each layer alone, 3D from both sides, the critical loops marked.
- **CHECK-4. Check against the datasheet, not against your schematic.** They may share the same mistake.
- **CHECK-5. Name the three weakest points,** each with the test that would settle it (REV-5).
- **CHECK-6. Fix the cause, and look for its brothers.** One mirrored connector? Check them all.

## Pass 1: power

| Ask | Evidence |
|---|---|
| Does every rail carry its total peak with 30%? | Power budget |
| At the lowest input, is every rail still in range? | Dropout sum |
| At the highest input, is every part under 80% of its rating? | PSU-13 |
| How hot is each regulator, switch and charger on the hottest day? | `junction_temp` proofs |
| What happens at power-on, second by second? | Which rail comes first, what each enable does |
| Can two supplies meet? | PSU-8 |
| What's the sleep current, item by item? | A list |

## Pass 2: every signal

| Ask | Evidence |
|---|---|
| Levels, both ways, worst case? | BUS-2 |
| Who holds it at reset? | Resistor or pin state |
| Strapping pins with everything attached? | MCU-3 |
| Pull-ups counted, addresses different? | BUS-4, BUS-5 |
| TX to RX? | Trace it |
| Any input that floats? | Pin by pin |

## Pass 3: outside world

| Ask | Evidence |
|---|---|
| The fault table, complete? | PROT-1 |
| TVS clamp against the limit behind it? | Two datasheet pages |
| Fuse against wire, load and inrush? | PROT-5 |
| Can any two plugs be swapped? | PROT-7 |
| Does each connector's pin 1 match the real cable? | Drawing, photograph or the part itself |

## Pass 4: loads and safety

| Ask | Evidence |
|---|---|
| Stalled, shorted, stuck on: for each load? | One line each |
| Off while the MCU boots or hangs? | LOAD-3 |
| What stops a heater, pump or motor if the MOSFET fails shorted? | LOAD-10 |
| Lithium: charger, its current against the cell, protection, cut-off, fuse, heat, crush? | R10, PSU-9, PSU-14, LAY-9 |

## Pass 5: the board (custom PCB)

| Ask | Evidence |
|---|---|
| Ground layer whole? | Picture of that layer |
| Hot loop of each converter? | Picture, area in mm² |
| Each power net's narrowest point and via count? | `pcb_copper` proofs |
| Decoupling at every pin, on the same side? | Picture |
| Antenna clear on all layers, and in the case? | 15 mm, with stage 4b's agreement |
| Footprints checked: each new one? | List, with drawing pages |
| Outline, holes, heights? | Fit check |
| Is it made for this fab and this builder? | FAB's "use" column, R5 |

## Pass 5: the harness (modules)

| Ask | Evidence |
|---|---|
| Every wire: from, to, gauge, length, colour? | `harness.csv` |
| Drop on the longest power run? | WIRE-2 |
| Current through each module's small pins and regulator? | MOD-4 |
| Can the builder make it with their tools? | R5, WIRE-12 |
| One module at a time: can it be tested? | [bring-up](../bring-up/SKILL.md) |

## Pass 6: later

| Ask | Evidence |
|---|---|
| How is it programmed in the closed box? | MCU-6 |
| How is each block tested? | Test points, BRING's plan |
| Which part is hardest to buy, and what replaces it? | SRC-4, CMP-7 |
| What will fail first, in how many years? | Electrolytic, battery, connector, fan |

## Quick failure analysis

As in [design-review](../design-review/SKILL.md#quick-failure-analysis), 1 to 5 each. For electronics, go through each part with these words: **open, shorted, stuck, drifted, reversed, wet.**

| Part | How it fails | What happens then | Harm | Likely | Hidden | Score | What prevents it |
|---|---|---|---|---|---|---|---|
| *Pump MOSFET* | *Shorted* | *Pump runs until the tank is empty* | *2* | *2* | *3* | *12* | *Small tank, PTC in its supply* |

## What the tools don't see

All of these pass ERC and DRC:

- A MOSFET with gate and source swapped in its symbol
- A connector numbered from the wrong side
- A regulator rated for the current but not for the heat
- An enable pin above its voltage limit
- The right resistor on the wrong side of the divider
- 10 µF that's really 2 µF
- 5 V on an ADC pin when the MCU has no power
- A pull-up to a rail that's off
- A module whose clone has other pin-outs than the photograph
- A ground pour joined by one thin neck
- An antenna over the battery
- Two parts that are fine alone, and collide in height

## Finish

Write in the stage report:

1. What the review changed. If nothing, look again.
2. The three weakest points, with their tests.
3. Peak currents, hot parts and critical loops, for the next stage.
4. The rules that shaped the design, by ID (R15).

## Common mistakes

| Mistake | Fix |
|---|---|
| "ERC is clean, so it's right" | Read the design thinking again |
| Reviewing from memory | Datasheet open (CHECK-4) |
| Checking values, not pin numbers | CHECK-2 |
| Stopping at the first fault | CHECK-6 |

## Sources

The questions gather up the other electronics skills' rules. Their sources are given there.

## Your rules

<!-- Add your own review questions here, e.g.
- **CHECK-U1.** Is there a power switch? I always forget the power switch.
-->
