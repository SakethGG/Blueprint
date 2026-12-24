<!-- Generated from design/design_spec.json by `python -m generators.concept_docs`. Do not edit. -->

# Concept: esp32-sensor-node

A small USB-powered desk sensor that shows the room's temperature, humidity and pressure on a built-in screen. The builder has a 3D printer and can solder a header, nothing finer.

## What it does

| Req | What it does | How you'll check it |
|---|---|---|
| F1 | Measure temperature, humidity and pressure every 60 s | Breathe on the sensor: humidity rises within 2 minutes |
| F2 | Show the latest reading on a built-in display | The screen shows three values after power-on |
| F3 | Run from a USB phone charger | Plug into a 5 V USB charger: the screen lights |
| F4 | Fit in a 90 x 60 x 40 mm case with the screen visible | Measure the closed case; read the screen from the front |

## How it's built

| Choice | Option | Why |
|---|---|---|
| Case | 3D printed (FDM) | fdm: you have a printer, and a desk case carries no load |
| Electronics | Off-the-shelf modules | modules: one unit, no SMD soldering |

Builder: beginner skill, about 85 minutes of hands-on work, soldering: headers.

## Block diagram

![Block diagram](block_diagram.svg)

| Block | Does | Choice | Covers |
|---|---|---|---|
| mcu | compute + USB power entry | ESP32-DevKitC | F1, F2, F3 |
| sensor | temperature, humidity, pressure | BME280 I2C breakout | F1 |
| display | show readings | 0.96 in SSD1306 I2C OLED | F2 |
| structure | enclosure | two-part FDM case | F4 |

## Power

| Rail | Source | Capacity | Peak load | Margin |
|---|---|---|---|---|
| 5V_USB | USB charger | 500 mA | 371 mA | 35% |
| 3V3 | DevKitC regulator | 500 mA | 371 mA | 35% |

## Engineering proofs

Each decision that carries load, current or heat is proved (rules/proofs/common.md). Margin is how many times over the design meets its limit; the rules set the least margin allowed.

| Proof | Claim | Margin | Least allowed | How |
|---|---|---|---|---|
| P-ELEC-1 | The 5V_USB rail (USB charger) supplies every load at its peak with 1.35 times the current needed | 1.35 | 1.3 | Sum of each load's datasheet peak current against the source's rated current (ELEC-2, PROOF-5: all loads at peak at once) |
| P-ELEC-2 | The 3V3 rail (DevKitC regulator) supplies every load at its peak with 1.35 times the current needed | 1.35 | 1.3 | Sum of each load's datasheet peak current against the source's rated current (ELEC-2, PROOF-5: all loads at peak at once) |

## Cost and time

Cost band ₹900–1,600, against a budget of ₹2,000.

Lead time: 2–7 days before you can build.

**Where the cost goes:**

- Case: filament and screws; cheapest per part
- Electronics: each module bought ready-made; cheapest for one or two units

## Alternatives weighed

| Workflow | Cost band | Why not chosen |
|---|---|---|
| 3D printed (FDM) + Custom PCB (KiCad) | ₹1,800–3,000 | Smaller and neater, but a PCB order for one unit costs more and takes 1-2 weeks |

## Open assumptions

**Check these:**

- A1: The DevKitC's 3.3 V regulator supplies 500 mA (Example figure: confirm on the exact board's regulator datasheet)
- A2: The GY-BME280-3.3 runs from the 3V3 rail (1.71-3.6 V; never 5 V) and ships with a loose 6-pin header the builder solders (MOD-10) (From the robu.in listing's description, read through a search engine; the page itself blocks automated reads)
- A3: ESP32-DevKitC V4: 55.0 x 28.0 mm board, no mounting holes, headers soldered pins-down; USB end towards -x (Nominal figure; Espressif publishes the drawing only as an image. Measure your board and update wiring.modules[mcu].outline_mm)
- A4: GY-BME280 breakout: 15.0 x 11.5 mm, one 3.0 mm hole at (2.5, 5.75) from its bottom-left corner (Generic boards vary by seller. Measure yours and update wiring.modules[bme])
- A5: 0.96 in SSD1306 OLED: 27.3 x 27.8 mm, four 2.0 mm holes on a 23.3 x 23.8 mm pattern; glass 1.6 mm thick (Generic boards vary by seller. Measure yours and update wiring.modules[oled])
- A6: Modules are wired with Dupont female jumpers from below the boards, so each board sits 20 mm or more above the floor (Leaves room for the housings and the wire bend under the headers (MOD-5))
- A7: robu.in listings were not read directly: the shop blocks automated checks, so no stock is recorded (Open each listing in a browser before ordering, then record it with `orchestrator confirm --stage 4a --gate modules_real`)
- A8: Module bodies (wiring.modules[].bodies) are boxes around each board, its parts and the Dupont housings under its headers; access boxes are the USB plug's path and the display's view (From the assumed outlines (A3-A5) and a 14 mm Dupont housing plus wire bend; measure and adjust with the outlines)
- A9: BOM links come from search results; no price or stock is recorded (robu.in blocks automated reads, and search snippets are not the live page (SRC-3). Open each link, record price, stock and checked_at, then regenerate the shopping list)
- A10: The cost band ₹900-1,600 is an estimate from typical Indian shop prices (Not read from listings; stage 7 prices every line (SRC-3))
- A11: The I2C bus counts only the 10 kΩ pull-ups on the sensor board; the display's own aren't counted (The OLED's listing and drawing don't give them. 10 kΩ is weak enough for any pull-ups the display adds, and holds at 100 kHz, so the firmware sets that speed (BUS-4))

## Decide

Approve: python -m orchestrator approve --project <dir> --note "what you approve". Change: python -m orchestrator change --project <dir> --note "what to change".
