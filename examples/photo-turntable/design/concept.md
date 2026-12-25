<!-- Generated from design/design_spec.json by `python -m generators.concept_docs`. Do not edit. -->

# Concept: photo-turntable

A desk turntable that turns a product slowly for video, or stops at equal angles and fires a camera at each stop. A knob and a small display on the front run it, and it has its own controller board.

## What it does

| Req | What it does | How you'll check it |
|---|---|---|
| F1 | Turns 3 kg, placed within 60 mm of the centre, at 0.5 to 5 rpm | Time ten turns at 5 rpm with a 3 kg weight on it: 120 s, within 2 s |
| F2 | One knob starts it, stops it and sets the speed, and a display shows the mode and the speed | Press and turn the knob, and read the display |
| F3 | Nothing bends or cracks when someone leans 50 N on the platter 90 mm from its centre, with 3 kg already on it | With 3 kg on it, hang 5 kg from the rim for a minute, then check that the platter still turns freely |
| F4 | In photo mode it stops at 12, 24 or 36 equal angles and fires a camera at each through its wired remote | Choose 24, start it, and count 24 photos in one turn |
| F5 | After a full turn in photo mode it's back within 1 degree of where it began | Tape a mark on the rim and one on the base: they line up within 1.6 mm |
| F6 | Firmware loads over USB-C without opening the case | Plug in a USB-C cable and upload |

## How it's built

| Choice | Option | Why |
|---|---|---|
| Case | 3D printed (FDM) | fdm: the loads are light and the parts are large and hollow |
| Electronics | Custom PCB (KiCad) | custom_pcb: the showcase needs a board designed from the ground up |

Builder: intermediate skill, about 240 minutes of hands-on work, soldering: through_hole.

## Block diagram

![Block diagram](block_diagram.svg)

| Block | Does | Choice | Covers |
|---|---|---|---|
| mcu | Speed ramp, step counting, knob, display and camera timing | ESP32-S3-WROOM-1 module on the board | F2, F4, F6 |
| driver | Steps the motor quietly in small steps | TMC2209 stepper driver on the board | F1, F5 |
| motor | Turns the platter through a 3:1 toothed belt | NEMA 17 stepper, 40 mm long, 1.7 A, 0.4 N·m, run at 0.35 A | F1, F5 |
| power | Guards the 12 V input and makes 3.3 V | Fuse, reverse-polarity MOSFET, TVS diode and a TPS54202 buck converter on the board | F1 |
| ui | Shows the mode, takes the user's choice | 0.96 in OLED and a rotary encoder with a push switch | F2 |
| camera | Closes the camera's focus and shutter contacts, isolated from the turntable | Two optocouplers and a 3.5 mm socket on the board | F4 |
| usb | Loads the firmware | USB-C socket on the board, wired to the ESP32-S3's own USB | F6 |
| structure | Base, platter and spindle | Printed shell, with the spindle on two ball bearings | F1, F3 |

## Power

| Rail | Source | Capacity | Peak load | Margin |
|---|---|---|---|---|
| 12V | 12 V 2 A adapter | 2000 mA | 300 mA | 567% |
| 3V3 | TPS54202 buck converter on the board | 2000 mA | 549 mA | 264% |

## Engineering proofs

Each decision that carries load, current or heat is proved (rules/proofs/common.md). Margin is how many times over the design meets its limit; the rules set the least margin allowed.

| Proof | Claim | Margin | Least allowed | How |
|---|---|---|---|---|
| P-ELEC-1 | The rail's source can give 6.67 times what every load on it draws at once | 6.67 | 1.3 | Every load's datasheet peak at once, against what the source can give (ELEC-2) |
| P-ELEC-2 | The rail's source can give 3.64 times what every load on it draws at once | 3.64 | 1.3 | Every load's datasheet peak at once, against what the source can give; a switching converter draws Vout Iout / (efficiency Vin) (ELEC-2) |

## Cost and time

Cost band ₹14,500–20,000, against a budget of ₹20,000.

Lead time: 7–15 days before you can build.

**Where the cost goes:**

- Case: filament and screws; cheapest per part
- Electronics: one PCB order (5 boards minimum at most fabs) plus parts

## Alternatives weighed

| Workflow | Cost band | Why not chosen |
|---|---|---|
| 3D printed (FDM) + Off-the-shelf modules | ₹5,000–6,500 | A third of the cost for one unit, and quicker to get, but with a dev board, a driver module, a converter module and about 25 wires. A board of its own is what this showcase is for |

## Open assumptions

**Check these:**

- A1: The parts are 3D printed (Q1) (Nobody chose a process. The loads are light and the parts large and hollow, so printing is cheapest)
- A2: It carries up to 3 kg within 60 mm of the centre (Q3) (Covers shoes, bottles and small appliances on a 190 mm platter)
- A3: It fires a camera through its wired remote (Q4) (Most cameras have one: two contacts, focus and shutter, closed to a common wire)
- A4: A 12 V, 2 A adapter powers it (Q5) (It stays on a desk. A bought adapter keeps mains voltage out of the design (R9))
- A5: The builder solders through-hole parts, and the PCB factory places the small ones (The board has a 0.5 mm pitch driver chip that's hard to solder at home)
- A6: The budget is ₹20,000 for one turntable (You gave no budget. About ₹12,000 of it, with shipping and import duty, is the controller board: the factory's smallest order is five bare boards with two of them assembled. Everything else is about ₹4,000)

## Decide

Approve: python -m orchestrator approve --project <dir> --note "what you approve". Change: python -m orchestrator change --project <dir> --note "what to change".
