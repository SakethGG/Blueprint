# Orchestrator

The orchestrator runs Blueprint's stages in order. It contains no model: the design work is done by your own coding agent (Claude Code, Codex, Gemini CLI, Cursor, ...) or by you. For each stage it writes the agent's brief, checks the stage with its gates, routes failures back with the tool output, and stops when a person is needed. It doesn't design anything, and it never takes an agent's word that a stage is done (R14): a stage passes only when its gates pass.

It reads [`workflows/workflows.yaml`](../workflows/workflows.yaml) for each stage's rule packs, design skills, references, KiCAD-MCP-Server setup and gates, and [`prompts/`](../prompts) for the master and stage prompts.

## Ways to run it

**With your own coding agent (recommended).** Open the agent in the repo root and give it your idea. It follows [`AGENTS.md`](../AGENTS.md), which Codex, Cursor and others read on their own and Claude Code reads through `CLAUDE.md`: it runs the loop below itself and stops at every decision that is yours. It can start a fresh session for each stage, since all the state is on disk.

**By hand** (needs PyYAML only). The loop the agent runs:

```bash
python -m orchestrator init projects/weather-node --idea "A desk display for temperature, humidity and pressure"
python -m orchestrator status --project projects/weather-node
python -m orchestrator brief  --project projects/weather-node --stage 1     # writes design/briefs/1.md
#   ... give the brief to any agent or a person, and let it work in the project folder (brief --print writes it to stdout) ...
python -m orchestrator check  --project projects/weather-node --stage 1     # runs the gates, records the result
```

**Optional: unattended runs with the Claude Agent SDK** (`pip install claude-agent-sdk`; sign in with `ant auth login` or set `ANTHROPIC_API_KEY`). This is a convenience for Claude users, not a requirement:

```bash
python -m orchestrator run --project projects/weather-node            # runs agents until a person is needed
python -m orchestrator run --project projects/weather-node --until 2  # stop once stage 2 passes
python -m orchestrator run --project projects/weather-node --parallel # run 4a, 4b and 4c at the same time
```

Run from the repo root. `run` briefs each stage, runs its agent, checks it, and repeats until a stage needs a person: concept approval, three failed checks, or an external result it can't prove. Every agent is billed to your account; `status` shows the running total.

## Commands

| Command | What it does |
|---|---|
| `init <dir> --idea TEXT` | Creates `design/idea.md` and a blank `design_spec.json`. `--mechanical fdm\|cnc`, `--electronics modules\|custom_pcb` set the workflow. `--preset <name>` starts from a fixed architecture in [`presets/`](../presets/README.md), with stages 1 and 2 done |
| `status` | Every stage's status and what can move next (`--json` for scripts) |
| `brief --stage S` | Writes `design/briefs/S.md` and marks the stage running |
| `check --stage S` | Runs the stage's gates through `gates.run`, checks the interfaces contract, records PASSED / FAILED / NOT CHECKED |
| `answer` / `answer Q1 TEXT` / `answer --accept-recommended` | Lists intake's questions, answers one in the user's words, or takes every open recommendation (stage 1) |
| `confirm --stage S --gate G --note TEXT` | Records what the user checked by hand when a gate was NOT CHECKED. It never turns a FAILED gate into a pass |
| `approve --note TEXT` | The user approves the concept (stage 3), in their words. Logged in `gate_log.json` as the user's decision |
| `change --note TEXT [--to 1\|2]` | The user wants changes at stage 3: reopens the architect (or intake) with the note |
| `set-workflow --mechanical cnc` | Changes the workflow; every stage that depends on it runs again |
| `cr list` / `cr accept N --note` / `cr reject N --note` | Resolves change requests. An accepted one reopens the stage that owns the field |
| `reset --stage S` | Allows 3 more attempts after a person has looked at a stuck stage |
| `run` | Optional: runs stage agents unattended with the Claude Agent SDK |

Exit codes match the gates: 0 done, 1 failed, 2 usage error, 3 not proven yet.

## What is in a brief

`brief` puts everything the stage's agent needs in one file, in this order:

