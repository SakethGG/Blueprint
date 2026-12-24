---
name: design-review
description: How to review a hardware design before handing it in. Read at the end of stage 4b, at stage 6 when parts clash, and at stage 9 as the reviewer. A list of questions with the evidence each needs, a quick failure analysis, a disassembly walk-through, and the mistakes that gates can't catch.
---

# Design review: is it finished?

## Design thinking

You can't see your own mistakes by looking at your own drawing. You find them by **changing role**. Be the person who assembles it, then the one who drops it, then the one who repairs it, then the shop that makes it. Each finds things the others miss.

The gates catch what a script can measure. This review is for the rest. An answer without evidence isn't an answer: give a number, a file, a snapshot or a calculation (R14).

## Rules

- **REV-1. Every question gets an answer with evidence,** or "doesn't apply, because…". Never a bare "yes".
- **REV-2. Take it apart in your head,** one part at a time, before you call it done. If a part can't come out, it couldn't go in.
- **REV-3. List the five most likely failures** and what prevents each.
- **REV-4. Fix the cause.** When the review finds a fault, ask which earlier step allowed it, and go back there.
- **REV-5. Say what you're unsure of.** The three weakest points go in your stage report, with the test that would settle each.
- **REV-6. Look at pictures.** Section views through every screw, bearing, connector and snap fit, not only the pretty outside.

## Pass 1: does it do its job?

| Ask | Evidence |
|---|---|
| Is every requirement met by a named feature? | Requirement → part, in a list |
| Does every part have a function? | One line each. Otherwise delete it (HW-4) |
| Is the load path of each load case unbroken? | The list from STR-1 |
| Does the weakest link of each path have a proof? | Proof ids and margins |
| What's the largest deflection a user will notice? | mm, against STR's table |

## Pass 2: can it be built?

Walk through the assembly, step by step, holding the parts in your mind's hands.

| Ask | Evidence |
|---|---|
| In what order does it go together? | The list, one part per line |
| Which direction does each part enter from? | One direction for most (MECH-9) |
| What holds each part while the screw goes in? | A ledge, a lip or a third hand (not allowed) |
| Does the driver reach every screw, straight? | Section view, LAY-14 |
| Can any part go in the wrong way round? | HW-11 |
| Do the wires reach, and do they stay out of the seam? | Route and length |
| Can the soldering, inserts and glue be done before the parts get in the way? | Order again |
| Does every screw's length work at both ends? | Table: grip, engagement, tip clearance (FAST-10, FAST-11) |
| How many different tools and screws? | At most two drivers, two screw types |

## Pass 3: does it fit, at the limits?

| Ask | Evidence |
|---|---|
| Which gaps matter? | Stack-ups (TOL-7), worst case |
| Does it still work at the largest and smallest parts? | TOL-8 |
| Do moving parts clear everything, all the way through their travel? | Interference check at both ends and the middle |
| Is anything held twice in one direction? | TOL-6 |
| Is every bearing set right: two per shaft, one fixed, one free, shoulders on one ring only? | Section view, BRG-1, BRG-3, BRG-7 |

## Pass 4: can it be made?

| Ask | Evidence |
|---|---|
| Which way does each print stand, and which way is it loaded? | Orientation and load arrows (STR-10) |
| Any unplanned support, knife edge or thin wall? | `cad model dfm` log |
| How many setups for each machined part? | Count (CNC-2) |
| Which tolerances are tighter than general, and what breaks without them? | Three per part at most |
| Is every bought part in stock, with a second source? | R3, SRC-4 |

## Pass 5: does it survive?

| Ask | Evidence |
|---|---|
| Dropped on a corner? | STR's drop estimate, or a bumper |
| Someone pulls the cable, leans on it, pushes the button too hard? | HW's default load cases |
| The hottest day, at full load, for hours? | ENV-2 |
| The motor stalls? | DRV-13 |
| Power goes off mid-motion? | DRV-15 |
| Screws after a thousand hours of shaking? | FAST-14 |
| Plastic under constant load? | MAT-5 |

## Pass 6: will it hurt anyone?

| Ask | Evidence |
|---|---|
| Can a finger reach something moving, hot, sharp or live? | DRV-16, ENC-12 |
| Can the battery be shorted, crushed, pierced or cooked? | LAY-9, ENC's battery section |
| If the worst part fails, what happens next? | One line. If the answer is bad, add a second line of defence |
| Is every hazard on the step where it happens? | R11 |

## Pass 7: can it be lived with?

| Ask | Evidence |
|---|---|
| Can the battery, fuse and card be reached alone? | LAY-16 |
| Is it obvious how it opens, which way is up and what each port is? | Snapshot |
| Can the board be reprogrammed without opening it? | LAY-17 |
| What wears out first, and can the user buy and change it? | Name and BOM line |

## Quick failure analysis

One row for each important part. Score each from 1 (mild, rare, obvious) to 5 (dangerous, likely, hidden), and multiply. Work on the highest numbers. Anything that scores 5 for harm gets an answer, whatever the product is.

| Part | How it could fail | What happens then | Harm | Likely | Hidden | Score | What prevents it |
|---|---|---|---|---|---|---|---|
| *Lid hook* | *Cracks at its root* | *Lid falls open* | *2* | *3* | *2* | *12* | *Strain 1.1% against 2.1%, fillet 0.8* |

## What the gates don't see

They all pass on a design with any of these. Look for them on purpose.

- A screw that can't be reached because of the part beside it
- A lid that closes only if the wires happen to lie flat
- A print that's strong in the wrong direction
- A boss with a knife-thin wall between the insert and the outside
- A temperature sensor cooking next to its own regulator
- A part that fits in CAD but can't be moved into place
- Two identical-looking parts that aren't
- A single screw size with four lengths
- A connector that can be plugged in one pin to the side
- A slot that lets a coin in, above the battery

## Common mistakes

| Mistake | Fix |
|---|---|
| Reviewing right after modelling, in the same frame of mind | Change role: assembler, dropper, repairer, shop |
| "Looks fine" | A number, a file or a snapshot (REV-1) |
| Fixing a clash by shaving 0.5 mm off a wall | Ask why it clashed (REV-4) |
| Reviewing only the assembled view | Take it apart, one part at a time (REV-2) |

## Finish

Write in the stage report:

1. What changed because of this review. If nothing did, go round again: a first design that needs no change is rare.
2. The three weakest points, and the test for each (REV-5).
3. The rules that shaped the design, by ID (R15).

## Sources

The questions gather up the rules of the other skills, so their sources are given there. The failure score is a short form of the usual FMEA (severity × occurrence × detection), on a scale of 5 instead of 10.

## Your rules

<!-- Add your own review questions here, e.g.
- **REV-U1.** Could my mother open it?
-->
