# Blueprint

<p align="center">
  <img src="docs/images/sensor-concept.webp" alt="Concept illustration of the desk sensor progressing from a pencil sketch to an exploded assembly and a USB-powered device." width="100%">
  <br><em>Concept illustration based on the ESP32 reference CAD.</em>
</p>

<p align="center"><a href="https://sakethgg.github.io/Blueprint/"><b>Visit the website</b></a> · <a href="examples/photo-turntable/README.md">Open a full design</a> · <a href="examples/esp32-sensor-node/guide/assembly_guide.md">Read a build guide</a> · <a href="#technical-details">Technical details</a></p>

**Describe a gadget in plain words, and get everything you need to build it.**

Blueprint guides the AI agent you already use, such as Claude Code, through designing a real device. You end up with files for the 3D printed parts, the electronics, the code that runs on them, a shopping list with links, and picture-by-picture instructions like the ones that come with flat-pack furniture.

An AI can sound sure and still be wrong. So real engineering tools check its work at every stage, and anything that fails goes back to be fixed. The big decisions stay with you.

Blueprint is for makers, students and small teams. You don't need to know CAD, circuit design or programming. It's free and runs on your own computer. You pay for the parts, and your AI provider bills you for the agent's work.

## How it works

1. **You describe your idea.** Say what it should do, how big it can be and what you want to spend.
2. **You approve a concept.** The agent asks one round of questions, then shows you its plan, with the likely cost. Detailed design starts only after you say yes.
3. **The agent designs it, and tools check it.** Can the parts be printed? Do they fit together? Does the code build? Can everything be ordered?
4. **You order the parts and build it.** The shopping list and the picture guide take you to the first switch-on.

## See an example

