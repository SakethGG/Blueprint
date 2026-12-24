# Engineering proof rules

Applies to every stage that makes a design decision (2, 4a, 4b, 4c, 5, 6, 7) and to the review (9), in every workflow.

## Design thinking

Most people who use Blueprint can't check a stress calculation or a trace width themselves. So every choice that carries load, current, voltage or heat must come with its proof: the numbers, the method they came from, and how far the design is from failing. The proofs keep a vague prompt from turning into a design that only looks finished. A proof is written when the decision is made, not afterwards to justify it. When a proof fails, the design changes.

A proof is a record in `spec.proofs.<stage>`, which only that stage writes:

| Field | What goes in it |
|---|---|
| `id` | `P-<DISCIPLINE>-<n>`, e.g. `P-MECH-3`, one number for one proof across every stage; a cross-check adds a letter (`P-MECH-3h`) |
| `claim` | One sentence a non-engineer can read: "The arm holds twice the force of full thrust before it bends permanently" |
| `decision` | The spec path of the choice it backs, with the entry's id in a list: `mechanical.parts#arm`, `architecture.power_budget#3V3` |
| `discipline`, `method` | `mechanical`, `electrical`, `thermal`, `emc`, `flight` · `hand_calc`, `fea`, `spice`, `erc`, `drc`, `layout_measure`, `datasheet`, `test` |
| `basis` | The formula or tool, and its source (PROOF-4) |
| `inputs`, `result`, `limit` | The numbers, with units in their names (`load_N`, `stress_MPa`) |
| `margin`, `required_margin` | How far from the limit, and the least PROOF-2 allows |
| `cross_check`, `evidence`, `notes` | The second method's proof id, the file that shows the work, the method's limits |

## Rules

- **PROOF-1. What needs a proof.** At least these, wherever they occur:

  | Stage | Decisions that need a proof |
  |---|---|
  | 2 | Each power rail (ELEC-2); battery capacity and run time; the mass budget; heat in a closed enclosure over 1 W; the domain's performance (the multirotor pack's MR-2 to MR-6) |
  | 4a | Each regulator and battery charger: current, dissipation, junction temperature. Each switching converter: inductor saturation and ripple, output ripple (SPICE). Each protection part: fuse rating and I²t, TVS clamp against the protected part's absolute maximum. Each switch or MOSFET over 1 A: conduction loss and junction temperature. Each connector: current per contact. Logic levels that cross supply domains |
  | 4b | Each part that carries load: strength at limit load (FEA with a hand-calculation cross-check). Deflection where it matters (sensor mounts, prop clearance). Fasteners: shear or tension, thread engagement. Bearing and tear-out at holes. Buckling of slender parts in compression. First natural frequency where there is vibration. Fatigue where loads cycle more than 10⁴ times |
  | 4c | Any timing that safety relies on, such as a failsafe's trigger time or a watchdog period |
  | 5 | On a custom PCB, the copper of each rail that peaks at 0.5 A or more, at that peak: its narrowest track, its pour or its wire (IPC-2152, kind `pcb_copper`, decision `architecture.power_budget#<rail>`). Clearance for each voltage (IPC-2221B). Via current. The area of the critical current loops (`rules/electronics/emc.md`). Copper for parts that shed heat. For harnesses: wire gauge for current and voltage drop |
  | 6 | Clearances (the fit check). Temperature of hot parts inside the enclosure |
  | 7 | Each bought part's rating against its use, with PROOF-2's derating (ESCs, batteries, connectors, power supplies) |

