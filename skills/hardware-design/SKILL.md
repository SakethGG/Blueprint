---
name: hardware-design
description: How to design a mechanical part or a whole device, in what order and on what basis. Read this first, before any CAD, at stage 2 (architecture and layout) and stage 4b (mechanical CAD). It says how to turn requirements into numbers, how to decide between options, how many parts to make, what to size first, and which other design skill to open for each decision.
---

# Hardware design: where to start, and what to base each decision on

This is the front door to Blueprint's design skills. The rule packs in [`rules/`](../../rules/README.md) say what must be true of a finished design. These skills say how to get there.

## Design thinking

A good part is the answer to four questions, asked in this order:

1. **What must it do?** Hold, locate, move, seal, guide, protect or connect. If you can't name a part's function, delete the part.
2. **What is trying to stop it?** Loads, heat, wear, water, tolerance, clumsy hands.
3. **What is the simplest shape that does it?** With the process the user has, from stock the user can buy.
4. **How do I know it works?** A calculation, a tool's check, or a test with a number to pass.

Beginners start from a shape and look for reasons. Engineers start from the load, the interface and the assembly, and the shape follows. When you catch yourself drawing before you can write down the load and the interface, stop.

## Rules

- **HW-1. Every dimension has a basis.** Each dimension comes from one of the sources in the [basis table](#what-to-base-a-decision-on). "It looked right" is allowed only for faces that touch nothing, carry nothing and hold nothing.
- **HW-2. Numbers before geometry.** Before the first CAD script, write the [design inputs](#the-design-inputs) for the part: loads, interfaces, environment, life, process. An input you don't know is an assumption with a reason (R2), never a blank.
- **HW-3. Work from the outside in, and from the fixed to the free.** Place what the user or the physics has already fixed (a display, a plug, a motor shaft) before what you're free to choose (a wall, a rib, a screw).
- **HW-4. Fewest parts that can be made and assembled.** Merge two parts unless one of the [three reasons to separate](#how-many-parts) applies.
- **HW-5. Buy before you make.** Bearings, shafts, screws, springs, gears, hinges, feet and connectors are bought. A printed copy of a catalogue part is worse, slower and rarely cheaper.
- **HW-6. Constrain each part exactly once in each direction.** A rigid body has six degrees of freedom. Remove each one you need to remove, once. Two features fighting over the same direction means one of them doesn't touch, or the part bends ([tolerances-and-fits](../tolerances-and-fits/SKILL.md), TOL-6).
- **HW-7. Size for the worst case, then check the normal one.** Strength comes from the worst load case (PROOF-5, PROOF-6). Feel, noise, life and heat come from normal use. Do both.
- **HW-8. Stiffness usually decides before strength.** Most small devices fail by feeling flimsy, rattling, misaligning or buzzing, long before anything breaks. Check deflection first, then stress.
- **HW-9. Simple shapes first, detail last.** Model in this order: envelope, interfaces, load-carrying shape, joints, clearances, ribs, then fillets and chamfers. A fillet added early breaks when the shape under it moves.
- **HW-10. Design the assembly while you design the part.** For each part, know which direction it goes in, what holds it while the screw goes in, and what tool reaches the screw.
- **HW-11. Make the wrong assembly impossible.** If a part can go in backwards, somebody will put it in backwards. Use an asymmetric hole pattern, a key or a differently sized boss.
- **HW-12. Say what you gave up.** Each important choice records the option you didn't take and why. One line is enough.

## What to base a decision on

When two sources disagree, the higher one wins. This follows R16 and adds the engineering sources under it.

| Rank | Basis | Example |
|---|---|---|
| 1 | Safety, and the hard rules R1–R17 | A finger can't reach the belt |
| 2 | The user's requirement or constraint | "Fits in a 90 × 60 × 40 mm box" |
| 3 | An interface somebody else owns (`interfaces` in the spec) | The board's four holes |
| 4 | A calculation from a named method (PROOF-4) | Shaft diameter from bending and torque |
| 5 | A standard | ISO 273 clearance hole, ISO 286 fit |
| 6 | The maker's datasheet for a bought part | The insert's hole diameter |
| 7 | The process's limit (`fdm.md`, `cnc.md`) | 0.8 mm minimum wall |
| 8 | A Blueprint default | 2.0 mm enclosure walls |
| 9 | Looks and feel | A 4 mm outside corner radius |

A Blueprint default is a sensible starting number for someone with nothing better. The moment you have a calculation, a datasheet or a measurement, use that.

## The design inputs

Fill this in for the device, then for each part that carries load, moves or seals. It takes ten lines and saves most redesigns.

| Input | Ask | If nobody said |
|---|---|---|
| Function | What does this part hold, locate, move, seal or guide? | Delete the part |
| Loads | How much force, from where, in which direction, how often? | Use the [default load cases](#default-load-cases) |
| Interfaces | What does it touch, and which face or hole is the datum? | Read `spec.interfaces` |
| Motion | How far, how fast, how many cycles, how precisely? | Static |
| Environment | Temperature, water, dust, sun, chemicals, vibration? | Indoors, 5–30 °C, dry |
| Life | How long, how many openings, how many cycles? | 5 years, opened 10 times |
| User | Who assembles it, with which tools? | `requirements.user_capabilities` |
| Process and quantity | FDM or CNC, how many? | `meta.workflow`, one unit |
| Budget | Money and mass | `meta.budget_inr` |

### Default load cases

*Blueprint defaults*, for when the user didn't say and no domain pack does. Record the ones you use as assumptions.

| Case | Load to design for |
|---|---|
| Handheld device dropped | 1 m onto a hard floor, on a corner (PROOF-6) |
| Button or knob pushed too hard | 50 N on the button, along its axis |
| Plug pushed in or yanked | 40 N along the plug's axis, 20 N sideways at the plug's end |
| Someone leans on a desk device | 100 N straight down on the top, spread over a palm (80 × 80 mm) |
| Wall-mounted device pulled | 5 × its weight down, plus 50 N straight out |
| Lifted by any part a hand can grip | The whole weight × 3 through that part |
| Carried in a bag | 50 N on any face, over a 20 mm circle |
| Motor stall | The motor's stall torque through the whole drive, not its running torque |

## The order of work

1. **Restate** each requirement as a number with a unit. "Strong" becomes "holds 5 kg at 150 mm with under 1 mm sag".
2. **List the fixed things**: bought parts, user-facing features, the size limit.
3. **Lay them out** as plain boxes and cylinders, with their keepouts. Read [layout](../layout/SKILL.md). This is the step that decides most of the design.
4. **Draw the load path** for each load: from where it enters, through every part and joint, to the ground. Read [structure](../structure/SKILL.md).
5. **Split into parts** where the assembly, the process or the motion demands it, and nowhere else.
6. **Choose each joint** between parts. Read [joints](../joints/SKILL.md), then [fasteners](../fasteners/SKILL.md) for the screwed ones.
7. **Choose what guides the motion**: [bearings](../bearings/SKILL.md), then [shafts-and-drives](../shafts-and-drives/SKILL.md).
8. **Choose the material**: [materials](../materials/SKILL.md).
9. **Size the critical dimensions** by calculation: shafts, arms, bearings, fasteners, thin walls under load.
10. **Set fits and tolerances** where parts meet: [tolerances-and-fits](../tolerances-and-fits/SKILL.md).
11. **Close the enclosure** around it all: [enclosures](../enclosures/SKILL.md), [environment](../environment/SKILL.md).
12. **Treat the edges**: [edges](../edges/SKILL.md). Always last.
13. **Review** against [design-review](../design-review/SKILL.md) before you hand the stage in.

Expect to go round steps 3 to 9 two or three times. If a late step breaks an early one, go back and fix the early one. Don't patch the late one.

## How many parts

Ask three questions about each pair of neighbouring parts. If all three answers are no, make them one part.

1. Does one have to **move** relative to the other when the device works?
2. Must they be **different materials**, for a real reason such as wear, heat, grip, transparency or insulation?
3. Must they **come apart** for assembly, printing or machining, repair, battery change, or because one wears out?

| Merging helps when | Splitting helps when |
|---|---|
| FDM: complexity is free, so ribs, clips and standoffs join the wall | The part doesn't fit the bed, or no orientation avoids support |
| A joint would sit in the load path | Two regions want different print orientations for strength |
| Tolerances stack across the joint | One region wears and is cheap to replace alone |
| The joint needs its own seal | CNC: a pocketed block becomes two simple plates with less waste |

On CNC, a merged part that adds a setup can cost more than two simple parts and four screws. Count setups (CNC-2), not parts.

## First-guess sizes

Use these to draw the first version, then replace them with calculated numbers. All are *Blueprint defaults*.

| Feature | First guess |
|---|---|
| Enclosure wall, FDM | 2.0 mm (FDM-6), 2.5–3 mm over 150 mm long |
| Enclosure wall, CNC aluminium | 2–3 mm |
| Bracket or arm thickness, FDM | 1/10 of its unsupported length, at least 4 mm |
| Bracket or arm thickness, aluminium | 1/20 of its unsupported length, at least 3 mm |
| Shaft diameter | 1/10 of the distance between its bearings, at least 5 mm |
| Bearing spacing | 2–3 × shaft diameter, at least 1.5 × the overhang |
| Screw size | Close to the thickness of the thinner clamped part, M3 to start |
| Screw count on a lid | 4, one per corner; add mid-side screws from FAST-9 |
| Fillet where a wall meets a loaded floor or arm | Half the wall thickness |
| Outside edge break | 0.5 mm chamfer on metal, 0.8–1 mm on prints |
| Clearance between separate printed parts | 0.3 mm per side (FDM-10) |
| Space around a board | 0.5 mm in plane, 3 mm under it, 2 mm above its tallest part |

## Which skill for which question

| You're deciding | Read |
|---|---|
| Where each thing goes, how close, what goes on top | [layout](../layout/SKILL.md) |
| Whether it holds, how thick, ribs, arms, plates | [structure](../structure/SKILL.md) |
| PLA or PETG, aluminium or steel | [materials](../materials/SKILL.md) |
| Screw, clip, glue, pin, hinge, press fit | [joints](../joints/SKILL.md) |
| Which screw, how long, how many, where | [fasteners](../fasteners/SKILL.md) |
| Bearing or bushing, which size, how to hold it | [bearings](../bearings/SKILL.md) |
| Shafts, gears, belts, lead screws, springs, motors | [shafts-and-drives](../shafts-and-drives/SKILL.md) |
| Fillet or chamfer, where and how big | [edges](../edges/SKILL.md) |
| Clearances, fits, tolerance stacks, datums | [tolerances-and-fits](../tolerances-and-fits/SKILL.md) |
| Walls, lids, bosses, buttons, windows, vents, ports | [enclosures](../enclosures/SKILL.md) |
| Heat, water, dust, sun, vibration, noise | [environment](../environment/SKILL.md) |
| Whether it's finished | [design-review](../design-review/SKILL.md) |

## Worked example: a pan mount for a 400 g camera

The request is "something that turns my camera left and right". What an engineer writes down before any CAD:

- **Function.** Hold a 0.4 kg camera, turn it ±90°, stay where it's told.
- **Numbers.** Weight 0.4 × 9.81 = 3.9 N. The camera's centre of gravity sits 40 mm above the turntable and 20 mm off the axis. Someone will bump it: 50 N sideways at the lens, 40 mm up, so 2.0 N·m of tipping moment. The bump is the design load. The weight is 13 times smaller.
- **Fixed things.** The camera's 1/4-20 thread, the servo's shaft and ear holes, the tripod or table under it.
- **Load path.** Bump → camera plate → turntable → *bearing* → base → table. A beginner lets the servo's shaft carry the 2.0 N·m. The servo's own bearings aren't made for it, so the turntable gets its own bearing and the servo supplies torque only (DRV-3).
- **Bearing.** A pair of 61804 bearings (20 × 32 × 7) 20 mm apart sees 2000 N·mm ÷ 20 mm = 100 N each. Their static rating is 2320 N, so load isn't the issue. They were picked for the 20 mm bore, which lets the servo's horn and its cable pass through.
- **Joints.** The plate holds the camera with a bought 1/4-20 screw. The base closes with four M3 screws, because the servo has to come out if it fails.
- **Parts.** Turntable, base, bottom cover. The camera plate moves with the turntable, is the same material and never comes off, so it's the same part.
- **Not chosen.** A single large turntable bearing: one part fewer, but it's harder to buy with a second source, and the pair already has a static margin above 20.

Only now does the CAD start.

## Common mistakes

| Mistake | What to do instead |
|---|---|
| Drawing the box first and squeezing the insides in | Lay out the insides, then wrap the box around them |
| "Strong" by making everything thicker | Move material to the outside of the section, add a rib, shorten the span |
| Letting a motor, a connector or a board carry structural load | Give the load its own path to the frame |
| One clever part that needs supports in five places | Two simple parts and two screws |
| Copying a number from another project | Find the reason for the number, then see if it holds here |
| Six kinds of screw | One size and at most two lengths (MECH-8) |
| Leaving the wiring for later | Give wires a route and a bend radius at step 3 |

## Sources

The load cases, first-guess sizes and order of work are *Blueprint defaults*: sensible starting points, not a standard. Replace a load with your user's real one as soon as you know it. The sources for fasteners, bearings, materials and the rest are in their own skills.

## Your rules

<!-- Add your own design rules here, e.g.
- **HW-U1.** Everything I build must survive a 1.5 m drop.
-->
