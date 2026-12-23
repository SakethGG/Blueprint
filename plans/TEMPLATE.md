# Plan: <short name>

Status: proposed  <!-- proposed | approved | done | dropped -->
Date: <YYYY-MM-DD>
Asked for by: <who, and their request in their own words>

## Goal

<What the user or builder can do after this change that they can't do now. Two or three sentences.>

## Not in scope

- <What this change deliberately leaves out, so nobody adds it halfway through>

## How it works

<The design in plain words: which stages, spec fields, gates, generators and rules are involved, and how data moves between them. Name the real files and functions. Include any new spec fields with an example value.>

## Decisions

| Question | Choice | Why |
|---|---|---|
| <e.g. new gate or extend an existing one?> | <choice> | <reason> |

## Risks and open questions

- <Anything that could break existing projects, make a stage go stale, or needs the user to decide>

## Checklist

One line per commit, in order. Tests come before the code they test. Use the recipes in [`docs/dev-workflows/`](../docs/dev-workflows/README.md).

- [ ] Spec: <fields> in the schema, template and reference build
- [ ] Rules: <IDs> in `rules/<pack>.md`
- [ ] Tests: <test class>: passing case, faults <list>, NOT CHECKED case
- [ ] Code: <gate / generator / orchestrator change>
- [ ] Wiring: `workflows.yaml`, `pipeline.py`, `prompts/agents.md`
- [ ] Example: <what changes in examples/>
- [ ] Docs: <which READMEs>
- [ ] Full suite passes: `python3 -m unittest discover -s tests -t .`

## How we'll know it works

- <Commands to run and what they should print>

## What changed from the plan

<Filled in when the work is done.>
