---
name: shafts-and-drives
description: How to size shafts and choose what turns or pushes them. Read at stage 2 when a device moves something, to size the motor and pick the drive, and at stage 4b before modelling shafts, gears, belts, lead screws, couplings, springs or motor mounts. Covers shaft diameter, holding hubs on shafts, couplings, motor sizing, gear and belt choices for printed and bought parts, lead screws, compression springs, end stops and guarding.
---

# Shafts and drives: turning, pushing and holding things that move

Read with [bearings](../bearings/SKILL.md): a shaft and its bearings are one design.

## Design thinking

Work **backwards from the thing that moves**. What force or torque does it need, how fast, how far, how precisely, and what happens when it jams or loses power? Then choose the drive that turns a motor's fast, weak rotation into that. Then the motor. People who pick the motor first end up designing around it.

Each part of a drive has one job. The motor makes torque. The coupling passes torque and forgives misalignment. The bearings carry sideways load. The screw or belt changes motion. The guide keeps it straight. Trouble starts when one of them does its neighbour's job.

## Rules

- **DRV-1. Shaft diameter is calculated** from bending and torque together, then rounded up to a standard bore: **3, 4, 5, 6, 8, 10, 12, 15, 17, 20, 25 mm**.
- **DRV-2. Stiffness too.** Under load, the shaft bends less than 1/3000 of its span between bearings (*Blueprint default*), and less than 0.1 mm where a gear or pulley sits.
- **DRV-3. Motors give torque only.** Side loads and tipping go to separate bearings, unless the datasheet's radial load limit covers them with a margin of 2.
- **DRV-4. A shaft on two bearings meets a motor through a flexible coupling.** Motor bearings plus two shaft bearings on one rigid line is four supports for one shaft: something bends (BRG-1).
- **DRV-5. Keep what pulls sideways next to a bearing.** Pulley and gear centres within 1.5 × the shaft's diameter of the nearest bearing.
- **DRV-6. Torque passes by shape or clamp, not by a point.** Choose from [holding a hub](#2-hold-a-hub-on-a-shaft).
- **DRV-7. Every set screw sits on a flat.** Two screws at 90°, or one on a flat and one opposite. Threadlocked.
- **DRV-8. Belts keep at least 6 teeth engaged** on the smallest pulley. Fewer, and the teeth shear or skip.
- **DRV-9. Every belt can be tightened,** by a slotted motor mount or an idler, over at least 3% of the centre distance, and locked there.
- **DRV-10. Gears mesh with a little play.** Never none. Printed gears need 0.1–0.2 mm.
- **DRV-11. One stage of gears stays under 5:1,** a belt stage under 4:1. Need more? Use two stages, a worm, or a gear motor.
- **DRV-12. Motor margin.** At the working speed, the motor's torque is at least 2 × the calculated worst case for steppers and hobby servos, 1.5 × for motors with a published continuous rating.
- **DRV-13. Design for the stall.** When the mechanism jams or hits its stop, the motor's full torque goes through every part. Either everything survives it, or a clutch, a current limit or a weak link gives way first, on purpose.
- **DRV-14. Both ends of travel have a hard stop,** and a switch or a homing method before it.
- **DRV-15. Say what happens when power is lost.** It stays, it falls or it springs back. If a fall could hurt somebody, use a self-locking drive, a brake or a counterweight.
- **DRV-16. Fingers stay out.** Guard every belt, gear and pinch point that moves with more than 10 N or faster than a hand can dodge. Gaps are under 4 mm (a fingertip can't enter) or over 25 mm (a finger can't be crushed), the values ISO 13857 and ISO 13854 use. The guide carries a `pinch` warning (R11).
- **DRV-17. A thrust load has a thrust path.** The axial force of a lead screw goes into a bearing in the frame, not into the motor.
- **DRV-18. Springs stay inside their range.** Coil ratio D ÷ d between 4 and 12, and at most 80% of the travel to solid. A squashed spring is never the stop.

## 1. Size the shaft

1. Find the bearing loads ([bearings](../bearings/SKILL.md), step 2), then the largest bending moment M. For a load F hanging a distance a outside the bearing, M = F × a.
2. Find the torque T in the shaft: the motor's stall torque × the ratio, not the running torque (DRV-13).
3. Calculate the diameter, with n = 2 for steel in ordinary use (PROOF-2 for anything critical):

> d = ∛[ 16 n ÷ (π × S_y) × √( 4 (K_b M)² + 3 (K_t T)² ) ]

| Where | K_b bending | K_t torsion |
|---|---|---|
| Plain, smooth shaft | 1.0 | 1.0 |
| Shoulder with a good fillet (r = 0.1 × d) | 1.7 | 1.5 |
| Shoulder with a sharp fillet (r = 0.02 × d), as at a bearing | 2.7 | 2.2 |
| Milled keyway | 2.1 | 3.0 |
| Circlip groove | 5.0 | 3.0 |

*Example.* The pulley from the bearing skill: 80 N at 15 mm, so M = 1200 N·mm, with T = 500 N·mm. Steel with S_y = 350 MPa, a well-filleted shoulder, n = 2: d = 5.0 mm. Choose **6 mm or 8 mm**. The 8 mm shaft weighs little more, is 3 times as stiff as the 6 mm, and fits a 608.

Run it: `python3 -m calc shaft --moment 1200 --torque 500 --yield 350 --feature shoulder`.

4. Check the bend with the beam formulas in [structure](../structure/SKILL.md).
5. If the shaft turns while the load stays put, every turn is a full stress cycle. Do the fatigue proof (PROOF-1: over 10⁴ cycles).

**Design the shape:**

- Largest in the middle, stepping down to the ends, so that parts slide on from both sides.
- Each step is a shoulder that locates something. Step height follows the bearing's d_a (BRG-7), otherwise 10–20% of the diameter.
- Keep grooves, cross holes and keyways away from where the bending is largest.
- For one-off builds, avoid turning at all: a bought ground rod with collars and spacers does the same job.

**Material:** ground steel rod (silver steel, C45 or 1045) for ordinary shafts, hardened rod for ball bushings, stainless 304 for wet and light, aluminium only for slow, lightly loaded ones. Printed shafts are knobs, not shafts, with one exception: a short, fat, slow one, like a turntable's 20 mm spindle. It's printed standing up, so it bends across its layers, where it's half as strong, and it's brittle, so it needs a margin of 3. The calculator does both when you name the plastic:

```bash
python3 -m calc shaft --moment 4500 --material PETG --feature plain --diameter 20
```

That one passes with 4.1. Cut a shoulder into it for the bearing and it drops to 2.4 and fails: use a spacer instead of a shoulder, or put a metal screw through its length to take the pull.

## 2. Hold a hub on a shaft

| Method | Torque | Use | Watch out for |
|---|---|---|---|
| **D-flat and set screw** | Low | Small motors, pulleys | DRV-7. It works loose under reversing load |
| **Clamp hub** (split, one screw) | Medium | Couplings, collars, arms. The best for prototypes | Needs a round, clean shaft and a real slit |
| **Key** (3 × 3 on 8–10 mm, 4 × 4 on 10–12 mm shafts) | High | Machined hubs | Weakens the shaft, see the table above |
| **Cross pin or spring pin** | Medium | Permanent joints | Pin diameter up to a quarter of the shaft's |
| **Bolted flange hub** | High | Wheels and printed gears: screws carry the torque into the plastic at a large radius | Room |
| **Splined or servo horn** | As rated | Servos | **Never print the spline.** Screw the bought horn into a printed pocket |
| **Press fit** | High in metal | Machined parts | Not in plastic (JOIN-9) |

**Printed hubs:** a D-bore splits along the layers. Use a metal hub bolted to the print, or trap a nut for the set screw in the print, with at least 4 mm of plastic outside it. Spread torque to a radius of at least 3 × the shaft's.

## 3. Couple two shafts

| Coupling | Forgives | Use |
|---|---|---|
| Rigid | Nothing | Extending a shaft that has only one other support |
| Beam (helical cut) | A little angle and offset | Encoders, small lead screws |
| Jaw with a rubber spider | Angle, offset, shock | The general default |
| Oldham | Offset | Misaligned frames |
| Bellows or disc | Angle, no backlash | Precise servo drives |

Leave a 1–2 mm gap between the two shaft ends, and give access to the clamp screws.

## 4. Choose the drive

| You need | Use | Why not the others |
|---|---|---|
| Distance between motor and load, quiet, light | **Toothed belt** | Gears are noisy, chains are dirty |
| Compact, high ratio, slow | **Bought gear motor** | Printed gearboxes wear and play |
| Big slow force along a line | **Lead screw** | Belts stretch |
| Fast motion along a line | **Belt**, or a rack | Screws whip |
| Precise motion along a line | **Ball screw**, with a rail | Lead screws have play unless preloaded |
| It must hold with the power off | **Worm gear**, or a fine lead screw | The others run backwards |
| A small swing, on a budget | **Hobby servo and link** | |
| On or off, short stroke | **Solenoid**, or a cam | |

### Toothed belts (GT2, 2 mm pitch)

- Pitch diameter = teeth × 2 ÷ π: 16 teeth is 10.19 mm, 20 is 12.73, 36 is 22.92, 60 is 38.20.
- Belt pull = torque ÷ pitch radius. A 0.4 N·m motor on a 20-tooth pulley pulls 63 N: that's also the load on its shaft, before you add tension.
- **The motor's own shaft often can't take that** (DRV-3). A NEMA 17 that allows 28 N may see 14 N, which is 0.089 N·m on 20 teeth. Three ways out, cheapest first:
  1. **A lower current limit.** The belt pulls only as hard as the motor turns. If the load needs little torque, set the driver so the motor can't give more. It runs cooler too. `python3 -m calc stepper --limit 0.4 --supply 12 --coil-ohm 2.1 --rated 1.5 --holding 0.42` prints the most it pulls in a jam at that limit: 0.079 N·m.
  2. **A bigger pulley on the motor.** Twice the teeth, half the pull, and half the ratio.
  3. **The pulley on its own two bearings,** turned by the motor through a flexible coupling (DRV-4).

  Check it at the current limit, not at the running load, because a jam pulls that hard (DRV-13): `python3 -m calc belt --small 20 --big 60 --centre 60 --torque 0.08 --shaft-limit 28`.
- Teeth engaged on the small pulley = teeth × wrap ÷ 360°, with wrap = 180° − 2 × asin((D − d) ÷ 2C). A 20 and a 60 tooth pulley 60 mm apart: wrap 155°, 8.6 teeth. That passes DRV-8.
- Run it: `python3 -m calc belt --small 20 --big 60 --centre 60 --torque 0.4` gives the wrap, the teeth engaged, the pull and the belt length.
- Use at least 16 teeth on any pulley the belt drives, and a 6 mm wide belt to start. Take the working tension from the belt maker, and go to 9 or 10 mm if the pull exceeds it.
- Idlers: toothed ones against the teeth, smooth ones against the back. Put the tensioner on the slack side.
- Flange at least one pulley, or the belt walks off.
- **Pulleys are bought.** Printed ones work for a while, if at all.

### Gears

- **Same module** on both gears. Pitch diameter = module × teeth. Centre distance = module × (z₁ + z₂) ÷ 2, plus the play from DRV-10.
- **Teeth:** at least 17 on the small gear with the usual 20° pressure angle, or its roots are undercut. 12 is possible with a shifted profile.
- **Tooth numbers with no common factor** (17 and 60, not 20 and 60) wear evenly.

| | Printed (FDM) | Bought metal or POM |
|---|---|---|
| Module | At least 1.0 with a 0.4 mm nozzle, 1.5 for load | 0.5, 0.8, 1.0 |
| Face width | 8–12 × module | 6–10 × module |
| Material | PETG or nylon. Pair with a different plastic or a metal gear | |
| Type | Herringbone: quiet, self-centring, and free to print | Spur |
| Play | 0.1–0.2 mm on centre distance | 0.02–0.05 mm |
| Print | Flat on the bed, 4 or more walls, 100% infill near the teeth | |

- **Quick strength check:** bending stress at a tooth's root ≈ F ÷ (b × m × Y), with Y about 0.3 at 17–20 teeth and 0.4 at 60. Keep it under a quarter of the plastic's strength for something that runs, and check it at stall. Run it: `python3 -m calc gear --module 1.0 --small 17 --big 60 --torque 0.1 --width 8 --strength 47`.
- Support both sides of a gear shaft. An overhung gear tilts and rides on its edge.
- Grease that suits the plastic: silicone or PTFE, not mineral oil on ABS or PC.

### Lead screws

- Torque to push F: T = F × lead ÷ (2π × η). For a T8 screw with a brass nut, η is about 0.3 at 2 mm lead and 0.6 at 8 mm lead. So 100 N takes **0.11 N·m** at 2 mm lead and **0.22 N·m** at 8 mm.
- **Will it hold with the power off?** T8 with a 2 mm lead has a lead angle of 5°, well under its friction angle of 9–12°, so it holds. With an 8 mm lead the angle is 20°, and the load runs it backwards.
- Run it: `python3 -m calc leadscrew --load 100 --lead 2 --motor 0.3`. Add `--length` when the screw pushes, to check that it doesn't buckle.
- Fix one end in a pair of bearings that take thrust (DRV-17). Let the other end float in one bearing, or hang free if it's short.
- Pull, don't push, on long screws. A pushed screw buckles (margin at least 3, PROOF-2).
- Let the nut float sideways by 0.2–0.5 mm. The rails guide, the screw pushes. If both guide, they fight.
- Play: use a sprung anti-backlash nut where position matters in both directions.

## 5. Size the motor

1. **Force or torque to move** at steady speed: friction, gravity, cutting or pressing, the user.
2. **To accelerate:** T = J × α for rotation, F = m × a for a line. Bring everything back to the motor's shaft: torque ÷ ratio, inertia ÷ ratio².
3. **Add, then divide by efficiency:** belt 0.95, spur stage 0.9 (printed 0.8), worm 0.3–0.6, lead screw as above.
4. **Multiply by DRV-12's margin.** Compare with the motor's torque **at the working speed**. Run it: `python3 -m calc motor --load 0.5 --ratio 4 --efficiency 0.9 --motor 0.4`. **A stepper's label gives its holding torque,** standing still. Count on half of that at its rated current, and less past a certain speed: `calc stepper` works out both from four numbers on its listing ([steppers](../loads-and-drivers/SKILL.md#steppers)).
5. **Check heat.** At its rated current a stepper's case can reach 60–80 °C. PLA mounts sag (MAT-4).

| Motor | Good for | Watch out for |
|---|---|---|
| Hobby servo | Small swings, cheap, position built in | Stall current several times the running current. Plastic gears strip |
| Stepper (NEMA 17) | Repeatable position without a sensor | Loses steps silently, hot at rest |
| Brushed gear motor | Wheels, pumps | Needs an encoder for position. Electrical noise |
| Brushless with a driver | Speed and efficiency | Complex to control |
| Linear actuator | One push, holds with the power off | Slow, bulky |

**Microsteps make a stepper smooth, not exact.** Under load its shaft trails the steps it was told: by a third of a full step (0.6°) when it uses half its torque. Get fine positions from the ratio.

**Mounting a motor.** Use its own face screws, and check their maximum depth: a screw that's too long shorts the windings (MR-12). Let the raised ring on its face locate it in a hole 0.1–0.2 mm larger. A NEMA 17 has four M3 holes at the corners of a 31 mm square, at least 4.5 mm deep, round a ring 22 mm across and 2 mm high (FAST-10 says how long the screws are). Its shaft takes little side load: one common motor's datasheet allows 28 N, 20 mm from the face, and 10 N along the shaft. Slots for tensioning run in the belt's direction. Give NEMA 17 mounts at least 5 mm of plastic or 3 mm of aluminium, with ribs back to the base. 3 mm of aluminium suits an M3 × 6. 5 mm of plastic with a washer is 5.5 mm of grip, which suits no stock screw: counterbore the four holes 1 mm deep, and the 4 mm left plus a 0.5 mm washer suit an M3 × 8.

## 6. Springs

Buy springs, and design their seats.

- Compression spring rate: k = G × d⁴ ÷ (8 × D³ × N), with wire d, mean coil diameter D, active coils N, and G = 79 300 MPa for music wire. For d = 0.8, D = 8, N = 8: k = 1.0 N/mm. Run it: `python3 -m calc spring --wire 0.8 --coil 8 --turns 8 --travel 5 --free 24`.
- Coil ratio D ÷ d between 4 and 12 (DRV-18). Below is hard to wind, above tangles.
- Work between 20% and 80% of its travel. Never use the fully squashed length as a stop.
- Guide it if it's longer than 4 × its diameter: over a pin 0.5 mm smaller than its bore, or in a hole 0.5–1 mm larger than its outside.
- Extension springs fail at their hooks: use a larger margin, and add a safety cord if a flying hook could hurt someone.
- Printed springs are for soft, short, occasional motion. They creep if they're held compressed.

## Record it

- Motors, belts, pulleys, couplings, springs and circlips go in `mechanical.hardware` or `wiring.modules`, by full designation: "GT2 pulley, 20 teeth, 5 mm bore, 6 mm belt".
- Proofs in `proofs.4b`: shaft strength and deflection, motor torque margin (kind `requirement`), and stall load through the weakest part.
- The guide gets steps for belt tension and end-stop setting, with the number to aim for.

## Common mistakes

| Mistake | Fix |
|---|---|
| Arm bolted straight onto a servo horn, 200 mm long, with a load at the end | Put the arm on its own bearings. The servo only turns it |
| Two set screws on a round shaft | File or mill a flat |
| Belt with no way to tighten it | Slots, or an idler |
| Gears at the exact calculated distance | Add the play |
| Motor chosen by holding torque | Use the torque at speed |
| Lead screw fixed at both ends and gripped by a rigid nut | Fix one end, float the other, float the nut |
| No hard stop, "the firmware will stop it" | DRV-14: firmware fails |

## Sources

SKF's catalogue for bearing sizes. The SOYO SY42STH47-1206A datasheet for the NEMA 17's mounting holes and shaft loads. SDP/SI and Gates belt guides, as summarised in search results, for the six-tooth rule. Textbook methods to confirm before you cite them in a proof (PROOF-4): Shigley, *Mechanical Engineering Design*, for the shaft equation, first-estimate stress concentration factors, gear tooth bending, power screws and springs. The examples are calculated from the formulas shown. Efficiencies, plays and margins without a source are *Blueprint defaults*.

## Your rules

<!-- Add your own drive rules here, e.g.
- **DRV-U1.** NEMA 17 mounts are always aluminium.
-->
