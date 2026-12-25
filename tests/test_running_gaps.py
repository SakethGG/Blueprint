"""Tests for the running_gaps gate (stage 6, MECH-17): what turns stays clear of everything, at every angle.

The gate's judging runs against the fake cad from test_phase2, fed the line its probe prints. Set
BLUEPRINT_REAL_TOOLS=1 to also measure small shapes with the real cad: the probe needs its Python.
"""
from __future__ import annotations

import json
import math
import os
import re
import tempfile
import textwrap
import unittest
from pathlib import Path

from calc import mechanical as me
from gates import running_gaps
from gates.common import FAIL, PASS, UNDECIDED
from generators import fit_check_py
from generators.common import write
from tests.test_phase2 import Project, rules, run

PROOF = {"id": "P-MECH-9", "claim": "The rim can drop 2.16 mm, and there's 3.2 mm under it", "decision": "mechanical.parts#platter",
         "discipline": "mechanical", "method": "hand_calc", "kind": "clearance", "basis": "the sags, tilt and play added up (TOL-8)",
         "inputs": {"tolerances_mm": [0.72, 1.44], "gap_mm": 3.2}, "result": {"gap_mm": 3.2},
         "limit": {"gap_min_mm": 2.16, "source": "TOL-8"}, "margin": 1.48, "required_margin": 1.0}
PLATTER = {"id": "platter", "motion": "turns", "axis": {"dir": "z", "at": [0, 0]}, "parts": ["platter", "screw_platter_*"],
           "touches": ["spindle", "bearing_*"], "shift_mm": 2.16, "source": "P-MECH-9: the sags, the tilt and the play at the rim"}
BEARINGS = [{"id": i, "shaft": "platter", "kind": "ball", "designation": "6005ZZ", "role": r, "radial_N": 275, "axial_N": 0,
             "rpm": 5, "life_h": 3000} for i, r in (("top", "locating"), ("low", "floating"))]


def near(label, gap, open_mm=None, cable=False):
    return {"label": label, "gap_mm": gap, "cable": cable, "open_mm": open_mm, "at": [0, 0, 0]}


