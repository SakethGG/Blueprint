# Add a workflow option

**When:** Blueprint should support a new mechanical process (laser-cut sheet, sheet metal, moulding) or a new electronics mode. This is always big enough for a plan in [`plans/`](../../plans/README.md). This recipe is the skeleton of that plan's checklist.

[`workflows/README.md`](../../workflows/README.md#adding-an-option) has the short version. Here are the steps in full.

## Files

- `rules/<area>/<option>.md`, the new rule pack
- `workflows/workflows.yaml` → `choices` and a new entry under `mechanical_process` or `electronics_mode`
- `gates/common.py` → `MECH_PROCESSES` or `ELEC_MODES`
- `spec/design_spec.schema.json` → the `meta.workflow` enums (and `mechanical.parts[].process`, for a process)
- new gates in `gates/`, and tests
- `gates/workflow_fit.py`: what the builder needs to build this option
- `prompts/agents.md`: what changes for the stages that use it
- `README.md` (Workflows, Output package), `workflows/README.md`, `site/` if the site lists the options

## Steps

1. **Write the plan.** Include what each stage does differently, the outputs the option produces, the gates that prove them, the engine (text-to-cad already checks `--process sheet` and `--process molding`) and what the builder needs (`workflow_fit`).

2. **Write the rule pack** `rules/<area>/<option>.md`, in the shape of [`rules/mechanical/fdm.md`](../../rules/mechanical/fdm.md): what the option is good for, numbered rules with a new prefix, and an empty `## Your rules` section at the end.

3. **Tests first.** In `tests/test_gates.py` → `TestRunner`, assert that `gates_for` gives the new option's gates for a spec with the new `meta.workflow`. In `TestSpecSchema`, assert that the new value is accepted and a misspelt one is rejected. Add tests for each new gate ([add-a-gate.md](add-a-gate.md)) and for `workflow_fit` refusing a builder who can't build the option.

4. **Accept the value everywhere it is checked:** the `choices` options in `workflows.yaml`, the enum in `gates/common.py`, and the schema enums.

5. **Add the option's entry in `workflows.yaml`:** `label`, `lead_time_days`, `cost_note`, `engine` or `backend`, `rules`, `upstream` references (paths under `thirdparty/`), `gates` per stage, `outputs`, `sourcing`, and for a process `guide_hazards`. Copy the layout of an existing option in the same family. An electronics mode also gets its own entry under `design_skills` → `modes`, with the [design skills](../../skills/README.md) only it needs.

6. **Write the new gates**, then extend [`gates/workflow_fit.py`](../../gates/workflow_fit.py) and [`gates/package_complete.py`](../../gates/package_complete.py) if the option needs new builder capabilities or produces new outputs.

7. **Update the prompts.** In [`prompts/agents.md`](../../prompts/agents.md), the intake prompt must offer the option, and each affected stage must say what to do differently. Keep the option-specific detail in the rule pack. The prompt points to it.

8. **Docs:** the comparison tables in `workflows/README.md`, the README's Workflows and Output package sections, and `rules/README.md`'s tree.

## Check

```bash
python3 -m unittest discover -s tests -t .
python3 -m orchestrator init projects/try-<option> --idea "<a small device>" --mechanical <option>
python3 -m orchestrator brief --project projects/try-<option> --stage 4b --print   # the new pack and gates are in the brief
```

## Pitfalls

- Adding the value to `workflows.yaml` but not to `gates/common.py` or the schema: the spec then fails `spec_schema` or `requirements_testable` at stage 1.
- Forgetting `per_part_override`: a process can also be chosen per part (`mechanical.parts[].process`), so the gates must judge each part by its own process (`part_process` in `gates/common.py`).
- Pointing `upstream:` at a thirdparty path that the pinned version doesn't have. Check under `thirdparty/` after `scripts/setup_thirdparty.sh`.
