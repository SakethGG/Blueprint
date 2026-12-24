---
name: environment
description: How to design for heat, water, dust, sun, corrosion, vibration and noise. Read at stage 2 when a device makes over 1 W in a closed box or lives outdoors, and at stage 4b before placing vents, seals, gaskets, fans or soft mounts. Covers estimating temperature rise, vent and fan sizing, O-ring grooves and gaskets, IP ratings, cable entries, condensation, vibration isolation and quiet running.
---

# Environment: heat, water, dust, sun, shaking and noise

## Design thinking

The device works on your bench. Then it spends five years somewhere hot, wet, dusty and shaking. List what the place will do to it, worst day of the year, and give each one an answer.

Watch for answers that fight each other. Sealing keeps water out and heat in. Vents let heat out and dust in. Soft mounts stop vibration and let connectors wag. When two fight, decide which matters more and write it down (HW-12).

## Rules

- **ENV-1. List the worst day.** Highest and lowest temperature, sun or not, water from where, dust, vibration source. Defaults: 5–30 °C indoors, −10 to 40 °C outdoors, plus 15–20 °C more for a dark box in full sun (*Blueprint defaults*).
- **ENV-2. Over 1 W in a closed box gets a heat estimate** (PROOF-1), with the formula below, at the hottest ambient.
- **ENV-3. Each hot part has a heat path:** part → pad or copper → wall or sink → air. Name each step.
- **ENV-4. Touch limits:** under 48 °C for anything a person holds, and under 60 °C for plastic that's only touched for a moment (*Blueprint defaults*, 43 °C for something worn). Hotter needs a guard and a warning.
- **ENV-5. Vents come in pairs,** low in and high out, with a clear path between.
- **ENV-6. Claim an IP rating only if it's been tested.** Otherwise write "designed for splash".
- **ENV-7. The seal line is one closed loop** in one plane, unbroken by screws, wires or seams. Screws go outside it.
- **ENV-8. A sealed box breathes** through a membrane vent, or it sucks water in past its seals as it cools.
- **ENV-9. Water has a way out.** A drain hole at the lowest point, cables that dip before they enter, no upward-facing pockets.
- **ENV-10. Avoid resonance.** Natural frequencies stay 20% away from any steady shaking (PROOF-2, STR's vibration section).
- **ENV-11. Everything that can rattle is held,** including cables.
- **ENV-12. Outdoors: ASA, stainless screws, UV-proof cable ties,** no PLA.

## 1. Heat

### Will it get too hot?

For a closed box in still air:

> temperature rise of the wall ≈ P ÷ (h × A)

P in watts, A the outside area in m² that air can reach (leave out the face it stands on), and h about **10 W/m²K** for a small box losing heat by air and radiation together. The air inside is warmer than the wall by about the same amount again. So **double it for the air inside** (*Blueprint default*), and hot parts sit above that.

*Example.* 2 W in a 90 × 60 × 40 mm box: A = 0.0174 m². The wall is 11.5 °C above the room, and the air inside about 23 °C. In a 30 °C room that's 53 °C inside. PLA is at its limit (MAT-4), and a lithium cell is over its own (LAY-9).

Run it: `python3 -m calc heat --watts 2 --size 90 60 40 --ambient 30 --inside-max 45`. It also gives the vent area and the fan to buy.

### What to do about it, in order

1. **Make less.** A switching regulator instead of a linear one, a lower clock, a dimmer display.
2. **Spread it.** Join the hot part to a wall or an aluminium plate with a thermal pad (1–2 mm, slightly squeezed).
3. **Make the box bigger or finned.** Rise falls with area. Fins stand vertically, at least 6 mm apart in still air.
4. **Vent it.**
5. **Fan it.** Last: noise, dust, and it will fail one day.

### Vents

Warm air rises slowly: over a 40 mm height with a 10 °C rise, only about 0.1 m/s. Carrying 2 W that way takes at least **1800 mm² of open inlet and the same of outlet**. That's far more than the few slots people draw. In practice vents and walls share the work, so:

- Allow at least 300 mm² of open area per watt in and again out (*Blueprint default*, with the walls carrying the rest), then measure.
- Height matters: put inlets at the bottom and outlets at the top of the tallest side.
- A mesh or filter cuts the flow by half or more. Double the area.

### Fans

> flow in m³/h ≈ 3 × P ÷ (allowed air temperature rise in °C)

20 W with a 10 °C rise takes 6 m³/h. Choose a fan rated for at least **twice** that in free air, because the case resists it. Large and slow is quieter than small and fast. Blow **out** at the top to cool the whole box, or **onto** the one hot part. Leave half the fan's diameter clear on both sides.

## 2. Water and dust

### What the IP digits mean

| First digit: solids | Second digit: water |
|---|---|
| 2: a finger can't reach in | 0: none |
| 4: a 1 mm wire can't | 2: drips, tilted 15° |
| 5: dust gets in but does no harm | 4: splashes from any side |
| 6: dust-tight | 5: water jets. 7: under 1 m of water for 30 minutes |

| Aim | How |
|---|---|
| Indoors | Slots under 4 mm (IP20), or under 2.5 mm (IP30) |
| Rain from above (about IP23) | A roof with a drip edge, vents facing down under an overhang, board off the floor, a drain hole |
| Splash (about IP54) | Gasket in the lid, cable glands, membrane vent |
| Under water (IP67) | O-ring in a machined groove. A bare print leaks through its own walls: coat it, or machine it |

A roof, an overhang and a drain beat a poor gasket. Think shed, not submarine.

### O-ring in a face groove

From Parker's handbook, for a flat lid pressing on a ring in a groove:

| Ring thickness mm | Groove depth | Groove width | Squeeze |
|---|---|---|---|
| 1.78 | 1.27–1.37 | 2.57–2.72 | 19–32% |
| 2.62 | 1.88–2.03 | 3.45–3.61 | 20–30% |
| 3.53 | 2.57–2.72 | 4.50–4.75 | 20–30% |

- The ring fills 60–85% of the groove, never more than 90%: rubber doesn't compress, it only moves.
- Stretch it by 5% at most. Squeeze it by at least 0.2 mm.
- Groove corners: inside radius at least 3 × the ring's thickness, better 6 ×.
- The face it presses on is smooth: 0.8 µm Ra (32 µin) for liquids and 0.4 µm for gases, with any tool marks running along the ring, never across it. That's finer than a machine shop's default, so call it out on the drawing. A printed face needs sanding and coating.
- Pressure from outside: size the groove so that the ring sits against its inner wall. From inside: against the outer wall.
- For printed parts, use a thicker, softer ring (2.62 or 3.53 mm, 50 Shore A) or silicone cord. It forgives rough faces.

### Keep the lid flat on its seal

The ring pushes back, and the lid bows between the screws. For a strip of lid clamped at each screw:

> bow = q × p⁴ ÷ (384 × E × I)

q is the ring's push per mm of length (read it from the ring maker's chart, about 1 N/mm for a thin soft one), p the distance between screws, and I = w × t³ ÷ 12 for a strip w wide.

