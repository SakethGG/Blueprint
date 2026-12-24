# Add a gate

**When:** a stage needs a new pass/fail check.

There are two kinds:

- **Script gates** live in `gates/` and judge the spec and project files. Most gates are this kind.
- **External gates** are tools the stage agent runs (`cad model dfm`, KiCAD-MCP-Server's `run_drc`). The agent hands in the exit code and output. Only `workflows.yaml` and the stage prompt change; skip to [External gates](#external-gates).

If the gate's job is "this file matches the spec", write a generator and a three-line gate instead: see [add-a-generator.md](add-a-generator.md).

## Files

- `tests/test_gates.py` (spec-only gate) or `tests/test_phaseN.py` / a new `tests/test_<area>.py` (needs project files or tools)
- `gates/<name>.py`
- `workflows/workflows.yaml`
- `rules/<area>/<pack>.md`, if the rule it enforces is new (see [add-a-rule.md](add-a-rule.md))
- `gates/run.py`, only if the gate opens URLs (`OFFLINE_GATES`)
- `gates/README.md`, and `README.md` → Verification gates

## Steps

1. **Pick the rule.** Every finding names a rule ID. Find the rule the gate enforces in `rules/`, or add it first.

2. **Write the tests first.** Following the pattern in `tests/test_gates.py`:

   ```python
   class TestMyGate(unittest.TestCase):
       def test_reference_build_passes(self):
           self.assertEqual(run(my_gate, example_spec()).status, PASS)

       def test_<fault>_fails(self):
           spec = copy.deepcopy(example_spec())
           spec["architecture"]["power_budget"][0]["capacity_mA"] = 100   # plant ONE fault
           result = run(my_gate, spec)
           self.assertEqual(result.status, FAIL)
           self.assertIn("ELEC-2", rules(result))

       def test_nothing_to_judge_is_not_checked(self):
           spec = copy.deepcopy(example_spec())
           spec["architecture"]["power_budget"] = []
           self.assertEqual(run(my_gate, spec).status, UNDECIDED)
   ```

   Write one fault test for every way the design can be wrong that the gate exists to catch. If the gate reads project files, base the class on `tests.test_phase2.Project`, which copies the reference build to a temp folder and puts fake `cad` and `pio` on hand. Run the tests and watch them fail.

3. **Write `gates/<name>.py`.** Copy the shape of [`gates/power_budget.py`](../../gates/power_budget.py):

   ```python
   """Stage <S> gate: <one line on what it checks>.

   <When it passes, which spec fields it reads, defaults.>
   """
   from __future__ import annotations

   import argparse
   import sys
   from pathlib import Path

   from gates.common import GateResult, main

   NAME = "<name>"


   def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
       r = GateResult(NAME)
       items = ...                      # read what you judge
       if not items:
           r.unverified("RULE-N", "<field> is empty: nothing to judge")
           return r
       for item in items:
           r.checked += 1               # count every item you actually judged
           if bad:
               r.error("RULE-N", "<what is wrong> (<the number that would fix it>)", "<where>")
       return r


   if __name__ == "__main__":
       sys.exit(main(run, NAME, __doc__))
   ```

   - `r.error` fails the gate, `r.warn` and `r.info` don't, and `r.unverified` makes it NOT CHECKED.
   - Zero `checked` means NOT CHECKED. Don't increment `checked` for items you skipped.
   - Raise `SpecError` from `gates.common` for an unreadable spec (exit 2).
   - Options go in `_args(parser)`, passed as `main(run, NAME, __doc__, _args)`. Read them with `getattr(args, "x", None)` so tests can pass a bare `Namespace`.
   - Standard library only. Shared helpers (`pin_map`, `workflow`, `part_process`, the pin kinds) are in `gates/common.py`.
   - Design tables and formulas (screws, bearings, wire, regulators) are in [`calc/`](../../calc/README.md). Import them: a gate that has its own copy will drift from the skill and the calculator.
   - A gate that runs `cad` uses the helpers in [`gates/cad.py`](../../gates/cad.py), and one that runs `pio` follows [`gates/firmware_build.py`](../../gates/firmware_build.py). Both return NOT CHECKED when the tool is missing.
   - A gate that opens URLs takes `--offline` and is added to `OFFLINE_GATES` in `gates/run.py`.

4. **Run it on the reference build.**

   ```bash
   python3 -m gates.<name> --spec examples/esp32-sensor-node/design/design_spec.json
   ```

5. **Register it in `workflows/workflows.yaml`** under the right section:

   | The gate applies to | Put it under |
   |---|---|
   | every workflow | `shared: → <stage>: → gates:` |
   | one mechanical process | `mechanical_process: → <fdm\|cnc>: → gates: → <stage>:` |
   | one electronics mode | `electronics_mode: → <modules\|custom_pcb>: → stages: → <stage>: → gates:` |

   ```yaml
   - id: <short_id>
     script: gates/<name>.py
     pass: <one line on when it passes, with the rule ID>
   ```

   `TestWorkflowsFile` fails if the script path doesn't exist.

6. **Tell the stage agent.** If the agent must do something new for the gate to pass, say so in its stage prompt in [`prompts/agents.md`](../../prompts/agents.md).

7. **Update the docs:** add a row to the table in [`gates/README.md`](../../gates/README.md), and to the README's Verification gates section if it lists that stage's gates.

## External gates

For a tool the agent runs, add an entry with `run:` (a `cad` command or another CLI) or `tool:` (a KiCAD-MCP-Server tool) in place of `script:`, plus `optional: true` if the stage can pass without it. The brief then tells the agent to save the output under `logs/` and record the exit code in `design/external/<S>.json`. A required external gate with no result leaves the stage NOT CHECKED. Add a test in `tests/test_orchestrator.py` that the stage stays unproven without the result and passes with it.

## Check

```bash
python3 -m unittest discover -s tests -t .
python3 -m gates.run --spec examples/esp32-sensor-node/design/design_spec.json --stage <S> --offline
```

## Pitfalls

- A gate that returns PASSED on an empty list. That's the most common bug, and the NOT CHECKED test exists to catch it.
- Testing the fault on the shared spec without `copy.deepcopy`, which leaks the fault into later tests.
- Forgetting the reference build: if the new gate fails on it, fix the example in the same change, not the gate.
