# Plan: check screws, bearings, regulators and buses, and hand agents the design skills

Status: approved
Date: 2026-12-24
Asked for by: the repo owner. In their words: "write a detailed skills.md files for designing hardware components [...] how to select fastners, bearings, where to put what how many to put what size to use [...] also update any featurs you thinks needs improvement and also imrpove the pipelkine where necessary", then "now do the same for electronics design as well" and "and pcb design"
Approved with: "add what ever necessary to make this more functional and useful and really really good". That covers everything below, including the R7 change, and room to add to it.

## Goal

The design skills in [`skills/`](../skills/README.md) are written, and the stage prompts point to them. There are 13 for mechanical design and 16 for electronics and PCB design. But nothing checks that an agent followed them. Today a design can pass stage 4b with a screw that's 2 mm too short, or one bearing on a rotating shaft. It can pass stage 4a with a regulator that overheats, two I²C devices on one address or, on a custom PCB, a boot pin held at the wrong level.

After this change the agent writes down each screwed joint, bearing, regulator and I²C bus in the spec, and three new gates check the arithmetic. A calculator, `python -m calc`, does the same sums while the agent designs, and prints the proof record. Every brief for a design stage lists the skills with paths that work from any folder.

## Not in scope

- FEA, SPICE, PCB power and EMC gates, the `power.md` and `emc.md` rule packs, and the engineering report. They stay in [the engineering-proofs plan](2026-12-23-engineering-proofs.md). Track widths, clearances, loop areas and ground planes are measured there, by `pcb_power_emc`.
- Measuring the CAD to prove that a hole really is where the spec says. The gates check the numbers in the spec. `fit_check` and `cad model interference` check the shape.
- Gates for snap fits, belts, gears, seals, sensor accuracy, motor drivers and battery life. The skills cover them, and proofs carry their numbers for now.
- The drone project. It stays where it is, waiting for its owner at stage 3.

## How it works

**1. Skills in the brief.** `workflows.yaml` gets `design_skills`: `list` names each skill with its rule prefix and when to open it, `stages` says which ones each stage reads first, when needed or last, and `modes` adds the ones for one electronics mode. `orchestrator/brief.py` prints a "Design skills" section with full paths for stages 2, 4a, 4b, 4c, 5, 6, 8 and 9, the way it prints upstream references. So a module build isn't offered the PCB skills. This matters because an agent run by the orchestrator starts inside the project folder, where `skills/...` doesn't exist. The tables in `rules/mechanical/common.md` and `rules/electronics/common.md` then go, so the list lives in one place.

**2. New optional spec fields,** written by stage 4b, which already owns `mechanical`:

```json
"joints": [{
  "id": "lid", "parts": ["case_top", "case_bottom"],
  "screw": "M3x8", "count": 4, "into": "heat_set_insert", "into_material": "PLA",
  "grip_mm": 2.5, "thread_length_mm": 5.7, "hole_depth_mm": 6.7,
  "edge_distance_mm": 4.0, "longest_span_mm": 80, "clamped_thickness_mm": 2.5,
  "duty": "retention", "vibration": false, "hardware": ["M3x8 screw", "M3 heat-set insert"]
}],
"bearings": [{
  "id": "arm_upper", "shaft": "arm", "designation": "608", "role": "locating",
  "radial_N": 40, "axial_N": 5, "rpm": 60, "life_h": 5000
}]
```

**3. One home for the numbers,** the `calc/` package. `calc/mechanical.py`, `calc/electrical.py` and `calc/mcu_pins.py` hold the tables the skills print and the formulas they teach. The gates import them, a test compares them with the skills' tables, and `python3 -m calc <name>` runs them from the command line, so an agent doesn't do the sums in its head:

```
python3 -m calc screw --size M3 --grip 2.5 --into heat_set_insert
python3 -m calc ldo --vin-max 5.25 --vout 3.3 --load 0.3 --theta-ja 184 --proof P-ELEC-5
```

`--proof` prints ready records for `spec.proofs`, with the inputs, the limit, the margin and the least margin PROOF-2 allows. Exit 0 means every check in it holds, 1 that one doesn't, 2 a usage error.

**4. Gate `joints` (stage 4b).** It fails when:

