# Assembly guide rules

Applies to stage 8 (Assembly guide) in every workflow. The guide is written for a first-time builder who has the parts on the table and nothing else.

## Design thinking

Write the guide by taking the finished product apart in your head, one part at a time, and then reversing the order. Every step is one thing the builder does with their hands, shown in a picture, with the parts and the tool for it. If a step needs a paragraph, it is two steps.

## Rules

- **GUIDE-1. One action per step.** A title and at most two short sentences (40 words). The parts, tools and warnings are listed, not written into the text.
- **GUIDE-2. Every part goes in.** Every mechanical part and every module is added by some step (`adds`), and a module never before the part it mounts on (`interfaces.placements[].part`).
- **GUIDE-3. The BOM and the guide agree.** Every BOM line is used by some step, every step's `parts` are BOM lines, and each hardware item is used exactly as many times as `mechanical.hardware` says.
- **GUIDE-4. One step per wire.** In the modules workflow, every harness wire (`W1`, `W2`, ... from `harness.csv`) is connected in exactly one step, once both its modules are in, or are shown on their own (`show.isolate`) in that step or before: a jumper is often easier to plug in before its board goes into the case.
- **GUIDE-5. Warnings where the hazard is.** A step that uses a hot or sharp tool carries its warning (`hazards`): a soldering iron is `hot`, a craft knife `sharp`. A CNC part's first handling step warns of `sharp` edges (R11).
- **GUIDE-6. A picture for every step.** Each step's render is drawn from the fit model by `python -m generators.guide_renders`, showing what is built so far; `show.hide` and `show.isolate` choose what else to leave out or to draw alone.
- **GUIDE-7. It ends with a working device.** The last steps flash the firmware (`kind: flash`) and run its self-test (`kind: test`), as FLASHING.md says (FW-4, FW-6).
- **GUIDE-8. The guide is generated.** `guide/assembly_guide.md` and `.html` come from the spec through `python -m generators.guide_docs`: the parts-and-tools page from the BOM, the steps, then troubleshooting from `assembly.troubleshooting`.

## Gates (stage 8)

| Check | Tool | Pass when |
|---|---|---|
| Guide complete | `gates/guide_complete.py` | GUIDE-1 to GUIDE-8 |

## Your rules

<!-- Add your own guide rules here, e.g.
- **GUIDE-U1.** Write the guide in Hindi as well as English.
-->