- **PROOF-2. Minimum margins.** `margin` is capacity ÷ demand (a factor of safety), so higher is safer. Each proof names its `kind`, and `required_margin` may not be below that kind's minimum (the gate's `MIN_MARGIN`). These are Blueprint defaults. A domain pack or **Your rules** may raise them, never lower them:

  | Kind of proof (`kind`) | Required margin |
  |---|---|
  | Static strength, parts whose failure drops, throws or cuts: flight structure, anything over a person, spinning parts (`strength_critical`) | ≥ 2.0 on yield at limit load |
  | Static strength, other structure (`strength`) | ≥ 1.5 on yield |
  | Brittle or uncertain materials: carbon fibre laminate, cast metal, FDM plastic (use 50% of the datasheet strength across layers) (`brittle`) | ≥ 3.0 on ultimate strength |
  | Fatigue, more than 10⁴ cycles (`fatigue`) | ≥ 1.5 against the endurance limit by modified Goodman. Aluminium has none: use its fatigue strength at 5×10⁸ cycles (6061-T6: 96 MPa) |
  | Buckling (`buckling`) | ≥ 3.0 on the Euler or Johnson critical load |
  | Fasteners (`fastener`) | ≥ 2.0 on proof load. Thread engagement ≥ 1×D in steel, ≥ 1.5×D in aluminium (≥ 1×D in a bought part's own holes, with the proof on that thread), the insert maker's rating in plastic |
  | Natural frequency (`frequency`): margin is the larger of f_mode ÷ f_excitation and its inverse | ≥ 1.2, for every steady excitation (rotor speed and twice it, in the operating band) |
  | Semiconductors and polymer or electrolytic capacitors (`voltage`) | ≥ 1.25: voltage ≤ 80% of rating at the highest supply voltage |
  | Class II ceramic capacitors, X5R and X7R (`voltage_ceramic`) | ≥ 2.0: voltage ≤ 50% of rating, unless the proof uses the effective capacitance from the maker's DC-bias curve |
  | MOSFETs, connectors, wires, regulators (`current`) | ≥ 1.43: continuous current ≤ 70% of rating at the highest ambient temperature |
  | Junction temperature (`junction_temp`): the limit is Tj,max − 25 °C, margin = (limit − ambient) ÷ (Tj − ambient) | ≥ 1.0 at the highest ambient |
  | Power rails (`power_rail`) | ≥ 1.3: capacity ÷ total peak load (ELEC-2) |
  | PCB copper (`pcb_copper`): margin = allowed ÷ actual temperature rise or voltage drop | ≥ 1.0 against a 10 °C rise at continuous current and 20 °C at peak (IPC-2152), and a 2% drop on a power path |
  | Deflection, clearance, EMC measurements, a requirement met (`deflection`, `clearance`, `emc`, `requirement`) | ≥ 1.0 against the stated limit |
  | A domain's sizing, e.g. multirotor (`thrust_to_weight`, `hover_throttle`, `flight_time`, `battery_current`, `esc_current`, `motor_current`, `tip_speed`) | The domain pack's numbers: MR-2 to MR-7 |

- **PROOF-3. Two methods for anything that can hurt someone or end the design.** Every FEA and SPICE proof has a hand-calculation cross-check (`cross_check`) that agrees within 25%: beam theory for the arm FEA, the converter's ripple formula for its SPICE run. When they differ by more, find out why before going on (a stress concentration, the mesh, the boundary conditions, the model) and write the reason in `notes`. Matching numbers by tuning the model is not agreement.

- **PROOF-4. Name the method and the source.** The formula, and where it comes from: *Roark's Formulas for Stress and Strain*, *Shigley's Mechanical Engineering Design*, IPC-2152, IPC-2221B, the part's datasheet with its page, or the motor maker's test table. Material properties come from a named source with the temper or grade (ASM via MatWeb, the supplier's sheet). No number from memory (R3).

- **PROOF-5. Worst case, not typical.** Use the highest ambient temperature (40 °C outdoors and 30 °C indoors, *Blueprint defaults*), the lowest supply voltage for currents and the highest for voltage ratings, tolerances at their limits, and the heaviest configuration (with payload, full battery).

- **PROOF-6. Write down the load cases before analysing.** Every entry of `mechanical.parts` says in `load` what the part carries, with the force ("the lamp, 10 N at the tip"), or `none` when it only covers or locates something. For each part: normal use, the worst misuse you can foresee, and handling. Defaults: a drop from 1 m for anything handheld, and the domain pack's cases for vehicles. Give each case's source and why its numbers are right.

- **PROOF-7. State the method's limits.** In `notes`: linear static FEA doesn't cover buckling, fatigue, impact or vibration, so those need proofs of their own. With no field solver, EMI evidence is layout measurements against `rules/electronics/emc.md`, not a radiated-emissions result. Simulations are as good as their models: name the model (the maker's SPICE model, a generic one).

- **PROOF-8. A test for each high-risk proof.** List a bench test that would confirm it on the real build, with a pass criterion: a proof load at 1.5 × limit load, a thermal camera on the regulator at full load, a thrust stand. These are proofs with `method: test`, and the report shows them as the build's test plan.

- **PROOF-9. One source for each number, one id for each proof.** A proof's `inputs` repeat spec values. They don't introduce new ones. Give an input the name its field has in the spec (`vin_max_V`, `radial_N`, `material`). When the design changes, its proofs are redone: the gate compares the inputs with the record that the decision names, and one that differs is stale. Never change the input to make it fit. Do the sum again.

- **PROOF-10. Say it plainly.** The claim is a sentence the user can read without engineering training, with the margin in words: "holds 3.1 times the force of a hard landing", "runs 38 °C below its limit".

## Gates

| Check | Tool | Pass when |
|---|---|---|
| Proofs complete | `gates/proofs_complete.py` (stages 2, 4a, 4b, 5 with a custom PCB, and all of them again at 9) | Each power rail, each regulator the design adds, each part that carries something and the copper of each rail over 0.5 A has a proof, each margin meets PROOF-2, each evidence file exists, each cross-check agrees (PROOF-3), and each proof used the numbers that stand in the spec now (PROOF-9) |
| FEA strength | `gates/fea_strength.py` (planned) | Each study in `mechanical.studies` solves and meets its proof's margin |
| SPICE | `gates/spice_sim.py` (planned) | Each deck in `electronics.simulations` runs and its measures fall in range |

## Your rules

<!-- Add your own proof rules here, e.g.
- **PROOF-U1.** Replaces PROOF-2: static strength ≥ 2.5 on yield for anything sold.
-->
