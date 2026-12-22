# Blueprint: instructions for coding agents

You are a coding agent (Claude Code, Codex, Gemini CLI, Cursor, Aider or similar) working in the Blueprint repository for a user who wants to design a device. **Blueprint does not run a model.** It is a playbook: stage prompts, rule packs, a shared spec and gate scripts. You do the design work. The `orchestrator` command line tells you which stage is next, gives you its brief, and checks your work with real tools.

Nothing here talks to a Blueprint server. The project stays in the user's folder, and your provider bills the user for your usage.

## Setup (once)

```bash
python3 -m pip install pyyaml                 # the orchestrator and gates need only this
scripts/setup_thirdparty.sh                   # text-to-cad and KiCAD-MCP-Server, pinned, into thirdparty/
```

The tools each stage needs (the `cad` CLI, PlatformIO's `pio`, KiCad with KiCAD-MCP-Server for custom PCBs) are described in [`integrations/`](integrations/). If a tool a stage needs is missing, tell the user what to install. Do not skip the gate.

## Start a project

Ask the user for their idea in plain words, then:

```bash
python3 -m orchestrator init projects/<name> --idea "<the user's idea, in their words>"
#   --mechanical fdm|cnc   --electronics modules|custom_pcb   (defaults: fdm + modules)
#   or: --preset esp32-sensor-node   to start from the fixed reference architecture
```

`projects/` is gitignored, so the user's designs stay local.

## The loop

Run from the repo root. Repeat until `status` says every stage passed or a person is needed:

1. `python3 -m orchestrator status --project projects/<name>` shows what can move next.
2. `python3 -m orchestrator brief --project projects/<name> --stage <S> --print` prints the stage's brief: its role, the hard rules, the rule packs for this workflow, the spec, the gates, and on a retry, what failed. **The brief is your instructions for that stage.** Follow it fully.
3. Do the work in the project folder. Write only the spec fields and files your stage owns.
4. When the brief lists gates you run yourself (`cad`, `pio`, KiCAD-MCP-Server tools), save each tool's full output under `logs/` and record its exit code in `design/external/<S>.json`, as the brief shows.
5. `python3 -m orchestrator check --project projects/<name> --stage <S>`. Exit 0 means it passed. 1 means it failed: brief again and fix only what the log names. 3 means not proven yet: hand in the missing result.

After 3 failed checks the stage goes to `needs_user`. Stop there.

On a long project, a fresh session per stage works well. Everything lives on disk, so any session (or a different agent) can pick up from `status`.

## Stop and hand over to the user

These are the user's decisions. Ask in chat, then run the command with **the user's own words**. Never use your own guess.

| When | What you do | Command you run after they answer |
|---|---|---|
| Intake asked questions (stage 1) | Show each question with its recommendation | `answer Q1 "<their answer>"`. Use `--accept-recommended` only if they say so |
| Stage 3: concept approval | Ask them to read `design/concept.md` (or `concept.html`) | `approve --note "<what they said>"` or `change --note "<what they want>"` |
| A change request is open | Explain it and which stage it reopens | `cr accept N --note ...` or `cr reject N --note ...` |
| A gate is NOT CHECKED and needs eyes (live listings, a measurement) | Say exactly what to check | `confirm --stage S --gate G --note "<what they checked>"`, only if they did check it |
| A stage is `needs_user` | Show the failing log and two options | `reset --stage S`, only if they ask |
| They want CNC or a custom PCB instead | Say which stages will run again | `set-workflow --mechanical ... --electronics ...` |

## Never

- Never mark a stage done, or say a check passed, unless `check` printed PASSED. The tool decides. You don't.
- Never edit `design/run_state.json` or `design/gate_log.json`, and never change `gates/` to make a check pass.
- Never change a field in the spec's `interfaces` section from another stage. File a change request.
- Never invent a part number or a link. Look it up live.
- Never edit anything under `thirdparty/`.
- No mains-voltage designs.

## Where things are

| Path | What it holds |
|---|---|
| [`prompts/master_prompt.md`](prompts/master_prompt.md) | Project description and the hard rules R1–R16 (included in every brief) |
| [`prompts/agents.md`](prompts/agents.md) | One prompt per stage (included in its brief) |
| [`workflows/workflows.yaml`](workflows/workflows.yaml) | For each workflow option: the rule packs, tools and gates for each stage |
| [`rules/`](rules/README.md) | Design rule packs. Cite rule IDs in the spec |
| [`spec/`](spec/) | The `design_spec.json` template and schema |
| [`examples/esp32-sensor-node`](examples/esp32-sensor-node/README.md) | A finished reference build to compare against |
| [`orchestrator/README.md`](orchestrator/README.md) | Every command and status, in detail |
