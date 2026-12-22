# Mechanical engine: text-to-cad + build123d

Stage 4b (Mechanical CAD) and stage 6 (Fit check) run on **[text-to-cad](https://github.com/earthtojake/text-to-cad)** (MIT). Its `cad` command and library build **build123d** models written as Python, so an agent designs a part by writing and rerunning a script. It can then inspect it, check whether it can be made, and export it, all from the command line.

Blueprint uses text-to-cad as an **unmodified engine** and puts its own design thinking in rule packs:

```
thirdparty/text-to-cad/        upstream, pinned, never edited (gitignored)
  skills/cad/                  how to write, run, inspect and export models
  skills/cad/references/       manufacturing references (printing, CNC, sheet, molding)
  skills/print3d/              slicing with OrcaSlicer
  skills/engineering-drawing/  dimensioned PDF drawings
  skills/fea/                  stress checks with CalculiX
rules/mechanical/              Blueprint's rules: these override the upstream references
```

To change how Blueprint designs, edit `rules/mechanical/`, not `thirdparty/`. That keeps your rules in this repo, and upgrading text-to-cad stays a one-line change in [`scripts/setup_thirdparty.sh`](../../scripts/setup_thirdparty.sh).

## Setup

```bash
scripts/setup_thirdparty.sh        # clones the pinned upstream into thirdparty/
uv tool install cad                # the engine (Python 3.11+); the skills are written for cad 0.11.30
cad --version
cad server start                   # every cad command talks to this one server
```

For FDM slicing, install OrcaSlicer (`brew install --cask orcaslicer` on macOS).

## How stage 4b uses it

Each part is one script in the project's `mechanical/src/`:

```python
# mechanical/src/case_bottom.py
import build123d as bd
from cad import model

from interfaces import board_outline, mounting_holes   # read from design_spec.json (MECH-3)

WALL = model.param("wall", 2.0)        # FDM-6
CLEAR = model.param("pcb_clearance", 0.4)   # FDM-10


@model
def case_bottom():
    ...                                # build123d geometry
    part.label = "case_bottom"         # = spec.mechanical.parts[].id (MECH-4)
    return part


if __name__ == "__main__":
    case_bottom()
```

`mechanical/src/interfaces.py` is generated from the spec (`python -m generators.interfaces_py --spec design/design_spec.json`), never typed. The [reference build](../../examples/esp32-sensor-node/mechanical/src/) has working parts: `case_bottom.py`, `case_top.py`, the `assembly.py` that flips the lid onto the bottom, a `layout.py` of numbers both halves share, and `exports.py` for the print files. The `cad` skill's model contract (`thirdparty/text-to-cad/skills/cad/SKILL.md`) is the reference for the API.

The agent's loop is:

| Step | Command |
|---|---|
| Build or rebuild | `cad run mechanical/src/case_bottom.py` (prints the model's `id`) |
| Inspect a part, face or edge | `cad model inspect "$ID" ['<ref>']` |
| Look at it | `cad model snapshot "$ID" out.png` |
| Check it can be made | `cad model dfm "$ID" --process printing ...` or `--process cnc ...`, per the part's [rule pack](../../rules/mechanical/) |
| Check the assembly | `cad model interference "$ASSEMBLY_ID"` |
| Stress check (load-bearing parts) | fea skill: `cad model solve "$ID"` |
| Export | `cad model export "$ID" step/part.step stl/part.stl` |

The agent uses these to work. **The gates run them again themselves**, so a stage passes on the tool's own result, not on the agent's report (R14):

| Gate | What it runs |
|---|---|
| [`fdm_dfm`](../../gates/fdm_dfm.py) / [`cnc_dfm`](../../gates/cnc_dfm.py) | `cad run` on each part's script, then `cad model dfm <id> --json` with the part's material and the builder's printer (`mechanical.printer`, `build_volume_mm`, `nozzle_mm`) or the shop's tools (`shop_tools_mm`). The check's own `status` decides: `ok` passes, `failed` fails, `not_checked` is NOT CHECKED. Each part's result goes to `logs/4b_<gate>_<part>.txt` |
| [`mech_envelope`](../../gates/mech_envelope.py) | `cad run` on `mechanical.assembly`; its bounds must fit `max_size_mm` (MECH-14) |
| [`mech_interfaces`](../../gates/mech_interfaces.py) | No cad: `interfaces.py` must match the spec (MECH-3) |

A part's script must build a model named like the part (`case_bottom()` for part `case_bottom`, MECH-4). Without `cad` or its server, the gates are NOT CHECKED and say how to start it.

## What the agent is given in stage 4b

From `workflows.yaml`, for the part's process:

- **FDM:** `rules/mechanical/common.md`, `rules/mechanical/fdm.md`, then upstream `skills/cad/SKILL.md`, `references/manufacturing-printing.md` and `skills/print3d/SKILL.md`
- **CNC:** `rules/mechanical/common.md`, `rules/mechanical/cnc.md`, then upstream `skills/cad/SKILL.md`, `references/manufacturing-cnc.md` and `skills/engineering-drawing/SKILL.md`

text-to-cad also ships an MCP transport (`cad mcp`) and a Claude Code plugin. Blueprint loads the skill files directly, so the orchestrator controls which rules each stage sees.

## Notes

- text-to-cad turns on usage stats and crash reports the first time it runs. Turn them off with `cad telemetry off`.
- The server keeps a model's worker in memory (2 GB by default). If a run says a worker was retired for memory, it just rebuilds cold next time.
- Licence: MIT, © Thompson Labs Inc. Keep `thirdparty/text-to-cad/LICENSE` with any file you copy from it.