![On the left, the finished turntable: a white platter on a dark square base, with a display and a knob on the front. On the right, the same model taken apart along its axis, from the platter's screws down to the feet.](examples/photo-turntable/images/turntable.webp)

An AI agent designed this photo turntable by following Blueprint. It turns a product slowly for video, or stops at equal angles and fires a camera at each one. The mechanics and the circuit board were both designed from nothing, and the package includes a shopping list and a 36-step picture guide.

**Blueprint is still young, and nobody has built a device from it yet**, this one included. Open [the design](examples/photo-turntable/README.md) or [its guide](examples/photo-turntable/guide/assembly_guide.md), and see [what's proven and what isn't](examples/photo-turntable/README.md#where-it-stands).

## What you need

- **An AI coding agent on your computer.** Sign in to your agent as you normally would. Blueprint never asks for an API key. Only Claude Code has been tried so far. Nothing in Blueprint depends on it, but expect rough edges with Codex, Gemini CLI, Cursor or another agent, and please [open an issue](https://github.com/SakethGG/Blueprint/issues) to say how it went.
- **Git and Python 3.10 or newer.**
- **Basic tools for the build.** Blueprint assumes a home 3D printer, a simple soldering iron, screwdrivers and a USB cable. If you have more or less than that, tell your agent.

## Try it

```bash
git clone https://github.com/SakethGG/Blueprint.git && cd Blueprint
python3 -m pip install pyyaml
scripts/setup_thirdparty.sh        # fetches the CAD and circuit board engines
```

Open your agent in the `Blueprint` folder and tell it your idea:

> Design a little weather station for my desk that shows temperature and humidity. Follow AGENTS.md.

The agent takes it from there. It tells you if another tool has to be installed, and it stops to ask you whenever a decision is yours.

## Get the most out of Blueprint

Think of yourself as the client of a good engineer. You describe the need, make the decisions and check the things only a person can check.

**Start small.** For your first project, choose a 3D printed case with ready-made electronic modules, or ask your agent to start from the [`esp32-sensor-node` preset](presets/README.md), whose first two stages are already done. Try a circuit board of your own after that.

**Put the details in your first message.** The agent asks only one round of questions, and it writes down an assumption for whatever is still missing.

| Weak | Strong |
|---|---|
| "Make me a weather station." | "Design a desk weather station that shows temperature and humidity. Under 10 cm wide, USB powered, budget ₹2,000, parts bought in India. I have a 3D printer and can solder basic joints. I need one. Follow AGENTS.md." |

**While the agent works:**

| Do | Don't |
|---|---|
| Be honest about your tools and skills. The design is matched to them. | Accept every recommended answer without reading it. |
| Read the concept properly. Changes are cheapest before the detailed design starts. | Approve it just to keep things moving. |
| Open the shop links, and get the real circuit board quote, when the agent asks. | Confirm something you haven't checked. |
| Read NOT CHECKED as "not proven yet". | Let the agent skip a failed check, or change a check so that it passes. |
| Ask the agent for a change, then have that stage checked again. | Edit design files by hand without telling it. [Blueprint may not notice](orchestrator/README.md#limits). |
| Start a fresh chat for each stage of a long project. The progress is saved in the project folder. | Push a long project through one endless chat. |
| Build one and test it before you order more. | Take "passed" to mean "sure to work". Have an expert review anything that could hurt someone. |

Blueprint doesn't design mains-voltage devices, weapons or anything that makes a medical diagnosis.

---

# Technical details

The rest of this page is for engineers and developers: [what the agent produces](#what-the-agent-produces) · [how it runs](#how-it-runs) · [the turntable in detail](#the-photo-turntable-in-detail) · [workflows](#workflows-choose-how-it-gets-built) · [pipeline](#pipeline) · [verification gates](#verification-gates) · [hard rules](#hard-rules-summary) · [output package](#output-package) · [tech stack](#tech-stack) · [roadmap](#roadmap) · [repository layout](#repository-layout) · [licence](#licence)

**Blueprint is not a hosted service.** It doesn't run a model, store your designs or need an account. It is a repository of stage prompts, design rule packs, a shared spec and gate scripts, with a small command line (`python -m orchestrator`) that hands your agent one stage at a time. Your agent does each stage the way a senior mechatronics engineer would. Every design is written as code, and tools check every stage (ERC, DRC, printability, compiling, interference), so a pass is never just the model's own opinion.

> **Definition of done:** a first-time builder orders everything on the BOM, assembles it with the guide, flashes the firmware, and the device works at first power-on.

## What the agent produces

| Output | Contents |
|---|---|
| Mechanical CAD | 3D printed parts (STL/3MF) or CNC machined parts (STEP + drawings), and the full assembly as STEP |
| Electronics | A custom PCB (schematic, layout, Gerbers, pick-and-place), or off-the-shelf modules with a wiring diagram and harness list |
| Firmware | A PlatformIO project for the chosen microcontroller, with a self-test mode |
| BOM | Every line has a live, orderable source and an alternative |
| Assembly guide | Illustrated, one action per step, ending with flashing and the self-test |

Three steps from the [18-step sensor assembly guide](examples/esp32-sensor-node/guide/assembly_guide.md) show how the CAD becomes instructions a builder can follow.

| Step 1: print the two case parts | Step 15: lay the dev board on its supports | Step 16: close the lid |
|:---:|:---:|:---:|
| ![Exploded view of the printed case and its lid](examples/esp32-sensor-node/guide/renders/S1.png) | ![The ESP32 dev board and sensor sitting inside the open case](examples/esp32-sensor-node/guide/renders/S14.png) | ![The closed case with the display showing through the lid](examples/esp32-sensor-node/guide/renders/S15.png) |

---

## How it runs

[`AGENTS.md`](AGENTS.md) is the agent's operating manual. Codex, Cursor and most other agents read it automatically, and Claude Code reads it through [`CLAUDE.md`](CLAUDE.md). For any other agent, paste "Follow AGENTS.md" into the first message.

The manual makes the agent work in a loop:

```bash
python3 -m orchestrator init   projects/desk-weather --idea "..."
python3 -m orchestrator status --project projects/desk-weather              # what can move next
python3 -m orchestrator brief  --project projects/desk-weather --stage 1 --print   # the agent's instructions for this stage
#   ... the agent does the work ...
python3 -m orchestrator check  --project projects/desk-weather --stage 1    # real tools decide pass or fail
```

The agent stops and asks you at each of your decisions: intake's questions, approving the concept, change requests, and anything a tool can't check, such as whether a shop listing is real. Your project stays in `projects/` on your machine (gitignored). Your agent's provider bills you for its usage. Blueprint itself is free. Its only network calls are the gates that open shop links to check they are live (`check --offline` skips them).

If you'd rather not use a chat agent, run the same loop by hand, or let the optional built-in runner drive Claude through the Claude Agent SDK (`python -m orchestrator run`). See [`orchestrator/`](orchestrator/README.md).

---

## The photo turntable in detail

This is the design [shown above](#see-an-example), made as a test of the whole pipeline. It carries a product of up to 3 kg. The mechanics and the circuit board were fitted together and checked as one model.

| Inside, with the top left out | Cut through the middle | Its own board |
|:---:|:---:|:---:|
| ![The cover with the circuit board, the motor, the display and the knob on it. Three cables join them, and go around a ring that fences off the spindle's orange end](examples/photo-turntable/images/inside.webp) | ![A section: the orange spindle on two bearings, the motor beside it, and the belt under the platter](examples/photo-turntable/images/section.webp) | ![The assembled circuit board, with the ESP32-S3 module on the right and the sockets along the top](examples/photo-turntable/images/board.webp) |

| | What's in the package |
|---|---|
| Mechanics | 8 printed parts, two ball bearings and a toothed belt, with 28 written proofs of strength, stiffness and drive |
| Board | 90 × 50 mm, 4 layers, 66 parts: an ESP32-S3, a quiet motor driver, a 12 V supply, USB-C and an isolated camera output |
| Firmware | Speed control, a photo mode and a self-test, updated over USB-C with the case closed |
| Orders | 17 lines, about ₹15,600 before shipping. ₹12,200 of it is an estimate for the board |
| Guide | 36 steps, each with a picture |

The checks changed the design on the way. It got a thicker spindle, a gentler motor and another voltage converter, and the last review added a ring that keeps the wires off the one part that turns inside the case. **Nobody has built one yet.** Open [the design](examples/photo-turntable/README.md), [its guide](examples/photo-turntable/guide/assembly_guide.md) or [its schematic](examples/photo-turntable/pcb/schematic.pdf), and see [what's proven and what isn't](examples/photo-turntable/README.md#where-it-stands).

### Inside the Vector handheld

![Two renders from the Vector STEP assembly. The closed handheld sits beside an exploded view showing the controls, display, Raspberry Pi and vented rear housing.](docs/images/vector-assembly.webp)

Blueprint's author designed this handheld separately from Blueprint. Both views come from the same CAD model, `Vector_Assembly.step`. Lifting the front housing shows how the display, Raspberry Pi 4B and battery share the space between the two grips.

---

## Workflows: choose how it gets built

<p align="center">
  <img src="docs/images/workflows.svg" alt="A two by two grid. Rows: 3D printed or CNC machined parts. Columns: a custom PCB or off-the-shelf modules. A printed case with modules is the reference build and the easiest first build." width="100%">
</p>

Every project makes two choices at intake. Each option has its own rule pack, gates and outputs, so a machined part is designed with machining thinking and a module build with module thinking.

| Choice | Option | Design thinking | Best for |
|---|---|---|---|
| **Mechanical process** | **3D printed (FDM)** | Orientation first, no supports, heat-set inserts, snap fits | Low cost, same-day parts, home printer |
| | **CNC machined** | Few setups, round inside corners, tapped holes, drawings with tolerances | Strength, precision, metal parts |
| **Electronics mode** | **Custom PCB** | Datasheet reference designs, JLCPCB parts, factory assembly | Ten or more units, small products, kits |
| | **Off-the-shelf modules** | Fewest modules and wires, keyed connectors, mount by module holes | One-offs, beginners, lowest cost |

All four combinations have their own rules and gates, and a project can mix processes per part (a CNC base with a printed lid). **The examples so far are all 3D printed**, with modules or with a custom board. No CNC design has been through every stage yet. The details are in [`workflows/`](workflows/README.md). Your own design rules go in each pack's **Your rules** section in [`rules/`](rules/README.md).

### Engines

| Work | Engine | How Blueprint uses it |
|---|---|---|
| Mechanical CAD | **[text-to-cad](https://github.com/earthtojake/text-to-cad)** (`cad` + build123d) | Each part is a Python build123d script the agent writes, runs, inspects and checks with `cad model dfm`. [Integration guide](integrations/text-to-cad/README.md) |
| PCB design | **[KiCAD-MCP-Server](https://github.com/mixelpixx/KiCAD-MCP-Server)** | Each stage gets only the KiCad toolboxes it needs; ERC, DRC, routing and fab exports are its tools. [Integration guide](integrations/kicad-mcp/README.md) |

Both are pinned upstream code, cloned into `thirdparty/` (gitignored) by [`scripts/setup_thirdparty.sh`](scripts/setup_thirdparty.sh) and never edited. Blueprint's own layer is the rules, design skills, calculators, workflows, prompts and gates in this repo.

### Design skills and calculators

An agent that can draw a bracket doesn't always know which screw it needs, how many, or how far from the edge. [`skills/`](skills/README.md) teaches it. There's a skill for each subject, from loads, layout, fasteners, bearings, fits, fillets and chamfers to power, schematics, PCB layout, EMC and bring-up. Each one says what to base the choice on, what size, how many and where, with the numbers and a worked example. Every stage's brief names the ones it needs.

[`calc/`](calc/README.md) does the sums, so nobody works them out in their head:

```bash
python3 -m calc screw --size M3 --grip 2.5 --into heat_set_insert   # length, thread engaged, hole depth, boss size
python3 -m calc bearing --help                                      # inputs and an example
```

The gates use the same tables and formulas. A screw that's too short, a shaft on one bearing, a regulator that runs too hot or two I²C devices on one address stops at its stage, before anything is ordered.

---

## Pipeline

<p align="center">
  <img src="docs/pipeline.png" alt="Blueprint pipeline: workflow choices (3D printed or CNC; custom PCB or modules), idea, intake, architect, human concept approval, parallel electronics / mechanical / firmware, PCB layout or wiring plan, fit check, sourcing and BOM, assembly guide, package and review, design package. Every arrow is a gate; dashed red arrows are failures and change requests." width="720">
</p>

<details>
<summary>Text version of the diagram (Mermaid)</summary>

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
        S4a["4a Electronics<br/>schematic or module pick"]
        S4b["4b Mechanical CAD<br/>FDM or CNC rules"]
        S4c["4c Firmware"]
    end

    S4a -->|"gate: ERC / pins + levels OK"| S5
    S5["5 PCB layout<br/>or wiring plan"] -->|"gate: DRC clean / wiring complete"| S6
    S4b -->|"gate: DFM check OK"| S6
    S6["6 Fit check<br/>board or modules in case"] -->|"gate: zero interference"| S7
    S4c -->|"gate: builds, self-test passes"| S7
    S7["7 Sourcing and BOM"] -->|"gate: every line orderable"| S8
    S8["8 Assembly guide"] -->|"gate: BOM and steps match"| S9
    S9["9 Package and final review"] -->|"gate: every requirement traced"| ZIP

    ZIP(["Design package (zip)"])

    S6 -.->|"change request"| S5
    S6 -.->|"change request"| S4b
    S9 -.->|"gaps found: orchestrator re-routes"| S1
```

</details>

The image is generated by [`docs/make_pipeline.py`](docs/make_pipeline.py) (`python3 docs/make_pipeline.py docs/pipeline.svg`); `docs/pipeline.png` is a 2× render of that SVG.

**How to read it:**

- **Every stage is done by your agent.** Blueprint supplies the stage's brief; your agent does the work.
- **Every arrow is a gate.** A stage hands over only after its checks pass. A failure goes back to the stage that caused it, with the tool's log and up to 3 repair attempts before the user is asked.
- **One human step.** Concept approval (stage 3) comes before the expensive parallel work starts.
- **One shared state.** Every stage reads and writes the same [`design_spec.json`](spec/design_spec.template.json). Its `interfaces` section (board outline, mounting holes, connectors, pin map) is the contract between mechanical and electrical work. Neither side may change it alone: changes go through a change request to the orchestrator.

### Stages

| # | Stage | Role | Produces |
|---|---|---|---|
| 0 | Orchestrator | Runs the stages, checks gates, routes failures | Briefs, run log (`design/run_state.json`) |
| 1 | Intake and requirements | Requirements engineer | Numbered requirements, assumptions, `PRD.md` |
| 2 | System architect | Systems architect | Blocks, power budget, fixed interfaces, block diagram, cost band |
| 3 | Concept approval | Presenter (human gate) | Recorded approve / change decision |
| 4a | Electronics | Electronics design engineer | **PCB:** KiCad schematic, draft BOM · **Modules:** chosen modules with pinouts, draft BOM |
| 4b | Mechanical CAD | Mechanical design engineer | build123d parts and assembly tree · **FDM:** STL/3MF, print settings · **CNC:** STEP, drawings |
| 4c | Firmware | Embedded firmware engineer | PlatformIO project, self-test, `FLASHING.md` |
| 5 | PCB layout or wiring plan | PCB layout / wiring engineer | **PCB:** Gerbers, drill, pick-and-place, board STEP · **Modules:** wiring diagram, harness list |
| 6 | Fit check | Integration engineer | Interference and clearance report |
| 7 | Sourcing and BOM | Procurement engineer | `BOM.csv`, shopping list grouped by order |
| 8 | Assembly guide | Technical illustrator | `guide/assembly_guide.md` and `.html`, a render per step |
| 9 | Package and review | Chief engineer (sceptical reviewer) | Final `README.md`, traceability, known limitations |

Full prompts for every stage are in [`prompts/agents.md`](prompts/agents.md).

---

## Verification gates

| Desk timer concept | What the power check caught |
|:---:|---|
| <img src="docs/images/timer-concept.webp" width="220" alt="Concept illustration of a USB desk timer with a rotary knob and a ring of lights."> | At full brightness, the LED ring brought estimated peak demand to **815 mA** on a **500 mA** USB supply. Capping brightness at 25% brought the estimate down to **275 mA**. The revised design passed the power check and awaits concept approval. [Read the timer design notes](examples/desk-timer/README.md). |

Every gate is a script that returns pass or fail with a log. **The LLM never grades its own work.** Blueprint's own gates are in [`gates/`](gates/README.md); run a stage's gates with `python -m gates.run --spec <project>/design/design_spec.json --stage <id>`, or let the [orchestrator](orchestrator/README.md) run them with `python -m orchestrator check`.

| Stage | Check | Tool | Pass when |
|---|---|---|---|
| 1 Intake | Requirements testable | Schema validation + reviewer agent | Every requirement has `verify_by` |
| 2 Architect | Coverage, power and proofs | Script over spec | Every requirement maps to a block; every rail has ≥ 30% margin and a proof |
| 3 Approval | User decision | Chat | Explicit approve recorded |
| 4a Electronics (PCB) | Electrical rules | KiCAD-MCP `run_erc` | Zero ERC errors |
| 4a Electronics (PCB) | Parts real | KiCAD-MCP `get_jlcpcb_part` | MPN found, stock > qty, footprint + 3D model exist |
| 4a Electronics (modules) | Modules, pins, levels, power | Gate scripts over the spec | Live listings; no pin used twice; levels compatible; 30% power margin |
| 4a Electronics | Regulators, chargers, I²C buses, MCU pins | Script over the spec | Regulators run cool and in range; a charger suits its cell; pull-ups and addresses fit; no signal on a pin the chip needs for itself |
| 4b Mechanical (FDM) | Printability | `cad model dfm --process printing`; OrcaSlicer CLI (optional) | `OK`; if it's sliced, no unplanned supports |
| 4b Mechanical (CNC) | Machinability | `cad model dfm --process cnc`, drawing check | `OK`; a drawing per part |
| 4b Mechanical | Screws and bearings | Scripts over the spec | Every joint has enough thread, depth, edge distance and screws; every shaft has two bearings that last |
| 4a, 4b, 5 PCB | Proofs | Script over the spec | Each added regulator's heat, each part that carries something and each power rail's copper is proved, with the margin its kind needs |
| 4b Mechanical | Strength | text-to-cad fea skill (CalculiX) | Safety factor ≥ 2 by default (load-bearing parts only) |
| 4c Firmware | Builds and runs | `pio run`; Wokwi (optional) | Zero errors and warnings; if it's simulated, the self-test passes |
| 5 PCB | Design rules | KiCAD-MCP `run_drc` | Zero DRC errors, zero unconnected pads |
| 5 PCB | Interface match | Script: outline, holes, connectors vs spec | Within 0.1 mm |
| 5 Wiring (modules) | Wiring complete | Gate script over the harness | Every signal wired once; current within the wire and its connector; under 2% of the voltage lost; one plug per pin |
| 6 Fit check | Interference | `cad model interference` | No interfering pairs; clearances ≥ the process minimum |
| 6 Fit check | Room around what turns | Script that measures the model with `cad` | At every angle, 1 mm more than it can sag, tilt or play, and 5 mm to a cable or a wall between |
| 7 BOM | Orderable | Script over the BOM, which also opens every link | Every line has a price and enough stock on record; every link opens; total within budget. A person opens the pages of shops that block scripts |
| 8 Guide | Completeness | Script: BOM refs vs step parts | Every BOM line used; every step has a render |
| 9 Review | Traceability | Reviewer agent + gate log | Every requirement traced to passed evidence |

Two rules keep the repair loop from thrashing:

1. Fix only what the log names.
2. Never change an interface field without an accepted change request.

---

## Hard rules (summary)

Every agent follows these. The full text is in [`prompts/master_prompt.md`](prompts/master_prompt.md).

- **Source of truth:** `design_spec.json` is the only shared state. Each agent writes only its own section and records every assumption with a reason.
- **Parts:** never invent a part number. Every part comes from a live distributor lookup. Prefer parts with stock > 500 and a second source. Match the build to the builder: modules, through-hole or factory assembly for anyone who can't solder SMD.
- **Design:** everything as code or tool-edited files (build123d via `cad`, KiCad via KiCAD-MCP-Server, PlatformIO). Standard metric hardware, a minimum of fastener types. Every part follows its process's rule pack.
- **Workflow:** each stage reads the rule packs its workflow selects and cites rule IDs. Precedence: hard rules, then rule packs (your rules first), then design skills, then upstream references. `thirdparty/` is never edited.
- **Safety:** no mains-voltage designs. Lithium cells need a charger IC and protection. Hazards are flagged in the guide on the step where they happen.
- **Process:** a stage is done only when its gate passes. One round of clarifying questions at intake, never more. Never claim a check passed unless the tool output says so.

---

## Output package

The user downloads one zip (`package/<name>-kit.zip`, made by `python -m generators.kit_zip`). A builder needs only `README.md`, `sourcing/` and `guide/`; the rest is for anyone who wants to modify the design.

```
<project-name>/
  README.md                 what it is, renders, cost, build time, skill level, known limitations
  guide/
    assembly_guide.md/.html IKEA-style guide: parts page, steps, flashing, troubleshooting (print the HTML)
    renders/                one picture per step, drawn from the CAD
  sourcing/
    BOM.csv                 ref, item, qty, pack, supplier, link, price, stock, second source
    shopping_list.md        grouped by shop, one order each
  pcb/                      custom PCB workflow only
    gerbers.zip             upload straight to the fab
    bom_fab.csv, cpl.csv    for factory assembly (if chosen)
    kicad/                  editable KiCad project
    schematic.pdf
    board.step              board with components, for the fit check
  electronics/              modules workflow only
    wiring_diagram.svg      every module and wire, colour-coded (generated from the spec)
    harness.csv             from, to, signal, colour, gauge, length, connector
    modules.md              each module, why, pinout link
  mechanical/
    stl/, 3mf/              FDM: one file per printed part, in print orientation
    print_settings.md       FDM: material, layer height, infill, supports
    drawings/               CNC: one dimensioned PDF per machined part
    cnc_notes.md            CNC: material, stock, finish, tolerances
    step/                   parts + full assembly
    src/                    build123d source, one script per part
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

Every tool runs from a command line or MCP, so any coding agent can drive it as code. The two engines are text-to-cad (mechanical) and KiCAD-MCP-Server (PCB); Blueprint adds the stage order, rules and gates on top. The model is yours to choose.

| Layer | Choice | Why |
|---|---|---|
| Agent | Yours: Claude Code, Codex, Gemini CLI, Cursor or any agent that can run shell commands | Blueprint gives it instructions and checks, not a model |
| Orchestration | `python -m orchestrator` (plain Python, no model) | Stage order, briefs, gates, retries and state on disk, so any session can resume |
| Optional runner | Claude Agent SDK (`orchestrator run`) | Runs the stages unattended until a person is needed |
| Models | Your choice. A strong model pays off most for the architect and the final review | Spend goes to the decisions that matter |
| Mechanical CAD | text-to-cad `cad` + build123d (OpenCASCADE) | Parametric Python, DFM checks for printing and CNC, interference, STEP/STL export |
| Schematic and PCB | KiCAD-MCP-Server on KiCad 9/10 + Freerouting | ~260 tools: schematic, layout, autorouting, ERC, DRC, JLCPCB parts, fab exports |
| Simulation | CalculiX (text-to-cad fea skill) | Strength of the parts that carry load. A gate for circuit simulation (ngspice) is planned |
| Printability | `cad model dfm`; OrcaSlicer CLI (text-to-cad print3d skill) when the builder's presets are known | Checks the model itself; slicing is optional |
| Drawings | text-to-cad engineering-drawing skill | Dimensioned PDFs for CNC parts |
| Firmware | PlatformIO; Wokwi (optional) | One build command; simulation for common MCUs |
| Sourcing | JLCPCB's parts library through KiCAD-MCP-Server; shop pages for everything else | The agent reads each price and its stock from the listing, with the date, and a gate opens every link |
| Assembly renders | text-to-cad `cad`, from the same model as the fit check | One picture per step, showing what's built so far |
| Guide | Markdown and printable HTML, generated from the spec | IKEA-style layout; print the HTML for paper or a PDF |
| Domain knowledge | Rule packs, [design skills](skills/README.md) and calculators, plus datasheets looked up live | Works on day one; fine-tune later on logged runs |

**On tuning:** expertise goes into the rule packs' **Your rules** sections, gate scripts and a library of reviewed reference designs first. Fine-tuning becomes worth it once there are a few hundred logged runs with gate results to train on.

---

## Roadmap

Start with one narrow device class (an **ESP32 sensor node in a printed case**) and hard-code the architecture for it. Open-ended ideas come last, once every downstream stage is proven. **Each phase ends only when a real build passes its gate.**

- [ ] **Phase 1: Spine.** `design_spec.json` schema, orchestrator reading `workflows.yaml`, gate runner and gate log, and the gate scripts it lists under `gates/`
  - [x] Gate scripts, runner and gate log ([`gates/`](gates/README.md)), with tests
  - [x] JSON Schema for `design_spec.json` ([`spec/design_spec.schema.json`](spec/design_spec.schema.json)), checked at every stage
  - [x] Orchestrator ([`orchestrator/`](orchestrator/README.md)): briefs, gate checks, repair loop, concept approval, change requests, re-runs on change; driven by any coding agent ([`AGENTS.md`](AGENTS.md)), by hand, or by the optional Claude Agent SDK runner
  - [ ] First end-to-end run with real agents
- [ ] **Phase 2: Fixed device.** Hard-coded ESP32 sensor-node architecture in the simplest workflow (FDM + modules); stages 4a, 4b, 4c and 5 with their gates
  - [x] Fixed architecture as a preset ([`presets/esp32-sensor-node`](presets/README.md)): `orchestrator init --preset` starts at concept approval
  - [x] Tool gates the orchestrator runs itself: `cad` printability and CNC checks, the size envelope, the PlatformIO build
  - [x] Generators for files that must match the spec: `interfaces.py`, `pins.h`, the harness list and wiring diagram ([`generators/`](generators/))
  - [x] Reference build ([`examples/esp32-sensor-node`](examples/esp32-sensor-node/README.md)): printed case, firmware, wiring; 4b, 4c and 5 pass with the real tools
  - [x] A person's check for what tools can't see (`orchestrator confirm`), logged as the user's
  - [ ] Confirm the module listings and measure the real modules
  - [ ] Agent run from the preset reaches the reference build's gates
  - [ ] A real build: printed, wired, flashed, and its self-test passes
- [ ] **Phase 2b: Other workflows.** The same device as custom PCB, then with CNC parts
  - [x] A design with its own board, checked by KiCad's electrical and design rules ([`examples/photo-turntable`](examples/photo-turntable/README.md))
  - [ ] That board ordered, assembled and switched on
- [ ] **Phase 3: Integration.** Fit check (6), sourcing and BOM (7)
  - [x] Fit check: module bodies and access boxes in the spec, a generated fit model, and `cad model interference` judged pair by pair ([`gates/fit_check.py`](gates/fit_check.py)); it found and fixed three collisions in the reference case
  - [x] BOM gate and generated shopping list: coverage of every module, screw and filament, live links, prices, stock, second sources, budget ([`rules/sourcing`](rules/sourcing/common.md))
  - [ ] Prices and stock for the reference BOM, read from the live listings
  - [ ] Harness lengths measured from the CAD (MOD-8)
- [ ] **Phase 4: Builder output.** Assembly guide with renders (8), packaging and review (9)
  - [x] Assembly steps in the spec, a render per step drawn from the fit model, and the guide generated as Markdown and printable HTML ([`rules/guide`](rules/guide/common.md))
  - [x] Guide gate: every part, BOM line, screw and wire used in an order that can be built, warnings on hot and sharp steps, ending with the self-test
  - [x] Review gates: every requirement traced to a passed gate, a guide step or a file; every stage passed and current; the package complete; the kit zip
  - [ ] Wire steps that draw the wire, not just the two boards
  - [ ] A PDF of the guide, and a builder's review of the reference guide
- [ ] **Phase 5: Open ideas.** Intake (1) and architect (2) for arbitrary ideas, with the concept-approval step (3)
  - [x] Intake asks one round of questions in the spec; the user answers with `orchestrator answer`; gates for the questions (R13), a safety screen (R9) and the builder's skills (R5)
  - [x] Architect gates: the enclosure and blocks fit, cost, build and links stated, lithium protected (ARCH-1 to ARCH-3, R10) ([`rules/architecture`](rules/architecture/common.md))
  - [x] A generated concept with a block diagram, power, cost against budget, lead time and alternatives; `approve` refuses a missing or stale one
  - [x] An open idea through stages 1-3: [`examples/desk-timer`](examples/desk-timer/README.md)
  - [ ] Agent runs on new ideas, and the desk timer built through stages 4-9

---

## Repository layout

```
README.md                          this file
AGENTS.md                          operating manual for your coding agent (Codex, Cursor, ...): using Blueprint, and changing it
CLAUDE.md                          points Claude Code at AGENTS.md
LICENSE                            MIT
THIRD_PARTY_NOTICES.md             credits, and the few files under other licences
plans/                             a written plan for each big change, made before coding (TEMPLATE.md)
workflows/
  workflows.yaml                   workflow options -> rule packs, tools, gates per stage
  README.md                        what changes per option
rules/
  mechanical/                      common.md, fdm.md, cnc.md   (add yours under "Your rules")
  electronics/                     common.md, custom_pcb.md, modules.md
  firmware/                        common.md
  sourcing/                        common.md
skills/                            how to design hardware (layout, fasteners, bearings, fits...) and electronics (power, schematics, PCB...)
calc/                              the sums behind the skills and the gates: tables, formulas, calculators (python -m calc)
integrations/
  text-to-cad/                     how the mechanical stages use cad + build123d
  kicad-mcp/                       how the PCB stages use KiCAD-MCP-Server
orchestrator/                      hands your agent one stage at a time: briefs, checks, repairs (python -m orchestrator)
projects/                          your own projects (gitignored)
gates/                             verification gates + runner (python -m gates.run)
generators/                        files made from the spec: interfaces.py, pins.h, the fit model, wiring and BOM documents
presets/                           fixed architectures (stages 1-2 done)
examples/
  esp32-sensor-node/               reference build (FDM + modules): spec, case, firmware, wiring, guide
  photo-turntable/                 a full design with its own board (FDM + custom PCB): mechanics, KiCad project, firmware, orders, guide
  desk-timer/                      an open idea through intake, architecture and the concept (stages 1-3)
tests/                             tests for the gates, orchestrator, generators, calculators and skills: passing designs and planted faults
scripts/
  setup_thirdparty.sh              clones the pinned engines into thirdparty/
thirdparty/                        upstream engines (gitignored, not committed)
docs/
  dev-workflows/                   recipes for repeated changes: add a gate, a generator, a spec field, a rule, a design skill, a workflow option
  pipeline.png, pipeline.svg       pipeline diagram
  make_pipeline.py                 script that draws the diagram
  images/                          README illustrations and CAD renders
  make_readme_images.py            script that draws the SVG illustrations
site/                              the website, deployed to GitHub Pages by .github/workflows/pages.yml
.github/workflows/tests.yml        runs the test suite on every push and pull request
prompts/
  master_prompt.md                 project description + hard rules (orchestrator system prompt)
  agents.md                        per-stage agent prompts
spec/
  design_spec.template.json        a small example design with every field; each brief shows its stage's part
  design_spec.schema.json          JSON Schema the spec is checked against at every stage
```

### Using the prompts

The **master prompt** is the project description plus the hard rules. Your agent gets, for every stage, the master prompt, its own stage prompt from `prompts/agents.md`, the rule packs and design skills `workflows/workflows.yaml` selects for its stage, and the current `design_spec.json`. The [orchestrator](orchestrator/README.md) assembles all of that into one brief per stage (`python -m orchestrator brief --print`), so neither you nor your agent pastes prompts by hand.

The prompts set roles and rules; the verification gates make the output trustworthy. **Build the checks before tuning the prompts.**

---

## Licence

Blueprint is under the [MIT licence](LICENSE): use it, change it and sell what you make with it. That covers the code, the rules, the skills and the example designs. A few files come from other projects and keep their own licences: see [credits and third-party licences](THIRD_PARTY_NOTICES.md).

It comes with no warranty. The gates catch many mistakes, but a design that passes them still hasn't been built and tested. Check it yourself before you spend money on it, power it or rely on it.
