# PCB backbone: KiCAD-MCP-Server

Stages 4a (Schematic) and 5 (PCB layout) in the `custom_pcb` workflow run on **[KiCAD-MCP-Server](https://github.com/mixelpixx/KiCAD-MCP-Server)** (MIT). It's an MCP server, written in TypeScript with a Python backend, that drives KiCad's own Python API. It exposes about 260 tools: schematic editing, board layout, Freerouting autorouting, ERC and DRC, JLCPCB part search and every fabrication export. The `modules` workflow can use it to draw the wiring diagram.

```
thirdparty/KiCAD-MCP-Server/   upstream, pinned, gitignored
  src/                         MCP server (TypeScript)
  python/                      KiCad backend (pcbnew, kicad-skip, kipy)
rules/electronics/             Blueprint's rules for using it
```

To build on it, write Blueprint's own code (gate scripts, wrappers, extra tools) in this repo, and keep `thirdparty/` as the pinned upstream. If you need to change the server itself, fork it on GitHub, point [`scripts/setup_thirdparty.sh`](../../scripts/setup_thirdparty.sh) at your fork, and send fixes upstream where they're general.

## Setup (macOS)

You need KiCad 9 or 10 (for its Python with `pcbnew`) and Node 18 or later.

```bash
scripts/setup_thirdparty.sh
cd thirdparty/KiCAD-MCP-Server

# A venv on KiCad's own Python: the server finds venv/ in its folder by itself
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
  -m venv venv --system-site-packages
source venv/bin/activate
pip install -r requirements.txt
npm install && npm run build
./setup-macos.sh --verify          # checks Node, KiCad's Python and pcbnew
```

macOS support is marked experimental upstream; Linux is its main platform. For autorouting, Freerouting needs Java, Docker or Podman.

## Registering it with Claude Code

```bash
claude mcp add kicad -- node "$PWD/thirdparty/KiCAD-MCP-Server/dist/index.js"
```

Or copy [`mcp.example.json`](mcp.example.json) into the project's `.mcp.json` and fix the path.

## Toolboxes and modes per stage

The server can load only some tool categories (`KICAD_MCP_TOOLBOXES`) and can restrict writes (`KICAD_MCP_OPERATING_MODE`). The orchestrator starts it for each stage with the settings from [`workflows.yaml`](../../workflows/workflows.yaml). That way each agent sees only the tools its job needs, which saves context and prevents a stage from editing what it doesn't own (R1).

| Stage | `KICAD_MCP_TOOLBOXES` | `KICAD_MCP_OPERATING_MODE` |
|---|---|---|
| 4a Schematic | `schematic,schematic_batch,schematic_layout,schematic_hierarchy,library,symbol_library,symbol_pins,footprint,jlcpcb,validation,export` | `write` |
| 5 PCB layout | `board,component,routing,autoroute,drc,footprint,export` | `write` |
| 5 Wiring diagram (modules) | `schematic,schematic_batch,library,symbol_library,export` | `write` |
| 6 Fit check, 7 BOM | `export` | `manufacturing` |
| 9 Review | `core` | `readonly` |

The `gui-driver` toolbox is never opened: Blueprint works headless (R6).

## Tools the gates use

| Gate | Tool |
|---|---|
| ERC | `run_erc` |
| Netlist for the pin-map gate | `export_netlist`, format `KiCad`, into `pcb/kicad/` |
| Part exists, stock, price | `get_jlcpcb_part`, `search_jlcpcb_parts`, `suggest_jlcpcb_alternatives` |
| Board outline and holes from the spec | `set_board_size`, `add_board_outline`, `add_mounting_hole` |
| Fab rules | `set_design_rules` |
| Schematic to board | `create_board_from_schematic`, `sync_schematic_to_board` |
| Autorouting | `autoroute` |
| DRC | `run_drc`, `get_drc_violations` |
| Unrouted nets | `run_drc`: its report counts the unconnected pads. Not `get_ratsnest`, which joins pads by position and never reads the copper, so a finished board and an empty one look the same to it |
| Fab files | `export_gerbers`, `export_drill`, `export_position_file`, `export_bom`, `export_schematic_pdf` |
| Board STEP for the fit check | `export_3d` |

A tool's result is evidence only when it says so: a gate passes on the tool's output, never on the agent's summary of it (R14).

## Notes

- The exported netlist's `<source>` line holds the schematic's full path on your computer. Shorten it to the file's name before you publish a project.
- JLCPCB part search works offline from a local database once `download_jlcpcb_database` has run.
- Licence: MIT, © 2024 mixelpixx.
