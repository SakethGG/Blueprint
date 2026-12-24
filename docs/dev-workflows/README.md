# Development workflows

Step-by-step recipes for the changes that come up again and again in Blueprint. A coding agent working on the repository follows the recipe instead of working the steps out again. A person can follow them too.

These are about **changing Blueprint**. The design workflow options a project picks (FDM or CNC, modules or custom PCB) are in [`workflows/`](../../workflows/README.md), which is a different thing.

| Recipe | Use it when |
|---|---|
| [add-a-gate.md](add-a-gate.md) | A stage needs a new pass/fail check, either a script in `gates/` or a tool the agent runs |
| [add-a-generator.md](add-a-generator.md) | A project file must always match the spec (a header, a CSV, a drawing) |
| [change-the-spec.md](change-the-spec.md) | You add, rename or remove a field in `design_spec.json` |
| [add-a-rule.md](add-a-rule.md) | A design rule goes into a rule pack, with or without a gate to enforce it |
| [add-a-design-skill.md](add-a-design-skill.md) | An agent should learn how to design something new, or a number in a skill changes |
| [add-a-workflow-option.md](add-a-workflow-option.md) | A new mechanical process (laser-cut, sheet metal) or electronics mode |

A change bigger than one recipe (a new stage, several gates and fields at once) starts with a plan in [`plans/`](../../plans/README.md). The plan's checklist then points at these recipes.

## Every recipe ends the same way

```bash
python3 -m unittest discover -s tests -t .                                  # the whole suite passes
python3 -m gates.run --spec examples/esp32-sensor-node/design/design_spec.json --stage <S> --offline
```

and the docs listed under "Keep docs in step" in [`AGENTS.md`](../../AGENTS.md#keep-docs-in-step) are updated.

## Writing a new recipe

When you finish something repeated that has no recipe here, write one. An agent can draft it from the commits it just made (`git log -p`). Keep the same shape:

1. **When** to use it, in one line.
2. **Files** it touches, as a list of paths.
3. **Steps** in order, numbered. Tests come before code. Each step names the file and says what goes in it, with a short snippet when the shape matters.
4. **Check**: the commands that prove it worked.
5. **Pitfalls**: what went wrong before.

Add it to the table above.
