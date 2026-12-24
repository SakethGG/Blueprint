# Add or change a design skill

**When:** an agent needs to know *how* to design something: a new subject for [`skills/`](../../skills/README.md), or a changed number in a skill that's there. A rule that's only about the finished part ("walls at least 1.2 mm") goes in a rule pack: see [add-a-rule.md](add-a-rule.md). Your own defaults go under the skill's **Your rules** and need none of this.

## Files

- `skills/<name>/SKILL.md`
- `workflows/workflows.yaml` → `design_skills`
- `skills/README.md`: the two tables and the count at the top
- `calc/` and `tests/test_calc.py`, if the skill has a formula an agent will use or a table a gate reads
- `gates/<name>.py` and the spec, if a gate should enforce it (see [add-a-gate.md](add-a-gate.md) and [change-the-spec.md](change-the-spec.md))

## Steps to add one

1. **Check that no skill covers it.** `grep -rln "<key words>" skills/`. A new section in an existing skill is better than two skills an agent has to choose between. Split a skill when an agent would open it for one half and read past the other.

2. **Decide who reads it and when.** For each stage: read it before starting (`first`), open it when the design has the thing (`if_needed`), or go through it before handing in (`last`). A `first` skill costs every project its reading time, so keep those few.

3. **Write `skills/<name>/SKILL.md`** in the shape of [`skills/bearings/SKILL.md`](../../skills/bearings/SKILL.md):

   ```markdown
   ---
   name: <name>
   description: How to <decide what>. Read at stage 4b whenever <the design has this>, and at stage 7 when <...>. Covers <...>.
   ---

   # <Name>: <the questions it answers>

   ## Design thinking      why these parts fail, in a few short paragraphs
   ## Rules                - **ABC-1. Short name.** The rule, with its number and unit.
   ## <The decisions>      in the order they're made, each with its table
   ## Worked example       real numbers, and the calculator command that gives them
   ## Record it            what goes in the spec, as JSON
   ## Common mistakes
   ## Sources              which numbers were read where, and which are Blueprint defaults
   ## Your rules
   ```

   - The description names exactly the stages from step 2. A test compares them.
   - Pick a new prefix of 2 to 5 capitals and number from 1. Never reuse or renumber an ID.
   - Give every number its unit and say where it's from: a document you read, a textbook value to confirm (PROOF-4), or a *Blueprint default*. Don't write a number from memory as if it had a source (R3).
   - Don't restate a hard rule or a pack rule with a different number. Link to it.
   - Say how to choose, then what size, how many and where. "Use adequate fasteners" helps nobody.

4. **List it in `workflows.yaml`** → `design_skills`: an entry in `list` (its rule prefix and one line on when a design needs it), and its name under the stages. A skill that only one electronics mode needs goes under `modes`.

5. **Update `skills/README.md`**: a row in the skill table with the same words as `when`, the "By stage" table, and the count.

6. **Put its sums in `calc/`** if an agent will have to calculate: [`calc/README.md`](../../calc/README.md#add-a-calculator) has the steps. A table that a gate reads lives in `calc/`, and `tests/test_skills.py` compares it with the one the skill prints.

7. **Enforce what can be enforced.** A number the spec holds can be checked by a gate, and an agent follows a checked rule every time. Tell the stage's prompt in `prompts/agents.md` only what the agent must *write*. The brief already lists the skill.

## Steps to change a number

1. Change it in `calc/` first if it's there. The test that compares the tables fails until the skill says the same.
2. Look for the same number in the rule packs, the other skills and the prompts: `grep -rn "<number or rule id>" rules skills prompts gates calc`.
3. Run the calculators the skill shows again and correct its worked example.
4. Run the reference build's stages. If a gate now fails there, the example changes in the same commit.

## Check

```bash
python3 -m unittest tests.test_skills tests.test_calc                                  # form, links, IDs, tables, commands
python3 -m orchestrator init projects/try-skill --preset esp32-sensor-node
python3 -m orchestrator approve --project projects/try-skill --note "trying a skill"
python3 -m orchestrator brief --project projects/try-skill --stage 4b --print | grep -A 40 "## Design skills"
python3 -m unittest discover -s tests -t .
```

## Pitfalls

- A relative path to a skill in a prompt or a rule pack. A headless agent starts in the project folder, where `skills/` doesn't exist. Name the skill, and let the brief give the path.
- Advice without a number. An agent can't apply "keep the bearing close to the load" the same way twice. "Overhang at most half the bearing spacing" it can.
- Two skills that give different numbers for the same thing, such as a clearance in `tolerances-and-fits` and another in `enclosures`. Keep it in one and link to it.
- A long skill in `first`. An agent that reads eight skills before it starts has less attention left for the design.
