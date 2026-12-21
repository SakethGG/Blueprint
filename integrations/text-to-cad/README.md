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

This is a sketch of the layout, not a working part: the `cad` skill's model contract (`thirdparty/text-to-cad/skills/cad/SKILL.md`) is the reference for the exact API.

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

The process check's exit code is the gate: 0 with `OK` passes; 1 (`FAILED`) and 3 (`NOT CHECKED`) fail (MECH-12). The command for each process, with its flags, is in [`workflows.yaml`](../../workflows/workflows.yaml).

## What the agent is given in stage 4b

From `workflows.yaml`, for the part's process:

- **FDM:** `rules/mechanical/common.md`, `rules/mechanical/fdm.md`, then upstream `skills/cad/SKILL.md`, `references/manufacturing-printing.md` and `skills/print3d/SKILL.md`
- **CNC:** `rules/mechanical/common.md`, `rules/mechanical/cnc.md`, then upstream `skills/cad/SKILL.md`, `references/manufacturing-cnc.md` and `skills/engineering-drawing/SKILL.md`

text-to-cad also ships an MCP transport (`cad mcp`) and a Claude Code plugin. Blueprint loads the skill files directly, so the orchestrator controls which rules each stage sees.

## Notes

- text-to-cad sends anonymous usage stats and crash reports by default. Its privacy policy says how to turn that off; do so for any sensitive design.
- Licence: MIT, © Thompson Labs Inc. Keep `thirdparty/text-to-cad/LICENSE` with any file you copy from it.
