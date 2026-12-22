# Architecture rules

Applies to stage 2 (System architect) and the concept the user approves at stage 3, in every workflow.

## Design thinking

The architect decides what the product is made of before anyone designs a part. Get it roughly right and cheap to check: will the parts fit, can the power supply carry them, can this builder build it, what will it cost? A concept that's wrong here costs every later stage its work.

## Rules

- **ARCH-1. The enclosure fits the size limit.** `interfaces.enclosure_mm` fits inside `requirements.constraints.max_size_mm`, in some orientation.
- **ARCH-2. The blocks fit the enclosure.** Each block with a part gets a rough `size_mm`; each must fit the enclosure's inside (2 mm walls, *Blueprint default*), and together they fill at most 50% of it (*Blueprint default*), leaving room for wiring and air.
- **ARCH-3. The concept is complete.** A cost band (`cost_inr`), the build's time and skill (`build`), how the blocks connect (`links`, for the block diagram), and the workflows weighed and not chosen (`alternatives`), so the user decides with the facts in front of them.
- **ARCH-4. Prefer what is known.** A block's choice is a common module or a reference circuit from its datasheet; a part Blueprint has built before (a preset or an example) beats a new one.

Power (ELEC-2), the builder's skills (R5) and lithium cells (R10) are checked here too, by their own rules.

## Gates (stage 2)

| Check | Tool | Pass when |
|---|---|---|
| Coverage | `gates/coverage.py` | Every requirement maps to a block |
| Power | `gates/power_budget.py` | Every rail has 30% margin at peak (ELEC-2) |
| Workflow fit | `gates/workflow_fit.py` | The builder can build this workflow (R5) |
| Feasibility | `gates/feasibility.py` | ARCH-1 to ARCH-3, and R10 for lithium cells |

## Your rules

<!-- Add your own architecture rules here, e.g.
- **ARCH-U1.** Prefer ESP32-C3 boards for anything Wi-Fi.
-->
