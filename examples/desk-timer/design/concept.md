<!-- Generated from design/design_spec.json by `python -m generators.concept_docs`. Do not edit. -->

# Concept: desk-timer

A USB-powered Pomodoro timer for a desk: a knob sets the minutes and starts it, a ring of 12 lights shows the time left, and a buzzer beeps at the end. The builder has a 3D printer and has soldered a little.

## What it does

| Req | What it does | How you'll check it |
|---|---|---|
| F1 | Set 1 to 60 minutes by turning a knob | Turn the knob: the ring lights one LED per 5 minutes set |
| F2 | Show the time left on a ring of 12 lights | Start a 1-minute timer: the lit LEDs count down to none |
| F3 | Beep when the time is up | Let a 1-minute timer run out: the buzzer beeps |
| F4 | Press the knob to start and to pause | Press once: it starts; press again: it pauses |
| F5 | Run from a USB phone charger | Plug into a 5 V USB charger: the ring lights |
| F6 | Fit in an 80 x 80 x 45 mm case | Measure the closed case |

## How it's built

| Choice | Option | Why |
|---|---|---|
| Case | 3D printed (FDM) | fdm: you have a printer, and a desk timer carries no load |
| Electronics | Off-the-shelf modules | modules: one unit, and the LED ring, knob and buzzer all come as modules |

Builder: beginner skill, about 90 minutes of hands-on work, soldering: headers.

## Block diagram

![Block diagram](block_diagram.svg)

| Block | Does | Choice | Covers |
|---|---|---|---|
| mcu | compute + USB power entry | Seeed Studio XIAO ESP32C3 | F1, F2, F3, F4, F5 |
| leds | show the time left | 12-LED WS2812B ring, 37 mm | F2 |
| level | 3.3 V to 5 V for the ring's data line (ELEC-3) | 1-channel level shifter breakout | F2 |
| knob | set the minutes, start and pause | KY-040 rotary encoder module with push switch | F1, F4 |
| buzzer | beep at the end | passive buzzer module | F3 |
| structure | enclosure, knob through the top | two-part FDM case | F6 |

## Power

| Rail | Source | Capacity | Peak load | Margin |
|---|---|---|---|---|
| 5V_USB | USB phone charger (A1) | 500 mA | 275 mA | 82% |
| 3V3 | XIAO ESP32C3 regulator | 500 mA | 61 mA | 720% |

## Engineering proofs

Each decision that carries load, current or heat is proved (rules/proofs/common.md). Margin is how many times over the design meets its limit; the rules set the least margin allowed.

| Proof | Claim | Margin | Least allowed | How |
|---|---|---|---|---|
| P-ELEC-1 | The 5V_USB rail (USB phone charger (A1)) supplies every load at its peak with 1.82 times the current needed | 1.82 | 1.3 | Sum of each load's datasheet peak current against the source's rated current (ELEC-2, PROOF-5: all loads at peak at once) |
| P-ELEC-2 | The 3V3 rail (XIAO ESP32C3 regulator) supplies every load at its peak with 8.20 times the current needed | 8.20 | 1.3 | Sum of each load's datasheet peak current against the source's rated current (ELEC-2, PROOF-5: all loads at peak at once) |

## Cost and time

Cost band ₹900–1,500, against a budget of ₹1,500.

Lead time: 2–7 days before you can build.

**Where the cost goes:**

- Case: filament and screws; cheapest per part
- Electronics: each module bought ready-made; cheapest for one or two units

## Alternatives weighed

| Workflow | Cost band | Why not chosen |
|---|---|---|
| 3D printed (FDM) + Custom PCB (KiCad) | ₹1,800–3,200 | One board with the LEDs on it: neater and smaller, but a PCB order and SMD parts for one unit |

## Open assumptions

**Check these:**

- A1: The USB phone charger supplies 500 mA at 5 V (The lowest common rating; a bigger charger only adds margin)
- A2: The LED ring runs at 25% brightness at most, set in firmware (Q3: 12 LEDs at full white draw about 720 mA, over the charger's 500 mA)
- A3: The builder solders three wires to the LED ring (Q4; every other module has pins)
- A4: The ESP32-C3 draws at most 60 mA, Wi-Fi off (The timer needs no network; firmware keeps the radio off)
- A5: The cost band ₹900-1,500 is an estimate from typical Indian shop prices (Not read from listings; stage 7 prices every line (SRC-3))
- A6: A WS2812B at 5 V needs 3.5 V on its data input; the ESP32-C3 gives 3.3 V (ELEC-3: hence the level shifter block; stage 4a picks the module)

## Decide

Approve: python -m orchestrator approve --project <dir> --note "what you approve". Change: python -m orchestrator change --project <dir> --note "what to change".