| Fault | Rule |
|---|---|
| The screw is too short for its engagement (at least 90% of an insert's length), or isn't a stock length | FAST-10, MECH-8 |
| The tip bottoms out in a blind hole | FAST-11 |
| The hole is too near an edge | FAST-6 |
| The span between screws is too long for the plate | FAST-9 |
| A vibrating joint has no locking | FAST-14 |
| A structural joint has no fastener proof in `proofs.4b` | PROOF-1 |
| More than two screw sizes, not counting sizes a bought part's holes set | MECH-8 |
| M4 to M8 with neither a proof nor a bought part that needs it | R7 |
| The joints use a different number of screws than `mechanical.hardware` lists | SRC-1 |

It's NOT CHECKED when `hardware` lists screws but `joints` is empty.

**5. Gate `bearings` (stage 4b).** It fails when a rotating shaft doesn't have exactly two bearings without a stated reason, or doesn't have exactly one that locates (BRG-1, BRG-3), when the calculated life is under `life_h`, when the static margin is too low, or when the speed is over the limit. It's NOT CHECKED for a bearing that isn't in the table and has no ratings given, and for a design that doesn't say whether anything rotates.

**6. New optional electronics fields,** written by stage 4a, which already owns `electronics`:

```json
"mcu_part": "ESP32-S3-WROOM-1",
"regulators": [{
  "id": "u2", "part": "AP2112K-3.3", "kind": "ldo", "rail": "3V3",
  "vin_min_V": 3.55, "vin_max_V": 4.2, "vin_abs_max_V": 6.5, "vout_V": 3.3,
  "dropout_V": 0.2, "i_avg_mA": 120, "theta_ja_C_W": 184, "ambient_C": 40, "tj_max_C": 150
}],
"i2c_buses": [{
  "id": "main", "speed_kHz": 400, "vdd_V": 3.3, "capacitance_pF": 90,
  "pullups_ohm": [4700, 10000], "devices": [{"ref": "bme", "address": "0x76"}]
}]
```

**7. Gate `electronics_values` (stage 4a, both modes).** It fails when:

| Fault | Rule |
|---|---|
| A linear regulator's lowest input is under its output plus dropout | PSU-3 |
| Its junction passes T<sub>j,max</sub> − 25 °C at the hottest ambient | PROOF-2 |
| Its highest input is over 80% of the absolute maximum | PSU-13, PROOF-2 |
| A regulator's `rail` isn't in the power budget | ELEC-2 |
| Two devices on one bus share an address | BUS-5 |
| The pull-ups in parallel are too strong for 3 mA, or too weak for the rise time | BUS-4 |
| On a custom PCB, a signal uses a flash pin, an output uses an input-only pin, or a boot pin is used with no reason in `interfaces.pin_notes` | ELEC-6 |

The pin tables for the ESP32 family and the Pico live in `calc/mcu_pins.py`. It's NOT CHECKED for an MCU that isn't in the table, for a value the datasheet should give and the spec doesn't, and for a pin map with I²C signals but no `i2c_buses`.

**8. Two gaps in stage gates that exist today.**

- `power_budget` runs at stage 4a only for module builds. It should run there for a custom PCB too, once the real parts are known.
- `wiring_complete` checks a wire's current but not its voltage drop. It already has the gauge, current and length. The supply's own pin gives the voltage (`v` on the `power_out` pin), so no new field is needed, and it can fail a run that loses over 2% there and back (WIRE-2, PROOF-2). Its default table also gets 20, 18, 16, 14 and 12 AWG from the wiring skill, which are NOT CHECKED today, and it compares each wire's current with 70% of its connector family's rating (WIRE-3).

**9. A test for the skills themselves,** `tests/test_skills.py`: each has a name and description, every link and cited rule ID exists, no ID is used twice, the tables match `calc`, and `workflows.yaml` and `skills/README.md` list every skill. A new recipe, `docs/dev-workflows/add-a-design-skill.md`, says how to add one.

## Decisions

| Question | Choice | Why |
|---|---|---|
| How many gates? | `joints`, `bearings` and `electronics_values` | The first two read different fields and cite different rules. The electronics checks all read `electronics` at one stage, so one file does |
| Regulator heat: gate or proof? | Both | The proof says why. The gate does the sum again from the spec's numbers, so a wrong one is caught |
| New fields required? | Optional in the schema, NOT CHECKED in the gate when screws exist without joints | Old specs stay valid, and missing evidence never passes (R14) |
| Skills inlined in briefs? | No, listed with a path | Together they're over 56 000 words. Most devices need about ten of them |
| Printed strength across layers (PROOF-2) | Leave it at 50% of the in-plane figure | Prusa's 2018 PLA sheet gives 38 MPa across layers against 51 in plane (74%). A separate interlayer-adhesion figure of 17 MPa (33%) is only known second-hand. With the 3.0 margin, 50% is a fair default. The materials skill tells agents to use the maker's own figure when there is one |

## Risks and open questions

- R7 allowed only M2, M2.5 and M3. That's right for small boxes and wrong for motors, brackets and drone frames, where M4 to M6 are normal. **Decided:** M2 to M3 stay the default, and M4 to M8 are allowed where a proof shows that M3 isn't enough or a bought part's own holes need it.
- Any project already past stage 4a or 4b has to describe its regulators, buses and joints the next time that stage is checked. The only project here is at stage 3.
- A module's own regulator often has no published thermal resistance. Then the gate says NOT CHECKED and a person confirms it, which adds a step for beginners. **Decided:** the gate judges only regulators the design adds, and leaves a module's own to `power_budget`.
- The gates check what the agent wrote down. A wrong edge distance in the spec passes. The review at stage 9 is the second line of defence.

## Checklist

One line per commit, in order. Tests come before the code they test.

- [x] Mechanical design skills, and pointers in the prompts and packs (no code)
- [x] Electronics and PCB design skills, and pointers in the prompts and packs (no code)
- [x] Tests, then code: the `calc` package (tables, formulas, 30 calculators, proof records)
- [x] `tests/test_skills.py`, and the microcontrollers skill's pin tables for more chips
- [x] Spec: `mechanical.joints` and `mechanical.bearings` in the schema, template and reference build
- [x] Spec: `electronics.mcu_part`, `electronics.mcu_pins`, `electronics.regulators` and `electronics.i2c_buses`, in the same three places
- [x] Rules: R7 as decided, and every rule that repeats it
- [x] Tests, then code: gate `joints` (passing case, each fault above, NOT CHECKED)
- [x] Tests, then code: gate `bearings` (passing case, each fault above, NOT CHECKED)
- [x] Tests, then code: gate `electronics_values` (passing case, each fault above, NOT CHECKED)
- [x] Tests, then code: voltage drop, thicker wires and connector current in `wiring_complete`
- [x] Tests, then code: `design_skills` in `workflows.yaml` and the brief's "Design skills" section
- [x] Wiring: `workflows.yaml` stages 4a (both modes, with `power_budget` for a custom PCB) and 4b, stage prompts 4a, 4b, 4c and 5
- [x] Example: reference build's insert holes 6.0 → 6.7 mm, its display bus at 100 kHz, with new exports from `cad` and a new firmware build
- [x] Default model for headless runs: `claude-opus-5-5` → `claude-opus-5-6`
- [x] Recipe: `docs/dev-workflows/add-a-design-skill.md`
- [x] Docs: gates README, calc README, rules README, skills README, orchestrator README, README, AGENTS.md
- [x] A motorised sample project taken through the spec-only gates of 2, 4a, 4b and 5, outside the repo
- [x] A battery sample project on a custom PCB taken through the spec-only gates of 2, 4a and 5, outside the repo
- [x] From the sample projects: `load` on each part, and the `proofs` gate at stages 4a, 4b, 5 (custom PCB) and 9
- [x] Full suite passes: `python3 -m unittest discover -s tests -t .`

## How we'll know it works

- The reference build passes all three new gates, and each planted fault fails with the rule ID in the table.
- `python3 -m orchestrator brief --project <p> --stage 4b --print` lists the mechanical skills with full paths, and `--stage 4a` the electronics ones.
- `python3 -m gates.joints --spec examples/esp32-sensor-node/design/design_spec.json` prints PASSED.

## What changed from the plan

**Found by building the sample project,** a motorised photo turntable with a stepper, a belt, two bearings and a buck module. It passes every gate that reads only the spec at stages 2, 4a, 4b and 5. It was never drawn or sourced, so the gates that need CAD or live listings still fail on it.

- `calc` grew from 20 to 30 calculators. This sample needed `stepper` (current limit, back EMF, and what it pulls in a jam), `rail` (a power rail with its converter's losses), a screw you already own (`screw --bought`), a motor's shaft limit (`belt --shaft-limit`), ribs (`beam --ribs`) and a printed shaft (`shaft --material`).
- A bought part's own threaded holes are often too shallow for 1.5 × D of thread, as on a common NEMA 17 motor. There 1 × D is enough, with the proof on that thread (FAST-10, PROOF-2).
- `wiring_complete` also checks that every net is one piece, that grounds meet on a board, that each wire carries its loads' peak current, and that a pin takes one plug (WIRE-13, with `from_end`, `to_end` and `count`).
- The wiring diagram drew wires over each other. Its layout is new: each wire has its own line, and its number at both ends.
- The template's example design contradicted itself. It's now one small design that passes its own gates, and each brief shows the stage its own fields from it.

**Found by a second sample,** a battery plant waterer on a custom PCB: an ESP32-C3, a linear regulator, a boost converter for its 5 V pump, and a charger. It passes every gate that reads only the spec at stages 2, 4a and 5. It has no schematic or board, because the KiCad here is 7.0.8 and the pipeline needs 9 or 10.

- A battery charger had no place in the spec. Listed as a regulator, it was judged as the supply of the rail its cell feeds. It's now kind `charger`, with its cell. The gate checks the charge current against the cell (PSU-14), the heat on an empty cell and the input. `calc charger` does the same sums. A design that charges a lithium cell and lists no charger is NOT CHECKED.
- What a converter draws from the rail above is worked out again with the part that was chosen (ELEC-2). A boost on an emptying cell draws about twice the current it gives.
- A switching regulator had no way to prove its heat: `calc junction`.
- A battery's run time is proved on its own rail. The gate took that for a wrong power margin.
- A rail described as "3.3 V LDO from the battery" counted as coming from outside, because of the word "battery", so a regulator nobody listed passed the `electronics_values` gate. The gate now looks for the regulator in a rail's `source` first, in both electronics modes, and asks when the words don't tell.

**The `proofs` gate does more,** because a part that breaks and a track that burns were still nobody's job:

- Each entry of `mechanical.parts` says in `load` what it carries, or `none`. One that carries something needs a proof at stage 4b.
- Each regulator's heat is proved at 4a, and at 5 the copper of each rail that peaks at 0.5 A or more on a custom PCB. Stage 9 judges every proof again.
- A proof whose inputs no longer match the spec is stale (PROOF-9), and an id names one proof.

**Different from what the plan says:**

- The pin checks (ELEC-6) run in both electronics modes, not only on a custom PCB. A dev board's boot pins fail the same way.
- A regulator that's a ready-made module needs no thermal resistance. Its maker rarely publishes one, and stage 2 already proved its rail.
- `bearings` also judges plain bushings, by pressure and speed (BRG-15), and a design that says it has no bearings passes with an empty list.
- Track widths first came from IPC-2221's formula, which is out of date: it lets an outer track carry too much, and an inner one only half of what it can. They now come from IPC-2152, by Brooks and Adam's fit to its curves.
- The power skill first said to plan on 200–250 mA for an MCP73831 charger in SOT-23-5. Its datasheet rates the junction to 125 °C, not 150, so on a hot day that's 165 mA with a large copper area and 93 without.

**Bugs fixed on the way:** `concept_docs` crashed on a block diagram with a link that runs upwards. The fit check compared a module's own boxes with each other. A malformed spec field gave a traceback instead of its name. The brief's self-check left out a gate's own arguments.

**Changed in the reference build:** deeper insert holes (6.7 mm), a lip that locates the lid, thicker plastic round the end screws, display wires soldered on instead of two plugs on one pin, and the display bus at 100 kHz. Its guide has one more step (S3b), so three expected counts in `tests/test_phase4.py` went from 17 to 18.

**Left alone:** the concept page's block diagram cuts off long link labels. Changing its layout would make the drone project's waiting concept out of date.
