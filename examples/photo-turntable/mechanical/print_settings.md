# Print settings

Every part prints as exported, in the orientation it's modelled in (FDM-1), with no supports. The files are in `stl/` and `3mf/`. Regenerate them with `cad run src/exports.py` from `mechanical/`.

**Print all of them solid: 4 walls and 100% infill.** The strength sums assume it (P-MECH-5 to P-MECH-19), and it adds little, because hardly any section is over 5 mm thick.

| Part | Material | On the bed | Layer | Solid weight |
|---|---|---|---|---|
| `base` | PETG | Its top face. The walls, ribs and bearing tube grow upwards | 0.2 mm | 432 g |
| `cover` | PETG | Its outside | 0.2 mm | 210 g |
| `platter` | PLA | Its top face | 0.2 mm | 271 g |
| `spindle` | PETG | Its flange, with the thin end up | 0.2 mm | 81 g |
| `retainer` | PETG | Flat | 0.2 mm | 12 g |
| `spacer` | PETG | On end | 0.2 mm | 4 g |
| `endcap` | PETG | Its plain face up, the screw heads' pockets down | 0.2 mm | 4 g |
| `knob` | PLA | Its front face, with the hollow up | 0.2 mm | 7 g |

- That's 742 g of PETG and 278 g of PLA. With 15% to spare: 853 g and 320 g, so one 1 kg spool of each.
- PETG for the parts that hold bearings: PLA slowly gives way under a constant load, and the seat goes loose (BRG-14).
- PLA for the platter, because it's stiffer. It softens at about 55 °C, so don't leave the turntable in a parked car.
- Any colour works. The pictures' colours only tell the parts apart.
- Nozzle: 0.4 mm. Bed: at least 205 × 205 mm. The base and the cover are 200 mm square.
- PETG shrinks as it cools, and a 200 mm part can lift at its corners. Use a clean textured sheet, a 5 mm brim on the base and the cover, and no fan on the first three layers.
- **Two places in the base print over air.** The edge over the display window is a 25 mm bridge: run the fan at full speed for bridges. The step in the top bearing's seat hangs out 1.65 mm: scrape it flat with a knife before you fit the bearing.
- Not sliced yet: the builder's printer presets aren't known (FDM-15). Slice with your own profile, and check that it adds no supports.

## After printing

- **Bearing seats.** The top 6005 bearing should push into the base by hand, with a little force, and the low one should slide. If the top one won't go, raise `bearing_fit` in `base.py` from 0.1 to 0.15 mm and print the base again. Never hammer a bearing in by its inner ring.
- **Spindle.** Both bearings slide onto it by hand. If one sticks, rub the spindle with 400-grit paper.
- **Belt teeth.** Clear any strings from the 60 teeth on the spindle: one is enough to make the belt jump.
- **Knob.** It should grip the encoder's shaft. If it's loose, lower `bore` in `knob.py` from 6.1 to 6.0 mm. If it won't go on, raise it to 6.2 mm.
- **Inserts.** 22 M3 heat-set inserts, 6 mm long and 4.2 mm wide: 11 in the base (8 for the cover, 3 for the retainer), 7 in the spindle and 4 in the cover. Sink each one flush, or 0.1 mm below. **The iron is hot: hold the part, not the boss.**
