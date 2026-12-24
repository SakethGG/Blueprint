# ESP32 sensor node

A USB-powered desk sensor that shows temperature, humidity and pressure on a 0.96 in OLED, updated every minute. It is Blueprint's reference build: Phase 2's fixed device, in the simplest workflow, **3D printed case (FDM) + off-the-shelf modules**. An agent working from [the preset](../../presets/esp32-sensor-node/) should reach the same gates.

![The case, printed parts apart](guide/renders/S1.png)

| Module | Part |
|---|---|
| `mcu` | Espressif ESP32-DevKitC (USB power, 3.3 V regulator) |
| `bme` | GY-BME280-3.3 breakout, on I2C |
| `oled` | SSD1306 0.96 in I2C OLED, 4-pin |

## Build it

1. **Buy** everything on the [shopping list](sourcing/shopping_list.md). Prices are still to be checked (see [Known limitations](#known-limitations)).
2. **Print** the two case parts: [print settings](mechanical/print_settings.md), files in `mechanical/stl/` and `mechanical/3mf/`.
3. **Assemble** with the [assembly guide](guide/assembly_guide.md) (or the [printable version](guide/assembly_guide.html)): 18 steps, about 85 minutes plus printing. You need a soldering iron for the heat-set inserts, six header pins and four wires, a wire stripper, a small Phillips screwdriver and a 2.5 mm hex key.
4. **Flash** the firmware: [FLASHING.md](firmware/FLASHING.md). The self-test on screen says `PASSED` when everything is wired right.

## What's here

```
design/design_spec.json       the spec: requirements to assembly steps
mechanical/
  src/                        build123d parts: case_bottom.py, case_top.py, assembly.py,
                              layout.py (shared numbers), exports.py; generated: interfaces.py, fit_check.py
  stl/  3mf/  step/           print and CAD files (cad run src/exports.py, from mechanical/)
  print_settings.md
firmware/                     PlatformIO project; include/pins.h is generated from the pin map
electronics/                  generated: harness.csv, wiring_diagram.svg, modules.md
sourcing/                     generated: BOM.csv, shopping_list.md
guide/                        generated: assembly_guide.md and .html, renders/ (one per step)
```

![Wiring diagram](electronics/wiring_diagram.svg)

## Where it stands

| Stage | Gates | Result here |
|---|---|---|
| 4a Electronics | `modules_real`, `pins_and_levels`, `power`, `values` | Pins, levels, power and values **pass**: no boot or memory pin used, two addresses on one 100 kHz bus, pull-ups in range. `modules_real` is **NOT CHECKED**: the listings are on robu.in, which blocks automated reads (A7). Open them, then `orchestrator confirm` |
| 4b Mechanical | `mech_interfaces`, `fdm_dfm`, `mech_envelope`, `joints`, `bearings` | **Pass** with the real `cad`: no overhang under 45°, walls of 0.8 mm or more (the skin over the OLED's screw tips, at FDM-6's minimum), the closed case 90 × 60 × 39.5 mm. The three screwed joints fill enough thread and never bottom out. Nothing turns, so there are no bearings |
| 4c Firmware | `firmware_pins`, `firmware_build` | **Pass** with the real PlatformIO: zero warnings in its own code under `-Wall -Wextra` |
| 5 Wiring plan | `wiring_complete`, `wiring_docs` | **Pass**: every signal wired exactly once, each wire within its gauge and connector, under 2% lost on the supply, one plug per pin. The display's wires are soldered to the sensor's pins, because a header pin takes one jumper (WIRE-13) |
| 6 Fit check | `fit_check` | **Pass** with the real `cad`: every board clear of the case by its 0.3 mm clearance, the wiring under each header clear, the USB plug's path and the display's view open. Its first run found three faults, since fixed |
| 7 Sourcing | `bom_complete`, `bom_docs` | **FAILED until prices are recorded**: everything is covered, with listings at robu.in, Prusa and Elecrow, but no price or stock is recorded (A9) |
| 8 Assembly guide | `guide_complete` | **Pass**: every BOM line and screw used, one step per wire, warnings on the hot steps, a render for every step, ends with the self-test |
| 9 Review | `traceability`, `package_complete` | Each requirement names its evidence. **NOT CHECKED** until the stages are run through the orchestrator, which records the results it traces |

Check it yourself from the repo root:

```bash
cad server start
for s in 4a 4b 4c 5 6 7 8 9; do python -m gates.run --spec examples/esp32-sensor-node/design/design_spec.json --stage $s --no-log; done
```

## Known limitations

The design is complete, but not proven on a real build yet: Phase 2 ends when one is printed, wired and passes its self-test.

- **Module sizes are assumptions** (A3–A5). Generic boards vary by seller, and Espressif publishes the DevKitC drawing only as an image. Measure your boards, put the numbers in `wiring.modules[].outline_mm`, `holes` and `bodies`, regenerate, and rebuild: the case follows.
- **Prices and stock are not recorded** (A7, A9). Open each link in the shopping list, record `unit_price_inr`, `stock` and `checked_at` in `spec.bom`, and run stage 7 again. Five lines still need a second shop.
- **Soldering**: the GY-BME280 ships with a loose 6-pin header (A2), the display's four wires are soldered to it, and the inserts go in with a soldering iron.
- **Dupont jumpers loosen** (MOD-5 asks for them to be held in place). The guide doesn't yet add a dab of hot glue or a clip on each housing.
- **Harness lengths are estimates**; MOD-8 wants them measured along the routes in the CAD.
- **The temperature reads high at first**: the dev board warms the case. The sensor sits by the vents, at the far end from the ESP32, but expect a degree or two.
- **Wire steps show the two boards, not the wire**; the step's text and wire list name the pins and colour.
- **Not sliced**: the builder's printer presets aren't known, so slicing was skipped (FDM-15).

## Rebuild after a change

```bash
# from the repo root, after editing design/design_spec.json
S=examples/esp32-sensor-node/design/design_spec.json
for g in interfaces_py pins_h wiring_docs fit_check_py bom_docs guide_docs; do python -m generators.$g --spec $S; done
python -m generators.guide_renders --spec $S            # needs cad
(cd examples/esp32-sensor-node/mechanical && cad run src/exports.py)
python -m generators.kit_zip --spec $S                  # package/esp32-sensor-node-kit.zip
```
