---
name: layout
description: Where to put everything inside and on a device. Read at stage 2 when placing modules, boards, batteries, motors, connectors and screws (interfaces.placements, enclosure_mm), at stage 4b before drawing walls, and at stage 6 when things clash. Covers placement order, centre of gravity and tipping, heat and airflow, antenna and sensor keepouts, connector and tool access, cable routes, serviceability and human reach.
---

# Layout: where to put what

Read after [hardware-design](../hardware-design/SKILL.md). Layout decides more of a device's cost, strength and ease of assembly than any later step, and it's the cheapest thing to change while it's still boxes.

## Design thinking

Every component wants something from its place: the display wants the user's eyes, the battery wants to be low and reachable, the sensor wants still air away from the regulator, the antenna wants nothing near it, the connector wants an outside wall. Write down what each one wants, place the ones with no choice first, and spend the freedom you have left on short load paths and short wires.

## Rules

### Order
- **LAY-1. Place in this order.** (1) What the user touches or sees. (2) What must reach an outside wall: connectors, vents, antennas, sensors that sense the room. (3) What is big or heavy. (4) What makes heat. (5) What is sensitive to heat, noise, magnets or vibration. (6) Boards. (7) Cable routes. (8) Screws, bosses and standoffs. (9) Walls, last.
- **LAY-2. Screws and wires get space before the walls close.** Reserve the boss, the driver's path and the cable route as solid keepout volumes in the layout. They're the things most often forgotten.
- **LAY-3. Every item gets a body and a keepout.** The body is the part. The keepout is what it needs around it: clearance, plug path, view, airflow, finger room. Bodies may not touch keepouts (MECH-15).

### Weight and stability
- **LAY-4. Heavy things low and central.** Put the battery, motor and transformer near the bottom and near the centre of the footprint.
- **LAY-5. It doesn't tip.** The device stays up when tilted 15° in any direction (*Blueprint default*). With the centre of gravity at height h and the nearest tipping edge a horizontal distance e away, the tip angle is atan(e ÷ h), so e must be at least 0.27 × h.
- **LAY-6. Heavy things near their supports.** Every heavy item sits directly over or beside a screw, a rib or a foot. A 200 g battery in the middle of an unsupported floor is a drum.

### Heat
- **LAY-7. Heat sources high and near an outside wall.** Warm air rises. Put hot parts where it can leave, never under something that minds heat.
- **LAY-8. Sensors of the room sit in the room's air.** Temperature, humidity and gas sensors go at the bottom or the side, upstream of every heat source, at least 20 mm from a regulator or a radio module (*Blueprint default*), with their own vent and ideally a wall between.
- **LAY-9. Batteries stay cool.** Never place a lithium cell above or against a part that runs over 45 °C.

### Signals
- **LAY-10. Antennas hang over nothing.** Keep metal, wires, batteries, screws and the board's own copper at least 15 mm from a module's printed antenna, and point the antenna at a plastic wall. Check the module's own hardware design guide for its keepout.
- **LAY-11. Magnetometers stay away from current and iron.** At least 100 mm from motors, speakers and battery leads where there's room (MR-14), and never next to a steel screw. Use brass, nylon or stainless A4 near one.
- **LAY-12. Noisy and quiet at opposite ends.** Motors, switching regulators and their wires go at one end. Microphones, amplifiers, load cells and IMUs go at the other.
- **LAY-13. An IMU sits on something stiff,** near the centre of rotation, with its axes square to the device's axes, away from any thin wall that can drum.

### Access
- **LAY-14. Tools reach every screw in a straight line.** Allow a clear cylinder as wide as the screw head plus 2 mm, all the way out, plus 100 mm outside it for the driver and hand (MECH-10).
- **LAY-15. Fingers reach every plug.** Allow the plug's own body, plus 15 mm beside it for a finger and thumb, plus 30 mm along its axis to pull it out.
- **LAY-16. What wears out comes out first.** The battery, the fuse, the SD card and the belt come out without removing anything unrelated. Order the layers so that the part most often serviced is nearest the lid.
- **LAY-17. The reset, boot and programming connections stay reachable** after assembly, through a hole or a removable cover.

