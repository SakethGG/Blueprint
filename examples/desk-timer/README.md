# Desk timer: an open idea, stages 1–3

A Pomodoro desk timer: a knob sets the minutes and starts it, a ring of 12 lights shows the time left, and a buzzer beeps at the end. It runs from a USB phone charger.

This example shows Phase 5: an idea that isn't a preset, taken through intake (1), the architect (2) and up to concept approval (3) by the orchestrator. It stops where a person decides: the concept is **awaiting approval**, and nothing after it has been designed.

- The idea, in the user's words: [`design/idea.md`](design/idea.md)
- The concept to approve: [`design/concept.md`](design/concept.md) (or the [HTML](design/concept.html))
- The spec: [`design/design_spec.json`](design/design_spec.json)

![Block diagram](design/block_diagram.svg)

## How it got here

```bash
python -m orchestrator init examples/desk-timer --name desk-timer --idea "A Pomodoro desk timer: ..."
python -m orchestrator brief --project examples/desk-timer --stage 1   # intake writes 5 questions, answer: null
python -m orchestrator check --project examples/desk-timer --stage 1   # NOT CHECKED: waiting for the answers
python -m orchestrator answer --project examples/desk-timer            # lists the questions
python -m orchestrator answer --project examples/desk-timer --accept-recommended
python -m orchestrator brief --project examples/desk-timer --stage 1   # intake finishes with the answers
python -m orchestrator check --project examples/desk-timer --stage 1   # PASSED
python -m orchestrator brief --project examples/desk-timer --stage 2   # the architect
python -m orchestrator check --project examples/desk-timer --stage 2   # FAILED: 815 mA on a 500 mA charger
python -m orchestrator brief --project examples/desk-timer --stage 2   # repair: the ring capped at 25% (Q3)
python -m orchestrator check --project examples/desk-timer --stage 2   # PASSED
```

The stage work was done by hand in place of the agents, as for the sensor node. **The answers are the recommendations**, taken with `--accept-recommended` to show the flow; no real user answered them.

What the gates caught on the way:

- **Intake's first pass** without draft requirements failed `requirements_testable`: the brief now says to write the draft before stopping for answers.
- **The architect's first power budget**, with the 12 LEDs at full white (720 mA), put 815 mA on a 500 mA phone charger. `power_budget` failed it (ELEC-2); the repair caps the ring at 25% in firmware, as intake's Q3 had agreed, for 275 mA and an 82% margin.

## What the architect decided

| Block | Choice | Why |
|---|---|---|
| `mcu` | Seeed Studio XIAO ESP32C3 | Small, USB-C power entry and a 3.3 V regulator on board (MOD-3) |
| `leds` | 12-LED WS2812B ring, 37 mm | One data wire for all 12 lights |
| `level` | 1-channel level shifter | A WS2812B at 5 V needs 3.5 V on its data input; the ESP32-C3 gives 3.3 V (ELEC-3, A6) |
| `knob` | KY-040 rotary encoder with push switch | Turn to set, press to start and pause |
| `buzzer` | Passive buzzer module | Beeps and short tunes from one PWM pin |
| `structure` | Two-part FDM case, 76 × 76 × 42 mm | Inside the 80 × 80 × 45 mm limit; the blocks fill 17% of it |

The pin map avoids the ESP32-C3's strapping pins (GPIO2, 8 and 9, ELEC-6). Cost band ₹900–1,500 against a ₹1,500 budget, an estimate until stage 7 prices it (A5).

## Known limitations

- **Not approved**: approval is the user's decision, so the pipeline stops here. Everything after stage 3 (module data, the case, firmware, wiring, BOM, guide) is still to do.
- **The answers weren't a person's** (see above).
- **Block sizes and the cost band are estimates** (A5); stages 4a and 7 replace them with listed figures.
- **Module placements** in the enclosure are left to stage 4a's module data, so the fit is checked by volume only (ARCH-2) until the fit check at stage 6.