*Example.* A PLA lid 2.5 mm thick, a strip 10 mm wide, screws 60 mm apart: it bows **1.1 mm**, and a 1.78 mm ring squeezed by 0.45 mm leaks. At 4 mm thick it bows 0.28, still too much. Screws at 30 mm: **0.07 mm**, a sixteenth. Because of p⁴, **spacing beats thickness**. Keep the bow under a tenth of the ring's thickness.

Run it: `python3 -m calc seal --ring 1.78 --plate 2.5 --span 30 --material PLA` gives the groove, the bow and the widest spacing that still seals.

### Wires, buttons and windows

- **Cables:** a cable gland sized for the cable's outside diameter, on the side or underneath, with a drip loop.
- **Sockets:** rated ones with a cap. A bare USB socket is a hole.
- **Buttons:** a rubber boot, a flexing membrane, or a magnet and a sensor through a solid wall.
- **Windows:** bonded all round with a 3 mm wide bead or tape, on a ledge, so that water pushes it closed.
- **Breathing:** one stick-on membrane vent (PTFE), facing down, on a sealed box (ENV-8).
- **Condensation:** a sealed box traps damp air. Close it in dry air, add a desiccant bag, and coat the board.

## 3. Sun and corrosion

- White or light grey outside. A dark box in the sun is 15–20 °C hotter.
- Plastic that sees the sun is ASA, or painted.
- Metals together in the wet: see [materials](../materials/SKILL.md#what-may-touch-what).
- Screws outdoors are stainless A2, or A4 near the sea, with a drop of grease in aluminium.
- Copper, connectors and header pins corrode first: coat them, or use sealed connectors.

## 4. Vibration

**Find the source:** motor turns per second, twice that, blade count × turns per second, the vehicle.

**Stiffen or soften:**

- **Stiffen** when you can get the part's natural frequency above 1.2 × the source, better 2 ×.
- **Isolate** when you can't. A soft mount helps only when its natural frequency is well under the source: aim for half or less. Above 0.7 × the source it makes things **worse**, and at resonance it multiplies the shaking.

Natural frequency of a mass on soft mounts: f ≈ 15.8 ÷ √(static sag in mm). To isolate a 100 Hz buzz you need f under 50 Hz, so a sag over 0.1 mm: easy. To isolate a 10 Hz sway you need 10 mm of sag: hopeless, so stiffen instead.

- Four soft mounts, spread round the centre of gravity at its own height if you can, all sagging equally.
- Wires to an isolated part are thin, loose and looped, or they carry the vibration across.
- Lock every screw (FAST-14). Clip every cable (LAY-19). Press large parts on a board down with a dab of silicone.
- Balance what spins.

## 5. Noise

1. **Stop it at the source:** slower fan, helical or belt instead of spur gears, a stepper driver with a silent mode, a ramp instead of a jerk.
2. **Break the path:** rubber between motor and panel. A motor screwed to a thin panel is a loudspeaker.
3. **Stiffen or damp the panel:** ribs, a curve, foam or bitumen sheet on the middle.
4. **Block the air path:** no straight line from the noise to the ear. Foam-lined bends for vents.

## Worked example: an outdoor weather sensor

- **Worst day:** 40 °C, full sun, driving rain, −10 °C at night.
- **Heat:** 0.3 W, so self-heating is nothing. The sun is everything. White ASA, and the temperature sensor sits in a stack of louvred plates, shaded, with free air.
- **Water:** the electronics are in a separate small box with a 2.62 mm silicone ring, screws at 30 mm **outside** the ring, a membrane vent underneath and one gland facing down. The sensor is outside that box, in the louvres, coated.
- **The conflict:** the sensor needs air and the electronics need sealing. Two enclosures settle it, joined by one cable.
- **Metal:** A2 screws, aluminium pole clamp, plastic washers between.
- **Claim:** "designed for rain". Not an IP number (ENV-6).
- **Test:** ten minutes under a garden hose, with a paper towel inside.

## Common mistakes

| Mistake | Fix |
|---|---|
| Sealed box with a hot regulator | Do the sum. Put the heat into an aluminium wall |
| Two small slots and "it's ventilated" | Real area, in and out |
| Gasket with four corner screws | Screw spacing, or a stiffer lid |
| Cable entry at the top | Side or below, with a drip loop |
| Rubber mounts on everything | They amplify any shaking slower than 1.4 × their natural frequency. Calculate the sag first |

## Record it

- Heat over 1 W: a proof of kind `requirement` or `junction_temp`, with the ambient, the area and the margin.
- Seals: the ring's size and hardness on the BOM, groove sizes on the drawing.
- A test for each claim (PROOF-8): the hose, the thermometer after an hour at full load, the phone app that shows the spectrum of a hum.

## Sources

Read directly: Parker *O-Ring Handbook* ORD 5700, for the groove table, squeeze, fill, stretch, minimum squeeze, corner radius and surface finish. The vent, fan, bow and vibration figures are calculated from the formulas shown. IP digits: IEC 60529. The values for h, touch temperature, sun and vent area are *Blueprint defaults* for first estimates: measure the real thing.

## Your rules

<!-- Add your own environment rules here, e.g.
- **ENV-U1.** Mumbai: design for 45 °C and 95% humidity.
-->
