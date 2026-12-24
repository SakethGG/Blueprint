---
name: fasteners
description: How to choose screws, nuts, washers and inserts, and how many, what size, how long and where to put them. Read at stage 4b whenever two parts are screwed together, at stage 6 when a screw clashes, at stage 7 when listing hardware, and at stage 8 for how tight. Covers thread choice for printed, machined and bought parts, sizing from load, bolt patterns, edge distance, spacing, thread engagement, screw length, clearance and counterbore holes, torque, locking, and access.
---

# Fasteners: which screw, how many, how long, and where

Read [joints](../joints/SKILL.md) first if you haven't decided that the joint should be a screw.

## Design thinking

A tightened screw is a **stiff spring that squeezes two parts together**. The squeeze (the preload) is what does the work. Friction from it stops the parts sliding, and a joint that never opens never loosens. So a good screwed joint has three things: enough squeeze, enough thread to make that squeeze, and a clamped stack that doesn't creep, crush or slip away under it.

In metal the screw is the weak part, and you size the screw. In plastic the **plastic is the weak part**: the thread pulls out, the head sinks in, and the squeeze fades as the plastic creeps. Then you size the plastic, and you give sideways loads to a lip or a pin instead of trusting friction.

## The decision in ten steps

1. List the loads on the joint: pull (tension), slide (shear), pry (moment), and how often it's opened.
2. Choose what the thread bites into: [threads](#1-what-the-thread-bites-into).
3. Choose the size: [size](#2-size).
4. Choose how many and where: [pattern](#3-how-many-and-where).
5. Check the most loaded screw: [checking](#4-check-the-most-loaded-screw).
6. Set thread engagement and length: [length](#5-engagement-and-length).
7. Choose the head and washer: [heads](#6-heads-and-washers).
8. Size the holes: [holes](#7-holes).
9. Choose locking and tightening: [locking](#8-locking), [tightening](#9-tightening).
10. Record it: [record](#record-it).

## Rules

- **FAST-1. Size range.** M2, M2.5 and M3 by default. Start at M3. R7 allows M4 to M8 in two cases: a proof shows that M3 isn't enough, even with more screws and a wider pattern, or a bought part's own holes need the size (a NEMA 23 motor's take M5). Record which one: `proof` or `sized_by` in the joint. M10 is in the tables so you can compare. It's outside R7, so ask the user.
- **FAST-2. One size, two lengths.** Use one thread size across the product, at most two (MECH-8), and at most two lengths of each. Sizes set by a bought part's holes don't count. A builder with one driver and two bags of screws makes no mistakes.
- **FAST-3. The thread suits the material and the number of openings.** Follow the [thread table](#1-what-the-thread-bites-into). Opened more than once in plastic means a metal thread (FDM-12).
- **FAST-4. Screws clamp, other features locate.** Shear and position come from a lip, a boss in a recess, or two pins. Screws sit in clearance holes and never locate a part.
- **FAST-5. At least two screws, plus something that stops rotation.** One screw is a pivot, so a joint with one names the lip, wall or slot that stops it turning (`located_by`). Three define a plane. Four suit a rectangle.
- **FAST-6. Edge distance.** From the hole's centre to the nearest edge: 2 × D in metal, never under 1.5 × D. In plastic, half the boss's outside diameter round an insert (4 mm for M3), and 1.5 × D round a clearance hole, 2 × D if it's loaded sideways. A self-cut hole that only holds a board or cover in place may go down to 1 × D. The boss's own side is an edge too.
- **FAST-7. Spacing.** 4 × D between centres is the normal minimum in metal. Never closer than the head's diameter plus 2 mm for the tool.
- **FAST-8. Put screws where the load is.** The nearest screw is within 3 × D of where the force enters the joint, or a rib carries the force to it.
- **FAST-9. The clamped part doesn't gape between screws.** On a plain lid, the span between neighbouring screws is at most 35 × the lid's thickness (*Blueprint default*). With a gasket, at most 10 × the lid's thickness, and check the bow as in [environment](../environment/SKILL.md).
- **FAST-10. Engagement.** At least 1 × D in steel, 1.5 × D in aluminium (PROOF-2), the full length of a nut, at least 90% of an insert's, and 2 × D for a thread cut in plastic. A joint that only holds a board or a cover in place, with no outside load, may go down to 1 × D in plastic. A bought part's own threaded holes are as deep as they are, so 1 × D is enough there, and the joint's proof is on that thread.
- **FAST-11. The screw never bottoms out.** In a blind hole, leave at least two thread pitches between the screw's tip and the end of the thread, and never less than 0.5 mm. A bottomed screw feels tight and clamps nothing.
- **FAST-12. Pull inserts into the material, not out of it.** Put the insert on the far side of the plastic from the screw head where you can, so tightening pulls it deeper. If it must face the screw, it holds only by its knurls.
- **FAST-13. Never clamp plastic hard.** Keep long-term pressure under a head or washer on printed plastic below 10 MPa (*Blueprint default*). If a joint needs real preload, run a metal sleeve through the plastic so the screw clamps metal to metal.
- **FAST-14. Anything that vibrates is locked** with a nylon-insert nut or threadlocker (MR-12). Split and star lock washers don't count.
- **FAST-15. No threadlocker on plastic.** It can crack thermoplastics. Use a nylon-insert nut, or a nylon-patched screw.
- **FAST-16. Every screw has a tool path** (LAY-14), and the guide names the driver.
- **FAST-17. The hole pattern has one right way round** when the part does (HW-11).
- **FAST-18. Every joint carrying load has a proof** of kind `fastener`, margin at least 2.0 on proof load in metal (PROOF-2). In plastic the insert's pull-out is kind `brittle`, margin at least 3.0.

## 1. What the thread bites into

| Thread | Use when | Don't use when |
|---|---|---|
| **Heat-set insert** (brass, in FDM) | A printed part is opened more than once, or carries load. The default for FDM | CNC parts (CNC-10), resin prints, or a wall too thin for the boss |
| **Through-bolt and nut** | Both sides are reachable. The strongest joint in plastic, because it squeezes the layers together | Only one side is reachable, or the outside must be smooth |
| **Captive nut in a printed pocket** | Strength matters and only one side is reachable. Drop the nut in from the side or during a print pause | The pocket's thin roof carries the load: put solid plastic between the nut and the pull |
| **Screw cutting its own thread in plastic** | Closed once or twice, light loads: holding a small board or cover | Anything serviced, anything structural |
| **Tapped hole** | CNC parts, the thread at least 1.5 × D deep in aluminium, 2 × D in machined plastic | Thin sheet, a printed part, or an aluminium hole opened hundreds of times |
| **Wire thread insert in aluminium** | Frequent opening, or a stripped hole | Everything else: it's an extra tool and an extra step |
| **Self-clinching nut or stud in sheet metal** | Sheet under 1.5 × D thick | Plastic |
| **Threaded standoff** | Boards stacked above a plate | As a structural column: it bends at its thread |

### Heat-set inserts

The insert's datasheet wins (FDM-12). These figures are from two common families, ruthex and CNC Kitchen, and they differ by 0.1 mm in places.

| Thread | Insert length | Insert OD | Hole | Least wall round the hole | Boss OD to use |
|---|---|---|---|---|---|
| M2 | 4.0 (short 3.0) | 3.6 | 3.2 | 1.3 | 6 |
| M2.5 | 5.7 (short 4.0) | 4.6 | 4.0 | 1.6 | 7.5 |
| M3 | 5.7 (short 3.0–4.0) | 4.6 | 4.0 | 1.6 | 8 |
| M4 | 8.1 (short 4.0) | 6.3 | 5.6 | 2.1 | 10 |
| M5 | 9.5 (short 5.8) | 7.1 | 6.4 | 2.6 | 12 |

- **Hole depth:** the insert's length plus 1 mm for the plastic it pushes down, and deeper if the screw's tip needs it (FAST-11).
- **Mouth:** a 0.5 mm × 45° chamfer guides the insert and catches the bulge.
- **Boss walls:** at least 3 perimeters, 4 for M4 and up. Infill around an insert holds almost nothing.
- **Tie the boss to a wall** with a rib or by overlapping it. A free-standing boss snaps at its base layer line. Fillet or chamfer that base (EDGE-4).
- **Set it flush or 0.1–0.2 mm below the face.** A proud insert holds the parts apart.

**How much does one hold?** Use the insert maker's figure if there is one. If not, this estimate treats the plastic round the insert as a cylinder that shears. It's NASA's pull-out formula, P = π × d × τ × L ÷ 3, with τ = 0.6 × 17 MPa. The 17 MPa is the layer-to-layer strength Prusa gives for its PLA.

| Insert | Estimated pull-out | Design load at margin 3 |
|---|---|---|
| M2 × 4.0 | 150 N | 50 N |
| M3 × 4.0 | 200 N | 65 N |
| M3 × 5.7 | 280 N | 90 N |
| M4 × 8.1 | 540 N | 180 N |
| M5 × 9.5 | 720 N | 240 N |

`python3 -m calc bolts --pull 90 --rows 1 --size M3` gives an insert's pull-out and its margin. These are deliberately low. One published bench test of M3 in PLA saw failures near 120 kgf (about 1200 N), whether the screw ran in an insert or straight into the plastic. Your printer, plastic and wall count decide, so test if you need more than the table gives.

## 2. Size

Take the largest of three answers.

**From the load.** Use the table below: the design load is half the proof load (margin 2.0, PROOF-2).

| Size | Pitch | Stress area mm² | Class 8.8: proof / design kN | A2-70 stainless: proof / design kN |
|---|---|---|---|---|
| M2 | 0.4 | 2.07 | 1.20 / 0.60 | 0.93 / 0.47 |
| M2.5 | 0.45 | 3.39 | 1.97 / 0.98 | 1.53 / 0.76 |
| M3 | 0.5 | 5.03 | 2.92 / 1.46 | 2.26 / 1.13 |
| M4 | 0.7 | 8.78 | 5.09 / 2.55 | 3.95 / 1.98 |
| M5 | 0.8 | 14.2 | 8.23 / 4.11 | 6.38 / 3.19 |
| M6 | 1.0 | 20.1 | 11.7 / 5.8 | 9.06 / 4.53 |
| M8 | 1.25 | 36.6 | 21.2 / 10.6 | 16.5 / 8.2 |
| M10 | 1.5 | 58.0 | 33.6 / 16.8 | 26.1 / 13.0 |

Stress area = π ÷ 4 × (d − 0.9382 p)². Proof stress is 580 MPa for class 8.8 and, for A2-70, its 450 MPa yield. An unmarked screw from a hobby kit may be class 4.8: use half of the 8.8 column.

One M3 screw can hold over 100 kg in steel. So for small devices **load rarely picks the screw**. The thread it bites into, the handling and the shape do.

**From the geometry.** The screw's diameter is about the thickness of the thinner clamped part, between 0.8 and 1.5 times it.

| Joint | Start with |
|---|---|
| Small sensor or display board (2 mm holes) | M2 |
| Dev board, Raspberry Pi (2.7 mm holes) | M2.5 |
| Enclosure lids, brackets, most things | M3 |
| NEMA 17 motor face | M3, as the motor is tapped |
| NEMA 23 motor face | M5, as its flange holes are 5 mm (`sized_by`, FAST-1) |
| Arms over 200 mm, anything that carries a person's lean | M4–M5, with the proof FAST-1 asks for |

**From handling.** M2 screws are fiddly, easy to drop and easy to strip. Below M3, use them only where the bought part's holes force you to.

## 3. How many, and where

Work through these in order. The count is the largest answer.

1. **Load:** n = joint load × margin ÷ what one screw or insert holds, rounded up.
2. **Shape:** two for a small part that also has a lip, a slot or a pin. Three for a round flange or a part that must sit flat on an uneven surface. Four for a rectangle.
3. **Gaping:** the longest span between neighbours ÷ (35 × thickness), from FAST-9. A 2.5 mm lid allows 87 mm between screws. A 160 mm side therefore needs one in the middle.
4. **Failure:** if losing one screw would drop something on a person, add one so that the rest still hold the full load at margin 1.5.

**Then place them:**

- Corners first, then the middle of the long sides, then evenly between.
- As **wide** as the part allows. In a joint that's pried, doubling the pattern's width halves the pull on each screw. A wider pattern beats a bigger screw every time.
- On the **tension side**. If a bracket is pushed down at its end, the top screws carry the pull: put more or bigger ones there, further from the pivot edge.
- Symmetric about the load's line, so that no screw gets more than its share.
- Never more than four in a line along the load. The end screws take most of it.
- At least 3 × the insert's diameter from each other in plastic, or one boss's heat softens the next.
- Never in a sealing groove's path. Put the screws **outside** the seal, so that water at the screw doesn't reach the inside.

| Part | Usual pattern |
|---|---|
| Board under 30 × 30 mm | 2 screws on a diagonal, or 1 screw and a slot |
| Board up to 100 × 100 mm | 4, at the board's own holes (MOD-9) |
| Lid up to 90 × 90 mm, 2.5 mm thick | 4 corners |
| Lid 160 × 90 mm | 6: corners and the middle of each long side |
| Lid hinged by two tongues on one edge | 2 screws on the opposite edge |
| Round flange | 3 up to 40 mm, 4 to 80 mm, 6 above |
| Bracket on a wall | 2 on the top row, at least 1 below |

## 4. Check the most loaded screw

**Straight pull F, n screws:** F ÷ n each, if F passes through the middle of the pattern.

**Sideways force V:** give it to a lip or pins (FAST-4). If the screws must take it in metal, friction holds μ × preload × n, with μ = 0.15 for plain dry metal. In plastic, count friction as zero.

**Prying** (a force F at distance a from the wall). The part pivots about its far edge. With each screw at distance yᵢ from that edge:

> pull on the furthest screw = F × a × y_max ÷ Σ yᵢ²

**Twisting in the plane of the joint** (torque T, screws at distance rᵢ from the pattern's centre):

> sideways force on the furthest screw = T × r_max ÷ Σ rᵢ², added as a vector to V ÷ n

**Pull and shear together** in metal: (pull ÷ design pull)² + (shear ÷ design shear)² ≤ 1, with design shear = 0.6 × design pull.

**A tapped hole can strip before the screw stretches.** The screw's proof load is in the table above. The thread holds NASA's pull-out formula again, on the metal: π × pitch diameter × 0.577 × yield × thread filled ÷ 3, with pitch diameter = D − 0.65 × pitch. Take the smaller of the two.

| M3 in | Thread filled | Strips at | Against an A2-70 screw's 2.26 kN |
|---|---|---|---|
| 6061-T6 | 4.5 mm (1.5 × D) | 2.0 kN | The thread is the weak part |
| 6061-T6 | 6 mm (2 × D) | 2.7 kN | The screw is |
| Die-cast aluminium, a motor's face | 3 mm (1 × D) | 0.73 kN | The thread, by far |
| Mild steel | 3 mm (1 × D) | 1.8 kN | The thread, just |

`python3 -m calc bolts --pry 30 --arm 20 --rows 5.5 36.5 --per-row 2 --size M3 --into tapped --into-material die-cast --thread 3` checks both.

### Worked example: a printed wall bracket

A PETG bracket carries 50 N at 60 mm from the wall. Four M3 × 5.7 inserts sit in two rows, 5 mm and 35 mm above the bottom edge.

- Moment = 50 × 60 = 3000 N·mm.
- Σ y² = 2 × 35² + 2 × 5² = 2500 mm².
- Top screws: 3000 × 35 ÷ 2500 = **42 N each**. The insert table allows 90 N, so it holds with a margin of 280 ÷ 42 = 6.7 on pull-out, against 3.0.
- Shear is 50 N. A 3 mm ledge under the bracket carries it, so the screws don't.
- Had the rows been 5 and 15 mm up, the top screws would see 3000 × 15 ÷ 500 = 90 N each: right at the limit, for the same four screws.

Run it: `python3 -m calc bolts --pry 50 --arm 60 --rows 5 35 --per-row 2 --size M3 --into heat_set_insert`. Add `--proof P-MECH-4 --decision "mechanical.joints#bracket"` and it prints the proof record too.

## 5. Engagement and length

| Thread in | Least engagement | Notes |
|---|---|---|
| Steel | 1 × D | A standard nut is about 0.8 × D and matches its bolt's class |
| Aluminium 6061-T6 | 1.5 × D (PROOF-2) | Strips before a class 8.8 screw reaches proof load. For full preload use 2.2 × D with 8.8, 1.7 × D with A2-70 |
| A bought part's own hole (`sized_by`) | 1 × D | A NEMA 17's M3 holes are at least 4.5 mm deep and no more, so 1.5 × D and room for the tip don't both fit |
| Nut | Its whole length | The tip stands 0–2 threads proud |
| Heat-set insert | At least 90% of its length | The rest is the price of a stock length |
| Self-cut in printed plastic | 2 × D, 2.5 × D under load | 1 × D for a joint that only retains |

More than 2 × D in metal, or 3 × D in plastic, adds nothing: the first few threads carry nearly all the load.

**Screw length** (measured under the head, or over everything for a countersunk screw):

> L = thickness clamped (lid + washer) + engagement

Round to a stock length: **4, 5, 6, 8, 10, 12, 16, 20, 25, 30, 35, 40, 45, 50 mm**. Then check both ends:

- Rounded **up**: does the tip still clear the end of the hole by FAST-11?
- Rounded **down**: is the engagement still enough by FAST-10?

If neither stock length works, change the lid's counterbore depth or the hole's depth, not the screw.

*Example.* A 2.5 mm lid into an M3 × 5.7 insert: 2.5 + 5.7 = 8.2 mm. M3 × 8 gives 5.5 mm of engagement, 96% of the insert, so it's fine. The hole must be at least 5.5 + 1.0 = 6.5 mm deep for the tip, and 6.7 mm for the insert. Use 6.7 or more.

Run it: `python3 -m calc screw --size M3 --grip 2.5 --into heat_set_insert --hole 6.7 --edge 4 --plate 2.5 --span 80`. It picks the stock length, gives every hole size and checks FAST-6, FAST-9, FAST-10 and FAST-11.

*Example: a motor.* A NEMA 17 on a 4 mm bracket. An M3 × 8 alone would reach 4.0 mm into a 4.5 mm hole, too near its end. With a 0.5 mm washer it reaches 3.5 mm: over 1 × D, and 1.0 mm short of the end. Run it: `python3 -m calc screw --size M3 --grip 4.5 --into tapped --thread 4.5 --bought`.

**You can't deepen a bought part's hole, so choose the grip to suit the screw.** For a thread T deep, a screw L long suits any grip from L − (T − tip clearance) to L − 1 × D. For that motor (T = 4.5, tip clearance 1.0):

| Screw | Grip it suits, washer included |
|---|---|
| M3 × 6 | 2.5–3 mm |
| M3 × 8 | 4.5–5 mm |
| M3 × 10 | 6.5–7 mm |

Anything in between fits no stock screw: a counterbore takes grip away, a washer adds it.

**Grip length.** Where vibration or cyclic load matters, let the screw clamp at least 3 × D of material. A long screw stretches more, so it loses less of its squeeze when something settles.

## 6. Heads and washers

| Head | Use for | Watch out for |
|---|---|---|
| **Socket cap** (ISO 4762) | The default. High torque, small footprint, sits in a counterbore | Tall: the head is as high as the thread is wide |
| **Button** (ISO 7380-1) | Low profile, smooth to touch, covers | A smaller hex that strips more easily. Not for high preload |
| **Countersunk** (ISO 10642) | A flush surface | It centres itself, so two or more in one part fight over position. Splits thin plastic. Never in a slot. Plate at least as thick as the head |
| **Pan or flanged** | Plastic: a wider head spreads the load | |
| **Hex** (ISO 4017) | High torque with a spanner, M6 and up | Needs room to swing the spanner |
| **Set screw** | Holding a hub on a shaft | Only on a flat ([shafts-and-drives](../shafts-and-drives/SKILL.md), DRV-7) |

**Drive:** hex socket or Torx. Avoid Phillips and slotted for anything opened more than twice.

| Size | Socket cap: head Ø × height, key | Button: head Ø × height, key | Hex nut: across flats × height | Washer: OD × thickness |
|---|---|---|---|---|
| M2 | 3.8 × 2, 1.5 | – | 4 × 1.6 | 5 × 0.3 |
| M2.5 | 4.5 × 2.5, 2 | – | 5 × 2.0 | 6 × 0.5 |
| M3 | 5.5 × 3, 2.5 | 5.7 × 1.65, 2 | 5.5 × 2.4 | 7 × 0.5 |
| M4 | 7 × 4, 3 | 7.6 × 2.2, 2.5 | 7 × 3.2 | 9 × 0.8 |
| M5 | 8.5 × 5, 4 | 9.5 × 2.75, 3 | 8 × 4.7 | 10 × 1.0 |
| M6 | 10 × 6, 5 | 10.5 × 3.3, 4 | 10 × 5.2 | 12 × 1.6 |
| M8 | 13 × 8, 6 | 14 × 4.4, 5 | 13 × 6.8 | 16 × 1.6 |
| M10 | 16 × 10, 8 | 17.5 × 5.5, 6 | 16 × 8.4 | 20 × 2.0 |

Nylon-insert nuts are taller than plain ones: allow 4 mm for M3, 5 mm for M4 and M5, 6 mm for M6, and check the listing.

**Use a washer** under any head on plastic, over any slot or oversize hole, and on soft aluminium that's opened often. Washers under both the head and the nut protect the surface from the part that turns.

**Why plastic needs care.** An M3 socket head presses on about 15 mm². Fully tightened, a stainless M3 would press at over 100 MPa. PLA yields at about 50 MPa and creeps well below that. A 7 mm washer doubles the area, and it's still far too much for a hard-tightened screw: hence FAST-13 and "snug, not tight".

## 7. Holes

| Size | Clearance: close / **normal** / loose (ISO 273) | Tap drill | Counterbore Ø | Screw cutting plastic: pilot Ø |
|---|---|---|---|---|
| M2 | 2.2 / **2.4** / 2.6 | 1.6 | 4.4 | 1.6 |
| M2.5 | 2.7 / **2.9** / 3.1 | 2.05 | 5.5 | 2.1 |
| M3 | 3.2 / **3.4** / 3.6 | 2.5 | 6.5 | 2.5 |
| M4 | 4.3 / **4.5** / 4.8 | 3.3 | 8 | 3.4 |
| M5 | 5.3 / **5.5** / 5.8 | 4.2 | 10 | 4.3 |
| M6 | 6.4 / **6.6** / 7.0 | 5.0 | 11 | – |
| M8 | 8.4 / **9.0** / 10.0 | 6.8 | 15 | – |
| M10 | 10.5 / **11.0** / 12.0 | 8.5 | 18 | – |

- **Normal** clearance by default. **Close** only when two screws are all that aligns a part, which breaks FAST-4 anyway. **Loose** when the pattern spans more than 150 mm or crosses two processes.
- **FDM holes come out small.** Model vertical clearance holes at the normal size, or the loose size if your printer runs tight, and test one.
- **Counterbore depth** is the head's height plus 0.5 mm for a flush head. Leave at least 2 mm of plastic under the head on a print, or 1 × D of metal on a machined part.
- **A counterbore that faces the bed** has a hole hanging in mid-air. Bridge it with one solid layer and cut it out after printing, or step it.
- **Slots** give adjustment. Make them as wide as the normal clearance hole, and use a washer.
- **CNC:** model the tap-drill hole, put the thread on the drawing (CNC-8). Drill at least 3 pitches deeper than the full thread, since a tap can't cut to the bottom. Countersink the mouth to the thread's outside diameter plus 0.2–0.5 mm.
- **Whole circles only.** Don't let a hole break through a wall or a fillet (CNC-9).

## 8. Locking

| Situation | Use |
|---|---|
| Static, indoors, metal, tightened properly | Nothing. Preload is enough |
| Vibration, motors, vehicles, anything that flies, in metal | Medium-strength threadlocker (the blue kind), or a nylon-insert nut |
| Screw in a plastic part that vibrates | Nylon-insert nut and a through-bolt, or a nylon-patched screw |
| M2–M3 that must come out again | Low-strength threadlocker (the purple kind) |
| A pivot that must stay free | Nylon-insert nut run up, then backed off, or a shoulder screw |
| Never to be opened | Red threadlocker: say in the guide that it needs heat |
| Fails dangerously | Two different methods, such as a nylon-insert nut plus a safety wire |

**Spring and star washers don't lock.** NASA's fastener manual puts it plainly: once the screw is tight, a split washer is flat, and its locking ability is nonexistent.

A nylon-insert nut is good for a handful of uses. Replace it when it can be spun on by hand.

## 9. Tightening

Metal to metal, dry, to 75% of proof load, from T = K × F × d with K = 0.2:

| Size | Class 8.8 | A2-70 stainless |
|---|---|---|
| M2 | 0.36 N·m | 0.28 N·m |
| M2.5 | 0.74 | 0.57 |
| M3 | 1.3 | 1.0 |
| M4 | 3.1 | 2.4 |
| M5 | 6.2 | 4.8 |
| M6 | 10.5 | 8.1 |
| M8 | 25 | 20 |

- K varies by a third or more with plating and oil, so torque sets the squeeze only roughly. Oil or threadlocker lowers K: reduce the torque by about a quarter.
- **In aluminium** with 1.5 × D engagement, use the A2-70 column even with an 8.8 screw, or the thread strips first.
- **In plastic, never use this table.** The guide says "turn until snug, then an eighth of a turn, by hand". Never a powered driver.
- **Tighten in a cross pattern**, in two passes, for four or more screws.
- **Stainless in stainless seizes.** Use a drop of oil or a nut of another grade.
- **Stainless in bare aluminium outdoors corrodes the aluminium.** Use a sealed or plated screw, or grease, and a washer ([environment](../environment/SKILL.md)).

## Record it

- **Every screwed joint is one entry in `mechanical.joints`** (MECH-16), one per pattern of screws. The `joints` gate does the sums again from these numbers:

```json
{"id": "lid", "parts": ["case_top", "case_bottom"], "screw": "M3x8", "count": 4,
 "into": "heat_set_insert", "into_material": "PLA", "grip_mm": 2.5,
 "thread_length_mm": 5.7, "hole_depth_mm": 6.7, "edge_distance_mm": 4.0,
 "longest_span_mm": 80, "clamped_thickness_mm": 2.5,
 "duty": "retention", "vibration": false, "located_by": "the lip on case_bottom",
 "hardware": ["M3x8 socket cap screw", "M3 heat-set insert"]}
```

| Field | What goes in it |
|---|---|
| `into` | `heat_set_insert`, `nut`, `tapped` or `self_cut` |
| `grip_mm` | Everything between the head and the thread: lid, washer, spacer |
| `thread_length_mm` | The insert's length, the nut's height, or the depth of full thread |
| `hole_depth_mm` | From the mating face to the bottom of the hole. A hole right through is `"through": true` |
| `edge_distance_mm` | From the hole's centre to the nearest free edge, the boss's own side included |
| `longest_span_mm` | The longest gap between neighbouring screws. `gasket: true` if a seal sits under the plate |
| `duty` | `retention` holds something in place. `structural` carries load, and names its `proof` |
| `vibration`, `locking` | If it shakes: `threadlocker`, `nylon_insert_nut`, `nylon_patch` or `safety_wire` (FAST-14) |
| `located_by` | What sets the position and stops rotation. Needed when there's one screw (FAST-5) |
| `sized_by` | The bought part whose holes set the size: a module, a motor. Then the size doesn't count against MECH-8 |

- Every screw, nut, washer and insert goes in `mechanical.hardware`, one line per item with the full size: "M3x8 socket cap screw, A2-70". Stage 7 buys from this list (SRC-1) and stage 8 counts it (GUIDE-3). A joint's `hardware` uses the same names, and the counts have to agree.
- Load-carrying joints get a proof in `proofs.4b`: the load case, the most loaded screw, the method, the margin.
- Put lengths, hole sizes and boss sizes in one shared layout module, as the reference build's [`layout.py`](../../examples/esp32-sensor-node/mechanical/src/layout.py) does, so that both halves agree.

## Common mistakes

| Mistake | Fix |
|---|---|
| Screws used as locating pins | Clearance holes and a lip (FAST-4) |
| The clamped part's hole threaded as well as the base's | Only the far part is threaded. The near part has a clearance hole, or the joint can't close |
| Screw one size too long, bottomed in the insert | FAST-11: check the tip, not only the engagement |
| Boss standing alone in the middle of a floor | Tie it to a wall or give it four gussets |
| Pattern bunched in the middle | Move it to the corners |
| Countersunk heads in 2 mm PLA | Button heads and washers |
| Different length in each corner | Change the counterbores so that one length fits all |

## Sources

Read directly for this skill: NASA RP-1228 *Fastener Design Manual* (edge distance 2D nominal and 1.5D minimum, 4D spacing, the pull-out formula, used here for tapped threads too, T = KFd, lock washers); the SOYO SY42STH47-1206A datasheet for a NEMA 17's holes (four M3, at least 4.5 mm deep); the ISO 273, ISO 4762, ISO 7380-1, ISO 4032, ruthex and CNC Kitchen figures in the open bd_warehouse data set; Prusa's PLA and PETG datasheets; Loctite 222's datasheet (not recommended on thermoplastics). The PLA layer strength and the M3 bench test come from published summaries.

Textbook values to confirm before you cite them in a proof (PROOF-4): the ISO 898-1 and ISO 3506 strengths, DIN 974-1 counterbores, and the prying and bolt-group method (Shigley, *Mechanical Engineering Design*). Stress areas, proof loads and torques are calculated from the formulas shown. Self-cutting pilot sizes, boss sizes and anything marked *Blueprint default* are starting points: test one on your printer.

## Your rules

<!-- Add your own fastener rules here, e.g.
- **FAST-U1.** M3 heat-set insert hole: 4.1 mm on my printer.
- **FAST-U2.** Only Torx heads.
-->
