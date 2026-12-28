# Photo turntable

A desk turntable for product photos and video. It turns up to 3 kg slowly and smoothly, or stops at 12, 24 or 36 equal angles and fires a camera at each one. One knob and a small display run it.

It is Blueprint's full example: **a printed mechanism and its own circuit board**, both designed from nothing by an AI coding agent that followed [AGENTS.md](../../AGENTS.md).

![On the left, the finished turntable: a white platter on a dark square base, with a display and a knob on the front. On the right, the same model taken apart along its axis, from the platter's screws down to the feet.](images/turntable.webp)

| Inside, with the top left out | Cut through the middle | Its own board |
|:---:|:---:|:---:|
| ![The cover with the circuit board, the motor, the display and the knob on it. Three cables join them, and go around a ring that fences off the spindle's orange end](images/inside.webp) | ![A section: the orange spindle on two bearings, the motor beside it, and the belt under the platter](images/section.webp) | ![The assembled circuit board, with the ESP32-S3 module on the right and the sockets along the top](images/board.webp) |

The pictures' colours only tell the parts apart. Print yours in any colour.

| | |
|---|---|
| Carries | 3 kg within 60 mm of the centre, with someone leaning 50 N on the platter as well |
| Turns | 0.5 to 5 rpm |
| Size | 200 × 200 × 90 mm, plus 15 mm for the knob. The platter is 190 mm wide |
| Power | A bought 12 V, 2 A adapter |
| Board | 90 × 50 mm, 4 layers, 66 parts, all placed by the factory |
| Cost | About ₹15,600 plus shipping. ₹12,200 of it is the board, which is an estimate ([why](#known-limitations)) |
| Your part | An estimated 4 hours after printing, with a soldering iron: 22 inserts and 13 wires |

## How it works

**The mechanism.** A NEMA 17 motor drives the platter through a toothed belt, 3 to 1. The belt's 60 teeth are printed on the spindle itself, which turns on two ball bearings, 25 mm apart. The upper bearing holds it in place, and the lower one is free to slide a little, so a part printed slightly short can't squeeze them.

**The board.** 12 V comes in through a fuse, a transistor that blocks a reversed plug and a surge clamp. One converter makes 3.3 V. An ESP32-S3 runs the display and the knob, and steps the motor through a quiet TMC2209 driver. The camera's two contacts close through optocouplers, so nothing electrical joins the turntable to the camera. There's no power switch: after a minute at rest the motor switches off and the display dims.

**What the checks changed.** Eight things are different because a sum, a rule, a live listing, a gate or the last review said so:

- **A thicker spindle.** A 3 kg object, a hand on the rim and the belt can all bend it the same way, 6.5 N·m together. At 20 mm it held 2.8 times that, and a printed part needs 3. At 25 mm it holds 5.5.
- **Room for the lower bearing.** It first sat tight against its step. It now has 0.5 mm.
- **A gentler motor.** It runs at 0.35 A of its rated 1.7 A. If the platter jams, the belt pulls the motor's shaft with half of what it can take.
- **Another converter.** The first choice was sold out.
- **A fence around the spindle's end.** The review asked where the wires lie. The display's cable crossed the only part that turns inside the case, so the cover got a ring around it. The cables are now drawn, and checked like every other part.
- **More room under the platter.** With 3 kg on it and a hand leaning on the rim, the rim can drop 2.3 mm. The gap was 2 mm, and it's 3.4 mm now, which leaves 1 mm to spare.
- **Lower ribs over the motor.** As drawn, the platter's ribs were 11 mm from the motor's shaft. Turned, they passed 1.5 mm above it, less than the platter can drop. They're lower there now, and clear it by 3.4 mm. Blueprint's gate for this measures a full turn.
- **One setting in the motor driver.** Every driver has a least current it can hold. At its usual switching speed this one's was above 0.35 A, so the motor would have got more than it was set to. One line of firmware fixed it, and the calculator that should have caught it does now.

## Build it

1. **Order the board first.** It takes longest. Upload `pcb/gerbers.zip`, `pcb/bom_fab.csv` and `pcb/cpl.csv` to [JLCPCB's quote page](https://cart.jlcpcb.com/quote): 4 layers, 1.6 mm, **ENIG finish**, five boards, two of them assembled, on the top side. In the preview, check that every chip's pin 1 is at its mark on the board.
2. **Buy** the rest on the [shopping list](sourcing/shopping_list.md): four shops, 16 lines.
3. **Print** the eight parts: [print settings](mechanical/print_settings.md), files in `mechanical/stl/` and `mechanical/3mf/`.
4. **Assemble** it with the [guide](guide/assembly_guide.md), or its [printable version](guide/assembly_guide.html): 36 steps, each with a picture. The last five test what it promises: loading firmware, its self-test, the load, the speed and the photos.
5. **Flash** the firmware when the guide says so: [FLASHING.md](firmware/FLASHING.md).

## What's here

```
design/design_spec.json   the spec: requirements, loads, proofs, orders and assembly steps
design/concept.md         the concept, as shown for approval
PRD.md                    what it must do, in one page
mechanical/
  src/                    one build123d script per part; assembly.py; layout.py (shared numbers);
                          vendor.py (bought parts); plug_check.py; pictures.py; exports.py
  stl/  3mf/  step/       print and CAD files
  print_settings.md
pcb/
  kicad/                  the KiCad 10 project, with its own footprints and 3D models
  schematic.pdf
  gerbers.zip, bom_fab.csv, cpl.csv      what the factory needs
  board.step              the finished board, as the case was checked against it
firmware/                 PlatformIO project; test/logic_test.cpp runs on a computer
sourcing/                 generated: BOM.csv, shopping_list.md
guide/                    generated: assembly_guide.md and .html, a picture per step
```

## Where it stands

Every result is from Blueprint's own gates (`python3 -m gates.run`) and the real tools: `cad`, KiCad 10 and PlatformIO.

| Stage | Result |
|---|---|
| 1 Intake, 2 Architect | **Pass.** Six requirements, each with a test. Both power rails have more than 3 times what they need |
| 3 Concept approval | **Approved** by the owner on 26 December 2026 |
| 4a Electronics | **Pass.** No errors or warnings from KiCad's electrical check. All 36 kinds of part were in stock at JLCPCB, by a copy of its parts list downloaded on 25 December 2026 |
| 4b Mechanical | **Pass.** 28 proofs of strength, stiffness and drive, six screwed joints and two bearings. Two warnings: the edge over the display window is a 25 mm bridge, and threadlocker mustn't touch the plastic |
| 4c Firmware | **Pass.** It builds with no warnings in its own code. Its logic also passes 8,741 checks on a computer |
| 5 Board layout | **Pass.** No design-rule errors, nothing unconnected, and the outline, holes and sockets are where the case expects them. Four warnings: outline marks that end at the board's edge |
| 6 Fit check | **Pass.** The finished board and its three cables clear the case, and nothing overlaps. Everything that turns keeps its room, at every angle |
| 7 Sourcing | **NOT CHECKED** until the factory quotes the board, and a person opens the pages of the shops that block scripts. The other 16 lines have a price and stock, read on 25 December 2026 |
| 8 Assembly guide | **Pass.** Every part and screw is used, in an order that can be built, with a picture for every step |
| 9 Review | The design has been reviewed, and three of the changes above came from it. Its sign-off waits for stage 7 |

## Known limitations

**Nobody has built one yet.** Every number here comes from drawings, datasheets, sums and tools. The first build will find what they missed.

*Before you order*

- **The board's price is an estimate.** It adds the factory's published fees, bare boards, shipping, duty and tax: ₹10,600 to ₹16,000. The smallest order is five boards with two assembled, so you get a spare.
- **Check part rotations in the factory's preview.** KiCad and the factory can disagree on which way round a chip lies.
- **The motor driver's pins are 0.5 mm apart**, so order the board with a flat finish (ENIG).
- **The 12 V socket's 5 A rating is from its listing.** Its drawing leaves the rating blank.
- **Use a 12 V adapter, never a stronger one.** Some 19 V and 24 V adapters have the same plug, and would burn out the board's protection.
- **The adapter's listing doesn't give its polarity.** Look for the centre-positive mark. The board is protected if it's reversed, but it won't run.
- **Two rolls of each filament were in stock** at the first shop. The shopping list's CSV has a second source for every line.

*When you print and build*

- **Nothing has been sliced.** The weights come from the CAD model, and your slicer's figures replace them.
- **Two places in the base print over air:** the edge over the display window, and the step under the top bearing. The print settings say what to do.
- **The cables' routes are a plan.** They're clear of everything in the model, but real wires lie where you put them: follow steps 28 and 29.
- **The motor's seller gives no limit for a sideways pull on its shaft.** The 28 N used here is what makers of similar motors allow.

*When you use it*

- **Photos longer than about a second will blur.** The platter moves on 1.1 seconds after the shutter's press. `SAVE_MS` in `firmware/include/turntable.h` sets it.
- **The camera socket is for a wired remote only.** Never connect a flash to it: the cable of an old one can carry over 100 V.
- **Keep it out of a hot car.** The platter is PLA, which softens at about 55 °C.

*If you change it*

- **USB doesn't power the board.** Plug in the 12 V adapter to load firmware.
- **Wi-Fi may have less range than the module can give.** Two of the board's screws are about 9.5 mm from the antenna, and Espressif asks for 15 mm. This firmware doesn't use Wi-Fi.
- **The board's corners are rounded** 2 mm inside the outline in the spec.
- **It's a design to build, not a product to sell.** Nobody has measured its radio noise. It also keeps its USB data line on without checking that a computer is there, which USB's rules don't allow.

## Weakest points

The review's three, with the test that settles each:

| What | Why | How to find out |
|---|---|---|
| The belt's teeth, printed on the spindle | They're 2 mm apart, and a string of plastic or a rough wall can make the belt climb | Hold the platter lightly while it turns: it slows nothing, and nothing clicks |
| The sizes of the display, the encoder and the motor's shaft | They come from typical drawings, because the shops don't show one | Try each in its place the day it arrives. `mechanical/src/layout.py` holds the numbers |
| Quiet running at so little current | It's 1.4 times the least this driver can hold | Run it at 0.5 rpm for half an hour: no jerks, and a motor that's barely warm |

## Rebuild after a change

```bash
# from this folder, after editing a part script or design/design_spec.json
export PYTHONPATH=../..                                          # Blueprint's own folder
(cd mechanical && cad run src/exports.py)                        # print and CAD files
for g in interfaces_py pins_h bom_docs guide_renders guide_docs; do
  python3 -m generators.$g --spec design/design_spec.json         # guide_renders needs cad
done
python3 -m gates.run --spec design/design_spec.json --stage 4b --no-log
```

The board changes only through KiCad: edit it, run its electrical and design-rule checks, then export the Gerbers, `bom_fab.csv`, `cpl.csv` and `board.step` again.

## Sources

- **Motor driver:** [TMC2209](https://www.lcsc.com/product-detail/C2150710.html), datasheet revision 1.03, for its pins, its least current (6.3.1) and its tuning before the first move (6.1).
- **Converter:** [TPS54202 datasheet](https://www.ti.com/lit/ds/symlink/tps54202.pdf).
- **Motor:** [17HS4401S data](https://www.datasheetcafe.com/17hs4401s-datasheet/). The sideways limit on its shaft is from similar motors: [QSH4218](https://wcm-cce.cldnet.analog.com/media/en/technical-documentation/data-sheets/QSH4218_datasheet_rev1.10.pdf), [LDO 42STH](https://datasheet.sic-components.com/ldo-42sth-info-sheet-1-14325.pdf) and [PBC Linear NEMA 17](https://sharvielectronics.com/wp-content/uploads/2020/06/NEMA17-4.2-kg-cm-Single-Shaft-Stepper-Motor.pdf).
- **Camera output:** [ICPL-356 optocoupler](https://www.lcsc.com/product-detail/C42432283.html) and [H5VNT2B protection](https://www.lcsc.com/product-detail/C20617925.html).
- **Board price:** [JLCPCB's assembly fees](https://jlcpcb.com/help/article/pcb-assembly-price) and [the real quotes it published](https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype).
- **Circuit-board footprints:** three are changed copies from the KiCad libraries, under CC BY-SA 4.0 ([credits](../../THIRD_PARTY_NOTICES.md)).
- **Everything you buy:** each line of the [shopping list](sourcing/shopping_list.md) links to its shop page. The other chips are in `pcb/bom_fab.csv`, by LCSC part number.
