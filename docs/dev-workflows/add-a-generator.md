# Add a generator

**When:** a project file must always match the spec, such as a header of pin numbers, a CSV, a drawing or a document built from spec values. Agents run the generator instead of typing the numbers, and a gate proves the file is current.

## Files

- `tests/test_phaseN.py` or a new `tests/test_<area>.py`
- `generators/<name>.py`
- `gates/<name>.py`, the gate that checks it (three lines, using `gates.generated.check`)
- `workflows/workflows.yaml`
- `prompts/agents.md`, the prompt of the stage that should run it
- the reference build: run the generator and commit its output
- `gates/README.md` → Generators, and the gate table

## Steps

1. **Write the tests first.** In a class based on `tests.test_phase2.Project` (see `TestGenerators`):
   - `generate(spec)` returns the expected paths, and the content holds the spec's values (parse it where you can: `exec` for Python, `ElementTree` for SVG, `csv` for CSV).
   - The gate passes on the reference build, fails when the file is missing, and fails when the file is edited by hand or the spec changes.
   - `generate` raises `SpecError` when the field it needs is empty.

2. **Write `generators/<name>.py`.** Copy [`generators/pins_h.py`](../../generators/pins_h.py):

   ```python
   """Write <path>: <what it is, from which spec fields>."""
   from __future__ import annotations

   import sys

   from gates.common import SpecError
   from generators.common import Outputs, main

   NAME = "<name>"


   def generate(spec: dict) -> Outputs:
       data = ...
       if not data:
           raise SpecError("<field> is empty: nothing to generate")
       return {"<project-relative path>": "<content>"}


   if __name__ == "__main__":
       sys.exit(main(generate, NAME, __doc__))
   ```

   - `generate` is pure: no file reads, no clock, no randomness. The same spec always gives byte-identical output, or the gate reports the file as stale.
   - Put a "Generated: do not edit" line at the top of the file, with the command that remakes it, wherever the format allows comments.
   - `generators/common.py` gives the CLI `--spec`, `--project` and `--check` for free.

3. **Write the gate**, like [`gates/firmware_pins.py`](../../gates/firmware_pins.py):

   ```python
   def run(spec, project, args=None):
       return check(NAME, project, spec, generate, "<RULE-N>",
                    "python -m generators.<name> --spec design/design_spec.json")
   ```

   Then register it in `workflows.yaml` (see [add-a-gate.md](add-a-gate.md), step 5).

4. **Tell the stage agent** in [`prompts/agents.md`](../../prompts/agents.md) to run the generator after it changes the spec, and never to edit the output by hand.

5. **Update the reference build:**

   ```bash
   python3 -m generators.<name> --spec examples/esp32-sensor-node/design/design_spec.json
   ```

   and commit the files it writes.

6. **Docs:** add the command to the Generators list in [`gates/README.md`](../../gates/README.md#generators) and the gate to its table.

## Check

```bash
python3 -m generators.<name> --spec examples/esp32-sensor-node/design/design_spec.json --check   # exit 0
python3 -m unittest discover -s tests -t .
```

## Pitfalls

- Output that depends on dict order you didn't control, the date or the machine. Sort keys and leave timestamps out.
- A trailing newline that differs between the generator and a hand-saved file. Always end with `"\n"`.
- Writing outside the project folder. Paths in `Outputs` are relative to the project root.
