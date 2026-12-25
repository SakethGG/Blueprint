# Electronics rules: custom PCB (KiCad)

Used when `meta.workflow.electronics_mode` is `custom_pcb`. Read together with [common.md](common.md). The backbone is **KiCAD-MCP-Server** (`thirdparty/KiCAD-MCP-Server`); every KiCad change goes through its tools. See [integrations/kicad-mcp](../../integrations/kicad-mcp/README.md) for setup and the toolboxes each stage gets.

## Design thinking

A custom board replaces modules and wires with one part the factory makes. It's only worth it when it's **easy to order and impossible to build wrong**. Follow each chip's datasheet reference design, use parts the fab stocks, and let the factory do the hard soldering. The board's outline, holes and connectors are fixed by the architect before the schematic starts, and the enclosure is designed around that same contract.

## Schematic (stage 4a)

- **PCB-1. Tools, not the GUI.** Edit the project in `pcb/kicad/` only through KiCAD-MCP-Server tools. The `gui-driver` toolbox is never opened (R6).
- **PCB-2. Reference designs.** Each block (power, MCU, USB, sensors) follows its datasheet's application circuit: decoupling per pin, pull-ups, boot and reset circuit.
- **PCB-3. ESD on every external connector**: USB, buttons on cables, sensor headers.
- **PCB-4. JLCPCB basic parts first.** Search with `search_jlcpcb_parts` and get alternatives with `suggest_jlcpcb_alternatives`. Extended parts cost an assembly fee each, so justify each one in the stage report.
- **PCB-5. Footprint and 3D model for every part.** A part without a 3D model can't pass the fit check (stage 6).

## Layout (stage 5)

- **PCB-6. Outline and holes from the spec.** Use `set_board_size` or `add_board_outline` and `add_mounting_hole` with the exact `spec.interfaces` values. Connectors sit at their spec'd edge positions.
- **PCB-7. Fab rules first.** Apply `set_design_rules` from the chosen fab's capabilities before placing anything.
- **PCB-8. Placement order.** Power path, then the MCU with decoupling caps closest to their pins, then connectors at their fixed edges, then the rest by block.
- **PCB-9. Routing.** Route power and critical nets (USB pair, crystal, high-current paths) by hand first, then `autoroute` (Freerouting) the rest, then pour ground on both layers and stitch with vias.
- **PCB-10. Defaults.** Two layers, 1.6 mm, HASL, green (*Blueprint default*: the cheapest and fastest at JLCPCB).
- **PCB-11. Assembly matches the builder.** If `user_capabilities.smd_soldering` is false, specify factory assembly (fab BOM and CPL) or use through-hole parts only (R5).

## Gates

| Stage | Check | KiCAD-MCP-Server tool | Pass when |
|---|---|---|---|
| 4a | Electrical rules | `run_erc` | Zero errors; each warning explained in the report |
| 4a | Power | Gate script over `power_budget` | Every rail has 30% margin or more at peak, with the real parts (ELEC-2) |
| 4a | Values | Gate script over `spec.electronics` | Regulators and chargers run cool and in rating, and a charger suits its cell; I²C pull-ups and addresses work; no MCU pin breaks the boot (ELEC-8) |
| 4a | Parts real | `get_jlcpcb_part` / `search_jlcpcb_parts` (or DigiKey tools) | Every part found, stock ≥ order quantity, footprint and 3D model present |
| 5 | Design rules | `run_drc`, `get_drc_violations` | Zero DRC errors against the fab rules |
| 5 | Fully routed | `run_drc` | The report says 0 unconnected pads |
| 5 | Interface match | Gate script over the board vs `spec.interfaces` | Outline, holes and connectors within 0.1 mm |
| 5 | Power copper | Gate script over `proofs.5` | Each rail that peaks at 0.5 A or more has a proof that its copper stays cool at that peak (PROOF-1) |

## Outputs (stage 5)

Use `export_gerbers`, `export_drill`, `export_position_file`, `export_bom`, `export_schematic_pdf` and `export_3d` (board STEP with components, for stage 6), written to `pcb/` as the [output package](../../README.md#output-package) describes.

## Your rules

<!-- Add your own PCB rules here, e.g.
- **PCB-U1.** Trace width: 0.25 mm signal, 0.5 mm per amp for power.
- **PCB-U2.** Every board gets a 2x3 test-point header for 3V3, GND and UART.
-->
