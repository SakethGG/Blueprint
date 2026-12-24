# Change the spec

**When:** you add, rename or remove a field in `design_spec.json`.

The spec is the contract between stages, so a field change touches the schema, every spec checked into the repo, the orchestrator's record of who writes the field, and the prompt that tells an agent to fill it. A rename or removal can break users' existing projects. Write a plan for those (see [`plans/`](../../plans/README.md)).

## Files

- `tests/test_gates.py` → `TestSpecSchema`
- `spec/design_spec.schema.json`
- `spec/design_spec.template.json`
- `examples/esp32-sensor-node/design/design_spec.json` (the reference build)
- `tests/fixtures/pcb_project/design/design_spec.json` (the custom-PCB fixture), and `examples/desk-timer/` / `presets/*/` if the field belongs to stages 1–2
- `orchestrator/pipeline.py` → the stage's `writes`, and `depends_on` of the stages that read it
- `prompts/agents.md` → the prompt of the stage that writes it

## Steps

1. **Decide which stage owns the field.** Exactly one stage writes it (or the `interfaces` section, which stage 2 writes and others change only by a change request). Write that down before anything else.

2. **Write the schema test first.** In `TestSpecSchema`, add a test that a bad value is caught at the right path:

   ```python
   def test_bad_<field>_fails(self):
       spec = example_spec()
       spec["architecture"]["<field>"] = "not a number"
       self.assertEqual(self.faults(spec), ["architecture.<field>"])
   ```

3. **Edit `spec/design_spec.schema.json`.** Objects use `"additionalProperties": false`, so a field missing from the schema fails every spec that has it. Use only the keywords [`gates/schema.py`](../../gates/schema.py) supports: `type`, `properties`, `required`, `additionalProperties`, `propertyNames`, `items`, `minItems`, `maxItems`, `enum`, `const`, `pattern`, `minimum`, `maximum`, `exclusiveMinimum`, `$ref`, `anyOf`, plus annotations like `description`. Any other keyword raises an error rather than being skipped. Add a `description` that says what the field means and its unit.

4. **Add it to `spec/design_spec.template.json`** with a value that fits its small example design. That's how an agent learns the field's shape: the brief shows each stage its own fields from the template. The example has to keep passing the gates that read the spec (`tests/test_skills.py` runs them), and its links go to `example.com` only. If only one electronics mode uses the field, add it to `NOT_USED` in [`orchestrator/brief.py`](../../orchestrator/brief.py).

5. **Fill it in the reference build** and any other spec in the repo that would now be incomplete. `test_template_example_and_fixture_pass` checks the template, the reference build and the PCB fixture.

6. **Update `orchestrator/pipeline.py`:**
   - Add the field's path to the owning stage's `writes`, or the contract check will fail that stage when it writes the field.
   - Add it to `depends_on` of every stage whose output would change if the field changed, so they go stale. Leave out fields that change without changing the design (statuses, notes).

7. **Tell the agent.** In the owning stage's prompt in [`prompts/agents.md`](../../prompts/agents.md), say what to put in the field and which rule it serves. If a later stage reads it, say so in that stage's prompt too.

8. **Gates and generators** that should read the field: follow [add-a-gate.md](add-a-gate.md) or [add-a-generator.md](add-a-generator.md).

## Renaming or removing a field

- Search every place that reads it: `grep -rn '"<field>"\|\.<field>\|\[.<field>.\]' gates generators orchestrator prompts rules spec tests examples presets`.
- Change them all in one commit, so no commit leaves the suite red.
- Say in the commit message that existing projects need the field renamed, and how.

## Check

```bash
python3 -m unittest tests.test_gates.TestSpecSchema -v
python3 -m gates.spec_schema --spec examples/esp32-sensor-node/design/design_spec.json
python3 -m unittest discover -s tests -t .
```

## Pitfalls

- Adding the field to the schema but not to the stage's `writes`. The schema test passes, but the stage fails its contract check the first time an agent fills the field.
- Making a field `required` that older projects don't have. Prefer optional, and let a gate return NOT CHECKED when it's missing.
- Changing a field under `interfaces` without thinking about change requests (R1): stages 4a–4c must not write it directly.
