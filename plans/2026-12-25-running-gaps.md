# Plan: check that what turns stays clear, at every angle

Status: done
Date: 2026-12-25
Asked for by: the repo owner. The agent had proposed two checks before open-sourcing, "a cable too close to a turning part, and too small a gap under one". Their answer: "add those two checks, then open a pr and merge it".

## Goal

The photo turntable passed every gate with two faults in it: a cable crossed the one part that turns inside the case, and the platter's rim could reach the case when someone leaned on it. The layout skill had a rule for both (1 mm more than a moving part can shift, and 5 mm to a wire), and nothing checked them. After this change stage 6 measures the finished model and fails a design with either fault.

## Not in scope

- Things that slide, or swing through part of a turn. The gate judges a full turn. The design review looks at the ends of a stroke.
- Working out how far a part shifts. The design says it, with a proof, and the gate checks that the two agree.
- How a cable moves in use. It's judged where it's drawn.

## How it works

Stage 4b, which owns `mechanical`, writes two new fields:

```json
"turning": [{
  "id": "platter", "motion": "turns", "axis": {"dir": "z", "at": [0, 0]},
  "parts": ["platter", "screw_platter_*"], "touches": ["spindle"],
  "shift_mm": 2.16, "source": "P-MECH-26: the sags, the tilt and the bearings' play at the rim"
}],
"cables": ["cable_motor", "cable_display"]
```

`parts`, `touches` and `cables` are labels in the assembly, or patterns of them. A new gate, `gates/running_gaps.py`, runs at stage 6 on the fit-check model, where the board, the modules and the cables are all in place. It has two halves:

1. **`gates/running_gaps_probe.py` measures,** inside `cad`'s own Python. A part that turns sweeps out a ring. So the probe folds the turning part and each thing around it into one half-plane, distance from the axis against distance along it. The shortest distance there is the shortest at any angle. Something that runs along itself, such as a belt, is measured as drawn.
2. **The gate judges,** with the standard library only. Everything fixed keeps `shift_mm` + 1 mm. A cable keeps 5 mm, unless a wall stands on every line between them that's shorter than that.

It's NOT CHECKED when `turning` or `cables` is missing, when the list is empty but the design has a bearing, a motor or a harness, or without `cad`.

## Decisions

| Question | Choice | Why |
|---|---|---|
| Extend `fit_check` or a new gate? | New | `fit_check` asks what overlaps, and `cad` answers it. This asks how near things come, and has to measure |
| One pose, or a full turn? | A full turn | In the turntable the ribs clear the motor's shaft by 11 mm as drawn, and by 1.5 mm when one passes over it |
| Which stage? | 6, with the fields written at 4b | The board isn't in the assembly before stage 5 |
| Where do 1 mm and 5 mm live? | `calc/mechanical.py`, compared with the layout skill by a test | One place for a number |
| A close cable behind a wall? | Passes | The layout skill allows it, and it's how the turntable was fixed |

## Risks and open questions

- Projects that already reached stage 4b get NOT CHECKED until they write the two fields. For a design where nothing turns, that's `"turning": []`.
- Curved faces are measured on a mesh that's within 0.02 mm of them, so the gate allows 0.02 mm.

## Checklist

- [x] Spec: `mechanical.turning` and `mechanical.cables` in the schema, template and reference build
- [x] Rules: MECH-17 in `rules/mechanical/common.md`, and how to record it in `skills/layout`
- [x] Tests: `tests/test_running_gaps.py`: passing case, planted faults, NOT CHECKED cases, and the probe on small shapes with the real `cad`
- [x] Code: `gates/running_gaps.py`, `gates/running_gaps_probe.py`
- [x] Wiring: `workflows.yaml` stage 6 for both processes, `prompts/agents.md` 4b and 6
- [x] Example: the photo turntable records what turns, and its ribs clear the motor's shaft
- [x] Docs: `gates/README.md`, `skills/README.md`, `README.md`
- [x] Full suite passes: `python3 -m unittest discover -s tests -t .`

## How we'll know it works

- On the turntable as it was before its review, the gate fails for the cable and for the rim.
- On the finished turntable, `python3 -m gates.run --spec examples/photo-turntable/design/design_spec.json --stage 6` passes.

## What changed from the plan

- **The turntable had a third fault.** The gate found that the platter's ribs passed 1.5 mm over the motor's shaft, less than the platter can drop. The ribs are now 9.1 mm tall where they cross it, and 12.5 mm near the hub.
- **The drop was worked out again.** The platter's sag had been summed for ribs it didn't have. With the real ones it's 0.88 mm, and a simulation of the platter gives 0.83. The base's sag is half of what it was, because its two pairs of ribs cross and share the force. The rim can drop 2.33 mm in all, so the gap under it went from 3.2 to 3.4 mm.
- **The gate checks the entries too:** what runs in bearings needs a proof for its shift, and a pattern that matches everything is refused.
- **It takes about a minute** on the turntable, most of it on the platter and the spindle.
