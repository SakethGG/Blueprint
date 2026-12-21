# Blueprint

**Blueprint turns a plain-language product idea into a kit someone can order and build.** You describe a device. Blueprint produces the mechanical CAD, electronics, PCB fabrication files, firmware, a sourced bill of materials and an IKEA-style assembly guide.

It is an agentic system: an orchestrator runs a team of specialist agents, each working like a senior mechatronics engineer. Every design is written as code and every stage is proven by a tool (ERC, DRC, slicing, compiling, interference checks), never by the model's own opinion.

> **Definition of done:** a first-time builder orders everything on the BOM, assembles it with the guide, flashes the firmware, and the device works at first power-on.

---

## Who it is for

Makers, students and small teams with no CAD, PCB or firmware experience. They should only have to order the parts, follow the guide and flash the firmware.

By default Blueprint assumes the builder has a home FDM 3D printer, a basic soldering iron, a screwdriver set and a USB cable, unless the user says otherwise.

## What you get

| Output | Contents |
|---|---|
| Mechanical CAD | Printable and cuttable parts (STL, DXF) and the full assembly as STEP |
| Electronics | Schematic, PCB layout, Gerbers, pick-and-place files |
| Firmware | A PlatformIO project for the chosen microcontroller, with a self-test mode |
| BOM | Every line has a live, orderable source and an alternative |
| Assembly guide | Illustrated, one action per step, ending with flashing and the self-test |

---

## Pipeline

```mermaid
flowchart TD
    IDEA(["User idea, sketches, constraints"]) --> S1

    S1["1 Intake and requirements"] -->|"gate: every requirement testable"| S2
    S2["2 System architect"] -->|"gate: coverage + 30% power margin"| S3
    S3{"3 Concept approval<br/>(human)"}
    S3 -->|"change"| S2
    S3 -->|"approve"| S4a
    S3 -->|"approve"| S4b
    S3 -->|"approve"| S4c

    subgraph PAR ["Parallel design work"]
        S4a["4a Electronics<br/>schematic"]
        S4b["4b Mechanical CAD"]
        S4c["4c Firmware"]
    end

    S4a -->|"gate: ERC clean, parts real"| S5
    S5["5 PCB layout"] -->|"gate: DRC clean, interfaces match"| S6
    S4b -->|"gate: slices clean"| S6
    S6["6 Fit check<br/>ECAD + MCAD"] -->|"gate: zero interference"| S7
    S4c -->|"gate: builds, self-test passes"| S7
    S7["7 Sourcing and BOM"] -->|"gate: every line orderable"| S8
    S8["8 Assembly guide"] -->|"gate: BOM and steps match"| S9
    S9["9 Package and final review"] -->|"gate: every requirement traced"| ZIP

    ZIP(["Design package (zip)"])

    S6 -.->|"change request"| S5
    S6 -.->|"change request"| S4b
    S9 -.->|"gaps found: orchestrator re-routes"| S1
```

**How to read it:**

- **Every arrow is a gate.** A stage hands over only after its checks pass. A failure goes back to the stage that caused it, with the tool's log and up to 3 repair attempts before the user is asked.
- **One human step.** Concept approval (stage 3) comes before the expensive parallel work starts.
- **One shared state.** Every stage reads and writes the same [`design_spec.json`](spec/design_spec.template.json). Its `interfaces` section (board outline, mounting holes, connectors, pin map) is the contract between mechanical and electrical work. Neither side may change it alone: changes go through a change request to the orchestrator.

### Stages