class TestRunningGaps(Project):
    def setUp(self):
        super().setUp()
        self.s = self.spec()
        self.s["mechanical"].update(turning=[json.loads(json.dumps(PLATTER))], cables=["cable_display"],
                                    bearings=json.loads(json.dumps(BEARINGS)))
        self.s.setdefault("proofs", {})["4b"] = [json.loads(json.dumps(PROOF))]
        write(self.project, fit_check_py.generate(self.s))

    def judge(self, *rows, spec=None, missing=(), **entry):
        found = {"id": "platter", "parts": ["platter"], "missing": list(missing), "near": list(rows)}
        self.setenv(FAKE_GAPS=json.dumps({"turning": [found], "missing_cables": entry.pop("missing_cables", [])}))
        self.s["mechanical"]["turning"][0].update(entry)
        return run(running_gaps, spec or self.s, self.project)

    # ---- what passes
    def test_a_clear_design_passes_and_says_how_near_it_comes(self):
        r = self.judge(near("base", 3.2), near("cable_display", 23.0, 23.0, True))
        self.assertEqual((r.status, r.checked), (PASS, 1), r.render())
        self.assertIn("3.2 mm from base", r.render())

    def test_the_probe_is_told_what_turns(self):
        self.judge(near("base", 3.2))
        asked = json.loads(self.cad_log.read_text().split("running_gaps_probe.py ")[1].split(" ", 1)[1])
        self.assertEqual(asked["cables"], ["cable_display"])
        self.assertEqual({k: asked["turning"][0][k] for k in ("parts", "touches", "axis")},
                         {k: PLATTER[k] for k in ("parts", "touches", "axis")})
        self.assertAlmostEqual(asked["turning"][0]["need_mm"], 3.16)
        self.assertEqual(asked["turning"][0]["cable_mm"], 5.0)

    def test_nothing_turns(self):
        self.s["mechanical"].update(turning=[], bearings=[])
        del self.s["mechanical"]["cables"]
        r = run(running_gaps, self.s, self.project)
        self.assertEqual((r.status, r.checked), (PASS, 1), r.render())

    # ---- the two faults it's for
    def test_too_small_a_gap_under_what_turns_fails(self):
        for gap, status in ((2.0, FAIL), (3.0, FAIL), (3.13, FAIL), (3.15, PASS)):   # 3.16, less the mesh's 0.02
            with self.subTest(gap=gap):
                r = self.judge(near("base", gap))
                self.assertEqual((r.status, rules(r)), (status, ["MECH-17"] if status == FAIL else []), r.render())
        self.assertIn("comes within 2 mm of base as it turns, and needs 3.16 mm", self.judge(near("base", 2.0)).render())
        self.assertIn("1.16 mm more", self.judge(near("base", 2.0)).render())

    def test_a_cable_too_near_what_turns_fails(self):
        r = self.judge(near("cable_display", 4.0, 4.0, True))
        self.assertEqual(rules(r), ["MECH-17"])
        self.assertIn("cable_display is 4 mm from platter", r.render())
        self.assertIn("5 mm", r.render())

    def test_a_wall_lets_a_cable_come_nearer(self):
        self.assertEqual(self.judge(near("cable_display", 4.0, None, True)).status, PASS)
        r = self.judge(near("cable_display", 3.5, 4.6, True))          # the wall is too short: one line gets past it
        self.assertEqual(rules(r), ["MECH-17"])
        self.assertIn("4.6 mm", r.render())

    def test_no_wall_excuses_a_cable_that_can_be_hit(self):
        self.assertEqual(rules(self.judge(near("cable_display", 1.0, None, True))), ["MECH-17"])

    def test_a_large_shift_moves_the_cables_away_too(self):
        self.s["proofs"]["4b"][0]["limit"]["gap_min_mm"] = 6.0
        self.assertEqual(rules(self.judge(near("cable_display", 6.5, 6.5, True), shift_mm=6.0)), ["MECH-17"])

    # ---- a spec that says too little
    def test_missing_lists_are_not_checked(self):
        for field in ("turning", "cables"):
            with self.subTest(field):
                spec = json.loads(json.dumps(self.s))
                del spec["mechanical"][field]
                r = self.judge(near("base", 9.0), spec=spec)
                self.assertEqual(r.status, UNDECIDED)
                self.assertIn(f"mechanical.{field}", r.render())

    def test_an_empty_list_that_the_design_contradicts_is_not_checked(self):
        self.s["mechanical"]["turning"] = []
        r = run(running_gaps, self.s, self.project)
        self.assertEqual(r.status, UNDECIDED)
        self.assertIn("platter", r.render())                                         # its bearings carry it
        self.s["mechanical"]["bearings"] = []
        self.s["mechanical"]["hardware"].append({"item": "NEMA 17 stepper motor", "qty": 1})
        r = run(running_gaps, self.s, self.project)
        self.assertEqual(r.status, UNDECIDED)
        self.assertIn("NEMA 17 stepper motor", r.render())

    def test_a_motor_among_the_modules_counts_too(self):
        self.s["mechanical"].update(turning=[], bearings=[])
        self.s["wiring"]["modules"][0]["name"] = "Micro servo"
        self.assertEqual(run(running_gaps, self.s, self.project).status, UNDECIDED)

    def test_no_cables_in_a_wired_design_is_not_checked(self):
        self.s["mechanical"]["cables"] = []
        r = self.judge(near("base", 9.0))
        self.assertEqual(r.status, UNDECIDED)                                        # the reference build has a harness
        self.assertIn("harness", r.render())
        self.s["wiring"]["harness"] = []
        self.assertEqual(self.judge(near("base", 9.0)).status, PASS)

    def test_every_shaft_in_bearings_is_listed(self):
        self.s["mechanical"]["bearings"][1]["shaft"] = "idler"
        r = self.judge(near("base", 9.0))
        self.assertEqual(r.status, UNDECIDED)
        self.assertIn("idler", r.render())

    def test_what_turns_needs_an_axis(self):
        del self.s["mechanical"]["turning"][0]["axis"]
        self.assertEqual(rules(self.judge(near("base", 9.0))), ["MECH-17"])
        self.assertEqual(self.judge(near("base", 9.0), motion="along_itself").status, PASS)   # a belt has none

    def test_the_shift_of_what_runs_in_bearings_is_proved(self):
        r = self.judge(near("base", 9.0), source="it looks stiff")
        self.assertEqual(rules(r), ["MECH-17"])
        self.assertEqual(rules(self.judge(near("base", 9.0), source="P-MECH-77")), ["MECH-17"])   # no such proof
        r = self.judge(near("base", 9.0), source="P-MECH-9", shift_mm=1.0)
        self.assertEqual(rules(r), ["MECH-17"])
        self.assertIn("2.16 mm", r.render())
        self.s["mechanical"]["bearings"] = []                                        # a knob on its encoder: a reason will do
        self.assertEqual(self.judge(near("base", 9.0), source="its push switch travels 0.5 mm", shift_mm=0.5).status, PASS)

    def test_a_pattern_that_excuses_everything_is_refused(self):
        for touches in (["*"], ["spindle", "?*"]):
            self.assertEqual(rules(self.judge(near("base", 9.0), touches=touches)), ["MECH-17"], touches)

    def test_two_entries_with_one_name(self):
        self.s["mechanical"]["turning"].append(json.loads(json.dumps(PLATTER)))
        self.assertIn("MECH-17", rules(self.judge(near("base", 9.0))))

    # ---- a model that doesn't match the spec
    def test_labels_the_model_does_not_have_fail(self):
        r = self.judge(near("base", 9.0), missing=["screw_platter_*"])
        self.assertEqual(rules(r), ["MECH-17"])
        self.assertIn("screw_platter_*", r.render())
        r = self.judge(near("base", 9.0), missing_cables=["cable_display"])
        self.assertEqual(rules(r), ["MECH-17"])
        self.assertIn("draw it", r.render())

    def test_a_stale_fit_model_fails(self):
        (self.project / fit_check_py.PATH).write_text("# old\n")
        self.assertEqual(rules(self.judge(near("base", 9.0))), ["MECH-3"])

    # ---- no evidence
    def test_without_a_measurement_it_is_not_checked(self):
        self.judge(near("base", 9.0))
        self.setenv(FAKE_GAPS="")
        r = run(running_gaps, self.s, self.project)
        self.assertEqual((r.status, r.checked), (UNDECIDED, 0), r.render())
        self.setenv(FAKE_CAD_SERVER_DOWN=1)
        self.assertEqual(run(running_gaps, self.s, self.project).status, UNDECIDED)

    def test_an_entry_the_probe_skipped_is_not_checked(self):
        self.setenv(FAKE_GAPS=json.dumps({"turning": [], "missing_cables": []}))
        self.assertEqual(run(running_gaps, self.s, self.project).status, UNDECIDED)

    def test_the_gaps_are_the_layout_skills(self):
        text = (Path(__file__).parent.parent / "skills" / "layout" / "SKILL.md").read_text()
        for row, value in (("Moving part to anything fixed", me.RUNNING_GAP), ("Moving part to a wire", me.CABLE_GAP)):
            self.assertEqual(float(re.search(rf"\| {row} \| ([\d.]+) mm", text).group(1)), value)


