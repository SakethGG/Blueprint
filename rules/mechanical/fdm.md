# Mechanical rules: 3D printed parts (FDM)

Used when a part's process is `fdm`. Read together with [common.md](common.md). The full upstream reference is `thirdparty/text-to-cad/skills/cad/references/manufacturing-printing.md`; slicing is `thirdparty/text-to-cad/skills/print3d/SKILL.md`.

## Design thinking

FDM is cheap, fast and in the builder's home, but it's weak between layers and can't print unsupported overhangs. Design every part around **how it stands on the bed**: choose the orientation first, then shape the part so it prints without supports. Make each part do more: snap fits, integrated standoffs and cable guides cost nothing extra to print.

## Rules

### Orientation and overhangs
- **FDM-1. Model it as it prints.** Z up, with the part standing on its largest flat face. The check measures the part as it stands, so to change the orientation, rotate the model and check again.
- **FDM-2. Overhangs at least 45° from horizontal.** Chamfer a down-facing edge at 45° instead of leaving it flat.
- **FDM-3. Bridges of 5 mm at most.** A flat ceiling wider than that needs a different orientation, a chamfer or a planned support.
- **FDM-4. Horizontal holes up to 10 mm round.** Wider ones get a teardrop shape, or the part is turned so the hole is vertical.
- **FDM-5. No supports unless planned.** If a part truly needs support, the guide says where and how, and the gate is told (R8).

### Walls, holes and detail
- **FDM-6. Walls.** At least 0.8 mm (two beads of a 0.4 mm nozzle) anywhere. Enclosure walls default to 2.0 mm (*Blueprint default*). A flat skin lying in the layer plane, such as a floor or a living hinge, is at least two layers.
- **FDM-7. Holes and pins of 1 mm or more,** vertical where possible. A pin is never thinner than the free-wall minimum.
- **FDM-8. Text.** Embossed text 1 mm high at least.
- **FDM-9. No knife edges.** Blunt an edge with under 45° of material to the wall minimum, or open it to 45° or more.

### Fits and fastening
- **FDM-10. Fits after printing: 0.3 mm** clearance per side is the starting point (common practice; tune per printer in Your rules). Around a PCB or a module, leave 0.3–0.5 mm.
- **FDM-11. Print-in-place fits need 0.76 mm** clearance, or the parts fuse.
- **FDM-12. Screws go into heat-set inserts** for anything opened more than once (M2 to M3, or M4 and M5 where R7 allows them). Self-tapping screws into plain bosses only for parts closed once. Size insert holes from the insert vendor's datasheet and record them in Your rules.
- **FDM-13. Snap fits** where they remove screws, with a cantilever along the print layers, never across them.

### Material and printer
- **FDM-14. Material.** PLA by default for indoor parts. PETG near heat (motors, regulators, sunlight) or outdoors. Pass the material to the check so it can judge warping risk.
- **FDM-15. The builder's printer.** Use the builder's build volume and nozzle (from their OrcaSlicer or Bambu Studio 3MF via `--printer`, or `--build-volume`). Without them, record the assumption (R2).

## Gates (stage 4b)

| Check | Command | Pass when |
|---|---|---|
| Printability | `cad model dfm "$ID" --process printing --technology fdm --material <m> [--printer <file.3mf>]` | Exit code 0 and the last line is `OK`. `FAILED` (1) and `NOT CHECKED` (3) both fail |
| Orientation | `cad stl dfm <part>.stl --technology fdm --candidates` (only when FDM-1 is in doubt) | The chosen orientation is the best ranked, or the reason is recorded |
| Slicing | OrcaSlicer CLI with the builder's own presets (print3d skill) | G-code is written with no unplanned supports. **Never invent a preset:** with none, skip slicing and say so in the gate log |

## Outputs

- `mechanical/stl/` and `mechanical/3mf/`: one file per part, in print orientation
- `mechanical/step/`: parts and the full assembly
- `mechanical/print_settings.md`: material, layer height, infill, walls, supports and orientation per part

## Sourcing and guide notes

- BOM lines: filament (grams from the slicer, plus 15% *Blueprint default*), heat-set inserts, screws.
- Guide: a heat-set insert step carries a **hot soldering iron** warning (R11).

## Your rules

<!-- Add your own FDM rules here, e.g.
- **FDM-U1.** M3 heat-set insert hole: <diameter> x <depth> mm.
- **FDM-U2.** Replaces FDM-10: clearance 0.25 mm on my printer.
-->
