# Gates

A gate is a script that judges a stage's output and returns pass or fail with a log. **The model never grades its own work** (R14): a stage is done when its gates pass, not when its agent says so.

The gates need only Python 3.10 or later, with no packages. The schema check uses a small built-in validator ([`schema.py`](schema.py)); the tests compare it with the `jsonschema` package when that is installed. The runner also needs PyYAML to read `workflows.yaml`.

## Run them

```bash
# every gate of one stage, under the project's workflow, logged to design/gate_log.json
python -m gates.run --spec <project>/design/design_spec.json --stage 4a

# one gate on its own
python -m gates.wiring_pins --spec <project>/design/design_spec.json [--json]

# try it on the example project
python -m gates.run --spec examples/esp32-sensor-node/design/design_spec.json --stage 2
```

Run from the repo root. For the runner: `pip install -r requirements-dev.txt`.

## Exit codes

Every gate uses the same codes as text-to-cad's `cad model dfm`:

| Code | Verdict | Meaning |
|---|---|---|
| 0 | PASSED | Nothing failed and everything was judged |
| 1 | FAILED | At least one error |
| 2 | USAGE ERROR | Bad arguments, an unreadable spec or file, or a spec field of the wrong shape (the message names it) |
| 3 | NOT CHECKED | Something could not be judged. **Never a pass.** A gate that had nothing to judge is NOT CHECKED too |

Each finding is an `error`, `warning`, `unverified` or `info` and names the rule it comes from (`ELEC-3`, `MOD-6`, `PCB-6`…), so the repair agent knows which rule to read.

## The gates

