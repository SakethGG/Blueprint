---
name: bearings
description: How to choose bearings and bushings, how many, what size, how far apart, and how to hold them. Read at stage 2 when a device has anything that rotates or slides, and at stage 4b before modelling a shaft, wheel, hinge, turntable, pulley or slide. Covers bushing or ball bearing, load and life calculation, a table of common sizes with ratings and shoulder dimensions, fixed and floating arrangements, shaft and housing fits, printed bearing seats, preload, sealing and linear bearings.
---

# Bearings: which one, how many, how far apart, and how to hold them

## Design thinking

A bearing lets one thing move in one direction and **stops it moving in every other**. So the first question isn't "which bearing?" but "which motions do I allow, and which loads must I carry?" After that, most bearing failures in small devices aren't the bearing's fault. They come from putting only one bearing on a shaft, putting two too close together, trapping both so the shaft can't grow, pressing on the wrong ring, or letting dirt in.

For small devices, **bore size and stiffness usually pick the bearing, not load**. A 608 skate bearing carries far more than a desk gadget ever will. Do the life calculation anyway: it takes one line, and it catches the cases where that isn't true.

## Rules

- **BRG-1. Every rotating shaft has two bearings,** and only two unless there's a proven reason. One lets the shaft wobble. Three can't all line up.
- **BRG-2. Space them.** Between 2 and 3 × the shaft's diameter at least, and at least 1.5 × the overhang of whatever hangs outside them. Further apart is stiffer until the shaft itself bends.
- **BRG-3. One bearing locates, the other floats.** Fix one bearing's inner and outer rings along the shaft. Let the other slide in its housing. Short shafts (under 100 mm, small temperature range) may instead be trapped between two shoulders with 0.1–0.3 mm of end play.
- **BRG-4. The ring that turns relative to the load is the tight one.** Shaft turns, load stays still: tight on the shaft, loose in the housing. Wheel turns on a fixed axle: tight in the wheel, loose on the axle.
- **BRG-5. Check life and static load.** L10h meets the [life table](#4-check-the-life), and s₀ = C₀ ÷ P₀ is at least 1.5, or 2 where the load is uncertain or it must run quietly. Kind of proof: `requirement`.
- **BRG-6. Rings are held by shoulders, not friction.** Each located ring sits against a shoulder on one side and a retainer on the other.
- **BRG-7. Shoulders touch one ring only.** Use the d_a and D_a columns. A shoulder that's too tall rubs the other ring or the seal, and the bearing drags.
- **BRG-8. The corner fillet is smaller than the bearing's corner.** Use at most r_a from the table, or an undercut. Otherwise the ring rides up on the fillet and sits crooked.
- **BRG-9. Force never passes through the balls during assembly.** Press on the ring that has the tight fit. The guide says which.
- **BRG-10. Buy sealed.** 2RS (rubber seals) wherever there's dust, water or hair. ZZ or 2Z (metal shields) for clean, fast or low-friction use. Open only inside an oiled gearbox.
- **BRG-11. A bearing can be got out again.** Leave a way to push on the ring from behind: a through-bore, two notches, or two holes in the shoulder.
- **BRG-12. Motor shafts carry torque only.** Side load on a motor's shaft stays within its datasheet, or the load gets its own bearings and a coupling ([shafts-and-drives](../shafts-and-drives/SKILL.md), DRV-3).
- **BRG-13. Common sizes only.** Choose from the table below unless the bore rules them out: they're cheap, stocked and have second sources (SRC-4).
- **BRG-14. No bearing sits in PLA near heat or under constant load.** PLA creeps and the seat goes loose. Use PETG, ABS or ASA, or clamp the ring.
- **BRG-15. A bushing stays under its maker's limits:** pressure, speed, and pressure × speed with a margin of 2. A plain sleeve takes no push along the shaft: that needs a flange or a thrust washer.

## 1. Choose the type

| Motion and load | Use | Why |
|---|---|---|
| Slow, occasional turning, light load: hinges, knobs, levers | **Plain hole or a bushing** | Cheap, silent, thin, takes shock |
| Continuous slow rotation, dirt, no maintenance | **Polymer or sintered bronze bushing** | No seals to fail. Check the maker's PV limit |
| Continuous rotation, any speed, mostly sideways load | **Deep-groove ball bearing** (6xx, 60xx) | The default. Takes some push along the shaft too |
| The same, but the space around the shaft is thin | **Thin-section** (618xx, sold as 68xx) | Large bore, slim ring, lower rating |
| Strong push along the shaft: lead screws, turntables | **Thrust bearing** plus a radial one, or an angular-contact pair | Deep-groove bearings take limited axial load |
| Tipping loads: turntables, robot joints, camera heads | **Two bearings spread apart**, or one crossed-roller bearing | Distance between bearings resists tipping |
| Sliding on a round rod | **LMxxUU ball bushing** or a polymer one | LM8UU for 8 mm rods. Polymer runs dry and quiet |
| Precise, stiff sliding | **Linear rail** (MGN9, MGN12) | Stiff in every direction. Needs a flat, straight mount |
| A shaft that can't be aligned with its housing | **Self-aligning or spherical** (KP08, UCP) | Accepts tilt. Good for long shafts across a frame |
| One-way rotation | **One-way needle clutch** (HF) | Needs a hardened shaft |

**Bushing or ball bearing?** Take the ball bearing if it turns continuously faster than about 1 turn per second, if friction costs battery life, or if position matters. Take the bushing if it's slow, dirty, shock-loaded, silent, or there's no room.

### Sizing a bushing

- Pressure p = F ÷ (d × L), over the projected area. Sliding speed v = π × d × n ÷ 60 000 (m/s, d in mm, n in rpm).
- Keep p, v and p × v each under the maker's limits, with 2 × margin on p × v (BRG-15).
- Length L between 1 and 1.5 × the bore. Shorter wears at the edges, longer binds.
- Shaft: smooth, hard and rust-free. A printed hole running on a threaded screw is a file, not a bearing. Use a shoulder screw or a plain pin.
- Running clearance: 0.02–0.05 mm for bought bushings, 0.2–0.3 mm on the diameter for a printed hole.

## 2. Find the loads

1. Draw the shaft as a beam on two supports.
2. Put on every force: weight, belt pull (both sides added), gear forces, the user's push.
3. Solve for each support. For a force F hanging outside the bearings, with overhang a and bearing spacing b:

> near bearing = F × (a + b) ÷ b  far bearing = F × a ÷ b, in the opposite direction

So a pulley with F = 80 N, a = 15 mm, b = 30 mm puts **120 N** on the near bearing, one and a half times the belt's pull, and 40 N on the far one. That's why pulleys go as close to a bearing as possible.

4. Multiply by a shock factor: 1.0 smooth, 1.5 for motors that start and stop, 2–3 for impact or rough ground.

A tipping moment M across a pair spaced b apart puts M ÷ b on each. Doubling the spacing halves the load.

## 3. Pick a size

Deep-groove ball bearings: bore d, outside D, width B in mm. C is the dynamic rating and C₀ the static rating. d_a is the smallest shaft shoulder, D_a the largest housing shoulder, and r_a the largest corner fillet. The speed limit is for the open bearing in rpm. Shields lower it by about a fifth, contact seals by half or more. Data: SKF. Cheap unbranded bearings may have lower ratings, so assume 70% of these (*Blueprint default*).

| Bearing | d × D × B | C kN | C₀ kN | Limit rpm | d_a min | D_a max | r_a max | Typical use |
|---|---|---|---|---|---|---|---|---|
| 623 | 3 × 10 × 4 | 0.54 | 0.18 | 80 000 | 4.2 | 8.8 | 0.1 | Idlers on M3 screws |
| 624 | 4 × 13 × 5 | 0.936 | 0.29 | 67 000 | 5.8 | 11.2 | 0.2 | Idlers on M4 |
| 625 | 5 × 16 × 5 | 1.14 | 0.38 | 60 000 | 7.4 | 13.6 | 0.3 | V-wheels, M5 axles |
| 626 | 6 × 19 × 6 | 2.34 | 0.95 | 50 000 | 8.4 | 16.6 | 0.3 | Small wheels |
| 608 | 8 × 22 × 7 | 3.45 | 1.37 | 48 000 | 10 | 20 | 0.3 | Skate bearing. The cheapest of all |
| 6000 | 10 × 26 × 8 | 4.75 | 1.96 | 40 000 | 12 | 24 | 0.3 | 10 mm shafts |
| 6001 | 12 × 28 × 8 | 5.4 | 2.36 | 38 000 | 14 | 26 | 0.3 | 12 mm shafts |
| 6002 | 15 × 32 × 9 | 5.85 | 2.85 | 32 000 | 17 | 30 | 0.3 | |
| 6003 | 17 × 35 × 10 | 6.37 | 3.25 | 28 000 | 19 | 33 | 0.3 | |
| 6004 | 20 × 42 × 12 | 9.95 | 5.0 | 24 000 | 23.2 | 38.8 | 0.6 | |
| 6005 | 25 × 47 × 12 | 11.9 | 6.55 | 20 000 | 28.2 | 43.8 | 0.6 | |
| 61800 (6800) | 10 × 19 × 5 | 1.72 | 0.83 | 48 000 | 12 | 17 | 0.3 | Thin joints |
| 61801 (6801) | 12 × 21 × 5 | 1.74 | 0.915 | 43 000 | 14 | 19 | 0.3 | |
| 61802 (6802) | 15 × 24 × 5 | 1.9 | 1.1 | 38 000 | 17 | 22 | 0.3 | |
| 61803 (6803) | 17 × 26 × 5 | 2.03 | 1.27 | 34 000 | 19 | 24 | 0.3 | |
| 61804 (6804) | 20 × 32 × 7 | 4.03 | 2.32 | 28 000 | 22 | 30 | 0.3 | Turntables, cables through the bore |
| 61805 (6805) | 25 × 37 × 7 | 4.36 | 2.6 | 24 000 | 27 | 35 | 0.3 | |

**How to pick:** start from the shaft diameter the load needs (DRV-1), and round it up to a bore in the table. Then check life. If life fails, go to the next series with the same bore (618xx, then 60xx, then 62xx) before you change the shaft.

## 4. Check the life

**Equivalent load.** With radial load F_r and axial load F_a:

- Mostly radial (F_a ÷ F_r small, up to about 0.2): **P = F_r**.
- Otherwise P = 0.56 × F_r + Y × F_a, with Y from this table. Use f₀ = 8 for the 623, 624 and 625 and 13 for the larger ones, unless you have the exact value from the catalogue. If F_a ÷ F_r is at or below e, P = F_r.

| f₀ F_a ÷ C₀ | 0.172 | 0.345 | 0.689 | 1.03 | 1.38 | 2.07 | 3.45 | 5.17 | 6.89 |
|---|---|---|---|---|---|---|---|---|---|
| e | 0.19 | 0.22 | 0.26 | 0.28 | 0.30 | 0.34 | 0.38 | 0.42 | 0.44 |
| Y | 2.30 | 1.99 | 1.71 | 1.55 | 1.45 | 1.31 | 1.15 | 1.04 | 1.00 |

**Life** in hours at n rpm, for 90% of bearings:

> L10h = (C ÷ P)³ × 1 000 000 ÷ (60 × n)

| Machine | Aim for (hours) |
|---|---|
| Household devices, instruments | 300–3 000 |
| Used now and then: hand tools, workshop lifting gear | 3 000–8 000 |
| 8 hours a day, partly loaded | 10 000–25 000 |
| 8 hours a day, fully loaded | 20 000–30 000 |
| Runs all the time | 40 000–50 000 |

Halving the load multiplies life by eight. That's why a slightly wider spacing or a closer pulley is worth more than a better bearing.

**Static check**, which governs slow, oscillating or parked bearings: P₀ = 0.6 × F_r + 0.5 × F_a, and never less than F_r. Then s₀ = C₀ ÷ P₀ against BRG-5.

**Axial load alone** stays under 0.25 × C₀ for every bearing in the table above.

**Too little load is a problem too.** A fast ball bearing needs at least 0.01 × C or its balls skid. Preload it with a wave spring.

### Worked examples

- **608 in a fan**, 100 N, 3000 rpm: (3450 ÷ 100)³ × 10⁶ ÷ (60 × 3000) = **228 000 hours**. Fine by a mile.
- **625 on a loaded belt idler**, 200 N, 1000 rpm: (1140 ÷ 200)³ × 10⁶ ÷ (60 × 1000) = **3 090 hours**. Fine for a household device, not for one that runs all day. Its static margin is 380 ÷ 200 = 1.9, just enough for a well-known load. A 626 with twice the rating costs the same and gives 26 700 hours.

Run it: `python3 -m calc bearing --designation 608-2RS --radial 80 --overhang 15 --spacing 30 --rpm 300 --life 3000`. It works out the bearing loads, life, static margin and speed limit, and gives the shoulder and fillet sizes. It takes 70% of the ratings unless you add `--branded`.

## 5. Arrange them

**Shaft turns in a fixed housing** (most machines):

```
        locating                       floating
   housing │                              │ housing
   shoulder▌[bearing A]▐retainer     [bearing B]   gap ≥ 0.5 mm
   ════════╪═══════════╪══════════════╪═══════════╪════ shaft
        shoulder     circlip       shoulder     circlip
```

- A: both rings held both ways. It takes all the axial load, so put it at the end where that load enters.
- B: the inner ring is held on the shaft, and the outer ring is free to slide in its bore.

**Wheel turns on a fixed axle** (idlers, casters): two bearings pressed into the wheel against a central shoulder, **with a spacer tube between their inner rings**. The axle's bolt then clamps inner ring, spacer, inner ring, and the wheel spins freely. Without the spacer, tightening the bolt pushes the inner rings together and locks the wheel. The spacer should be 0–0.1 mm longer than the shoulder between the outer rings.

**Turntable or arm joint:** two bearings as far apart as the height allows. Play at the end of an arm is the bearing's radial play × arm length ÷ spacing. With 0.02 mm of play, 20 mm spacing gives 0.1 mm at 100 mm out.

**Removing play:** push the outer ring of the floating bearing gently with a **wave spring**, or stack a pair face to face and preload it with a nut. A printed flexure works for light loads. Don't preload by overtightening.

## 6. Fits

Metal shafts and housings, from SKF's recommendations:

| Case | Shaft | Housing |
|---|---|---|
| Shaft turns, light load (P under 5% of C) | js5 up to 17 mm, j6 above | H7 |
| Shaft turns, normal load (5–10% of C) | js5 to 10 mm, j5 to 17 mm, k5 above | H7, or J7 if it needn't slide easily |
| Wheel turns on a fixed axle, light load | h6, or g6 to slide easily | M7 |
| Wheel turns on a fixed axle, normal load | h6 or g6 | N7 |

In a shop that quotes ±0.01–0.02 mm rather than ISO 5, ask for the shaft at nominal +0 / −0.01 and hold the inner ring with a shoulder and a nut, or with retaining compound made for bearings. Give bearing seats their own callout on the drawing (CNC-12).

**Bought 8 mm smooth rod** is usually h6 or g6, so a 608 slides on. Clamp the inner ring between a shoulder collar and a nut or a circlip.

**Printed seats:**

| Feature | Start at |
|---|---|
| Bore for the outer ring, printed vertically | D + 0.1 mm for a push fit, D + 0.2 mm to slide |
| Post for the inner ring | d − 0.1 mm. Better: a metal screw or pin |
| Depth of the seat | B + 0.2 mm, then a retainer presses on the ring |
| Relief behind the inner ring | 0.5 mm deep, wider than d_a, so that nothing touches the inner ring or the seal |
| Lead-in at the mouth | 0.5–1 mm × 30–45° chamfer |
| Walls round the seat | At least 3 mm, 4 or more perimeters |
| Crush ribs, for a snug fit on any printer | 3 or 6 thin ribs, 0.6 mm wide, standing 0.2 mm into a bore of D + 0.3 mm |

Print a **test ring** first: just the seat, 5 mm tall. It takes ten minutes and settles the clearance for your printer. Record the result in Your rules.

Print seats with the axis vertical, so the bore is round. A horizontal bore prints slightly oval and droops at the top. Never use a press fit across layer lines: it splits them.

## 7. Hold them in place

| Method | Use |
|---|---|
| Shoulder and cover plate with 2–4 screws | The default for housings. Leave a 0.1–0.2 mm gap under the plate so that it clamps the ring and not the housing |
| Circlip in a groove (DIN 471 on shafts, DIN 472 in bores) | Compact and strong. The groove is a stress raiser, so keep it outside the loaded length |
| Shoulder screw or a bolt with a nylon-insert nut | Idlers and wheels |
| Shaft collar with a clamp screw | Bought rods with no shoulder |
| Flanged bearing (F608, F623) | A wall you can only drill straight through |
| Printed snap ring or lip | Light loads only: at least 1 mm overlap on the outer ring |
| Retaining compound | Metal to metal, when a press fit isn't possible. Never on plastic |

## 8. Linear guides

- **LM8UU** is 8 × 15 × 24 mm. Use two on the main rod, one on the other, or the carriage binds.
- **Avoid binding.** A carriage of length S, pushed at a distance a from its guide, jams when a is more than S ÷ (2μ). With μ = 0.25, that's a ≤ 2 × S before it locks. Keep a ≤ S and it stays well clear. Push close to the guide that carries the load.
- **Two rods, one master.** Fix one rod exactly. Let the other float sideways by 0.2–0.5 mm in one mount. Two exactly fixed rods are never exactly parallel.
- **Rails** need a mount flat to about 0.05 mm along the block. A printed mount isn't: put the rail on an aluminium plate or extrusion.
- Hardened rods only for ball bushings. The balls carve grooves in plain steel or aluminium.

## Record it

- **Each bearing is one entry in `mechanical.bearings`** (MECH-16). Two bearings on one shaft are two entries with the same `shaft`. The `bearings` gate counts them and does the life sum again. If nothing in the design turns or slides on a bearing, write `"bearings": []`.

```json
[{"id": "arm_near", "shaft": "arm", "kind": "ball", "designation": "608-2RS", "role": "locating",
  "radial_N": 120, "axial_N": 5, "rpm": 300, "life_h": 3000, "hardware": "608-2RS ball bearing"},
 {"id": "arm_far", "shaft": "arm", "kind": "ball", "designation": "608-2RS", "role": "floating",
  "radial_N": 40, "axial_N": 0, "rpm": 300, "life_h": 3000, "hardware": "608-2RS ball bearing"}]
```

| Field | What goes in it |
|---|---|
| `kind` | `ball`, `bushing` or `thrust` |
| `role` | `locating` or `floating` (BRG-3). `trapped` for both of a pair held between two shoulders, or in a wheel with a spacer |
| `radial_N`, `axial_N` | The load on **this** bearing, with the shock factor in it |
| `branded` | `true` for a known maker's bearing. Then the full rating counts |
| `C_kN`, `C0_kN`, `limit_rpm`, `source` | From the maker's datasheet, for a bearing that isn't in the table |
| `why_not_two` | The reason, when a shaft has one bearing, or more than two (BRG-1) |
| `sets` | How many shafts like this one there are. Four wheels alike are one shaft with `"sets": 4`, on both its bearings |
| `bore_mm`, `length_mm`, `max_p_MPa`, `max_v_m_s`, `max_pv` | For a bushing: its size and the maker's limits (BRG-15) |

- Each bearing goes in `mechanical.hardware` with its full designation: "608-2RS ball bearing, 8x22x7". The gate counts them against the entries here.
- Write one proof per loaded bearing in `proofs.4b`: loads, spacing, P, L10h and s₀ against their targets.
- The assembly guide says which ring to press on, and shows the spacer and the wave spring.

## Common mistakes

| Mistake | What happens |
|---|---|
| One bearing on a pulley shaft | It wobbles, the belt walks off, the bearing dies |
| Two bearings side by side as "a pair" | Almost no resistance to tipping. Spread them |
| No spacer between inner rings | The wheel locks when the bolt is tightened |
| A flat housing floor behind the bearing | It rubs the inner ring and the seal. Relieve it |
| Both bearings clamped both ways | The shaft grows warm, the bearings fight, and both run hot |
| Bearing pressed in by hammering the inner ring | Dents in the track, and it's noisy from day one |
| Ball bearings for a hinge that moves 10° | The balls wear pits in one place. Use a bushing |

## Sources

Read directly for this skill: SKF *Rolling bearings* catalogue 17000 EN, for the size and rating table, shoulder dimensions, e and Y factors, life formula and guideline lives, static safety factors, minimum load, axial limits, and the shaft and housing tolerance classes. The outer-ring fits for a fixed axle come from its table 8.

*Blueprint defaults* to tune on your printer: every printed-seat size, the bushing clearances, the shock factors and the 70% allowance for unbranded bearings.

## Your rules

<!-- Add your own bearing rules here, e.g.
- **BRG-U1.** 608 seat on my printer: 22.15 mm bore.
-->
