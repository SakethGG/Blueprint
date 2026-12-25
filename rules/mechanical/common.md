# Mechanical rules: all processes

Applies to every part in stage 4b (Mechanical CAD) and the fit check in stage 6, together with the pack for the part's process ([fdm.md](fdm.md) or [cnc.md](cnc.md)).

This pack says what must be true of the design. The [design skills](../../skills/README.md) teach how to get there: which part, what size, how many, where. The brief lists the ones for the stage, with their paths ([`workflows.yaml`](../../workflows/workflows.yaml) → `design_skills`). When a skill and a rule pack disagree, the pack wins (R16).

## Engine: build123d through text-to-cad

- **MECH-1. One script per part.** Each part is a build123d model in `mechanical/src/<part_id>.py`, written as a text-to-cad `@model` function and built with `cad run`. The assembly is `mechanical/src/assembly.py`; it calls each part's model and places it. Follow the model contract in `thirdparty/text-to-cad/skills/cad/SKILL.md`.
- **MECH-2. Named parameters.** Wall thickness, clearances, fits, fillet radii and fastener sizes are `model.param(...)` values at the top of the script, never numbers buried in geometry. A user's tweak is a parameter change and a rerun.
- **MECH-3. Interfaces come from the spec.** Board outline, mounting holes, connector positions, module footprints and keepouts are read from `design_spec.json` → `interfaces` through one helper module (`mechanical/src/interfaces.py`). Never retype those numbers into a part script.
- **MECH-4. Labels are the contract with the guide.** Every part's label equals its `spec.mechanical.parts[].id`. The assembly tree's labels drive the assembly guide (stage 8), so a part without a label cannot be built.
- **MECH-5. Units and axes.** Millimetres, +Z up.

## Process and material

- **MECH-6. Every part records its process.** Each part's process comes from `spec.mechanical.parts[].process`, which defaults to `meta.workflow.mechanical_process`. One project may mix processes: a CNC base with a printed lid, for example. Set the material with its process on the part (`part.material = ...(process=...)`) so every check uses the same one.
- **MECH-7. Read the process pack before modelling.** Build the process limits into the first version; don't add them during a review at the end.

## Fasteners and assembly

- **MECH-8. Few fastener types.** Use one screw size where possible (M3 by default, *Blueprint default*) and at most two across the product. A size that a bought part's own holes set doesn't count. Use metric screws only, in lengths a hardware store stocks: 4, 5, 6, 8, 10, 12, 16, 20, then every 5 mm to 50. R7 says which sizes.
- **MECH-9. One assembly direction.** Where possible, every part goes in from the same side, usually top-down into a base.
- **MECH-10. Access.** Every external connector, button and LED lines up with its opening, and every screw has a straight path for a screwdriver.
- **MECH-16. Joints and bearings are in the spec.** Every screwed joint is an entry in `mechanical.joints` and every bearing one in `mechanical.bearings`, so that the `joints` and `bearings` gates can do their sums again: thread engagement, hole depth, edge distance, spacing and locking; two bearings per shaft, life and load. The fasteners and bearings skills list the fields. A design with none of them says so with an empty list.
- **MECH-17. What turns stays clear.** Everything that turns or runs is an entry in `mechanical.turning`, a knob, a fan and a belt too, with how far sag, tilt and play can shift it. At every angle it stays 1 mm further than that from everything fixed, and 5 mm from a cable unless a wall stands between. Every cable inside is drawn in the assembly along its route, with its own label, and listed in `mechanical.cables`. The `running_gaps` gate measures the finished model at stage 6. The layout skill lists the fields. A design where nothing turns, or nothing is wired, says so with an empty list.

## Checks

- **MECH-11. Check every change.** Run `cad model interference` on the assembly after any change to a part that touches another, and run the part's process check (see its pack) once the shape is settled.
- **MECH-12. "NOT CHECKED" is a failure.** A check that exits with `NOT CHECKED` (exit code 3), or that fails to run, has not passed (R14).
- **MECH-13. Strength.** Each entry of `mechanical.parts` says in `load` what it carries, with the force, or `none`. One that carries something has a proof in `proofs.4b` that it holds (the `proofs` gate). Load-bearing parts (brackets, hinges, mounts that carry a motor or the device's weight) get a stress check with text-to-cad's fea skill (CalculiX). Target a safety factor of 2 or more (*Blueprint default*). Other parts skip it.
- **MECH-15. The fit check holds every module.** Each module in `spec.wiring.modules` lists its `bodies` (the board, grown on every side by the process's fit clearance: 0.3 mm for FDM, FDM-10; the parts on it; the wiring under its headers) and its `access` (a plug's path, a display's view). `mechanical/src/fit_check.py`, generated from the spec, places them beside the case assembly, and `cad model interference` on it must find nothing but each module's own access fits: no body in a case part or another module, no case part in an access box (MECH-10). A custom board is a module as well: import `pcb/board.step` into the assembly under one label, `board.pcb`. Its own pins in its own holes are then no clash, and a part of it in the case is.
- **MECH-14. The assembly fits the size limit.** `spec.mechanical.assembly` names the assembly script; its bounds, as `cad run` reports them, fit inside `requirements.constraints.max_size_mm` in some orientation.

## Your rules

<!-- Add your own mechanical rules here, e.g.
- **MECH-U1.** ...
-->
