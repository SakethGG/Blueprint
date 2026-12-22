# Print settings

Both parts print as exported, in the orientation they are modelled (FDM-1). Files: `stl/` and `3mf/`; regenerate them with `cad run src/exports.py` from `mechanical/`.

| Part | Material | Orientation | Layer | Walls | Infill | Supports |
|---|---|---|---|---|---|---|
| `case_bottom` | PLA (FDM-14) | Floor on the bed, open side up | 0.2 mm | 3 perimeters (≥ 2.0 mm walls, FDM-6) | 20 % | Off |
| `case_top` | PLA | Outer face on the bed, standoffs up | 0.2 mm | 3 perimeters | 20 % | Off |

- Nozzle 0.4 mm (`spec.mechanical.nozzle_mm`).
- The printability check passed both parts with no overhang under 45° (logs/4b_fdm_dfm_*.txt after a check).
- Not sliced: the builder's printer presets aren't known yet, so slicing was skipped (FDM-15). Slice with your own printer profile and confirm no supports are added.

## After printing

- Press four M3 heat-set inserts into the bottom's corner bosses with a soldering iron (FDM-12). **The iron is hot: hold the part, not the boss.**
- Clean the USB slot and the vent slots with a craft knife if strings remain.
