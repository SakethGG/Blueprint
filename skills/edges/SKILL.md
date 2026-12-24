---
name: edges
description: Where to use a fillet, where to use a chamfer, where to leave an edge sharp, and how big. Read at the end of stage 4b, once a part's shape is settled, and when a part cracks at a corner, prints badly at an edge, or costs too much to machine. Covers inside and outside corners, load-path fillets, printed and machined edges, lead-ins, bearing and screw edges, bed edges, touch edges, and the order to add them in CAD.
---

# Edges: fillets, chamfers, and when to leave them alone

## Design thinking

An edge treatment always has a job. There are only six: **lower stress, help assembly, make it printable or machinable, clear a mating part, protect a hand, or look good.** Name the job and the type and size follow. If there's no job, use the smallest edge break the process gives you and move on.

Two facts settle most arguments:

- **Inside corners crack. Outside corners don't.** A fillet on an inside corner is structure. On an outside corner, it's comfort or looks.
- **A fillet is smooth in every direction. A chamfer is a flat ramp.** Smooth is right for flowing stress and for skin. A ramp is right for guiding a part in, for printing downward, and for cheap machining.

## Fillet or chamfer?

| The edge | Use | Size |
|---|---|---|
| Inside corner in a load path | **Fillet** | Half the wall thickness, at least 1 mm (EDGE-3) |
| Base of a boss, rib, post or hook | **Fillet**, or a 45° chamfer on prints | 0.5 × the thinner thickness, 0.5–2 mm |
| Outside vertical edge of a printed box | **Fillet** | 3–5 mm. Inside radius = outside radius − wall |
| Outside edge touching the print bed | **Chamfer** | 0.4–0.6 mm × 45° |
| Outside edge facing down, above the bed | **Chamfer** | Any size, at 45° (FDM-2) |
| Outside edge facing up on a print | Either | 0.5–2 mm. A large flat fillet shows steps |
| Outside edges of a machined part | **Chamfer** | 0.5 mm × 45° (CNC-13) |
| Inside vertical corner of a machined pocket | **Fillet**, and you have no choice | See [machined parts](#machined-parts) |
| Floor-to-wall corner of a pocket | **Sharp** | A flat end mill leaves it sharp for free (CNC-4) |
| Mouth of a hole that takes a pin, shaft or bearing | **Chamfer** | 15–30° from the axis, 0.5–1 mm long |
| Mouth of a threaded hole | **Chamfer** | Thread's outside diameter + 0.2–0.5 mm, 90° |
| Mouth of an insert hole | **Chamfer** | 0.5 mm × 45° |
| End of a shaft or pin | **Chamfer** | 0.5–1 mm × 30–45° |
| Shaft step under a bearing | **Fillet**, smaller than the bearing's own corner | r_a from the bearing table, 0.1–0.6 mm (BRG-8) |
| Shaft step anywhere else | **Fillet** | 0.1 × the smaller diameter |
| Edge a hand holds or carries | **Fillet** | At least 2 mm, 5 mm or more for a handle |
| Edge a person might bump | **Fillet or chamfer** | At least 0.5 mm. Corners at least 2 mm |
| Where a wire crosses | **Fillet** | At least 1 mm, or a grommet |
| Where an O-ring passes during assembly | **Chamfer** | 15–20°, longer than the ring is thick, no burrs |
| Sealing faces, datum faces, mating edges, the holding face of a hook | **Sharp**, deburred only | Largest break 0.2 mm |

## Rules

- **EDGE-1. Every treated edge has a job.** One of the six above.
- **EDGE-2. Edges come last.** After the shape, the joints and the clearances are settled, and as named parameters (MECH-2). Fillet late, chamfer last, one group at a time.
- **EDGE-3. Fillet every inside corner in a load path.** Radius at least half the thickness of the thinner wall, and at least 1 mm. Most of the gain comes by half the thickness, and beyond one thickness there's almost none.
- **EDGE-4. Tie every boss, post and rib to its floor** with a fillet or chamfer of 0.5–2 mm. On prints this is the layer line that snaps.
- **EDGE-5. A down-facing edge on a print is a 45° chamfer, never a fillet.** The first layers of a fillet are nearly flat and hang in the air.
- **EDGE-6. Chamfer the bed edge,** 0.4–0.6 mm. The first layer spreads (an "elephant's foot") and would stop parts fitting together.
- **EDGE-7. Everything that enters something has a lead-in,** on the part or the hole, or both.
- **EDGE-8. Mating corners must clear.** An outside corner that sits in an inside corner needs the larger radius, or a chamfer larger than the fillet it meets. Fillet 2 on the pocket means at least 2.5 on the part.
- **EDGE-9. Walls stay the same thickness round a corner.** Outside radius = inside radius + wall. Otherwise the corner is thin and weak, or thick and warps.
- **EDGE-10. One radius family.** Two or three sizes in the whole product, such as 0.5, 2 and 4 mm. It's cheaper to machine and it looks designed.
- **EDGE-11. A fillet never eats something it shouldn't.** Not a screw's seat, a sealing face, a hole's mouth, a datum or the minimum wall. Keep a washer's radius plus 0.5 mm flat round every screw hole.
- **EDGE-12. No knife edges.** Nothing under 45° of material or 0.8 mm thick at an edge (FDM-9). Chamfer the tip off.

## Printed parts

- **Vertical edges:** 3–5 mm radius on the outside of boxes. Sharp vertical corners lift off the bed as they cool, and the nozzle jerks at them. A radius costs nothing to print.
- **Top edges:** a fillet up to about 1.5 mm looks fine at 0.2 mm layers. Above that the steps show: use a 45° chamfer, or an arc that starts at 45°.
- **Bottom edges:** chamfer only. For a rounded look, use a 45° chamfer blended into a fillet above it.
- **Ribs and posts:** a 45° chamfer at the base prints as well as a fillet, and it's more robust in CAD.
- **Holes facing sideways:** a chamfer at the mouth hides the droop at the crown.
- **Snap hooks:** fillet the stretched side of the root at 0.5 × the beam's thickness. The holding face stays sharp and flat.

## Machined parts

- **Inside vertical corners** take the cutter's radius. Make them **bigger than the cutter's** by at least 10%, so that the tool sweeps round rather than stopping and chattering: 3.5 mm for a 6 mm cutter, not 3.0.
- **As large as the design allows:** a third of the pocket's depth or more. Deep, tight corners are the most expensive thing on many parts.
- **Square part into a round corner?** Don't ask for a sharp corner. Drill a relief hole at the corner ("dog-bone"), or chamfer the part that goes in.
- **Same radius everywhere** in a pocket means one tool.
- **Floor fillets** need a ball or bull-nose cutter and an extra pass. Leave the floor sharp unless the part is loaded there. If it is, 0.5–1 mm is enough.
- **Outside edges: chamfer, don't fillet.** A chamfer is one quick pass with one tool. An outside fillet needs a special cutter or 3D surfacing.
- A **general note** covers the rest: "Break all sharp edges 0.2–0.5 mm unless noted." Mark the ones that must stay sharp.
- Edges that would only be reached from a new side add a setup (CNC-2). Hand deburring is cheaper: say so in the notes.

## In CAD

1. Finish the shape first. Save it. Check that it passes the process check.
2. Fillet **inside, load-carrying** corners, largest radius first.
3. Then vertical outside edges.
4. Then shells and walls that depend on them.
5. Then small edge breaks, chamfers and lead-ins.
6. Select edges by **what they are**, not by index: by axis, by position, by the face they belong to. An index changes when the model does. See `thirdparty/text-to-cad/skills/cad/references/build123d-modeling.md`.
7. If a fillet fails, it's nearly always larger than the space it has. Check the shortest neighbouring edge, or two fillets meeting. Reduce it, or fillet in another order. Never delete a load-path fillet to make the model build.
8. Look at a snapshot. Then run the process check again.

## Worked example: a printed servo bracket

An L-shape: a 4 mm base with two M3 holes, a 4 mm upright holding the servo, and a triangular gusset.

| Edge | Job | Treatment |
|---|---|---|
| Inside corner, base to upright | Stress: it carries the servo's stall | Fillet 2 mm (half of 4), clear of the screw heads by EDGE-11 |
| Gusset to base and upright | Stress | Fillet 1 mm |
| Outside corner of the L | None. It isn't in the way, and it's in compression | 0.5 mm chamfer |
| Bed edges (it prints on its side) | Printing | Chamfer 0.5 mm |
| Servo pocket's mouth | Assembly | Chamfer 1 mm × 30° |
| Screw holes | Assembly | Chamfer 0.3 mm |
| Top corners of the upright | Hands | Fillet 3 mm |

Fillet needs 2 mm, the screw's 7 mm washer needs 3.5 mm plus 0.5 mm flat: so the hole's centre is at least 6 mm from the upright. The edge treatment moved the hole. That's why the layout reserves space for it.

## Common mistakes

| Mistake | Fix |
|---|---|
| Fillets on every edge, to make it look finished | Name the job, or leave a 0.5 mm break |
| Fillet on the bed edge | Chamfer |
| Sharp inside corner in a machined pocket | Radius, or relief hole |
| Fillet radius equal to the cutter's radius | 10% larger |
| Bearing that won't seat | The shaft's fillet is larger than the bearing's corner |
| Lid that won't close because of corner radii | EDGE-8 |
| 1 mm fillet at the root of a 6 mm arm | At least 3 mm |

## Sources

Bearing corner sizes: SKF's catalogue. Overhang, bridge, corner-radius and knife-edge limits: text-to-cad's manufacturing references, as cited in [`fdm.md`](../../rules/mechanical/fdm.md) and [`cnc.md`](../../rules/mechanical/cnc.md). One-half of the wall thickness as a corner radius is the usual advice in injection-moulding guides, and it suits prints for the same reason. The rest are *Blueprint defaults* from common shop practice.

## Your rules

<!-- Add your own edge rules here, e.g.
- **EDGE-U1.** House style: 1 mm chamfers, no fillets.
-->