1. The master prompt and the stage's own prompt.
2. On a retry, what failed.
3. The rule packs for the project's workflow, in full.
4. The [design skills](../skills/README.md) for the stage, as paths: which to read first, which to open when the design has the thing they cover, and which to go through before handing in. Each line says when a design needs the skill and which [calculators](../calc/README.md) go with it. The paths are absolute, because an agent may start in the project folder. A module build isn't offered the PCB skills.
5. The upstream references, the KiCAD-MCP-Server setup and the gates.
6. The spec fields the stage may write, with an example of each from [`design_spec.template.json`](../spec/design_spec.template.json), so an agent copies the field names instead of guessing them. Fields the project's workflow has no use for are left out.
7. Open change requests.

## What it keeps track of

`design/run_state.json` holds each stage's state and an event log (briefed, passed, failed, reopened, agent cost). A stage's status is worked out from that record and the current spec:

| Status | Meaning | Next |
|---|---|---|
| `waiting` | A stage it needs hasn't passed | — |
| `ready` | Everything it needs has passed | `brief` |
| `running` | Briefed, not yet checked | `check` |
| `repair` | Its last check failed | `brief` again: the brief starts with what failed |
| `unproven` | Its last check was NOT CHECKED: an external result is missing, or something couldn't be judged | hand in the result, `check` |
| `needs_user` | Failed 3 checks | a person fixes it and runs `check`, or `reset` |
| `awaiting_approval` | Stage 3 | `approve` or `change` |
| `stale` | It passed, but something it depends on has changed since | `brief` again |
| `passed` | It passed and nothing it depends on has changed | — |

**Re-running after a change.** When a stage passes, the orchestrator stores a digest of the spec fields it depends on (`depends_on` in [`pipeline.py`](pipeline.py)). If any of them changes later (a new requirement, an accepted pin map change, a workflow switch), that stage becomes `stale` and every stage after it waits until it passes again. A stage whose inputs came out unchanged doesn't re-run. `status` keys, assumptions, gates and change requests aren't part of the digest.

**The interfaces contract.** Each stage may write only its own fields (`writes` in `pipeline.py`; every stage may also add change requests). When a stage is checked, the orchestrator compares the spec with the copy it took at the brief. A change outside the fields of the stages still running fails the check and tells the agent to file a change request instead. This enforces R1. Stages that run side by side, such as 4a, 4b and 4c, can finish in any order: when one is judged, what it wrote goes into the others' copies. A change to its fields after that counts against them again.

**External gates.** `cad` checks and KiCAD-MCP-Server tools run inside the agent. The agent saves each tool's output under `logs/` and records the exit code in `design/external/<stage>.json`, and `check` hands both to the gate runner as evidence. A missing result leaves the stage NOT CHECKED, never passed.

## The optional Claude Agent SDK runner

[`agent_sdk.py`](agent_sdk.py) runs one stage with the Claude Agent SDK. Nothing else in Blueprint depends on it:

- The system prompt is Claude Code's, with the stage brief appended.
- The agent works in the project folder and may read the Blueprint repo (rules, skills, gates, thirdparty references).
- Permission mode is `dontAsk`: the agent gets file tools, single gate runs, the generators, the calculators (`python3 -m calc`), and per stage `cad`, `pio` or web search. Anything else is refused, not prompted for.
- No user or project settings are loaded, so runs repeat.
- KiCAD-MCP-Server is started for stages that use it, with that stage's toolboxes and operating mode from `workflows.yaml`. A custom-PCB stage stops with a clear error if the server isn't built (see [integrations/kicad-mcp](../integrations/kicad-mcp/README.md)).
- The default model is `claude-opus-5-6` (`--model` to change it).

Stage 1 asks the user questions. In a headless run, the agent writes them to `intake.questions` in the spec with its recommended answers, and stops. The user answers with `answer`, and the next `run` lets intake finish with the answers.

## Limits

- Digests cover the spec only. A changed KiCad file or part script doesn't make a stage stale by itself; the stage's own gates catch it when it re-runs.
- Some checks still run inside the agent: ERC, DRC, part lookups and unrouted nets in KiCad, slicing, and the Wokwi simulation. The agent hands in each tool's output as evidence.
- The gates judge the numbers in the spec. A joint whose edge distance is wrong in the spec, or right in the spec and wrong in the CAD, is for the design review to find.
- Parallel agents (`--parallel`) edit the same spec file. Each may write only its own fields, but two agents saving at the same moment can still overwrite each other. Sequential runs are the default.
