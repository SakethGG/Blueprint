# Reference build: ESP32 sensor node

A USB-powered desk sensor that shows temperature, humidity and pressure on a 0.96 in OLED. It is Phase 2's fixed device, built in the simplest workflow: **3D printed case (FDM) + off-the-shelf modules**.

This folder is what stages 4a, 4b, 4c and 5 produce for it. It is the yardstick for agent runs: an agent working from [the preset](../../presets/esp32-sensor-node/) should reach the same gates.

| Module | Part |
|---|---|
| `mcu` | Espressif ESP32-DevKitC (USB power, 3.3 V regulator) |
| `bme` | GY-BME280-3.3 breakout, on I2C |
| `oled` | SSD1306 0.96 in I2C OLED, 4-pin |

## What's here

```
design/design_spec.json       the spec: requirements to harness
mechanical/
  src/                        build123d parts: case_bottom.py, case_top.py, assembly.py,
                              layout.py (shared numbers), interfaces.py (generated), exports.py
  stl/  3mf/  step/           print and CAD files (cad run src/exports.py, from mechanical/)
  print_settings.md
firmware/                     PlatformIO project: reads the BME280 every 60 s, self-test at power-on
  include/pins.h              generated from the pin map
  FLASHING.md
electronics/                  generated: harness.csv, wiring_diagram.svg, modules.md
```

![Wiring diagram](electronics/wiring_diagram.svg)

## Where it stands

| Stage | Gates | Result here |
|---|---|---|
| 4a Electronics | `modules_real`, `pins_and_levels`, `power` | Pins, levels and power **pass**. `modules_real` is **NOT CHECKED**: the listings are on robu.in, which blocks automated reads, so no stock is recorded (assumption A7). Open the three listings yourself, then `orchestrator confirm` |
| 4b Mechanical | `mech_interfaces`, `fdm_dfm`, `mech_envelope` | **Pass** with the real `cad`: both parts print with no overhang under 45°, walls of 1.4 mm or more, and the closed case is 90 × 60 × 39.5 mm. Slicing (optional) waits for your printer's preset |
| 4c Firmware | `firmware_pins`, `firmware_build` | **Pass** with the real PlatformIO: builds for `esp32dev` with `-Wall -Wextra` and zero warnings in its own code |
| 5 Wiring plan | `wiring_complete`, `wiring_docs` | **Pass**: every signal wired exactly once, each wire within its gauge, documents current |

Check it yourself from the repo root:

```bash
cad server start
for s in 4a 4b 4c 5; do python -m gates.run --spec examples/esp32-sensor-node/design/design_spec.json --stage $s --no-log; done
```

## Before you build one

The design is complete, but not proven on a real build yet. Phase 2 ends when one is printed, wired and passes its self-test. These were not checked from here:

- **Module sizes** (assumptions A3–A5). Generic boards vary by seller, and Espressif publishes the DevKitC drawing only as an image. Measure your boards, put the numbers in `wiring.modules[].outline_mm` and `holes`, then regenerate `interfaces.py` and rebuild: the case follows.
- **Stock and price** (A7): open the listings in `electronics/modules.md`.
- **Soldering**: the GY-BME280 ships with a loose 6-pin header (A2), so the builder solders 6 joints.
- **Heat-set inserts**: four M3 inserts in the bottom's corner bosses. Check the hole size against your inserts' datasheet (FDM-12).
- **Harness lengths** are estimates; MOD-8 wants them measured along the routes in the assembly.

## Rebuild after a change

```bash
# from the repo root, after editing design/design_spec.json
for g in interfaces_py pins_h wiring_docs; do python -m generators.$g --spec examples/esp32-sensor-node/design/design_spec.json; done
(cd examples/esp32-sensor-node/mechanical && cad run src/exports.py)
```