| # | Stage | Role | Produces |
|---|---|---|---|
| 0 | Orchestrator | Runs the stages, checks gates, routes failures | Run log |
| 1 | Intake and requirements | Requirements engineer | Numbered requirements, assumptions, `PRD.md` |
| 2 | System architect | Systems architect | Blocks, power budget, fixed interfaces, block diagram, cost band |
| 3 | Concept approval | Presenter (human gate) | Recorded approve / change decision |
| 4a | Electronics | Electronics design engineer | Schematic as code, KiCad netlist, draft BOM |
| 4b | Mechanical CAD | Mechanical design engineer | build123d parts, STEP/STL, assembly tree |
| 4c | Firmware | Embedded firmware engineer | PlatformIO project, self-test, `FLASHING.md` |
| 5 | PCB layout | PCB layout engineer | Gerbers, drill, pick-and-place, board STEP |
| 6 | Fit check | Integration engineer | Interference and clearance report |
| 7 | Sourcing and BOM | Procurement engineer | `BOM.csv`, shopping list grouped by order |
| 8 | Assembly guide | Technical illustrator | `assembly_guide.pdf` |
| 9 | Package and review | Chief engineer (sceptical reviewer) | Final `README.md`, traceability, known limitations |

Full prompts for every stage are in [`prompts/agents.md`](prompts/agents.md).

---

## Verification gates

Every gate is a script that returns pass or fail with a log. **The LLM never grades its own work.**

| Stage | Check | Tool | Pass when |
|---|---|---|---|
| 1 Intake | Requirements testable | Schema validation + reviewer agent | Every requirement has `verify_by` |
| 2 Architect | Coverage and power | Script over spec | Every requirement maps to a block; every rail has ≥ 30% margin |
| 3 Approval | User decision | Chat | Explicit approve recorded |
| 4a Electronics | Electrical rules | `kicad-cli sch erc`, ngspice | Zero ERC errors; sims meet targets |
| 4a Electronics | Parts real | Distributor API | MPN found, stock > qty, footprint + 3D model exist |
| 4b Mechanical | Printability | OrcaSlicer / PrusaSlicer CLI | Slices clean, no unplanned supports |
| 4b Mechanical | Strength | CalculiX | Safety factor ≥ DOMAIN RULES value (load-bearing parts only) |
| 4c Firmware | Builds and runs | `pio run`, Wokwi | Zero errors and warnings; self-test passes |
| 5 PCB | Design rules | `kicad-cli pcb drc` with fab rules | Zero DRC errors, zero unrouted nets |
| 5 PCB | Interface match | Script: outline, holes, connectors vs spec | Within 0.1 mm |
| 6 Fit check | Interference | build123d / OCC boolean intersection | Zero overlap volume; clearances ≥ minimum |
| 7 BOM | Orderable | Distributor APIs + link check | Every line in stock, link returns 200, total within budget |
| 8 Guide | Completeness | Script: BOM refs vs step parts | Every BOM line used; every step has a render |
| 9 Review | Traceability | Reviewer agent + gate log | Every requirement traced to passed evidence |

Two rules keep the repair loop from thrashing:

1. Fix only what the log names.
2. Never change an interface field without an accepted change request.

---

## Hard rules (summary)

Every agent follows these. The full text is in [`prompts/master_prompt.md`](prompts/master_prompt.md).

- **Source of truth:** `design_spec.json` is the only shared state. Each agent writes only its own section and records every assumption with a reason.
- **Parts:** never invent a part number. Every part comes from a live distributor lookup. Prefer parts with stock > 500 and a second source. No SMD boards for users who can't solder SMD.
- **Design:** everything as code (build123d, SKiDL/atopile, PlatformIO). Standard metric hardware, a minimum of fastener types, support-free prints.
- **Safety:** no mains-voltage designs. Lithium cells need a charger IC and protection. Hazards are flagged in the guide on the step where they happen.
- **Process:** a stage is done only when its gate passes. One round of clarifying questions at intake, never more. Never claim a check passed unless the tool output says so.

---

## Output package

The user downloads one zip. A builder needs only `README.md`, `bom/` and `assembly_guide.pdf`; the rest is for anyone who wants to modify the design.

