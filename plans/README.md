# Plans

A plan is written before a big change is coded. The agent (or a person) drafts it, the user reads it and says yes, and only then does the code start. The plan stays here as the record of why the change was made the way it was.

## When to write one

Write a plan when a change:

- touches more than one area: the schema and a gate and a prompt, say
- adds or changes a stage, a workflow option, or a stage's `writes` / `depends_on` in [`orchestrator/pipeline.py`](../orchestrator/pipeline.py)
- adds a dependency or an external tool
- will take more than a handful of commits

A bug fix, a new test, a doc fix or a single rule doesn't need one.

## How

1. Copy [`TEMPLATE.md`](TEMPLATE.md) to `plans/<YYYY-MM-DD>-<short-name>.md`, for example `plans/2026-12-23-laser-cut-option.md`.
2. Fill it in after reading the code it touches. Name real files and functions, not guesses. Use the recipes in [`docs/dev-workflows/`](../docs/dev-workflows/README.md) for the steps they cover.
3. Set `Status: proposed` and show it to the user. Change it to `approved` once they say yes.
4. Work through the checklist in order, ticking items as they land. Tests come before the code they test.
5. When it's merged, set `Status: done` and note anything that turned out differently under **What changed from the plan**.

## The usual order for a feature

Blueprint's past phases were each built in this order, one commit per step. A plan's checklist usually follows it:

1. Spec fields: schema, template, reference build
2. Rule pack: the new rule IDs
3. Tests for the new gates and generators (passing case, planted faults, NOT CHECKED)
4. The gates and generators
5. Wiring: `workflows.yaml`, `pipeline.py`, the stage prompt in `prompts/agents.md`
6. Example or reference build updated so it passes
7. Docs: the gates README, the README, the orchestrator README, the roadmap
