# Blueprint: instructions for coding agents

You are a coding agent (Claude Code, Codex, Gemini CLI, Cursor, Aider or similar) working in the Blueprint repository for a user who wants to design a device. **Blueprint does not run a model.** It is a playbook: stage prompts, rule packs, a shared spec and gate scripts. You do the design work. The `orchestrator` command line tells you which stage is next, gives you its brief, and checks your work with real tools.

Nothing here talks to a Blueprint server. The project stays in the user's folder, and your provider bills the user for your usage.

**Which job are you doing?**

- **Designing a device** with the pipeline (the user has an idea): read Part 1, which starts below.
- **Changing Blueprint itself** (a gate, generator, rule pack, stage, the orchestrator, the site): read [Part 2](#part-2-changing-blueprint-itself).

# Part 1: designing a device

## Setup (once)

```bash
python3 -m pip install pyyaml                 # the orchestrator and gates need only this
scripts/setup_thirdparty.sh                   # text-to-cad and KiCAD-MCP-Server, pinned, into thirdparty/
```

The tools each stage needs (the `cad` CLI, PlatformIO's `pio`, KiCad with KiCAD-MCP-Server for custom PCBs) are described in [`integrations/`](integrations/). If a tool a stage needs is missing, tell the user what to install. Do not skip the gate.

## Start a project

Ask the user for their idea in plain words, then:

```bash
python3 -m orchestrator init projects/<name> --idea "<the user's idea, in their words>"
#   --mechanical fdm|cnc   --electronics modules|custom_pcb   (defaults: fdm + modules)
#   or: --preset esp32-sensor-node   to start from the fixed reference architecture
```

`projects/` is gitignored, so the user's designs stay local.

## The loop

Run from the repo root. Repeat until `status` says every stage passed or a person is needed:

1. `python3 -m orchestrator status --project projects/<name>` shows what can move next.
2. `python3 -m orchestrator brief --project projects/<name> --stage <S> --print` prints the stage's brief: its role, the hard rules, the rule packs for this workflow, the spec, the gates, and on a retry, what failed. **The brief is your instructions for that stage.** Follow it fully.
3. Do the work in the project folder. Write only the spec fields and files your stage owns.
4. When the brief lists gates you run yourself (`cad`, `pio`, KiCAD-MCP-Server tools), save each tool's full output under `logs/` and record its exit code in `design/external/<S>.json`, as the brief shows.
5. `python3 -m orchestrator check --project projects/<name> --stage <S>`. Exit 0 means it passed. 1 means it failed: brief again and fix only what the log names. 3 means not proven yet: hand in the missing result.

After 3 failed checks the stage goes to `needs_user`. Stop there.

On a long project, a fresh session per stage works well. Everything lives on disk, so any session (or a different agent) can pick up from `status`.

## Stop and hand over to the user

These are the user's decisions. Ask in chat, then run the command with **the user's own words**. Never use your own guess.

| When | What you do | Command you run after they answer |
|---|---|---|
| Intake asked questions (stage 1) | Show each question with its recommendation | `answer Q1 "<their answer>"`. Use `--accept-recommended` only if they say so |
| Stage 3: concept approval | Ask them to read `design/concept.md` (or `concept.html`) | `approve --note "<what they said>"` or `change --note "<what they want>"` |
| A change request is open | Explain it and which stage it reopens | `cr accept N --note ...` or `cr reject N --note ...` |
| A gate is NOT CHECKED and needs eyes (live listings, a measurement) | Say exactly what to check | `confirm --stage S --gate G --note "<what they checked>"`, only if they did check it |
| A stage is `needs_user` | Show the failing log and two options | `reset --stage S`, only if they ask |
| They want CNC or a custom PCB instead | Say which stages will run again | `set-workflow --mechanical ... --electronics ...` |

## Never

- Never mark a stage done, or say a check passed, unless `check` printed PASSED. The tool decides. You don't.
- Never edit `design/run_state.json` or `design/gate_log.json`, and never change `gates/` to make a check pass.
- Never change a field in the spec's `interfaces` section from another stage. File a change request.
- Never invent a part number or a link. Look it up live.
- Never edit anything under `thirdparty/`.
- No mains-voltage designs.

## Where things are

| Path | What it holds |
|---|---|
| [`prompts/master_prompt.md`](prompts/master_prompt.md) | Project description and the hard rules R1–R17 (included in every brief) |
| [`prompts/agents.md`](prompts/agents.md) | One prompt per stage (included in its brief) |
| [`workflows/workflows.yaml`](workflows/workflows.yaml) | For each workflow option: the rule packs, design skills, tools and gates for each stage |
| [`rules/`](rules/README.md) | Design rule packs. Cite rule IDs in the spec |
| [`skills/`](skills/README.md) | How to design hardware and electronics: loads, layout, fasteners, bearings, fits, power, schematics, PCB layout and more. Read the ones your stage's brief names |
| [`calc/`](calc/README.md) | The sums: `python3 -m calc` lists the calculators. Run one before you pick a screw, bearing, beam, regulator or wire size |
| [`spec/`](spec/) | The `design_spec.json` template and schema |
| [`examples/esp32-sensor-node`](examples/esp32-sensor-node/README.md) | A finished reference build to compare against (printed case, off-the-shelf modules) |
| [`examples/photo-turntable`](examples/photo-turntable/README.md) | A full design with moving parts and its own board (printed case, custom PCB) |
| [`orchestrator/README.md`](orchestrator/README.md) | Every command and status, in detail |

# Part 2: changing Blueprint itself

This part is for work on the repository: gates, generators, the orchestrator, rule packs, prompts, the schema, examples, docs and the site. Part 1's rules still apply to anything that touches a project.

## How work is done here

1. **Plan big changes first.** Anything that touches more than one area (schema + gate + prompt, a new stage, a new workflow option) or more than a handful of files starts as a plan in [`plans/`](plans/README.md), copied from [`plans/TEMPLATE.md`](plans/TEMPLATE.md). Show it to the user and get a yes before writing code. A small fix needs no plan.
2. **Follow the recipe when one exists.** Repeated integrations (add a gate, add a generator, change the spec, add a rule, add a design skill, add a workflow option) are written down step by step in [`docs/dev-workflows/`](docs/dev-workflows/README.md). Follow the recipe rather than working it out again. If you do something repeated that has no recipe, write one when you finish.
3. **Tests first.** Write the failing test before the code (see [Testing](#testing)). Run it, see it fail for the right reason, then make it pass.
4. **Finish clean.** The full suite passes, the docs that describe what you changed are updated (see [Keep docs in step](#keep-docs-in-step)), and the plan's checklist is ticked.

## Dos

- Keep gates on Python's standard library (3.10+). PyYAML is allowed only in the runner and the orchestrator, and `jsonschema` only in tests.
- Give every finding a rule ID (`ELEC-2`, `MOD-6`, `R14`) so the repair agent knows which rule to read.
- Return NOT CHECKED (`r.unverified(...)`, exit 3) whenever something can't be judged, including when a gate had nothing to judge (`r.checked == 0`).
- Make files that must match the spec with a generator in `generators/`, and have the gate call the generator's `--check` rather than parse the file again.
- Keep `workflows/workflows.yaml` the single place that says which rules, design skills, tools and gates a stage gets. Prompts and code read it. They don't copy it.
- Keep a design table or formula in `calc/` only. Gates and calculators import it, and a test compares it with the skill that prints it.
- Keep the reference build ([`examples/esp32-sensor-node`](examples/esp32-sensor-node/)) passing every spec gate. When you add a spec field or a gate, update it in the same change.
- Run commands from the repo root, as `python3 -m gates.<name>`, `python3 -m generators.<name>` and `python3 -m orchestrator ...`.
- Write commit messages as one short imperative line that says what changed for the user ("Add the feasibility gate for the architect"), with one change per commit.

## Don'ts

- Don't let a gate pass on missing evidence, an unreachable tool or an empty input. That is NOT CHECKED, never PASSED (R14).
- Don't weaken, skip or delete a test to make a change pass. If the test is wrong, say so to the user and fix the test in its own commit.
- Don't add a dependency to the gates or the orchestrator without asking the user. `requirements-dev.txt` lists everything there is.
- Don't edit anything under `thirdparty/`. Pin a new upstream version in [`scripts/setup_thirdparty.sh`](scripts/setup_thirdparty.sh) instead.
- Don't hard-code a stage's gates, rule packs or tools in Python or in a prompt. They belong in `workflows.yaml`.
- Don't change a stage's `writes` or `depends_on` in [`orchestrator/pipeline.py`](orchestrator/pipeline.py) without a plan. It changes the interfaces contract and which stages go stale.
- Don't commit anything under `projects/`, `logs/`, `.pio/` or a project's run records (see `.gitignore`).
- Don't add mains-voltage, weapon or medical-diagnostic support (R9).

## Coding style

Match the code around you. In short:

- Start every module with `from __future__ import annotations` and a docstring that says what the file does and, for a gate, which stage it serves and when it passes. The gate's `--help` text comes from the docstring's first paragraph.
- Use type hints on public functions, `pathlib.Path` for paths, and `dataclass` for records. Imports go stdlib first, then `gates.*` / `generators.*` / `orchestrator.*`.
- Keep lines to about 120 characters.
- Keep each gate in one file with `NAME = "<gate>"`, `run(spec, project, args) -> GateResult`, an optional `_args(parser)`, and `sys.exit(main(run, NAME, __doc__, _args))`. Shared code goes in [`gates/common.py`](gates/common.py), not copied between gates.
- Keep each calculator to one function in [`calc/calculators.py`](calc/calculators.py): keyword arguments with their unit in the name, and a `Result` with numbers and checks. [`calc/README.md`](calc/README.md#add-a-calculator) has the steps.
- Keep each generator to `generate(spec) -> {project-relative path: content}`, with no side effects. [`generators/common.py`](generators/common.py) handles writing and `--check`.
- Name things plainly and comment why, not what. Messages say what is wrong and what number would fix it ("peak 410 mA against 500 mA is 22% margin, under 30% (needs 533 mA)").
- Write docs and messages in plain English: short sentences, no hype, numbers with units.

## Testing

```bash
python3 -m pip install -r requirements-dev.txt     # pyyaml, plus jsonschema for the schema cross-check
python3 -m unittest discover -s tests -t .          # the whole suite, about 20 s, no network or real tools needed
python3 -m unittest tests.test_gates.TestPowerBudget -v   # one class while you work
BLUEPRINT_REAL_TOOLS=1 python3 -m unittest tests.test_phase2   # also runs real cad and pio on the reference build
```

CI runs the suite on every push and pull request ([`.github/workflows/tests.yml`](.github/workflows/tests.yml)).

**The pattern for a gate test:** run the gate on a design that should pass (the reference build or a fixture) and assert PASSED. Then, for each fault the gate exists to catch, deep-copy the spec, plant that one fault, and assert FAILED with the expected rule ID. Add one test for the NOT CHECKED path: missing input, or a tool that isn't there. Tests that need project files copy the reference build into a temp folder (`tests.test_phase2.Project`) and use the fake `cad` and `pio` there. They never touch the network or the real tools.

**Test-driven development:** for a new gate or behaviour, write the tests first: the passing case, every planted fault and the NOT CHECKED case. Use the strongest model available for this step, since good fault cases are the hard part. Then write the code until they pass, without changing the tests to fit the code. Put new tests in the test file for the area (`test_gates.py` for spec-only gates, `test_design_gates.py` for joints, bearings and electronics values, `test_calc.py` for calculators, `test_skills.py` for the skills, `test_orchestrator.py` for the orchestrator, `test_phaseN.py` for the gates and generators of that phase), or a new `test_<area>.py`.

## Keep docs in step

| When you change... | ...also update |
|---|---|
| A gate | The table in [`gates/README.md`](gates/README.md), and the README's [Verification gates](README.md#verification-gates) if the stage list changes |
| A generator | The list in [`gates/README.md`](gates/README.md#generators) |
| A spec field | [`spec/design_spec.schema.json`](spec/design_spec.schema.json), [`spec/design_spec.template.json`](spec/design_spec.template.json), the reference build's spec, and the stage prompt in [`prompts/agents.md`](prompts/agents.md) that writes it |
| A rule | Its pack in [`rules/`](rules/README.md). Cite the new ID in the gate that enforces it. If a [design skill](skills/README.md) or a table in [`calc/`](calc/README.md) has the same number, change it too |
| A design skill | [`workflows/workflows.yaml`](workflows/workflows.yaml) → `design_skills`, the tables in [`skills/README.md`](skills/README.md), and the matching table in [`calc/`](calc/README.md) |
| A calculator | The table in [`calc/README.md`](calc/README.md) and the skill that shows its command |
| A command or status | [`orchestrator/README.md`](orchestrator/README.md), and Part 1 of this file if agents use it |
| The repository layout | The [Repository layout](README.md#repository-layout) block in the README |