```
<project-name>/
  README.md                 what it is, renders, cost, build time, skill level
  assembly_guide.pdf        IKEA-style guide: parts page, steps, flashing, troubleshooting
  bom/
    BOM.csv                 ref, MPN, qty, supplier, link, unit price, alt part
    shopping_list.pdf       grouped by order (PCB fab, components, hardware)
  pcb/
    gerbers.zip             upload straight to the fab
    bom_fab.csv, cpl.csv    for factory assembly (if chosen)
    kicad/                  editable KiCad project
    schematic.pdf
  mechanical/
    stl/                    one file per printed part, in print orientation
    step/                   parts + full assembly
    dxf/                    laser-cut parts (if any)
    print_settings.md       material, layer height, infill, supports
    src/                    build123d source
  firmware/
    platformio.ini, src/
    FLASHING.md
  design/
    design_spec.json        the full spec
    PRD.md, block_diagram.md
    gate_log.json           every check, its result and log
```

---

## Tech stack

Every tool runs from a command line, so agents can drive it as code. The plan is to start from a fork of **text-to-cad**, which already wires build123d and KiCad into Claude Code and Codex, and build stages 6 to 9 on top of it.

| Layer | Choice | Why |
|---|---|---|
| Orchestration | Claude Agent SDK or LangGraph | Stages, parallel branches, retries, state |
| Models | Strongest model for architect and review; a faster one for stage work | Spend goes to the decisions that matter |
| Mechanical CAD | build123d (OpenCASCADE) | Parametric Python, STEP/STL export, assembly trees |
| Schematic | SKiDL or atopile, compiled to KiCad | Circuits as code you can diff and check |
| PCB | KiCad + kicad-cli + Freerouting | ERC, DRC, Gerbers, STEP export, autorouting |
| Simulation | ngspice, CalculiX | Circuit values and part strength |
| Printability | OrcaSlicer or PrusaSlicer CLI | Real slicing, not guesses |
| Firmware | PlatformIO, Wokwi | One build command; simulation for common MCUs |
| Sourcing | LCSC/JLCPCB, DigiKey, Mouser, Nexar (Octopart) APIs | Live stock and price; a curated local catalogue for Indian shops without an API |
| Assembly renders | Blender (bpy) driven from the STEP tree | Exploded views with the part highlighted per step |
| Guide PDF | HTML templates to PDF | IKEA-style layout, easy to restyle |
| Domain knowledge | Rules files + retrieval over datasheets and notes | Works on day one; fine-tune later on logged runs |

**On tuning:** expertise goes into DOMAIN RULES, gate scripts and a library of reviewed reference designs first. Fine-tuning becomes worth it once there are a few hundred logged runs with gate results to train on.

---

## Roadmap

Start with one narrow device class (an **ESP32 sensor node in a printed case**) and hard-code the architecture for it. Open-ended ideas come last, once every downstream stage is proven. **Each phase ends only when a real build passes its gate.**

- [ ] **Phase 1: Spine.** `design_spec.json` schema, orchestrator, gate runner and gate log
- [ ] **Phase 2: Fixed device.** Hard-coded ESP32 sensor-node architecture; stages 4a, 4b, 4c and 5 with their gates
- [ ] **Phase 3: Integration.** Fit check (6), sourcing and BOM (7)
- [ ] **Phase 4: Builder output.** Assembly guide with renders (8), packaging and review (9)
- [ ] **Phase 5: Open ideas.** Intake (1) and architect (2) for arbitrary ideas, with the concept-approval step (3)

---

## Repository layout

```
README.md                          this file
prompts/
  master_prompt.md                 project description + hard rules (orchestrator system prompt)
  agents.md                        per-stage agent prompts
spec/
  design_spec.template.json        skeleton for the shared design spec
```

### Using the prompts

The **master prompt** is the project description plus the hard rules. Paste both into the orchestrator's system prompt (or a `CLAUDE.md`). Every stage agent gets the master prompt, its own stage prompt from `prompts/agents.md`, and the current `design_spec.json`.

The prompts set roles and rules; the verification gates make the output trustworthy. **Build the checks before tuning the prompts.**
