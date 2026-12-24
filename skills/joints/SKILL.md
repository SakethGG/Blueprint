---
name: joints
description: How two parts should be joined, located and separated. Read at stage 4b before choosing screws, for every place two parts meet. Covers choosing between screws, snap fits, press fits, adhesives, pins, dovetails, magnets and hinges, how parts locate on each other, how to size a snap-fit hook, and how to design hinges, latches and sliding fits for printed and machined parts.
---

# Joints: how parts meet

## Design thinking

A joint does three separate jobs: it **locates** (puts the part in the right place), it **carries load**, and it **holds** (stops the part coming away). Most bad joints ask one feature to do all three. Good ones share the work: a lip locates and takes the sideways load, and two screws only hold it shut.

Every joint is also a place where stiffness, sealing, tolerance and time are lost. So before you ask "which joint?", ask "do I need one?" (HW-4).

## Rules

- **JOIN-1. Choose by how it comes apart.** Never, rarely, often, or by the user without tools. The [choice table](#1-choose-the-joint) starts from that.
- **JOIN-2. Locate, then load, then hold.** Name the feature that does each job. If one feature does two, say why that's safe.
- **JOIN-3. Locate with one round and one long.** One pin or boss in a round hole sets the position. A second in a slot sets the angle. Two round holes on two round pins fight each other (HW-6).
- **JOIN-4. Load presses parts together.** Arrange the joint so that the working load closes it (compression, or a hook pulled tight), not opens it (peel, prying).
- **JOIN-5. Printed joints are loaded along the layers.** Hooks, pins and clips that pull or bend across layer lines break at a third to a half of the strength (FDM-13, PROOF-2). If the part must stand that way on the bed, print the hook as a separate piece lying down, or use a screw.
- **JOIN-6. Every snap fit has its strain calculated.** Below the limits in [snap fits](#2-snap-fits).
- **JOIN-7. A snap fit is relaxed when it's closed.** A hook left bent under load creeps and lets go within weeks.
- **JOIN-8. Glue in shear, never in peel.** Overlap the parts at least 3 × the thinner one's thickness.
- **JOIN-9. No press fit between two printed parts under load.** Plastic relaxes. Use crush ribs for location, and a screw, glue or pin to hold.
- **JOIN-10. Pins, not printed pegs, where it matters.** A 3 mm steel dowel costs almost nothing, and it's straight, round and strong in every direction.
- **JOIN-11. Every joint the user opens is obvious.** They can see where to press, slide or pull, and it takes under 30 N.
- **JOIN-12. Lead-ins on everything that enters something.** 30° by at least 1 mm on prints, 0.5 mm on machined parts (EDGE-7).

## 1. Choose the joint

| How it comes apart | First choice | Second choice |
|---|---|---|
| **Never** | Make it one part (HW-4) | Epoxy with an overlap and locating pins. Rivets in sheet |
| **Rarely** (repair, a few times) | Screws into inserts or tapped holes | Snap fit with a hidden release slot |
| **Often, with a tool** | Screws into metal threads, captive if possible | Quarter-turn fastener |
| **Often, by hand** | Snap latch, thumbscrew, magnets, sliding cover | Bayonet twist |
| **While running** (it moves) | Bearing or bushing: [bearings](../bearings/SKILL.md) | Flexure for small angles |

| Joint | Strong in | Weak in | Cost to the user |
|---|---|---|---|
| Screws | Everything | Vibration without locking | A tool, a minute each |
| Snap fit | Speed, no hardware | Fatigue, heat, wrong print orientation | None |
| Press fit (metal) | Alignment, torque | Needs ±0.01 mm | A press |
| Dowel pins | Shear, repeatable position | Don't hold axially | Reamed holes |
| Glue | Shear over a large area | Peel, heat, no way back | Waiting |
| Dovetail or slide | Guiding, no hardware | Needs a lock at the end | Fit tuning |
| Magnets | Open and close feel | Shear, shock. They wipe nothing else but they do upset compasses | Glue them in, mind the poles |
| Heat staking | Boards onto plastic posts | Never comes apart | A soldering iron |

## 2. Snap fits

The common one is the cantilever hook: a beam of length L, thickness t and width b, with a hook that must bend out of the way by the undercut y.

**Strain at the root** when it bends (straight beam, constant thickness):

> ε = 1.5 × t × y ÷ L²  so the largest undercut is y = 0.67 × ε × L² ÷ t

**Keep ε under:**

| Material | Closed once | Opened repeatedly |
|---|---|---|
| PLA, printed flat (hook bends along the layers) | 2.0% | 1.2% |
| PETG, printed flat | 3.6% | 2.1% |
| Polycarbonate (moulded figure) | 4.0% | 2.4% |
| PC/ABS (moulded figure) | 2.5% | 1.5% |
| Any plastic, bending across layers | Don't | Don't |

The PC and PC/ABS figures are Bayer's. The PLA and PETG figures apply Bayer's method (70% of the yield strain once, 60% of that for repeated use) to Prusa's printed-specimen data. For another plastic, do the same with its datasheet.

**Force to bend it:** P = b × t² × E × ε ÷ (6 × L). **Force to push it on:** W = P × (μ + tan α) ÷ (1 − μ × tan α), with α the lead-in angle and μ about 0.3.

*Example.* PETG hook: t = 1.6, L = 12, b = 6, undercut 1.0 mm. ε = 1.5 × 1.6 × 1.0 ÷ 144 = 1.7%, under 2.1%, so it survives repeated use. P = 5.3 N, and at a 30° lead-in it takes 5.7 N per hook to close. In PLA the same hook is over 1.2%: make it 15 mm long and it drops to 1.1%.

Run it: `python3 -m calc snap --thickness 1.6 --length 12 --width 6 --undercut 1.0 --material PETG --repeated`.

**Shape it well:**

| Feature | Value |
|---|---|
| Length to thickness | At least 6:1, 8–10:1 is easy |
| Thickness | At least 1.2 mm printed (3 beads), 1.6 is better |
| Width | At least 5 mm |
| Taper | Thin the beam to half its thickness at the hook end. It then bends over 60% further at the same strain |
| Root fillet | At least 0.5 × t, on the stretched side (EDGE-3). A sharp root is where they all break |
| Lead-in angle | 25–35° to push on |
| Holding angle | 45° to pull off by hand, 80–90° to stay until released |
| Undercut | 0.5 mm at least on a print, or the clearance eats it |
| Clearance when closed | 0.2–0.3 mm, and the beam straight (JOIN-7) |
| Stop | Something limits the bend to 1.5 × the undercut, so nobody snaps it off |

**How many?** At least two, facing each other or opposite a fixed tongue. One every 40–60 mm on a lid, and always near the corners, because a lid lifts at its corners first. A lid with **tongues on one edge and two hooks on the other** is the easiest to print, close and open.

**Alternatives:** an annular ring for round caps, a torsion lever for a push-to-release latch, a U-shaped arm when there's no room for length.

## 3. Lips, tongues and alignment

Two halves of a box need more than screws. Without a lip, the walls bow and the seam shows.

| Feature | Value |
|---|---|
| Lip height | 1.5–2.5 mm |
| Lip thickness | Half the wall, at least 1.0 mm printed |
| Gap beside the lip | 0.2–0.3 mm per side (FDM-10) |
| Gap above the lip | 0.3–0.5 mm, so the outside faces meet and the lip doesn't |
| A deliberate shadow gap | 0.5 mm. It hides a mismatch better than a flush seam does |

- Put the lip on the part whose inside is prone to bowing inward, usually the base.
- Break the lip at the connectors, and wherever a hook sits.
- A lip also carries sideways load, stops light and slows dust.

**Dowel pins** for machined parts: two pins as far apart as the part allows. Ream one hole round (H7) and make the other a slot along the line between them. Pin diameter about the same as the screws, press length 1.5–2 × the diameter. For printed parts, model the hole 0.1–0.2 mm over the pin and glue it, or let crush ribs grip it.

## 4. Press fits

In metal, use an ISO fit ([tolerances-and-fits](../tolerances-and-fits/SKILL.md)). H7/p6 is the usual light press for locating, held by friction only.

In printed plastic, a plain press fit depends on the printer and relaxes within days. Use **crush ribs**: a hole 0.3 mm oversize with 3 thin ribs standing 0.2–0.3 mm proud, which deform to suit. They locate well and hold a little. Then add something that really holds.

## 5. Adhesives

| Joint | Use | Prepare |
|---|---|---|
| Metal to metal, structural | Two-part epoxy | Abrade, wipe with isopropyl alcohol |
| Cylindrical metal in metal | Retaining compound | Clean, 0.05 mm gap |
| PLA or PETG to itself | Cyanoacrylate gel, or epoxy | Sand both faces |
| ABS or ASA to itself | Solvent weld (acetone) | Good ventilation: say so in the guide |
| Magnet or insert into plastic | Epoxy, in a pocket that also traps it | Roughen the magnet |
| Seal that must stay soft | Silicone, neutral cure near electronics | Acid-cure silicone corrodes copper |

- Gap 0.1–0.2 mm. Zero gap squeezes the glue out, and a big gap is weak.
- Area: at least 3 × the overlap you think. Design to 1/5 of the datasheet's shear strength.
- Give the glue somewhere to go: a chamfer or a small groove.
- Locate with pins or a lip while it cures.

## 6. Hinges and flexures

| Type | Use | Numbers |
|---|---|---|
| Steel pin through printed knuckles | The default. Lids, arms, doors | Pin 2–4 mm, knuckle wall at least the pin's diameter, 0.2 mm gap on the pin, 0.4 mm between knuckles, 3 or 5 knuckles |
| Bought hinge | Heavy or often used | Follow its drawing |
| Print-in-place hinge | Toys and demonstrations | 0.76 mm clearance at least (FDM-11), cones at 45° |
| Living hinge | Thin PP or TPU only | 0.4–0.6 mm thick, printed flat, bending across the bead direction. PLA and PETG crack |
| Flexure | Small precise motions, under 5° | Long, thin, filleted ends, stress under a quarter of yield for a long life |

- The hinge line needs the box's edges cleared: put the pin's centre outside the wall, or chamfer both edges by the wall's thickness.
- Two hinges, as far apart as possible, on one straight line.
- Give the door a stop at its end of travel, so the hinge isn't the stop.

## 7. Sliding covers, dovetails, bayonets and magnets

- **Dovetail:** 60° sides, 0.2–0.3 mm clearance per face on prints, sliding length at least 1.5 × its width. Add a taper of 1:50 so that it only tightens at the end. On CNC it's a special cutter (CNC-3): use a bolted strip instead.
- **Battery cover:** slides 5–10 mm, with one flexible tab that clicks. Never a screw the size of a grain of rice.
- **Bayonet:** three lugs, 20–60° of turn, a ramp of 3–5° and a small dimple to click into.
- **Magnets:** always in shear-proof pockets, with the pull taken by magnets and the sideways load by a lip. Magnet pull halves with every fraction of a millimetre of gap, so check the maker's curve at your real gap. Mark the poles in the guide.

## Worked example: a 120 × 80 mm battery-powered sensor box, opened twice a year

- **Comes apart:** rarely, by hand if possible. Candidates: four screws, or tongue and hooks.
- **Chosen:** two tongues on the back edge, two PETG hooks at the front, a 2 mm lip all round.
- **Locates:** the lip. **Carries load:** the lip (sideways) and the base's rim (down). **Holds:** the tongues and hooks.
- **Hooks:** printed as part of the lid. The lid prints face down, so the hooks stand up and would bend *across* the layers. JOIN-5 says no.
- **So:** either turn the hooks 90° so they bend in the lid's plane, or use screws. The box has room beside the lip, so the hooks lie in the plane, 15 mm long, 1.6 mm thick, with a 1.0 mm undercut: ε = 1.1%, against 2.1%.
- **Not chosen:** four M3 screws. They're stronger, but nothing here needs the strength, and the user would need a driver to change a battery.

## Common mistakes

| Mistake | Fix |
|---|---|
| Hooks standing up from the bed | Turn them into the layer plane, or use screws |
| Hook too short and thick, "for strength" | Longer and thinner. Strain grows with t and falls with L² |
| Two halves located only by their screws | A lip, or two pins |
| Two tight round pins | One round hole, one slot |
| Glue butt joints | Overlap or add a tongue |
| Lid sealing, locating and latching on the same 2 mm of edge | Give each job its own feature |

## Sources

Read directly: Bayer MaterialScience, *Snap-Fit Joints for Plastics* (permissible strain rule, one-time and repeated limits, the PC and PC/ABS values, taper gain, deflection and mating force); Prusa's PLA and PETG datasheets (yield strains). Metal fits follow ISO 286. Everything else is a *Blueprint default*: tune it on your printer.

## Your rules

<!-- Add your own joint rules here, e.g.
- **JOIN-U1.** Lip clearance 0.15 mm on my printer.
-->
