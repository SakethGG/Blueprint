---
name: enclosures
description: How to design the box around a device. Read at stage 4b for any case, lid, cover, panel or housing, after the layout is fixed. Covers how to split the box, wall thickness, corners, ribs, screw bosses, board standoffs, connector openings, buttons, displays, light pipes, vents, battery bays, cable strain relief, feet, wall mounting, labels, and how it opens for service.
---

# Enclosures: the box around it

Read after [layout](../layout/SKILL.md). The inside is already arranged. This skill wraps it.

## Design thinking

The box does five jobs: it holds things in place, keeps hands and dust out, lets heat, light, sound and plugs through, survives a fall, and tells the user what it is and how to open it. A good box looks simple because every one of those jobs has its own feature, and none of them fight.

Design it **from the parting line outwards**. Where the box splits decides how it's printed, how it's assembled, where the screws go and what the user sees.

## Rules

- **ENC-1. Everything mounts to one half.** The other half is a lid. Boards, connectors and battery on the base mean the device can be tested before it's closed.
- **ENC-2. Split where the connectors are,** or make openings that reach the parting line. A plug that sits in an open-topped slot drops in. One behind a closed hole has to be threaded in at an angle.
- **ENC-3. Even walls.** 2.0 mm on prints (FDM-6), 2.5–3 for sides over 150 mm or things that get dropped. Machined: 2–3 mm, and never under CNC-6.
- **ENC-4. Round the vertical corners:** outside 3–5 mm, inside = outside − wall (EDGE-9).
- **ENC-5. Big flat faces are stiffened.** Any unsupported panel over 80 × 80 mm at 2 mm gets a rib, a step or a curve (STR-5).
- **ENC-6. Bosses stand in the corners, joined to both walls.** One in open floor gets four gussets. Outside diameter from the insert table in [fasteners](../fasteners/SKILL.md#heat-set-inserts).
- **ENC-7. Halves locate with a lip** ([joints](../joints/SKILL.md), section 3), not with screws.
- **ENC-8. Boards sit on standoffs at their own holes** (MOD-9), at least 3 mm high, and nothing else touches them.
- **ENC-9. No force from outside reaches a solder joint.** Plug, button and cable forces go into the case: a stop behind the connector, a shoulder on the button, a clamp on the cable.
- **ENC-10. Openings are sized for the plug and its stack-up,** not for the socket (TOL-7, TOL-11).
- **ENC-11. Displays are supported by their frame, never by the glass,** and recessed at least 0.5 mm, so that a fall on the face lands on the case.
- **ENC-12. Every opening is finger-safe:** under 4 mm wide where there's something hot, sharp or moving behind it.
- **ENC-13. Heat gets out** by the calculation in [environment](../environment/SKILL.md), not by a few slots for luck.
- **ENC-14. It says what it is.** Labels at each port, the supply's voltage and polarity, and which way is up.
- **ENC-15. It opens the way it closed,** with one tool, in under a minute, without unplugging wires blind (LAY-20).
- **ENC-16. It stands still.** Feet or a mount that resist the push of its own buttons and plugs.

## 1. Choose the split

| Split | Good for | Watch out for |
|---|---|---|
| **Tray and flat lid** | Most devices. The lid prints flat, and the tray holds everything | The lid must be stiff enough (FAST-9) |
| **Two half shells** | Handhelds, round shapes | Two lots of tall walls, alignment all round |
| **Front bezel and rear box** | Wall panels, displays | Wires cross the split: LAY-20 |
| **Sleeve and end caps** | Long thin things, extrusions | Boards slide in on rails, connectors only at the ends |
| **Base and dome** | Lamps, sensors | The dome needs supports, or a flat top |

Choose the split that puts the most openings on the parting line, lets both parts print without supports, and hides the seam on an edge.

## 2. Screws and bosses

- Screw from **below or behind**, so that the user sees a clean face.
- The screw passes the lid with a clearance hole and bites into the base's insert (FAST-4).
- Boss height: insert length + 1 mm, plus whatever the screw's tip needs (FAST-11), plus a solid floor of at least 1.2 mm.
- The lid's underside **touches the boss before it touches the walls**, or at the same moment. If the walls touch first, the screw bends the lid into a bow.
- Recess screw heads 0.5 mm, or cover them with feet that peel off. Say so in the guide.

## 3. Board mounting

| Board has | Do |
|---|---|
| Four holes | Four standoffs. Screw all four on anything over 50 mm |
| Two holes | Two screws and a ledge under the far edge |
| No holes (most small dev boards) | Two end ledges between its header rows, end stops, and a post on the lid that presses it down with a 0.3 mm gap, as the [reference build](../../examples/esp32-sensor-node/mechanical/src/case_bottom.py) does |
| A large plug that gets pushed | A solid stop directly behind the plug's side of the board, 0.2 mm away |

- Standoff outside diameter: the board's bare ring round its hole, minus 0.5 mm. Tracks and parts must not touch it.
- One round hole and the rest loose: 2.4 mm posts or screws in 2.7 mm holes leave the play that TOL-7 counts.
- Leave 0.5 mm round the board, more on a side that slides in.

## 4. Openings

| Opening | Numbers |
|---|---|
| USB-C, wall flush with the socket | Overmould (up to 12.4 × 6.5) + 0.7 mm per side for a printed case, or a 1 mm wall with an opening of only the socket + 0.4 per side |
| Socket behind a thick wall | The plug's metal part is about 6.5 mm long. The wall between plug body and socket may eat no more than 1 mm of it: pocket the outside |
| Round DC jack or panel part | Its thread + 0.2 mm, with a flat to stop it turning |
| Slots cut in a vertical printed wall | Up to 5 mm wide without support (FDM-3), or a pointed or arched top |
| Cable exit | Grommet or a rounded slot, and a clamp (below) |
| SD card | A finger scoop 12 mm wide |
| Reset or boot button | A 2–3 mm hole for a paper clip, labelled |

**Strain relief:** a cable that leaves the case is clamped within 20 mm inside the wall by a screwed bar, a cable tie through two slots or a knot-sized chicane. The clamp takes a 40 N pull (the plug load in [hardware-design](../hardware-design/SKILL.md)) without the connector feeling it.

## 5. Buttons

| Type | How | Numbers |
|---|---|---|
| Printed cap over a tact switch | A loose cap with a flange behind the panel | 0.2–0.3 mm gap round it, 0.1–0.3 mm above the switch at rest, flange 1 mm wider than the hole |
| Flexing tongue in the panel | A U-shaped slit makes the panel itself the button | Tongue 15–25 mm long, 1–1.2 mm thick, slit 0.5–0.8 mm. Check strain as a snap fit (JOIN-6) |
| Panel button with a nut | Bought | Easiest, strongest, biggest |
| Capacitive pad behind the wall | No opening at all | Wall 1.5–2 mm, pad at least 12 mm, no metal nearby |

- A **stop** takes the push: the cap's flange or a post lands on the case after 0.2 mm of over-travel, so that a 50 N push never reaches the board.
- The cap can't rotate, fall in, or go in upside down.

## 6. Displays and lights

- The opening is the **visible area + 0.5 mm per side**, with its edge chamfered at 45° outward so that it doesn't shade the pixels.
- The visible area is rarely in the middle of the glass, and the glass is rarely in the middle of the board. Take both offsets from the drawing.
- Hold it by its frame or board, with 0.2 mm of foam behind. Pressure on the glass makes spots and cracks.
- Bare glass behind an opening gets a window: 1–1.5 mm polycarbonate from inside, in a 0.5 mm recess with tape.
- **Status light:** a 3 mm hole, a clear 3 mm rod as a light pipe, or a wall thinned to 0.6–0.8 mm in white plastic that glows through. Put a wall between two lights, or both glow.
- Black plastic at 2 mm is light-tight. White at 2 mm isn't.

## 7. Vents and sound

- Area from [environment](../environment/SKILL.md). Low inlets, high outlets, in different faces.
- Slots 1.5–2 mm wide with 2 mm bars. They're finger-safe, they bridge without support, and they keep coins out.
- Never in the top of something that lives on a desk with a coffee cup, unless there's a roof over them.
- **Speaker:** open area at least 20% of the cone, a sealed space behind it, foam round its rim. **Microphone:** a 1–2 mm hole straight to it, sealed round with foam, away from fans.

## 8. Battery bays

- **Cylindrical cells:** a bought holder. Printed spring contacts are a fire risk and a fault you'll chase for days.
- **Pouch cells:** a pocket with 10% spare thickness and smooth walls, a soft pad, and a strap or a lid that holds without squeezing. No screw tip can reach the pocket, even one two sizes too long.
- The charger and its heat are on the far side of a wall (LAY-9).
- Mark the polarity inside. Use a keyed connector.
- A vent path for a failed cell: never seal a lithium cell in an airtight box.

## 9. Feet and mounts

- **Feet:** 3 or 4 rubber pads, 8–12 mm across, as wide apart as possible, in 0.5 mm recesses. They stop sliding: check that friction (0.6 × weight) beats the push of a plug (HW's table), and if it doesn't, add weight or tell the user to hold it.
- **Wall:** two keyholes on a level line, 9 mm entry and 4.5 mm slot for a 4 mm screw, slot upwards at least 8 mm, 3 mm of solid plastic round it. Give the distance between them in the guide, or a paper template.
- **DIN rail, tripod (1/4-20), VESA (75 or 100 mm):** use the standard and buy the clip or the insert.
- **Hanging over people:** two independent fixings, each strong enough alone.

## 10. Looks

- One main radius, one accent. Openings lined up on shared centre lines (LAY-22).
- A 0.5 mm shadow gap at the seam instead of a flush joint ([joints](../joints/SKILL.md)).
- Put the print's best face, the one on the bed, where the user looks. A textured plate hides everything.
- Proportions: if you have the freedom, avoid nearly square. 3:2 or 16:10 look deliberate.
- **Text:** at least 0.6 mm wide strokes, 0.5 mm deep, 5 mm tall when engraved on a print (FDM-8). Engrave on the bed face or the top, not on the side.

## Worked example: checking the reference build's case

The [ESP32 sensor node](../../examples/esp32-sensor-node/README.md) case is 90 × 60 × 39.5 mm: a tray with a 2 mm wall and floor, and a 2.5 mm lid.

| Question | Answer |
|---|---|
| Split | Tray and lid. The USB slot is open to the rim, so it needs no bridge (ENC-2) ✓ |
| Corners | Outside 4 mm, inside 2 mm (ENC-4) ✓ |
| Lid span between screws | 80 mm, against 35 × 2.5 = 87 (FAST-9) ✓ |
| Boss | 8 mm, joined to the corner walls (ENC-6) ✓ |
| Screw | M3 × 8 through 2.5 mm: 5.5 mm into a 5.7 mm insert (FAST-10) ✓ |
| Insert hole | 6.7 mm deep for a 5.7 mm insert, so 1 mm is left for the plastic it pushes down (FDM-12) ✓ |
| Dev board without holes | Two ledges, an end lip and a post from the lid ✓ |
| Sensor on one screw | A wall along its far edge stops it turning (FAST-5) ✓ |
| Sensor | In the right wall's vents, away from the board (LAY-8) ✓ |
| Lip between halves | Two runs under the lid, 1.2 × 2 mm, 0.25 mm from the walls. The screw holes have 0.3 mm of play, so the lip locates and the screws only hold (ENC-7, FAST-4) ✓ |

The first version of this case passed every gate it had. Going down this list with real numbers still found a hole too shallow for its insert, a lid located by its screws, and a sensor free to spin on one screw. The `joints` gate now checks the numbers. The rest still takes someone who asks the questions.

## Common mistakes

| Mistake | Fix |
|---|---|
| Opening exactly the socket's size | Size it for the plug (ENC-10) |
| Lid rests on the walls and bows at the screws | Let it touch the bosses |
| Boards on both halves joined by a 40 mm wire | ENC-1, or a longer wire |
| No way to get the board out past the connector | Tilt path, or split the wall |
| Vents over the regulator only | Air has to come in too |
| Screw boss under the board, found at assembly | LAY-2 |

## Sources

USB-C sizes: the USB Type-C specification, to be confirmed against your cable. Insert and boss sizes: see [fasteners](../fasteners/SKILL.md#sources). FDM limits: [`fdm.md`](../../rules/mechanical/fdm.md). The rest are *Blueprint defaults*.

## Your rules

<!-- Add your own enclosure rules here, e.g.
- **ENC-U1.** My brand: 6 mm corners, matt black, orange buttons.
-->
