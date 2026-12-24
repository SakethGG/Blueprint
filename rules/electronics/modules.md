# Electronics rules: off-the-shelf modules

Used when `meta.workflow.electronics_mode` is `modules`. Read together with [common.md](common.md). There is no custom PCB: the electronics are standard boards bought online (a dev board, sensor breakouts, a power module, driver boards) joined by a wiring harness.

## Design thinking

Modules trade size and neatness for **low cost, low risk and no PCB order**. The hard part moves from the board to the wiring: every wire is a place the build can go wrong. Use as few modules and wires as possible, connectors the builder can't plug in backwards, and mounts that hold each module by its own holes. A module build should feel like assembling furniture, not like prototyping on a breadboard.

## Module selection (stage 4a)

- **MOD-1. Common modules only.** Use modules sold by several shops in the builder's region, each with a published pinout and dimensions. Prefer a module with a vendor STEP model; otherwise stage 4b models it from the vendor's dimensioned drawing.
- **MOD-2. A record for every module.** In `spec.wiring.modules`: name, listing link, pinout source URL, outline and mounting-hole dimensions, logic voltage, supply range and current draw.
- **MOD-3. Fewest modules.** Choose a dev board that already has what you need (USB, charger, regulator) before adding a module for it.
- **MOD-4. Power through one path.** One input, through a fuse or PTC, into a regulator or buck module sized with 30% margin (ELEC-2, ELEC-5). Modules never take power from each other's small on-board regulators unless their datasheets allow the current.

## Wiring plan (stage 5)

- **MOD-5. Keyed connectors.** Use pre-crimped JST-XH or JST-PH cables, or screw terminals. Dupont jumpers are allowed only for low-current signals, and only when held in place (a printed clip, a dab of hot glue on the housing): they loosen.
- **MOD-6. Wire gauge per current.** 22 AWG for power up to 2 A, 26–28 AWG for signals (*Blueprint default*; set your own table in Your rules). Above 2 A: 20 AWG to 3 A, 18 to 5, 16 to 8, 14 to 12 and 12 to 20. A power net also loses at most 2% of its voltage there and back (WIRE-2), which often asks for a thicker wire than the current does. Every power and ground wire gives its `current_mA`. So does a wire to a motor, pump, heater or speaker, or one over 5.5 V: it carries the load's current, whatever its pins are called.
- **MOD-7. Common ground.** Every module shares ground with the MCU, through the harness, not through the chassis.
- **MOD-8. Lengths come from the CAD.** Harness lengths are measured along the routes in the assembly, plus slack for opening the case. Mechanical adds cable guides along those routes.
- **MOD-9. Mount by the module's own holes.** Modules sit on standoffs or bosses at their mounting holes. Hot glue or tape is never the primary mount.
- **MOD-10. Soldering matches the builder.** If the builder can't solder, choose modules with pre-soldered headers and connectors only. Otherwise limit soldering to headers and wire-to-pad joints.
- **MOD-11. The wiring documents are generated.** `harness.csv`, `wiring_diagram.svg` and `modules.md` come from `spec.wiring` through `python -m generators.wiring_docs`. Change the spec and regenerate; never edit the documents by hand, so they can't disagree with the wiring the gates checked.

## Gates

| Stage | Check | Tool | Pass when |
|---|---|---|---|
| 4a | Modules real | Shop listing + link check | Every module has a live listing, stock and a pinout source |
| 4a | Pins and levels | Gate script over `spec.wiring` and `pin_map` | No pin used twice; no strapping or boot pin misused (ELEC-6); every connection passes the logic-level check (ELEC-3) |
| 4a | Power | Gate script over `power_budget` | Every rail has 30% margin or more at peak |
| 4a | Values | Gate script over `spec.electronics` | Regulators and chargers run cool and in rating, and a charger suits its cell; I²C pull-ups and addresses work; no MCU pin breaks the boot (ELEC-8) |
| 5 | Wiring complete | Gate script over `spec.wiring.harness` | Every `pin_map` signal is wired end to end exactly once; every wire's current is within its gauge (MOD-6) and its connector's rating (WIRE-3); no power net loses over 2% (WIRE-2); no pin gets two plugs (WIRE-13) |
| 5 | Wiring documents | `gates/wiring_docs.py` | The three documents below match `spec.wiring` (MOD-11) |
| 5 | Wiring diagram (optional) | KiCAD-MCP-Server `run_erc` on a schematic with module symbols | Zero ERC errors, when the diagram is drawn in KiCad |

## Outputs (stage 5)

All three are generated from the spec (MOD-11):

- `electronics/wiring_diagram.svg`: every module and wire, colour-coded, wire numbers matching the harness list. A KiCad schematic drawn with KiCAD-MCP-Server is optional, on top.
- `electronics/harness.csv`: from, to, signal, wire colour, gauge, current, length and connector per wire.
- `electronics/modules.md`: each module, its listing and its pinout source.

## Your rules

<!-- Add your own module rules here, e.g.
- **MOD-U1.** Preferred shops: Robu.in, Robocraze; Amazon.in as a fallback.
- **MOD-U2.** Use ESP32-C3 SuperMini for small Wi-Fi builds.
-->