@unittest.skipUnless(os.environ.get("BLUEPRINT_REAL_TOOLS"), "set BLUEPRINT_REAL_TOOLS=1 to measure with the real cad")
class TestTheProbe(unittest.TestCase):
    """Small shapes whose gaps are known by hand, measured with the real cad."""

    MODEL = """
        import build123d as bd
        from cad import model

        def put(shape, label, x=0, y=0, z=0):
            shape = bd.Pos(x, y, z) * shape
            shape.label = label
            return shape

        @model
        def fit_check():
            parts = [
                put(bd.Cylinder(50, 4), "disc", z=20), put(bd.Box(8, 40, 10), "arm", y=25, z=40),          # the arm reaches out to r = 45.2
                put(bd.Box(200, 200, 4), "plate", z=15), put(bd.Cylinder(3, 30), "post", x=-51, z=45),     # its near side is at r = 48
                put(bd.Cylinder(8, 2), "hub", z=60), put(bd.Cylinder(1, 60), "cable_bare", x=12, z=60),    # 3 mm from the hub
                put(bd.Cylinder(8, 2), "cap", z=100), put(bd.Cylinder(11, 20) - bd.Cylinder(10, 20), "fence", z=100),
                put(bd.Cylinder(1, 20), "cable_fenced", x=12.5, z=100),                                    # 3.5 mm off, behind the fence
                put(bd.Cylinder(8, 2), "lid", z=140), put(bd.Cylinder(11, 2) - bd.Cylinder(10, 2), "kerb", z=138),
                put(bd.Cylinder(1, 20), "cable_kerb", x=12.5, z=140),                                      # the kerb is too low to stop it
                put(bd.Cylinder(1, 20), "cable_just", x=-13.97, z=60)]                                     # 4.97 mm from the hub
            board = bd.Compound(children=[put(bd.Box(2, 2, 2), "chip"), put(bd.Box(2, 2, 2), "plug", y=4)], label="board")
            board = bd.Pos(0, 11, 60) * board                                                          # imported, then moved into place
            board.label = "board.pcb"
            return bd.Compound(children=[bd.Compound(children=[*parts, board], label="assembly")], label="fit_check")
        """

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        src = Path(cls.tmp.name) / "mechanical" / "src"
        src.mkdir(parents=True)
        (src / "fit_check.py").write_text(textwrap.dedent(cls.MODEL))
        os.environ.pop("CAD_BIN", None)

        def entry(name, touches=(), **kw):
            return {"id": name, "parts": [name], "touches": list(touches), "need_mm": 3.0, "cable_mm": 5.0,
                    "axis": {"dir": "z", "at": [0, 0]}, **kw}
        asked = {"assembly": "assembly", "cables": ["cable_*", "cable_lost"], "turning": [
            entry("disc", ["arm"]), entry("arm", ["hub"]), entry("hub"), entry("cap"), entry("lid"),
            {**entry("arm"), "id": "arm_as_drawn", "axis": None}, {**entry("disc"), "id": "lost", "parts": ["disk"]}]}
        cls.found = running_gaps.measure(Path(cls.tmp.name), asked)
        cls.near = {t["id"]: {n["label"]: n for n in t["near"]} for t in cls.found["turning"]}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_flat_faces(self):
        self.assertAlmostEqual(self.near["disc"]["plate"]["gap_mm"], 1.0, delta=0.02)
        self.assertNotIn("arm", self.near["disc"])                                          # it may touch that

    def test_an_arm_is_measured_all_the_way_round(self):
        reach = math.hypot(4, 45)
        self.assertAlmostEqual(self.near["arm"]["post"]["gap_mm"], 48 - reach, delta=0.05)
        self.assertGreater(self.near["arm_as_drawn"].get("post", {"gap_mm": 99})["gap_mm"], 10)

    def test_a_bare_cable_a_fenced_one_and_one_over_a_kerb(self):
        bare, fenced, kerb = self.near["hub"]["cable_bare"], self.near["cap"]["cable_fenced"], self.near["lid"]["cable_kerb"]
        self.assertAlmostEqual(bare["gap_mm"], 3.0, delta=0.05)
        self.assertEqual(bare["open_mm"], bare["gap_mm"])
        self.assertAlmostEqual(fenced["gap_mm"], 3.5, delta=0.05)
        self.assertIsNone(fenced["open_mm"])
        self.assertAlmostEqual(kerb["open_mm"], 3.5, delta=0.3)
        self.assertAlmostEqual(self.near["hub"]["cable_just"]["open_mm"], 4.97, delta=0.02)   # no line slips between the samples

    def test_a_board_is_where_it_was_moved_to(self):
        self.assertAlmostEqual(self.near["hub"]["board.pcb"]["gap_mm"], 2.0, delta=0.02)     # not at the axis, where its file has it

    def test_labels_that_are_not_there(self):
        self.assertEqual(self.found["missing_cables"], ["cable_lost"])
        self.assertEqual(next(t for t in self.found["turning"] if t["id"] == "lost")["missing"], ["disk"])


if __name__ == "__main__":
    unittest.main()
