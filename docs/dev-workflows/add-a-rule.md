# Add a rule

**When:** a design rule should go into a rule pack: Blueprint's own default rules, not a user's own (those go under each pack's **Your rules** section, as [`rules/README.md`](../../rules/README.md) explains).

## Files

- `rules/<area>/<pack>.md`
- the gate that enforces the rule, if one can (see [add-a-gate.md](add-a-gate.md))
- `prompts/agents.md`, only if a stage must do something new to follow it
- `skills/<name>/SKILL.md` and its table in `calc/`, if a [design skill](../../skills/README.md) covers the same subject (see [add-a-design-skill.md](add-a-design-skill.md))

## Steps

1. **Check it isn't there already.** `grep -rn "<key words>" rules/ skills/ prompts/master_prompt.md`. The hard rules R1–R17 in the master prompt beat any pack rule, so don't restate one.

2. **Pick the pack and the ID.** Packs are listed in [`rules/README.md`](../../rules/README.md): `common.md` for every workflow, or the option's own pack (`fdm.md`, `modules.md`...). Take the next free number in the pack's prefix (`ELEC-8` after `ELEC-7`). Never renumber or reuse an ID: gates, specs and logs cite them.

3. **Write it** in the pack's `## Rules` list, in the same form as the rules around it:

   ```markdown
   - **ELEC-8. <Short name>.** <The rule, in one or two sentences, with the number and unit wherever it has one.>
   ```

   A rule a gate can check needs a number ("at least 30% margin", "within 0.1 mm"). A rule only a person or the agent can judge says what evidence to record.

4. **Enforce it where you can.** If a gate can check it, write a planted-fault test for it, then add the check to an existing gate of that stage (when it reads the same fields) or a new gate. Findings cite the new ID.

5. **Make sure the stage gets the pack.** `workflows.yaml` lists each option's packs, and `pipeline.py` → `packs` says which pack families each stage receives. A new pack file must be added to both lists, or no agent will see it.

## Check

```bash
python3 -m orchestrator brief --project <a test project> --stage <S> --print | grep "ELEC-8"   # the rule reaches the brief
python3 -m unittest discover -s tests -t .
```

## Pitfalls

- A rule without a number, such as "keep enough margin", which neither an agent nor a gate can apply the same way twice.
- A rule that contradicts a rule in another pack the same stage gets. The earlier source wins (hard rules, then packs, then design skills, then upstream references), but the agent shouldn't have to resolve it.