| Gate | Stage | Workflow | Reads | Pass when |
|---|---|---|---|---|
| `spec_schema` | every stage | all | spec | The spec matches [`design_spec.schema.json`](../spec/design_spec.schema.json): field names, types, enums, id and pin formats. Runs first at every stage that has gates |
| `requirements_testable` | 1 | all | spec | Workflow valid; every requirement has an id, text and `verify_by`; every assumption has a reason |
| `intake_complete` | 1 | all | spec | One round of at most 5 questions, both workflow choices among them, every answer settled and matching `meta.workflow` (R13); unanswered ones wait for `orchestrator answer` |
| `safety_screen` | 1 | all | spec + `idea.md` | The requirements don't describe a mains, weapon, medical-diagnostic or safety-critical design (R9); a mention in the user's own idea asks a person to confirm |
| `workflow_fit` | 1, 2 | all | spec | The builder can build the workflow: a printer or print service, a CNC service, factory assembly for SMD (R5) |
| `feasibility` | 2 | all | spec | The enclosure fits the size limit, the blocks fit and fill at most half of it, the cost, build and links are stated, lithium cells have a charger and protection (ARCH-1 to ARCH-3, R10) |
| `concept_current` | 2 | all | `design/concept.*` | The concept the user approves matches the spec (ARCH-3) |
| `coverage` | 2 | all | spec | Every requirement is in some block's `covers` |
| `power_budget` | 2, 4a | all | spec | Every rail's `capacity_mA` ≥ peak load × 1.3 (`--min-margin`). It runs again at 4a, once the real parts are known |
| `proofs_complete` | 2, 4a, 4b, 5 (custom PCB), 9 | all | spec | Every power rail and the domain's sizing (2), the heat of every regulator the design adds (4a), every part that carries something (4b) and the copper of every rail that peaks at 0.5 A or more (5) has a proof. Every part says what it carries. Each proof's margin meets PROOF-2, with its method, basis and evidence. Its inputs still match the spec, and no two share an id (PROOF-1 to PROOF-10). Stage 9 judges them all again |
| `multirotor_performance` | 2 | multirotor | spec | The mass budget, thrust-to-weight, hover throttle, flight time, battery, ESC and motor current, and tip speed (MR-1 to MR-7) |
| `module_listings` | 4a | modules | spec + the web | Every module's listing and pinout link answer and its recorded stock covers its quantity (`--offline` checks the records only) |
| `wiring_pins` | 4a | modules | spec | Pins exist, none carries two signals, strapping pins have a reason, logic levels and supply voltages match, every module is grounded |
| `electronics_values` | 4a | all | spec | The MCU's pins suit their signals (ELEC-6). Each regulator the design adds regulates at its lowest input, survives its highest and stays cool (PSU-3, PSU-13, PROOF-2), and the rail it draws from keeps its margin (ELEC-2). Each battery charger suits its cell (PSU-14). Each I²C bus's pull-ups and addresses work (BUS-4, BUS-5) |
| `wiring_complete` | 5 | modules | spec | The harness makes every connection and nothing else. Every wire's current is within its gauge and its connector (MOD-6, WIRE-3), under 2% of the voltage is lost there and back (WIRE-2), and no pin gets two plugs (WIRE-13). A power wire, or one to a motor or another load, that doesn't give its current is NOT CHECKED |
| `pin_map_match` | 4a | custom PCB | KiCad netlist (`export_netlist`) | Every pin map signal's net reaches the MCU pin the spec names, by number or by the names the chip gives it (`USB_D-`, `TXD0/IO1`) |
| `board_interfaces` | 5 | custom PCB | `.kicad_pcb` | Outline, mounting holes and connectors within 0.1 mm of `spec.interfaces` (`--tol`) |
| `mech_interfaces` | 4b | all | `mechanical/src/interfaces.py` | The file matches what `generators.interfaces_py` makes from the spec (MECH-3) |
| `fdm_dfm` | 4b | FDM parts | `cad` | Each printed part builds and text-to-cad's printability check says OK (R8) |
| `cnc_dfm` | 4b | CNC parts | `cad` | Each machined part builds and text-to-cad's CNC check says OK (R8) |
| `cnc_drawings` | 4b | CNC parts | drawing PDFs | Each CNC part's drawing names its material, finish, a general tolerance and every thread |
| `mech_envelope` | 4b | all | `cad` | The assembly's bounds fit `max_size_mm` (MECH-14) |
| `joints` | 4b | all | spec | Every screwed joint is listed and holds: a size and length shops stock, enough thread, a tip that doesn't bottom out, edge distance, spacing, locking, and a proof where it carries load (MECH-16, MECH-8, R7, FAST-3 to FAST-15). The hardware list has as many screws, inserts and nuts as the joints use (SRC-1) |
| `bearings` | 4b | all | spec | Every bearing and bushing is listed: two to a shaft with one that holds it endways, and life, static load, side load and speed in range (MECH-16, BRG-1 to BRG-15). The hardware list agrees (SRC-1) |
| `firmware_pins` | 4c | all | `firmware/include/pins.h` | The header matches the pin map (FW-1) |
| `firmware_build` | 4c | all | PlatformIO | `pio run` (after a clean) exits 0 with no warning in the project's own code (FW-3) |
| `wiring_docs` | 5 | modules | `electronics/` | `harness.csv`, `wiring_diagram.svg` and `modules.md` match the spec (MOD-11) |
| `fit_check` | 6 | all | `cad` | Each module's bodies sit clear of the case and each other, and its access boxes (plug path, display view) are free (MECH-15, MECH-10). A custom board, imported as `board.pcb`, is one module; its plugs' paths aren't checked |
| `running_gaps` | 6 | all | `cad` | Everything in `mechanical.turning` stays 1 mm further than it can shift from everything fixed, and 5 mm from every cable or behind a wall, at every angle. Every cable is drawn (MECH-17). It judges a full turn, or a belt in its path. What slides or swings is for the design review |
| `bom_complete` | 7 | all | spec + the web | The BOM covers every module, hardware item, filament and the harness; every line is live, priced, in stock, with a second source; the total fits the budget (SRC-1 to SRC-5; `--offline` skips the links) |
| `bom_docs` | 7 | all | `sourcing/` | `BOM.csv` and `shopping_list.md` match the spec (SRC-7) |
| `guide_complete` | 8 | all | spec + `guide/` | Every part, BOM line, screw and wire used in an order that can be built; warnings on hot and sharp steps; a current render per step; ends with flashing and the self-test (GUIDE-1 to GUIDE-8) |
| `traceability` | 9 | all | spec, gate log, run record | Every requirement's evidence holds (a passed gate, a guide step, a file); every stage 1–8 passed and current in the orchestrator's record (R12, R14) |
| `package_complete` | 9 | all | the project | Every output the workflow promises exists; the README has its known limitations, and its links to the project's files work |

The KiCad readers in [`kicad.py`](kicad.py) parse KiCad's files directly, so these gates run without KiCad installed. `cnc_drawings` uses `pdftotext` (poppler) to read PDFs.

`joints`, `bearings`, `electronics_values` and `wiring_complete` do their sums with the tables and formulas in [`calc/`](../calc/README.md), and so does the calculator an agent runs while it designs (`python3 -m calc screw`). `running_gaps` takes its two gaps from there. So a number that passes in the calculator passes in the gate. They judge the numbers in the spec. Whether the CAD and the board really have those numbers is for `fit_check`, `running_gaps`, the DFM checks and the reviews.

The gates that run `cad` and PlatformIO find them on PATH, in `~/.local/bin` (cad) or beside this Python (pio), or at `$CAD_BIN` / `$PIO_BIN`. Without them, or without the cad server, they are NOT CHECKED. The tests run them against fake tools that print what the real ones print; `BLUEPRINT_REAL_TOOLS=1` also runs the real tools on the reference build.

