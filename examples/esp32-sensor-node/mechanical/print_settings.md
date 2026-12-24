# Print settings

Both parts print as exported, in the orientation they are modelled (FDM-1). Files: `stl/` and `3mf/`; regenerate them with `cad run src/exports.py` from `mechanical/`.

| Part | Material | Orientation | Layer | Walls | Infill | Supports |
|---|---|---|---|---|---|---|
| `case_bottom` | PLA (FDM-14) | Floor on the bed, open side up | 0.2 mm | 3 perimeters (≥ 2.0 mm walls, FDM-6) | 20 % | Off |
| `case_top` | PLA | Outer face on the bed, standoffs and lip up | 0.2 mm | 3 perimeters | 20 % | Off |

- Nozzle 0.4 mm (`spec.mechanical.nozzle_mm`).
- The printability check passed both parts with no overhang under 45° (logs/4b_fdm_dfm_*.txt after a check).
- Not sliced: the builder's printer presets aren't known yet, so slicing was skipped (FDM-15). Slice with your own printer profile and confirm no supports are added.

## After printing

- Press four M3 heat-set inserts, 5.7 mm long, into the bottom's corner bosses with a soldering iron (FDM-12). The holes are 6.7 mm deep, so melted plastic has somewhere to go. **The iron is hot: hold the part, not the boss.**
- Try the lid on. Its lip should slide inside the long walls with a little play (0.25 mm a side). If it binds, lower `lip_thickness` or raise `lip_gap` in `case_top.py`, and print the lid again.
- Clean the USB slot and the vent slots with a craft knife if strings remain.
