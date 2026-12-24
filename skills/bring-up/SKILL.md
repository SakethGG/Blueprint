---
name: bring-up
description: How to switch on a new circuit for the first time without destroying it, and find what's wrong. Read at stage 4a to place test points, at stage 4c for the self-test, and at stages 8 and 9 for the guide's first power-on and test plan. Covers checks before power, current-limited start, rail by rail tests, programming, load, heat and endurance tests, and a symptom table.
---

# Bring-up: the first time it's switched on

## Design thinking

New hardware has mistakes in it. Bring-up finds them **one at a time, at low energy**. Don't switch everything on and hope. Prove each block before the next one depends on it.

Write this plan at stage 4a, while you can still add the test point it needs. The guide's first power-on step (stage 8) is the same plan, made simple for a person with a multimeter.

## Rules

- **BRING-1. Cold checks first:** eyes, then resistance, then power.
- **BRING-2. Limit the current** at the first power-on. A bench supply at 1.2 × the expected current, or a USB meter and a PTC.
- **BRING-3. One block at a time,** in the order power flows. Links or unfitted parts keep the rest off (SCH-9).
- **BRING-4. Every test has an expected number,** written down before measuring.
- **BRING-5. Loads and motors last,** without propellers, blades or anything attached that can hurt.
- **BRING-6. Change one thing at a time,** and write it down.
- **BRING-7. Test at the corners** too: lowest and highest supply, hot, stalled, long cable, weak Wi-Fi.
- **BRING-8. Batteries come last.** First run from a limited supply. A lithium cell doesn't limit anything.
- **BRING-9. A failure goes back to the design** (a change request), not only into a bodge wire.

## The plan

| Step | Do | Expect |
|---|---|---|
| 1 | Look, with a magnifier: bridges, rotated chips, missing parts, polarity | None |
| 2 | Resistance, each rail to ground, power off | Over 100 Ω, and rising as capacitors charge. Under 10 Ω: stop |
| 3 | Resistance between neighbouring pins on power connectors | Open |
| 4 | Power on, limit at 100 mA, nothing attached | Current settles within a second at the calculated value |
| 5 | Touch-test, carefully, or use a thermal camera | Nothing hot |
| 6 | Measure each rail | ±3% |
| 7 | Rails under load (a resistor) | ±5%, ripple under 50 mV |
| 8 | Reset and boot pins' levels | As designed |
| 9 | Load firmware: blink | It answers |
| 10 | Bus scan | Each address on the list |
| 11 | Each sensor | Plausible, and changes when you breathe on it |
| 12 | Outputs with a dummy load, then the real one | Current as calculated |
| 13 | Stall or short, briefly | The limit acts. Nothing hot |
| 14 | Everything on, one hour, in the closed case | Temperatures against the proofs |
| 15 | Power off and on 20 times. Pull the plug mid-write | Always starts |
| 16 | Battery | Charges, stops at 4.2 V, cuts off at its limit |
| 17 | 24–72 hours of normal use | No resets in the log |

**For a module build,** steps 1–6 become: check the harness list wire by wire, meter for shorts at the power plug, power the dev board alone by USB, then add one module at a time.

## Tools

| Must | Good | Nice |
|---|---|---|
| Multimeter | Bench supply with a limit | Oscilloscope, 50 MHz or more |
| USB serial cable | USB power meter | Logic analyser (a cheap 8-channel one) |
| Magnifier | Small resistors as loads | Thermal camera |

Steps that need a tool the builder doesn't own go to whoever has it, or get a simpler test. Say so in the guide.

**Measuring ripple:** short ground spring on the probe, not the long clip, or you measure the clip.

## Finding faults

| Symptom | Look first at |
|---|---|
| Limit hits at once | Bridge, reversed chip, reversed electrolytic, shorted TVS |
| Regulator hot, no load | Oscillating: capacitor value or type. Or a short behind it |
| Rail low | Feedback resistors, dropout, too much load |
| Rail fine, MCU dead | Reset held low, exposed pad unsoldered, boot pin level |
| Loads firmware only sometimes | Boot pin, long cable, USB charge-only cable |
| Resets when Wi-Fi starts | Supply dip: bulk, thin leads, weak USB port |
| Resets when the motor starts | Shared supply or ground (LOAD-5), missing diode |
| Bus finds nothing | SDA and SCL swapped, no pull-ups, wrong rail, no common ground |
| Bus works, then hangs | Noise, pull-ups too weak, a module without power |
| Sensor reads too warm | Self-heating, too near something (LAY-8) |
| Works when touched | Floating pin, cold joint |
| Works on the bench, not in the case | Antenna detuned, pinched wire, heat |
| Battery empties overnight | Something never sleeps. Remove parts one at a time and measure |

**Method:** halve the problem. Is the fault before or after this point? Measure in the middle. Then again.

## What the design must provide

- Test points: ground (two, one of them a loop for a clip), each rail, each converter's output before its link, reset, serial, one spare pin.
- A 0 Ω link after each converter, and a way to measure the total current.
- An LED on 3.3 V, and one the firmware controls.
- Self-test firmware that prints what it finds, line by line (FW-4).

## Common mistakes

| Mistake | Fix |
|---|---|
| Battery first "because it's a battery device" | BRING-8 |
| Ten changes, then it works | BRING-6: now you don't know why |
| Testing at 25 °C only | BRING-7 |
| Probing fine pins with a thick probe while powered | Test points |

## Record it

Each step goes into the test plan as a proof with `method: test` (PROOF-8): what to do, the expected number, and space for the measured one. The guide gets the short version, with hazards marked at their step (R11).

## Sources

Common practice, set down here as *Blueprint defaults*. Limits for each rail come from its own proof.

## Your rules

<!-- Add your own bring-up rules here, e.g.
- **BRING-U1.** I have a 30 V, 5 A bench supply and a Rigol DS1054Z.
-->