### Wires
- **LAY-18. A cable has a route, not a hope.** Draw it as a tube. Bend radius is at least 4 × the cable's outside diameter where it's fixed and 10 × where it flexes in use (*Blueprint defaults*, use the cable maker's figure when you have it).
- **LAY-19. Wires go round the edge, not across the middle.** Keep them off heat sources, sharp edges, moving parts and screw paths. Clip them every 60–80 mm, and within 25 mm of each connector so the connector takes no pull.
- **LAY-20. The lid opens.** If parts sit on both halves, the wires between them are long enough to lay the halves side by side.

### Whole device
- **LAY-21. One assembly direction.** Stack parts so that each one drops onto the last from the same side (MECH-9).
- **LAY-22. Line things up.** Align hole patterns, connector centres and edges on shared lines. It's cheaper to machine, easier to check, and it looks designed.
- **LAY-23. Leave room.** Keep at least 50% of the inside empty (ARCH-2). A layout with no slack can't absorb the first change.

## Procedure

1. List every item with its size, weight, power and what it wants: an outside wall, a view, cool air, silence, access.
2. Draw each as a box with its keepout. Use the vendor drawing for the box, not the photo.
3. Fix the user-facing items on the outside faces. Check them against [reach and sight](#reach-and-sight).
4. Pick the **base plane**: the stiff face that everything mounts to. One base plane is best. Two means wires and tolerances between them.
5. Place heavy, hot and sensitive items by the rules above.
6. Try **three different arrangements**, not one: flat, stacked and split. Compare them in a table: outside volume, longest wire, screws from one side, tip angle, hottest neighbour. Keep the table as your evidence (HW-12).
7. Route the wires. If a route crosses a screw or a hot part, move something.
8. Place bosses in the corners the layout left empty.
9. Wrap the walls: inside clearance 0.5–1 mm to each body, then wall thickness, then round the corners.
10. Write positions to `interfaces.placements` (stage 2 owns them) and the outer size to `interfaces.enclosure_mm`.

### Flat, stacked or split

| Arrangement | Good for | Cost |
|---|---|---|
| **Flat**: everything on one base | Easy assembly, one-sided screws, heat spreads | Large footprint |
| **Stacked**: boards on standoffs above each other | Small footprint | Lower layers trapped, heat trapped, long screws |
| **Split**: some parts on the base, some on the lid | Displays and buttons on the lid | Wires across the opening, two tolerance chains |

## Clearances to reserve

*Blueprint defaults* unless a source is named.

| Around | Keep clear | Why |
|---|---|---|
| Board edge to wall | 0.5 mm | Board outline tolerance and print tolerance |
| Under a board with through-hole parts | 3 mm | Solder tails are up to 2 mm long |
| Above the tallest part | 2 mm, 5 mm if it's warm | Lid sag, air |
| Moving part to anything fixed | 1 mm, plus its deflection and bearing play, all the way round (MECH-17) | It must never touch |
| Moving part to a wire | 5 mm, or a wall between (MECH-17) | Wires move |
| Fan inlet or outlet to the nearest obstruction | Half the fan's diameter | Flow and noise |
| USB-C plug body | 12.4 × 6.5 mm for the largest overmould the USB-C standard allows, plus 1 mm all round | Fat cables don't seat in a tight recess |
| JST-PH or XH latch side | 5 mm beside, 15 mm above | To pull it by the housing, not the wires |
| Lithium pouch cell | 10% of its thickness, no hard edges | Pouch cells swell |
| Hot part (over 60 °C) to plastic | 5 mm of air, or a heat path to metal | PLA softens near 55 °C |

## Reach and sight

*Blueprint defaults* for adult hands. Widen them for children, gloves or limited dexterity.

| Thing | Number |
|---|---|
| Button diameter | At least 10 mm, 15 mm if it's the main one |
| Button spacing, centre to centre | At least 18 mm |
| Button travel you can feel | 0.3–1.5 mm |
| Knob diameter | 12–25 mm for fingertip turning, 40 mm or more for torque |
| Grip diameter for a whole hand | 30–40 mm |
| Handle opening | At least 110 × 35 mm |
| Text height | Reading distance ÷ 200 at least: 2.5 mm at 500 mm |
| Desk display angle | Tilted back 15–30° from vertical |
| Status light | Visible from where the user stands, not hidden behind their hand |

Put controls below or beside the display they affect, so a hand on the control doesn't cover the reading. Group controls that belong together. Put the destructive one (reset, erase) apart and recessed.

## Worked example: a USB air-quality monitor

Items: a dev board with a USB plug and a radio, a 1.3 inch display, a particle sensor with a small fan (50 × 38 × 21 mm), a temperature sensor, and a buzzer.

1. **The user sees** the display: front face, upper half, tilted back 20°.
2. **Must reach an outside wall:** USB at the back, low, so the cable lies on the desk. The particle sensor's inlet and outlet go on the left side, and they mustn't feed each other: the maker's drawing gives their spacing, and a rib between them keeps the air apart.
3. **Heavy:** the particle sensor is the heaviest part, so it goes on the floor.
4. **Hot:** the dev board's regulator and radio. The board goes at the back right, upright, with vents above it.
5. **Sensitive:** the temperature sensor goes at the bottom left front, behind its own slots, with a wall between it and the board. The distance to the regulator is 60 mm, against LAY-8's 20 mm.
6. **Antenna:** the board's antenna end points up at the plastic roof, 18 mm from the nearest screw.
7. **Wires** run along the floor's edge. The display's cable is long enough to lay the front face flat on the bench.
8. **Tip check.** The centre of gravity is 28 mm up and the nearest edge is 24 mm away: atan(24 ÷ 28) = 41°, against the 15° limit.

## Record it

- **Everything that turns or runs is one entry in `mechanical.turning`** (MECH-17), written at stage 4b: a platter, a wheel, a fan, a pulley, a knob, a belt. What's screwed to it goes in the same entry. If nothing does, write `"turning": []`.
- **Every cable is drawn in the assembly** along its route (LAY-18), under its own label, and listed in `mechanical.cables`: `["cable_motor", "cable_display"]`. Write `[]` when nothing inside is wired.

```json
[{"id": "platter", "motion": "turns", "axis": {"dir": "z", "at": [0, 0]}, "parts": ["platter", "screw_platter_*"],
  "touches": ["spindle"], "shift_mm": 2.33, "source": "P-MECH-9: the sags, the tilt and the bearings' play at its rim"},
 {"id": "belt", "motion": "along_itself", "parts": ["belt"], "touches": ["pulley", "spindle"],
  "shift_mm": 1.0, "source": "its slack side bows up to 1 mm when the motor starts"}]
```

| Field | What goes in it |
|---|---|
| `motion` | `turns`, or `along_itself` for a belt, which stays in its own path |
| `axis` | For what turns: the direction it lies along, and where, in the assembly's millimetres. `at` is the two other coordinates, in x, y, z order |
| `parts` | The labels that turn together, or patterns of them |
| `touches` | What it's meant to touch or run in: its bearings, its shaft, its belt. Nothing else. The gate doesn't measure these |
| `shift_mm` | How far the worst load, tilt and play can move it, at the place that moves most |
| `source` | Where that number comes from. In bearings it's a proof that adds up each sag, tilt and play against the gap: `python3 -m calc stack --tolerances 0.36 0.55 0.42 0.12 0.88 --gap 3.4` |

The `running_gaps` gate measures all of it at stage 6, at every angle. Leave the room at stage 4b, because a wall is cheap to move then. Look at a full turn, not at the drawing: a rib can clear a motor by 11 mm where it's drawn, and by 1.5 mm when it passes over it.

## Common mistakes

| Mistake | What happens |
|---|---|
| Temperature sensor beside the voltage regulator | It reads several degrees high, forever |
| Screw boss in the plug's path | The connector fits in CAD until someone brings a cable |
| Battery under the board | The whole device comes apart to change it |
| Antenna against the battery | Range drops, and nobody knows why |
| Wires crossing the lid's lip | Pinched insulation on the third opening |
| A gap under a turning part measured at rest | It rubs when someone leans on it |
| A cable that nobody drew | It lies against the one part that turns |
| A symmetric layout for its own sake | The lid goes on backwards |

## Checks

- `gates/feasibility.py` (stage 2) checks sizes and fill (ARCH-1, ARCH-2). `gates/fit_check.py` (stage 6) checks bodies and access boxes. `gates/running_gaps.py` (stage 6) measures the room around what turns. None of them judges heat, tipping, antennas or reach: state those in your stage report with their numbers.

## Sources

USB-C overmould size: USB Type-C cable and connector specification. The 15 mm antenna clearance: Espressif's hardware design guidelines for ESP32 modules. Confirm both, and the other numbers for your exact part, in the current document before relying on them. The rest are *Blueprint defaults*.

## Your rules

<!-- Add your own layout rules here, e.g.
- **LAY-U1.** Power sockets always on the back.
-->