## Generators

Files that must never drift from the spec are made by [`generators/`](../generators/), not typed:

```bash
python -m generators.interfaces_py --spec design/design_spec.json   # mechanical/src/interfaces.py
python -m generators.pins_h        --spec design/design_spec.json   # firmware/include/pins.h
python -m generators.wiring_docs   --spec design/design_spec.json   # electronics/harness.csv, wiring_diagram.svg, modules.md
python -m generators.fit_check_py  --spec design/design_spec.json   # mechanical/src/fit_check.py: the assembly + module bodies
python -m generators.bom_docs      --spec design/design_spec.json   # sourcing/BOM.csv, shopping_list.md
python -m generators.concept_docs  --spec design/design_spec.json   # design/concept.md, .html, block_diagram.svg
python -m generators.guide_docs    --spec design/design_spec.json   # guide/assembly_guide.md and .html
python -m generators.guide_renders --spec design/design_spec.json   # guide/renders/S*.png (needs cad)
python -m generators.kit_zip       --spec design/design_spec.json   # package/<name>-kit.zip
```

`--check` writes nothing and exits 1 when a file is missing or stale. The `mech_interfaces`, `firmware_pins` and `wiring_docs` gates use the same check.

## A person's check

Some things only a person can check: most shops block automated reads, so `module_listings` can't see their stock and is NOT CHECKED. After opening the pages yourself:

```bash
python -m orchestrator confirm --project <dir> --stage 4a --gate modules_real --note "opened all three listings, in stock, 22 Dec"
```

The runner then counts that gate as passed, logged as `CONFIRMED BY USER` with your note. A confirmation only settles a NOT CHECKED gate; a FAILED one stays failed.

## External gates

Some gates are tools the stage agent runs: `cad model dfm` and `cad model interference` from text-to-cad, and `run_erc` and `run_drc` from KiCAD-MCP-Server. The agent hands each result to the runner with its exit code and the tool's own output, which goes into the log as evidence:

```bash
python -m gates.run --spec design/design_spec.json --stage 4b \
  --external fdm_dfm=0:logs/dfm_case_bottom.txt --external fdm_slice=0:logs/slice.txt
```

A required external gate with no result is **PENDING**, and the stage stays NOT CHECKED.

## What the spec needs

[`spec/design_spec.template.json`](../spec/design_spec.template.json) is a small example design with every field a gate reads, and it passes the gates that read only the spec. [`examples/esp32-sensor-node`](../examples/esp32-sensor-node/design/design_spec.json) is a complete spec that passes every spec gate. The conventions:

- **Pins** are `module:pin` (`bme:SDA`). A bare pin (`GPIO21`) is on the MCU module (`interfaces.mcu.module`, or the module with `"role": "mcu"`).
- **Pin kinds:** `io`, `input`, `output`, `analog_in`, `power_in`, `power_out`, `gnd`. `v` is the logic level or supply voltage, `max_v` the most an input tolerates, and `strapping: true` marks a boot pin. Knobs, buttons and motors have pins too: the [wiring](../skills/wiring/SKILL.md#record-it) skill shows how to record them.
- **Connections** (stage 4a) are the nets the design needs. **Harness** wires (stage 5) are how they're made.
- **Wire ends:** each end of a harness wire is a plug on its pin unless `from_end` or `to_end` says otherwise (`soldered`, `splice`). A name that's printed at more than one pin of a board, such as `GND`, gives its `count`.
- **Joints and bearings** (stage 4b) are in `mechanical.joints` and `mechanical.bearings`. **Regulators, battery chargers and I²C buses** (stage 4a) are in `electronics.regulators` and `electronics.i2c_buses`, and `electronics.mcu_part` names the MCU. Each has a "Record it" section in its [design skill](../skills/README.md). `[]` says the design has none. A missing list is NOT CHECKED, because nobody has said.
- **Board coordinates** are mm from the outline's bottom-left corner, +x right, +y up. A connector's `pos_mm` runs along its edge: from the bottom on the left and right edges, from the left on the top and bottom edges.

## Tests

```bash
python -m unittest discover -s tests -t .
```

Each gate is run on a design that passes, then on copies with one fault planted (a 5 V signal into a 3.3 V pin, a missing wire, a moved mounting hole…) to prove it catches that fault.

## Adding a gate

1. Write `gates/<name>.py` with `run(spec, project, args) -> GateResult` and a `main(...)` call, like the others.
2. Add it under its stage in [`workflows.yaml`](../workflows/workflows.yaml) as `script: gates/<name>.py`.
3. Add a passing test and at least one planted-fault test.
