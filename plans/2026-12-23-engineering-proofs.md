# Plan: engineering proofs, and a heavy-lift drone as the test

Status: approved (2026-12-23: stage by stage; install all tools; custom FC + PDB, bought ESCs)
Date: 2026-12-23
Asked for by: the repo owner (a mechanical engineer). In their words: "design me a drone which can carry 1 kg payload … entire hardware and pcbs from scratch … frame … cnc machined … bldc motors … kicad files … gerbers … proof that the circuit design is correct … routing is good like without any emf interference … proof for all the mechanical build strength … in detail documentation, page limit is 5 pages … all of this in a zipfile." And: "many users are going to be non engineers so their prompt will be vague so be sure to include skills to ensure all the safety and proofs are there for every design choice based on maths and proven engineering concepts in electrical, mechanical, finite element analysis etc."

## Goal

Every Blueprint design comes with proof for each choice that carries load, current, voltage or heat: a calculation from a named method, a simulation where a tool exists (FEA, SPICE, DRC/ERC), and a margin against a stated limit. A gate refuses a stage whose decisions have no proof, so a vague prompt from a non-engineer still gets an engineered design. The final kit holds the proofs and a report of at most 5 pages.

The test is a hard design run through the pipeline: a CNC-framed multirotor that carries 1 kg, with BLDC motors and custom PCBs, delivered as one zip with frame CAD, KiCad projects, Gerbers, proofs and the report.

## Not in scope

- Writing flight-control or motor-control firmware from scratch. The boards are designed for proven open firmware (ArduPilot for the flight controller, AM32 for the ESCs) and the firmware stage configures and builds it.
- Certification of any kind (CE, FCC, aviation authority). The report states what a builder must check for their country.
- Buckling, fatigue, vibration and impact by FEA: text-to-cad's FEA is linear static only. These are covered by hand calculations from standard methods, said plainly in the report.
- Full-wave EMI simulation: no field solver is available. EMI evidence is measured layout facts against EMC rules (below), not a simulated spectrum.

## How it works

### 1. Proof records in the spec

A new top-level `proofs` list in `design_spec.json`. Each record proves one claim:

```json
{
  "id": "P-MECH-3",
  "claim": "Arm survives a 3 g crash load at the motor mount",
  "decision": "mechanical.parts.arm",           // the spec path of the choice it proves
  "discipline": "mechanical",                   // mechanical | electrical | thermal | emc | flight
  "method": "fea",                              // hand_calc | fea | spice | erc | drc | layout_measure | datasheet
  "basis": "Euler-Bernoulli cantilever; text-to-cad fea (CalculiX), Al 6061-T6 yield 276 MPa",
  "inputs": {"load_N": 51.5, "length_mm": 280},
  "result": {"max_stress_MPa": 88.0, "deflection_mm": 1.9},
  "limit": {"yield_MPa": 276},
  "margin": 3.1,                                // factor of safety, or result/limit as the rule defines
  "required_margin": 2.0,
  "cross_check": "P-MECH-3h",                   // a hand calc a simulation must agree with
  "evidence": "proofs/mech/arm_crash/result.json",
  "stage": "4b"
}
```

