# Workflows

Every Blueprint project makes two choices at intake. They're recorded in `design_spec.json` → `meta.workflow`, and [`workflows.yaml`](workflows.yaml) turns them into the rules, tools and gates each stage uses.

| Choice | Options | Default |
|---|---|---|
| **Mechanical process** | `fdm`: 3D printed · `cnc`: CNC machined | `fdm` |
| **Electronics mode** | `custom_pcb`: a KiCad board · `modules`: off-the-shelf boards and a wiring harness | `modules` |

All four combinations are valid. A project can also mix processes per part: set `spec.mechanical.parts[].process` to override the default for one part, such as a CNC base with a printed lid.

## What changes per choice

### Mechanical process

| | FDM (3D printed) | CNC machined |
|---|---|---|
| Design thinking | Orientation first, no supports, combine features into one part | Few setups, round inside corners, tight tolerances only on fits |
| Rule pack | [fdm.md](../rules/mechanical/fdm.md) | [cnc.md](../rules/mechanical/cnc.md) |
| Fastening | Heat-set inserts, snap fits | Tapped holes, through-bolts with nuts |
| 4b gates | `cad model dfm --process printing` + slicing | `cad model dfm --process cnc` + a drawing per part |
| 4b gates, both | Size, screwed joints, bearings | Size, screwed joints, bearings |
| Outputs | STL / 3MF in print orientation, print settings | STEP + dimensioned PDF drawings |
| Sourcing | Filament, inserts, screws | A machining quote per part, screws |
| Cost and time | Low, same day | High, days to weeks |

Both use the same engine: text-to-cad's `cad` with build123d. Each part is a Python model script an agent writes, runs and checks; see [integrations/text-to-cad](../integrations/text-to-cad/README.md).

### Electronics mode

| | Custom PCB | Off-the-shelf modules |
|---|---|---|
| Design thinking | Datasheet reference designs, factory assembly, one board | Fewest modules and wires, keyed connectors, mount by module holes |
| Rule pack | [custom_pcb.md](../rules/electronics/custom_pcb.md) | [modules.md](../rules/electronics/modules.md) |
| Stage 4a | Schematic in KiCad | Module selection |
| Stage 5 | PCB layout and fab files | Wiring plan and harness |
| Backend | KiCAD-MCP-Server | None needed; KiCAD-MCP-Server optional for the wiring diagram |
| Gates | ERC, parts, pin map, DRC, fully routed, interface match | Listings, pins and levels, wiring complete |
| Gates, both | Power budget, regulators, battery chargers, I²C buses, MCU pins | Power budget, regulators, battery chargers, I²C buses, MCU pins |
| Sourcing | PCB order (+ assembly), components | Modules, cables, connectors |
| Best for | Ten or more units, small products, kits | One-offs, beginners, lowest cost |

See [integrations/kicad-mcp](../integrations/kicad-mcp/README.md) for how stages 4a and 5 drive KiCad.

### Design skills

`workflows.yaml` → `design_skills` says which of the [design skills](../skills/README.md) each stage reads, and when: before starting, when the design has the thing they cover, or before handing in. A custom PCB adds the schematic and board skills, and a module build adds wiring at stage 5. Every brief lists them with their paths.

## Adding an option

To add a process (say, laser-cut sheet) or an electronics mode:

1. Write its rule pack in `rules/`, ending with a **Your rules** section.
2. Add it under `choices` and as its own entry in `workflows.yaml`: rules, upstream references, gates, outputs.
3. Add its outputs to the [output package](../README.md#output-package) and its gate scripts to `gates/`.

text-to-cad already checks sheet metal (`--process sheet`) and injection moulding (`--process molding`), so those two are the easiest to add.
