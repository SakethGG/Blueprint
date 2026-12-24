---
name: structure
description: How to make a part strong and stiff enough without wasting material. Read at stage 4b for every bracket, arm, frame, plate, lid or mount that carries load, and before running FEA, and at stage 2 when a long arm or a heavy load decides the size. Covers load paths, choosing a section, ribs and gussets, beam and torsion formulas, deflection limits, buckling, stress concentration, print direction, drop loads, and how to prove the result by hand and with the fea skill.
---

# Structure: load paths, sections, ribs, and proving that it holds

## Design thinking

Force flows through a part like water, from where it enters to where it leaves, and it takes the **stiffest** route, not the one you drew it for. Good structure is a short, direct route with no sudden narrowing. Three ideas do most of the work:

1. **Shorten it.** Bend of an arm grows with length cubed. Half the length is an eighth of the sag.
2. **Move material away from the middle.** Bending stiffness grows with depth cubed. Twice the depth is eight times the stiffness for twice the material.
3. **Triangulate or close it.** A triangle pulls and pushes instead of bending. A closed box resists twist 50 times better than the same box with a slit.

Adding thickness everywhere is what you do when you haven't found the load path.

## Rules

- **STR-1. Draw the load path first.** For each load case, name every part and joint from the load to the ground, in order. A gap in the list is a failure waiting to happen.
- **STR-2. Stiffness and strength are separate checks.** Do both, stiffness first (HW-8).
- **STR-3. Deflection has a limit.** Use the [deflection table](#deflection-limits), or a number from the requirement.
- **STR-4. Turn sections so that the depth faces the load.** A flat bar on its edge, not on its face.
- **STR-5. Add a rib before you add thickness.** Rib thickness 0.5–0.8 × the wall on prints (at least 1.2 mm), 1 × on machined parts. Height up to 5 × the wall on prints and 4 × the rib's thickness on CNC (CNC-6). Spacing at least 2 × the wall.
- **STR-6. Ribs run along the load, from support to load,** and end by running into another wall, a boss or a taper. A rib that stops dead in the middle of a plate moves the crack to its end.
- **STR-7. Closed sections for twist.** Box or tube, or an X of diagonal ribs. Never an open channel.
- **STR-8. No sudden change** of thickness or direction in a loaded region. Blend over at least 3 × the step, and fillet every inside corner in the load path (EDGE-3).
- **STR-9. Holes go where stress is low:** on the middle line of a beam, away from the root, and never next to a fillet.
- **STR-10. Printed parts carry load along the layers.** Orient the part so that the main pull lies in the layer plane. Across the layers, use the weaker figure in [materials](../materials/SKILL.md) (MAT-3).
- **STR-11. Slender parts in compression get a buckling check,** when they're longer than 10 × their least thickness. Margin at least 3 (PROOF-2).
- **STR-12. Loads enter over an area.** Spread a point load with a washer, a boss or a plate, so that it doesn't dent or split what's under it.
- **STR-13. Supports go wide.** Mount to the widest base the space allows. Joint forces fall in proportion to the base's width.
- **STR-14. Prove it twice.** A hand calculation always. FEA as well for anything critical, and they agree within 25% (PROOF-3, MECH-13).
- **STR-15. Then take material away** where the FEA or the formula says stress is under a tenth of the limit, if mass or cost matters. Not before.

## Formulas you'll use

F is force in N, L length in mm, E modulus in MPa, I second moment of area in mm⁴, M moment in N·mm. σ = M × c ÷ I, with c the distance from the middle to the outer face.

| Case | Largest moment | Largest sag |
|---|---|---|
| Arm, load at its tip | F L | F L³ ÷ (3 E I) |
| Arm, load spread along it (total W) | W L ÷ 2 | W L³ ÷ (8 E I) |
| Beam on two supports, load in the middle | F L ÷ 4 | F L³ ÷ (48 E I) |
| Beam on two supports, spread load | W L ÷ 8 | 5 W L³ ÷ (384 E I) |
| Beam clamped at both ends, load in the middle | F L ÷ 8 | F L³ ÷ (192 E I) |
| Shaft in twist, torque T | – | angle = T L ÷ (G J) rad |

| Section | I | J (twist) |
|---|---|---|
| Rectangle, width b, depth h | b h³ ÷ 12 | about b t³ ÷ 3 for a thin one, t the thickness |
| Solid round, diameter d | π d⁴ ÷ 64 | π d⁴ ÷ 32 |
| Tube, D outside, d inside | π (D⁴ − d⁴) ÷ 64 | π (D⁴ − d⁴) ÷ 32 |

The real end of an arm is rarely perfectly clamped. In a screwed plastic joint, expect up to twice the calculated sag, and say so in the proof.

### Deflection limits

*Blueprint defaults*, when the requirement gives no number.

| Part | Limit |
|---|---|
| Anything a person sees or touches | Length ÷ 200 at the normal load |
| Lid or panel under a 20 N press | 0.5 mm, and it touches nothing inside |
| Sensor, camera or laser mount | What its accuracy allows: 1 mrad is 0.1 mm at 100 mm |
| Shaft at a gear or pulley | 0.1 mm (DRV-2) |
| Board between its screws | 0.5% of the distance, or solder joints crack |
| Moving part near a fixed one | A third of the gap |

## Procedure

1. Load cases, from the domain pack or HW's [default table](../hardware-design/SKILL.md#default-load-cases). Write each with force, point and direction.
2. Load path for each (STR-1). Look for places where the load turns a corner, passes through one small joint, or crosses layers.
3. Simplify each part to a beam, a plate or a strut.
4. Solve the formula **backwards** for the size you need, from the deflection limit.
5. Check the stress at that size against yield ÷ margin (PROOF-2): 1.5 in metal, 2.0 where failure can hurt, 3.0 on ultimate for printed plastic.
6. Check the joints at each end. They usually fail before the part does.
7. Shape it: depth, ribs, gussets, fillets.
8. FEA if MECH-13 asks for it. Compare. Explain any gap over 25%.
9. Write the proofs.

### Worked example: a printed arm

*Hold 5 kg (50 N) at 150 mm, with under 1 mm of sag. PETG, E = 1500 MPa.*

- Needed I = F L³ ÷ (3 E × 1 mm) = 50 × 150³ ÷ 4500 = **37 500 mm⁴**.
- A 20 × 10 mm bar lying flat has I = 1 667: it sags 22.5 mm. The same bar on its edge has I = 6 667 and sags 5.6 mm. Same plastic, four times stiffer.
- At 20 mm wide it needs a depth of **28 mm**.
- Stress there: 50 × 150 ÷ (20 × 28² ÷ 6) = 2.9 MPa. PETG yields at 47 MPa along the layers. **Stiffness decided this, by a factor of 16.** That's normal.
- Better: a triangle. A 20 × 8 mm top bar, with a 20 × 8 mm strut from 140 mm out down to the wall 100 mm below, sags about 0.4 mm with 60% of the plastic. The strut carries 92 N in compression and buckles at about 430 N, a margin of 4.6. The strut must reach nearly to the load: start it at 100 mm and the last 50 mm of bar sags 5 mm on its own.
- In aluminium the same arm needs a depth of 8 mm, because E is 46 times higher.
- Run it: `python3 -m calc beam --case arm_tip --load 50 --length 150 --material PETG --width 20 --sag 1.0`. Give no depth and it works out the one you need.
- Now the joint: 7500 N·mm at the wall over screws 40 mm apart is about 190 N on the upper pair. That's 95 N each: over the 90 N an M3 insert is allowed (FAST tables). Go 50 mm apart, or bolt through. **The joint was the weak point,** as usual.

### Worked example: a rib

A 20 mm wide strip of 3 mm plate has I = 45 mm⁴. One rib, 1.8 mm thick and 8 mm tall, down its middle raises that to 473: **ten times stiffer for 24% more material**. To get the same from thickness alone, the plate would have to be 6.6 mm thick, more than double the weight.

*A turntable's platter, 5 mm of PLA, must take a hand leaning 50 N on its edge, 70 mm out from the hub, with 0.35 mm of sag.* The strip that carries it is about 60 mm wide. On its own it sags 4 mm. Give the calculator the ribs, and it works out how tall they must be and checks STR-5:

```bash
python3 -m calc beam --case arm_tip --load 50 --length 70 --material PLA --width 60 --depth 5 --ribs 3
```

Three ribs of 3.5 × 11 mm under each strip do it. That's 62% of the plastic that a plain plate as stiff would take, 11.2 mm thick.

## Plates, lids and boxes

- A flat panel is the floppiest shape there is. Give it a rim, a curve, a step or ribs. A 3 mm turned-down edge around a lid does more than another millimetre of thickness.
- Rib grids: ribs both ways, spaced 15–25 × the wall's thickness. Triangles instead of squares if it also twists.
- An open box twists. Its lid, screwed down all round, is what makes it stiff. If the lid must carry that load, say so, and use FAST-9's spacing.
- Corners where three walls meet are the strongest points of a box. Mount things there.

## Brackets and gussets

- An L-bracket fails at its inside corner. Add a **gusset**: a triangle reaching at least half-way along both legs, or two, one at each edge.
- Put the gusset where it's pushed, not pulled, if it's printed across layers.
- Print an L-bracket **on its side**, so that the layers follow the L. Printed standing up, the corner is a layer line and it snaps there.
- Screws on the pulled side, close to the corner (FAST-8).

## Twist

A 20 mm tube with a 2 mm wall is **60 times** stiffer in twist than the same tube with a slit down its side. So close the section, or tie the open side across with screwed-on plates or diagonal ribs. A channel with a bolted cover counts as closed only if the screws are close together, at most 1.5 × the channel's width apart.

## Buckling

Euler's load for a slender strut: P = π² × E × I ÷ (K L)².

| Ends | K |
|---|---|
| Both pivoted | 1.0 |
| Both clamped | 0.5 in theory, use 0.65 |
| One clamped, one free (a post) | 2.0 in theory, use 2.1 |

A 6 mm aluminium rod 200 mm long, pivoted at both ends, buckles at 1080 N, so it may carry 360 N at a margin of 3 (`python3 -m calc strut --length 200 --diameter 6 --material 6061-T6 --ends pivoted --load 360`). The formula is for long, thin struts. For short, thick ones, check plain compression as well. Thin walls also buckle locally: keep unsupported printed walls under 25 × their thickness in the direction they're pushed.

## Stress raisers

Stress crowds round holes, notches and sharp corners.

| Feature | Raises stress by about |
|---|---|
| Small round hole in a wide pulled plate | 3 × |
| Shoulder with r = 0.1 × d, in bending | 1.7 × |
| Sharp shoulder, r = 0.02 × d, in bending | 2.7 × |
| Really sharp inside corner | More than you can calculate: always fillet it |

Ductile metal under a steady load forgives this by yielding a little at the point. Printed plastic, cast metal, carbon plate and anything that sees many cycles do not. For those, multiply.

## Drops and shocks

A dropped device lands with energy m × g × h. Its peak force depends on how far things give: F ≈ m g h ÷ s, with s the crush or flex distance.

*Example:* 150 g from 1 m is 1.5 J. If it stops in 2 mm, the average force is 740 N, or 500 g. With a 6 mm TPU bumper that squashes 4 mm, it halves.

- Give corners something to give: a radius, a bumper, a rib that crushes.
- Heavy items inside (batteries) hit the case like hammers. Trap them on all six sides, with foam.
- Never let a display or a connector be the first thing to touch the floor. Recess it by at least 0.5 mm.
- Linear FEA can't prove a drop (PROOF-7). Use the steady load above as an estimate, and test.

## Vibration

- First natural frequency of a mass m on something of stiffness k: f = √(k ÷ m) ÷ 2π. A quick check: f ≈ 15.8 ÷ √(sag in mm under its own weight).
- Keep f at least 20% away from every steady exciting frequency (PROOF-2, kind `frequency`): motor turns per second, twice that, and blades × turns per second.
- Too low? Shorten, deepen, lighten the tip. Can't? Go the other way and mount it softly, with f under half the exciting frequency.

## Printed parts

- **Walls beat infill.** Strength lives in the perimeters. Go from 2 to 4 or 6 walls before raising infill above 30%.
- Solid regions where screws clamp and pins bear.
- For strength in every direction, run a **metal screw or threaded rod through the layers** and tighten it. The print is then always squeezed, and plastic is good at that.
- Split a part that needs strength two ways into two parts, each printed in its best direction.
- Design to the datasheet's **printed-specimen** values, in the right direction, divided by 3. Never to the filament's headline number.

## Record it

- **What each part carries,** in `load` on its entry in `mechanical.parts`: what and how hard, "the lamp, 10 N at the tip". Write `none` when it only covers or locates something. The `proofs` gate at stage 4b asks for a proof of each part that carries something:

```bash
python3 -m calc beam --case arm_tip --load 10 --length 150 --material PETG --width 20 --depth 28 --proof P-MECH-1 --decision "mechanical.parts#arm"
```

- Studies in `mechanical.studies`, results under `proofs/`, and proofs in `proofs.4b` with their hand cross-check.
- For a non-engineer: "The arm sags 0.9 mm with 5 kg on it, and would hold 16 times that before bending for good" (PROOF-10).

## Common mistakes

| Mistake | Fix |
|---|---|
| 100% infill as a strength plan | More walls, better direction, more depth |
| Rib on the wrong axis | Depth in the load's direction |
| Strong arm, weak screws | Check the joint first |
| FEA with a face "fixed" that is really two screws | Fix the screw holes, not the face |
| Reading peak stress at a sharp corner | It grows without limit as the mesh gets finer. Add the real fillet, then read it |
| Only checking gravity, when a bump is ten times larger | Default load cases |

## Sources

Beam, torsion and buckling formulas are standard: *Roark's Formulas for Stress and Strain* and Shigley. Confirm the formula number when you cite it in a proof (PROOF-4). Stress raisers: Shigley's first estimates and Peterson. The PETG figures come from Prusa's datasheet. Every worked number was calculated from the formulas shown. Rib, spacing and deflection limits are *Blueprint defaults*, unless a rule ID is named.

## Your rules

<!-- Add your own structure rules here, e.g.
- **STR-U1.** Anything over a bed or a desk: margin 4.
-->
