# Mechanical rules: CNC machined parts

Used when a part's process is `cnc`. Read together with [common.md](common.md). The full upstream reference is `thirdparty/text-to-cad/skills/cad/references/manufacturing-cnc.md`; drawings are `thirdparty/text-to-cad/skills/engineering-drawing/SKILL.md`.

## Design thinking

CNC parts are strong, precise and expensive, and a shop makes them, not the builder. **Cost comes from setups, tool changes and tight tolerances**, not from material. Design every part around how a 3-axis mill reaches it: put features on as few sides as possible, round every inside corner to a standard tool, and keep tight tolerances only where a fit needs them. Keep the part count low: one well-designed machined part often replaces three printed ones.

## Rules

### Setups and reach
- **CNC-1. 3-axis by default.** Every face is reached straight from one of the part's six directions. 4- and 5-axis only when the user's shop offers it, recorded as an assumption.
- **CNC-2. Few setups.** Each side a tool must face is one setup; aim for two at most (*Blueprint default*). The check warns at six.
- **CNC-3. No undercuts** (T-slots, dovetails, grooves inside bores) unless the shop has the special cutter; never a face no straight tool reaches.

### Corners, pockets and depth
- **CNC-4. Round every inside vertical corner** to at least half the smallest end mill. With no shop tool list, use a 1.25 mm minimum radius; larger is cheaper. A sharp inside corner is an error. Floor-to-wall corners may stay sharp.
- **CNC-5. Cavity depth at most 4× its width.** Past that the tool can't reach without chatter.
- **CNC-6. Walls of at least 0.8 mm in metal and 1.5 mm in plastic.** Gaps are 2.5 mm or wider. Ribs and bosses are no taller than 4× their thickness.

### Holes and threads
- **CNC-7. Standard drill sizes**, 1 mm or larger, no deeper than 4× the diameter.
- **CNC-8. Model a thread as its tap-drill hole** and put the thread callout (e.g. M3×0.5, 6 mm deep) on the drawing. Don't model threads.
- **CNC-9. Whole hole mouths.** A drilled hole's mouth is a full circle on one face, never straddling a wall or a step.
- **CNC-10. Screws go into tapped holes,** or through-holes with nuts. Heat-set inserts are an FDM technique and are not used here.

### Material, tolerance and finish
- **CNC-11. Material.** Aluminium 6061-T6 by default (*Blueprint default*). Pass the material to the check so it uses metal or plastic limits.
- **CNC-12. Tolerances only where needed.** The drawing's general tolerance is ISO 2768-m (*Blueprint default*). Tighter tolerances go only on fits (bearing bores, locating pins), each one called out.
- **CNC-13. Finish.** State the finish on the drawing (as-machined, bead blast or anodise). Break sharp outside edges with a 0.5 mm chamfer by default (*Blueprint default*).
- **CNC-14. Stock.** Design to a standard plate or bar size where possible; pass it with `--stock`.

## Gates (stage 4b)

| Check | Command | Pass when |
|---|---|---|
| Machinability | `cad model dfm "$ID" --process cnc --material <m> --axes 3 --tools <shop end mills, e.g. 3,6,10> [--stock XxYxZ]` | Exit code 0 and the last line is `OK`. `FAILED` (1) and `NOT CHECKED` (3) both fail. Warnings are fixed, or listed in the stage report with the reason |
| Drawing | Engineering drawing per part (engineering-drawing skill) | A PDF exists for every CNC part, with material, finish, general tolerance and every thread callout |
| By hand (reviewer) | Upstream "Review the part" list: holder collisions, fixturing, thread engagement | Each item answered in the stage report; none may be claimed as checked by a tool |

## Outputs

- `mechanical/step/`: one STEP per part (what the shop quotes from) plus the assembly
- `mechanical/drawings/`: one dimensioned PDF per part
- `mechanical/cnc_notes.md`: material, stock, finish, tolerances and quantity per part

## Sourcing and guide notes

- BOM lines: one machining quote per part from a CNC service (STEP + PDF drawing), plus screws. Lead time and cost are far higher than FDM: show both at concept approval (stage 3).
- Guide: machined parts can have sharp edges and burrs (R11); include a deburr step if the finish is as-machined.

## Your rules

<!-- Add your own CNC rules here, e.g.
- **CNC-U1.** My shop's end mills: 2, 3, 6, 10 mm. Use --tools 2,3,6,10.
- **CNC-U2.** Replaces CNC-11: default material 6082-T6.
-->