The owning stage writes its own proofs (added to each stage's `writes`). Stage 9 checks them all.

### 2. Rule packs

| Pack | Selected by | What it adds (examples) |
|---|---|---|
| `rules/proofs/common.md` | every workflow | PROOF-1: which decisions need a proof. PROOF-2: minimum margins (yield FoS ≥ 2 on flight structure at limit load, ≥ 1.5 elsewhere; parts derated to ≤ 80% of voltage and ≤ 70% of current ratings at worst case). PROOF-3: every simulation has a hand calc that agrees within 25%, or the difference is explained. PROOF-4: name the method and source (Roark, IPC-2152, the datasheet page) |
| `rules/electronics/power.md` | custom PCB | Trace and plane widths by IPC-2152 for each net's current at a stated temperature rise; clearance by IPC-2221 for the voltage; MOSFET conduction and switching loss, junction temperature; bulk capacitor ripple current; TVS and reverse-polarity protection; current sensing |
| `rules/electronics/emc.md` | custom PCB | Four or more layers when power switching and an MCU share a board; an unbroken ground plane under every signal; the power switching loop and gate loop area measured and below a limit; IMU and compass a stated distance from switching nodes and high-current paths; decoupling within a stated distance of each pin; no track over a plane split; via stitching on board edges; filtered connectors |
| `rules/domains/multirotor.md` | a new `meta.domain: multirotor` | Thrust-to-weight ≥ 2:1 at max take-off weight; hover throttle ≤ 60%; flight time from battery energy and hover power; battery C-rating ≥ 1.5 × peak draw; arm first bending mode outside the motor speed band; crash load case; prop clearance; failsafe (land or return on link loss, low battery); arming switch and prop-off bench mode; LiPo storage and charging warnings; registration and weight-class notes |

`workflows.yaml` gets a `domains:` section, selected by `meta.domain`, so a domain adds rule packs and gates to stages the same way a process or mode does. Intake picks the domain.

### 3. Gates (tests first for each)

| Gate | Stage | What it judges | Tool |
|---|---|---|---|
| `proofs_complete` | 2, 4a, 4b, 5, 6, 9 | Every decision PROOF-1 lists for the stage has a proof; each margin ≥ its rule's minimum; each evidence file exists; each simulation's cross-check agrees (PROOF-3) | spec only |
| `fea_strength` | 4b (CNC and FDM) | Runs each study in `mechanical.studies` with `cad step solve`, reads `result.json`, checks safety factor and deflection against the proof | text-to-cad fea (fetches CalculiX itself) |
| `spice_sim` | 4a (custom PCB) | Runs each deck in `electronics.simulations` with ngspice in batch mode, reads its `.meas` results, checks them against the targets | ngspice |
| `pcb_power_emc` | 5 (custom PCB) | Reads the `.kicad_pcb` with the existing parser in `gates/kicad.py`: each high-current net's narrowest copper against IPC-2152 for its current; clearances against IPC-2221 for its voltage; the declared critical loops' areas; a ground zone on the layer next to every signal layer; the IMU's distance from switching parts | spec + `.kicad_pcb` |
| `multirotor_performance` | 2 | Thrust-to-weight, hover throttle, flight time and C-rating from the motor and prop data the spec cites | spec only |
| `report_complete` | 9 | `design/engineering_report.pdf` exists, is at most `requirements.constraints.report_pages` pages (default 5) and cites every proof id | `pdfinfo` (poppler) |

ERC and DRC stay KiCAD-MCP-Server's external gates, as now.

### 4. Generators

- `generators/engineering_report.py`: the report as Markdown and HTML from the spec and proofs (what it is, requirements, architecture, each discipline's key proofs in a table, the limits, the test plan). The HTML is printed to PDF.
- `generators/kit_zip.py`: also packs `proofs/`, the KiCad projects, Gerbers and the report.

### 5. Safety screen

`gates/safety_screen.py` gets an "elevated hazard" class: aircraft, spinning blades over 5 inches, batteries over 100 Wh, currents over 20 A. These don't block. They add the domain's safety rules and ask a person to confirm they understand the hazard (`orchestrator confirm`), as a mention of mains in the user's idea already does.

## Decisions

| Question | Choice | Why |
|---|---|---|
| Firmware | Design for ArduPilot (and configure the bought ESCs), don't write flight code | Flight control is safety-critical; both are proven, open and run on boards like ours |
| How the work is ordered | Stage by stage: before the drone reaches a stage, add that stage's proof rules and gates (tests first), then run the drone through it | Builds only the gates the test proves are needed, and every gate gets a real design to run on |
| EMI proof | Layout measurements against EMC rules | No field solver is available. Measured facts are honest; claims of "no interference" are not |
| Domain packs | New `domains:` in `workflows.yaml`, picked at intake | Keeps drone rules out of every other project, and leaves room for other domains later (robots, e-bikes) |

## Risks and open questions

- **Tools to install** (needs the user's OK): KiCad 10 (KiCAD-MCP-Server needs 9 or 10; 7.0.8 is installed), ngspice, a Java runtime and Freerouting for autorouting.
- **Which boards are custom:** decided 2026-12-23: a custom flight controller and power distribution board; the ESCs are bought, and proven from their datasheets (current rating against the motor's peak with PROOF-2's derating).
- **Size of the job:** this is many sessions of work: four or more new gates, three rule packs, a schema change, and a two-board PCB design. Progress is saved on disk after each stage.
- **What "proof" can mean:** calculations, simulations, ERC/DRC and layout measurements show the design meets its rules with margin. They are not a guarantee that a first-spin board flies. The report includes a bench test plan (prop-off motor test, thrust stand, tethered hover) and says so.
- Rough sizing to check at intake, not yet a design: payload 1 kg, all-up weight about 3.5 kg, so about 7 kg of thrust at 2:1, so about 1.75 kg per motor on a quad. That points to 6S, 15-inch props, motors around 400 KV, about 30 A peak each. A hexacopter would keep flying after one motor fails, which matters with a payload: intake will ask.

## Checklist

Framework (each line tests first, then code):

- [x] Spec: `meta.domain`, `proofs`, `mechanical.studies`, `electronics.simulations` in the schema and template; `proofs.<stage>` added to each stage's `writes` (reference build: with its proofs, below) ([change-the-spec.md](../docs/dev-workflows/change-the-spec.md))
- [x] Rules: `rules/proofs/common.md`, `rules/domains/multirotor.md`; `domains:` and `proofs` in `workflows.yaml`, the runner and the brief
- [ ] Rules: `rules/electronics/power.md`, `rules/electronics/emc.md` (before stage 4a)
- [x] Gate: `proofs_complete` (stage 2; later stages add their PROOF-1 decisions as they're built)
- [x] Gate: `multirotor_performance`
- [ ] Gate: `fea_strength`
- [ ] Gate: `spice_sim`
- [ ] Gate: `pcb_power_emc`
- [x] Safety screen: elevated-hazard class, hard rule R17
- [ ] Generator: `engineering_report` + gate `report_complete`; `kit_zip` packs proofs, KiCad and Gerbers
- [ ] Prompts: each stage in `prompts/agents.md` writes proofs for its decisions
- [ ] Reference build: its proofs, so it still passes every gate
- [ ] Docs: gates README, rules README, workflows README, README, a recipe for adding a domain

The drone, through the pipeline (`projects/heavy-lift-drone`, gitignored):

- [x] Stage 1: intake (quadcopter, 15 min, about 1.3 m, Rs 2 lakh, services; hazards confirmed by the user)
- [x] Stage 2: architecture + flight performance proofs (MN5008 KV400, P16x5.4, ALPHA 60A, Tattu 10 Ah 6S: T/W 2.30, hover 56%, 16.6 min)
- [ ] Stage 3: the user approves the concept
- [ ] Stage 4a: schematics, SPICE proofs, ERC
- [ ] Stage 4b: CNC frame, FEA and hand-calc proofs, drawings
- [ ] Stage 4c: ArduPilot board definition and build
- [ ] Stage 5: layout, routing, DRC, power and EMC measurements, Gerbers
- [ ] Stages 6–9: fit check, BOM, guide, report, kit zip
- [ ] Full suite passes: `python3 -m unittest discover -s tests -t .`

## How we'll know it works

- Each new gate fails on a planted fault and passes on the drone.
- `python3 -m orchestrator status --project projects/heavy-lift-drone` shows every stage passed.
- `package/heavy-lift-drone-kit.zip` holds the frame STEP and drawings, two KiCad projects (flight controller, power distribution) with Gerbers, `proofs/` with every FEA and SPICE result, and a report of at most 5 pages.

## What changed from the plan

- 2026-12-23: proofs are keyed by stage (`proofs.<stage>`) rather than one list with a `stage` field, so the existing interfaces contract stops a stage writing another's proofs.
- 2026-12-23: the drone's stage 1 found a bug: `workflow_fit` wanted `pcb.assembly` at intake, which stage 1 may not write. Fixed with a `factory_assembly` builder capability.
- 2026-12-23: tools: ngspice 47, Java 27 (Freerouting 2.6.0 needs Java 25+; Java 21 was also installed and isn't needed), Freerouting at `~/.kicad-mcp/freerouting.jar`. KiCad 10 needs the user to run the install (it asks for an administrator password).
- 2026-12-23: stage 2 found two more gaps, both fixed: `interfaces` held only one board (now `interfaces.boards`; the interfaces generator and `board_interfaces` gate still read only the single-board fields: fix at stages 4b and 5), and the concept the user approves didn't show the proofs (now it does).
- 2026-12-23: a gate entry in `workflows.yaml` may pass `args` to its script (`proofs_complete --stage 2`).
- 2026-12-24: `proofs_complete` also runs at stages 4a, 4b, 5 (custom PCB) and 9, added with the [design skills](2026-12-24-hardware-design-skills.md). 4a proves the heat of each regulator the design adds. 4b proves each part that carries something, and each entry of `mechanical.parts` says in `load` what that is. 5 proves the copper of each rail that peaks at 0.5 A or more. A proof whose inputs no longer match the spec is stale. `fea_strength`, `spice_sim` and `pcb_power_emc` are still to do. For `pcb_power_emc`, `calc/electrical.py` now has IPC-2152's equation (`track_rise_C`).
