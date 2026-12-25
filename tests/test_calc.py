"""Tests for `python -m calc`: every worked example in the design skills, the limits it checks, and its command line.

The skills print these examples with their answers. If a formula or a table
changes in calc/, the answer changes here, and tests/test_skills.py says when a
skill's table no longer matches.
"""
from __future__ import annotations

import contextlib
import io
import itertools
import json
import re
import shlex
import tempfile
import unittest
from pathlib import Path

from calc import __main__ as cli
from calc import calculators as c
from calc import electrical as el
from calc import mechanical as me
from calc.core import Check, Result
from gates import proofs_complete
from gates.common import GateResult
from gates.schema import validate

REPO = Path(__file__).resolve().parent.parent
SCHEMA = json.loads((REPO / "spec" / "design_spec.schema.json").read_text())


def failed(result: Result) -> list[str]:
    return [ch.rule for ch in result.checks if not ch.ok]


def call(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = cli.main(list(argv))
        except SystemExit as e:  # argparse
            code = int(e.code or 0)
    return code, out.getvalue(), err.getvalue()


class Near(unittest.TestCase):
    def near(self, result: Result, **expected):
        for key, value in expected.items():
            got = result.value(key)
            self.assertAlmostEqual(got, value, delta=abs(value) * 0.02 or 0.01, msg=f"{result.name}.{key}")


# --------------------------------------------------------------------------
# Mechanical: the skills' worked examples
# --------------------------------------------------------------------------
class TestFasteners(Near):
    def test_lid_screw_into_an_insert(self):
        r = c.screw(size="M3", grip_mm=2.5, into="heat_set_insert")
        self.near(r, length_mm=8, engaged_mm=5.5, hole_depth_min_mm=6.7)
        self.assertTrue(r.ok)

    def test_a_shallow_hole_bottoms_the_screw(self):
        r = c.screw(size="M3", grip_mm=2.5, into="heat_set_insert", hole_mm=6.0)
        self.assertIn("FAST-11", failed(r))
        self.assertTrue(c.screw(size="M3", grip_mm=2.5, into="heat_set_insert", hole_mm=6.7).ok)

    def test_aluminium_needs_more_thread_than_steel(self):
        self.near(c.screw(size="M4", grip_mm=4, into="tapped", into_material="6061-T6"), engaged_min_mm=6.0)
        self.near(c.screw(size="M4", grip_mm=4, into="tapped", into_material="steel 1018"), engaged_min_mm=4.0)
        self.near(c.screw(size="M4", grip_mm=4, into="tapped", into_material="POM"), engaged_min_mm=8.0)
        self.near(c.screw(size="M4", grip_mm=4, into="tapped"), engaged_min_mm=6.0)  # aluminium, unless it says plastic

    def test_a_motors_own_holes_are_shallow(self):
        """A NEMA 17's M3 holes are 4.5 mm deep: 1.5 x D and room for the tip don't both fit."""
        motor = dict(size="M3", into="tapped", thread_mm=4.5)
        self.assertFalse(c.screw(grip_mm=4.5, length_mm=8, **motor).ok)
        r = c.screw(grip_mm=4.5, bought=True, **motor)  # a 4 mm bracket and a washer
        self.near(r, length_mm=8, engaged_mm=3.5, engaged_min_mm=3.0, tip_gap_mm=1.0)
        self.assertTrue(r.ok)
        self.assertIn("FAST-11", failed(c.screw(grip_mm=4.0, length_mm=8, bought=True, **motor)))
        self.assertIn("FAST-10", failed(c.screw(grip_mm=5.5, length_mm=8, bought=True, **motor)))

    def test_grips_that_suit_a_hole_nobody_can_deepen(self):
        grips = dict(me.grips("M3", depth_mm=4.5, need_mm=3.0))
        self.assertEqual({n: grips[n] for n in (4, 8, 10)}, {4: (0.5, 1.0), 8: (4.5, 5.0), 10: (6.5, 7.0)})
        self.assertEqual(me.grips("M3", depth_mm=3.5, need_mm=3.0), [])  # 3 mm of thread and 1 mm to spare don't fit

    def test_the_fix_for_a_motors_hole_is_the_grip_not_the_hole(self):
        motor = dict(size="M3", into="tapped", thread_mm=4.5, bought=True)
        for grip in (5.5, 5.6):  # no stock length fits: 8 is too short and 10 too long
            r = c.screw(grip_mm=grip, **motor)
            fixes = " ".join(ch.fix for ch in r.checks if not ch.ok)
            self.assertIn("4.5 to 5 mm with an M3x8", fixes)
            self.assertIn("6.5 to 7 mm with an M3x10", fixes)
            self.assertNotIn("make the hole", fixes)
        short = c.screw(grip_mm=5.5, length_mm=8, **motor)
        self.assertIn("4.5 to 5 mm with an M3x8", " ".join(ch.fix for ch in short.checks if not ch.ok))
        self.assertNotIn("make the hole", c.screw(grip_mm=5.5, **motor).render())
        shallow = c.screw(size="M3", into="tapped", thread_mm=3.5, bought=True, grip_mm=4.0)
        self.assertIn("too shallow", " ".join(ch.fix for ch in shallow.checks if not ch.ok))

    def test_a_length_you_already_have_is_checked(self):
        r = c.screw(size="M3", grip_mm=2.5, into="heat_set_insert", length_mm=6)
        self.assertIn("FAST-10", failed(r))
        self.assertIn("MECH-8", failed(c.screw(size="M3", grip_mm=2.5, into="heat_set_insert", length_mm=9)))

    def test_self_cut_screw_that_only_retains(self):
        r = c.screw(size="M2", grip_mm=1.6, into="self_cut", duty="retention", hole_mm=3.5, edge_mm=2.25)
        self.near(r, length_mm=4, engaged_mm=2.4)
        self.assertTrue(r.ok)
        self.assertEqual(c.screw(size="M2", grip_mm=1.6, into="self_cut", duty="structural").value("engaged_min_mm"), 4.0)

    def test_edge_and_span(self):
        self.assertIn("FAST-6", failed(c.screw(size="M3", grip_mm=2.5, into="heat_set_insert", edge_mm=3.0)))
        ok = dict(size="M3", grip_mm=2.5, into="heat_set_insert", plate_mm=2.5)
        self.assertTrue(c.screw(span_mm=87, **ok).ok)
        self.assertIn("FAST-9", failed(c.screw(span_mm=160, **ok)))
        self.assertIn("FAST-9", failed(c.screw(span_mm=60, gasket=True, **ok)))

    def test_no_stock_screw_reaches(self):
        with self.assertRaises(ValueError):
            c.screw(size="M3", grip_mm=60, into="nut")

    def test_wall_bracket_prying(self):
        r = c.bolts(pry_N=50, arm_mm=60, rows_mm=[5, 35], per_row=2, size="M3", into="heat_set_insert")
        self.near(r, pull_N=42, capacity_N=280)
        self.assertAlmostEqual(r.checks[0].margin, 6.7, delta=0.05)
        self.assertEqual(r.checks[0].kind, "brittle")
        near = c.bolts(pry_N=50, arm_mm=60, rows_mm=[5, 15], per_row=2, size="M3", into="heat_set_insert")
        self.near(near, pull_N=90)

    def test_insert_pull_out_table(self):
        for size, length, newtons in (("M2", 4.0, 150), ("M3", 4.0, 200), ("M3", 5.7, 280), ("M4", 8.1, 540), ("M5", 9.5, 720)):
            self.assertAlmostEqual(me.insert_pullout(size, length), newtons, delta=newtons * 0.03)

    def test_metal_screw_uses_its_proof_load(self):
        r = c.bolts(pull_N=1460, rows_mm=[10], per_row=1, size="M3", into="nut", grade="8.8")
        self.near(r, capacity_N=2920)
        self.assertEqual((r.checks[0].kind, round(r.checks[0].margin, 1)), ("fastener", 2.0))
        self.assertIn("FAST-18", failed(c.bolts(pull_N=1600, rows_mm=[10], per_row=1, size="M3", into="nut")))

    def test_a_tapped_thread_strips_before_the_screw_stretches(self):
        """The skill's rule: full preload in 6061-T6 takes 2.2 x D of thread with an 8.8 screw, 1.7 x D with A2-70."""
        for grade, times in (("8.8", 2.18), ("A2-70", 1.69)):
            needs = me.proof_load("M3", grade) / me.thread_strip("M3", 3.0, 276)
            self.assertAlmostEqual(needs, times, delta=0.01)
        one = dict(pull_N=500, rows_mm=[10], per_row=1, size="M3", into="tapped")
        r = c.bolts(**one)  # 1.5 x D in 6061-T6, the least FAST-10 takes
        self.near(r, thread_mm=4.5, strip_N=2008, proof_N=2264, capacity_N=2008)
        self.assertEqual(r.checks[0].kind, "fastener")
        self.near(c.bolts(thread_mm=9.0, **one), capacity_N=2264)  # now the screw is the weak part
        self.near(c.bolts(into_material="1018", **one), thread_mm=3.0, strip_N=1795)

    def test_a_motors_face_is_weaker_than_machined_aluminium(self):
        r = c.bolts(pry_N=30, arm_mm=20, rows_mm=[5.5, 36.5], per_row=2, size="M3", into="tapped", thread_mm=3.0,
                    into_material="die-cast aluminium")
        self.near(r, pull_N=8.04, capacity_N=727)
        self.assertEqual(me.material_of("Die cast ADC12"), me.material_of("die-cast aluminium"))

    def test_a_thread_tapped_in_plastic_is_brittle(self):
        r = c.bolts(pull_N=50, rows_mm=[10], per_row=1, size="M4", into="tapped", into_material="POM")
        self.assertEqual((r.checks[0].kind, r.checks[0].required), ("brittle", 3.0))
        self.assertLess(r.value("strip_N"), me.proof_load("M4"))
        self.near(r, thread_mm=8.0)


class TestBearings(Near):
    def test_608_in_a_fan(self):
        r = c.bearing(designation="608", radial_N=100, rpm=3000, life_h=3000, branded=True)
        self.near(r, life_h=228_000)
        self.assertTrue(r.ok)

    def test_625_on_a_belt_idler(self):
        r = c.bearing(designation="625ZZ", radial_N=200, rpm=1000, life_h=3000, branded=True)
        self.near(r, life_h=3_090, static_margin=1.9)
        self.assertIn("BRG-5", failed(c.bearing(designation="625ZZ", radial_N=200, rpm=1000, life_h=10_000, branded=True)))
        self.near(c.bearing(designation="626", radial_N=200, rpm=1000, life_h=3000, branded=True), life_h=26_700)

    def test_overhung_pulley(self):
        r = c.bearing(designation="608", radial_N=80, rpm=300, overhang_mm=15, spacing_mm=30, life_h=3000)
        self.near(r, near_N=120, far_N=40)

    def test_unbranded_is_derated(self):
        branded = c.bearing(designation="608", radial_N=100, rpm=3000, life_h=1000, branded=True).value("life_h")
        plain = c.bearing(designation="608", radial_N=100, rpm=3000, life_h=1000).value("life_h")
        self.assertAlmostEqual(plain / branded, 0.7 ** 3, places=3)

    def test_axial_load_counts(self):
        r = c.bearing(designation="608", radial_N=100, axial_N=150, rpm=1000, life_h=1000, branded=True)
        self.assertGreater(r.value("equivalent_N"), 100)
        self.assertIn("BRG-5", failed(c.bearing(designation="608", radial_N=10, axial_N=400, rpm=10, life_h=10, branded=True)))

    def test_seals_lower_the_speed_limit(self):
        self.assertIn("BRG-5", failed(c.bearing(designation="608-2RS", radial_N=20, rpm=30_000, life_h=100, branded=True)))

    def test_names_sold_two_ways(self):
        self.assertEqual(me.bearing_of("6800-2RS"), me.bearing_of("61800"))
        self.assertIsNone(me.bearing_of("6999"))
        with self.assertRaises(ValueError):
            c.bearing(designation="6999", radial_N=1, rpm=1, life_h=1)


class TestStructure(Near):
    def test_printed_arm(self):
        r = c.beam(case="arm_tip", load_N=50, length_mm=150, material="PETG", width_mm=20, sag_mm=1.0)
        self.near(r, inertia_needed_mm4=37_500, depth_needed_mm=28.2, depth_mm=28.5, stress_MPa=2.77)
        self.assertTrue(r.ok)

    def test_the_same_bar_flat_and_on_edge(self):
        flat = c.beam(case="arm_tip", load_N=50, length_mm=150, material="PETG", width_mm=20, depth_mm=10, sag_mm=1.0)
        edge = c.beam(case="arm_tip", load_N=50, length_mm=150, material="PETG", width_mm=10, depth_mm=20, sag_mm=1.0)
        self.near(flat, sag_mm=22.5)
        self.near(edge, sag_mm=5.6)
        self.assertIn("STR-3", failed(edge))

    def test_printed_strength_is_brittle_and_weaker_across_layers(self):
        args = dict(case="arm_tip", load_N=50, length_mm=100, material="PLA", width_mm=10, depth_mm=10, sag_mm=50)
        along, across = c.beam(**args), c.beam(across_layers=True, **args)
        self.assertEqual(along.checks[1].kind, "brittle")
        self.assertAlmostEqual(along.checks[1].margin / across.checks[1].margin, 2.0)

    def test_a_rib_stiffens_a_plate(self):
        """skills/structure's worked example: a 20 x 3 mm strip, plain and with one 1.8 x 8 mm rib down its middle."""
        strip = dict(case="arm_tip", load_N=5, length_mm=60, material="PLA", width_mm=20, depth_mm=3, sag_mm=1.0)
        self.near(c.beam(**strip), inertia_mm4=45)
        ribbed = c.beam(**strip, ribs=1, rib_thickness_mm=1.8, rib_height_mm=8)
        self.near(ribbed, inertia_mm4=473)
        self.near(ribbed, stress_MPa=5 * 60 * (11 - 2.565) / 473)  # the rib's edge is furthest from the middle
        self.assertTrue(ribbed.ok, ribbed.render())

    def test_it_works_out_the_ribs_a_plate_needs(self):
        plate = dict(case="arm_tip", load_N=50, length_mm=70, material="PLA", width_mm=60, depth_mm=5)
        self.assertIn("STR-3", failed(c.beam(**plate)))
        r = c.beam(**plate, ribs=3)
        self.near(r, rib_thickness_mm=3.5, rib_height_mm=11, depth_needed_mm=11.24)
        self.assertTrue(r.ok, r.render())
        self.assertIn("STR-3", failed(c.beam(**plate, ribs=3, rib_height_mm=10)))
        self.assertIn("62%", " ".join(r.notes))  # of the plastic a plain plate that stiff takes
        self.near(c.beam(**{**plate, "material": "6061-T6", "depth_mm": 2}, ribs=2), rib_thickness_mm=2)
        self.near(c.beam(**{**plate, "depth_mm": 1.5, "load_N": 1}, ribs=2), rib_thickness_mm=1.2)

    def test_ribs_keep_to_STR_5(self):
        plate = dict(case="arm_tip", load_N=20, length_mm=70, width_mm=60, depth_mm=3, sag_mm=10)
        good = dict(material="PLA", ribs=2, rib_thickness_mm=2, rib_height_mm=12)
        self.assertEqual(failed(c.beam(**plate, **good)), [])
        for name, change in {"over 5 x the plate": {"rib_height_mm": 16}, "under 1.2 mm": {"rib_thickness_mm": 1.0},
                             "3 mm apart": {"ribs": 12},
                             "machined, over 4 x its thickness": {"material": "6061-T6", "rib_thickness_mm": 2.5}}.items():
            with self.subTest(name):
                self.assertEqual(failed(c.beam(**plate, **{**good, **change})), ["STR-5"])

    def test_its_advice_suits_the_shape(self):
        bar = dict(case="arm_tip", load_N=50, length_mm=150, material="PETG")
        rod = c.beam(**bar, diameter_mm=10).checks[0].fix
        self.assertIn("31.8 mm", rod)  # (64 x 50 000 / pi) ^ 1/4, the diameter that sags 0.75 mm
        self.assertNotIn("rib", rod)
        self.assertIn("ribs", c.beam(**bar, width_mm=20, depth_mm=10).checks[0].fix)

    def test_it_says_where_its_sag_limit_comes_from(self):
        """A stubby tab nobody sees fails length / 200 for no good reason: it has its own limit."""
        tab = dict(case="arm_tip", load_N=28, length_mm=8, material="PETG", width_mm=20, depth_mm=3)
        self.assertIn("--sag", " ".join(c.beam(**tab).notes))
        self.assertNotIn("--sag", " ".join(c.beam(**tab, sag_mm=0.1).notes))

    def test_a_rib_needs_a_plate(self):
        arm = dict(case="arm_tip", load_N=20, length_mm=70, material="PLA")
        for wrong in ({"diameter_mm": 10, "ribs": 2}, {"width_mm": 20, "ribs": 2},
                      {"width_mm": 20, "depth_mm": 3, "rib_height_mm": 8}):
            with self.subTest(wrong), self.assertRaisesRegex(ValueError, "rib"):
                c.beam(**arm, **wrong)

    def test_strut(self):
        r = c.strut(length_mm=200, diameter_mm=6, material="6061-T6", ends="pivoted", load_N=360)
        self.near(r, critical_N=1080, allowed_N=360)
        self.assertTrue(r.ok)
        self.assertIn("STR-11", failed(c.strut(length_mm=200, diameter_mm=6, material="6061-T6", ends="pivoted", load_N=400)))

    def test_a_short_strut_is_limited_by_crushing(self):
        r = c.strut(length_mm=30, diameter_mm=10, material="6061-T6", ends="pivoted")
        self.assertLess(r.value("critical_N"), 276 * me.area_round(10) * 1.001)

    def test_stack_up(self):
        r = c.stack(tolerances_mm=[0.2, 0.2, 0.2, 0.1], gap_mm=0.3)
        self.near(r, worst_mm=0.7, likely_mm=0.36)
        self.assertIn("TOL-8", failed(r))
        self.assertTrue(c.stack(tolerances_mm=[0.2, 0.2, 0.2, 0.1], gap_mm=0.7).ok)


class TestJointsAndDrives(Near):
    def test_petg_hook(self):
        r = c.snap(thickness_mm=1.6, length_mm=12, width_mm=6, undercut_mm=1.0, material="PETG", repeated=True)
        self.near(r, strain_pct=1.667, bend_N=5.3, push_on_N=5.66)
        self.assertTrue(r.ok)
        self.assertIn("JOIN-6", failed(c.snap(thickness_mm=1.6, length_mm=12, width_mm=6, undercut_mm=1.0, material="PLA", repeated=True)))
        self.assertTrue(c.snap(thickness_mm=1.6, length_mm=15, width_mm=6, undercut_mm=1.0, material="PLA", repeated=True).ok)

    def test_shaft(self):
        r = c.shaft(moment_Nmm=1200, torque_Nmm=500, yield_MPa=350, feature="shoulder")
        self.near(r, needed_mm=5.0)
        self.assertEqual(r.value("diameter_mm"), 5)
        self.assertIn("6 mm would be 1.7 times as strong", " ".join(r.notes))
        self.assertIn("DRV-1", failed(c.shaft(moment_Nmm=1200, torque_Nmm=500, yield_MPa=350, feature="shoulder", diameter_mm=4)))

    def test_a_printed_shaft(self):
        """It's printed standing up, so it bends across its layers, and plastic is brittle: a margin of 3 (PROOF-2)."""
        spindle = dict(moment_Nmm=4500, material="PETG", diameter_mm=20)
        r = c.shaft(**spindle, feature="plain")
        self.near(r, strength_factor=4.1, needed_mm=18.0)
        self.assertEqual((r.checks[0].kind, r.checks[0].required), ("brittle", 3.0))
        self.assertIn("DRV-1", failed(c.shaft(**spindle, feature="shoulder")))
        steel = c.shaft(moment_Nmm=1200, material="304")
        self.assertEqual((steel.checks[0].kind, steel.checks[0].required), ("strength_critical", 2.0))
        with self.assertRaisesRegex(ValueError, "not both"):
            c.shaft(moment_Nmm=1200, material="PETG", yield_MPa=100)

    def test_a_shafts_proof_says_the_strength_it_used(self):
        for given, strength in (({}, 350), ({"yield_MPa": 500}, 500), ({"material": "PETG", "feature": "plain"}, 23.5)):
            with self.subTest(given):
                inputs = c.shaft(moment_Nmm=1200, **given).proofs("P-MECH-1", "mechanical.parts#spindle")[0]["inputs"]
                self.assertEqual(inputs["yield_MPa"], strength)
                self.assertEqual(inputs.get("material"), given.get("material"))
                self.assertIn("diameter_mm", inputs)

    def test_lead_screw(self):
        self.near(c.leadscrew(load_N=100, lead_mm=2), torque_Nm=0.106, lead_angle_deg=5.2)
        self.near(c.leadscrew(load_N=100, lead_mm=8), torque_Nm=0.216, lead_angle_deg=20.0)
        self.assertTrue(c.leadscrew(load_N=100, lead_mm=2).value("holds"))
        self.assertFalse(c.leadscrew(load_N=100, lead_mm=8).value("holds"))
        self.assertIn("DRV-12", failed(c.leadscrew(load_N=100, lead_mm=8, motor_Nm=0.4)))

    def test_belt(self):
        r = c.belt(small_teeth=20, big_teeth=60, centre_mm=60, torque_Nm=0.4)
        self.near(r, wrap_deg=155, engaged_teeth=8.6, pull_N=63)
        self.assertTrue(r.ok)
        self.assertIn("DRV-8", failed(c.belt(small_teeth=12, big_teeth=60, centre_mm=40, torque_Nm=0.1)))

    def test_a_belt_pulls_on_the_motors_shaft(self):
        """A NEMA 17's shaft takes 28 N: a 20-tooth pulley at 0.3 N·m pulls 47."""
        drive = dict(small_teeth=20, big_teeth=60, centre_mm=60, shaft_limit_N=28)
        r = c.belt(torque_Nm=0.3, **drive)
        self.near(r, pull_N=47.1)
        self.assertEqual(failed(r), ["DRV-3"])
        fix = next(ch.fix for ch in r.checks if not ch.ok)
        self.assertIn("0.089 N·m", fix)      # the most torque that keeps a margin of 2
        self.assertIn("its own bearings", fix)
        ok = c.belt(torque_Nm=0.08, **drive)
        self.near(ok, pull_N=12.6)
        self.assertEqual(failed(ok), [])
        with self.assertRaises(ValueError):
            c.belt(**drive)  # the pull isn't known without a torque

    def test_gears(self):
        r = c.gear(module_mm=1.0, small_teeth=17, big_teeth=60, torque_Nm=0.1, width_mm=8, strength_MPa=47)
        self.near(r, centre_mm=38.5, ratio=60 / 17)
        self.assertIn("DRV-11", failed(c.gear(module_mm=1.0, small_teeth=17, big_teeth=100)))

    def test_motor(self):
        r = c.motor(load_Nm=0.5, ratio=4, efficiency=0.9, motor_Nm=0.4, kind="stepper")
        self.near(r, needed_Nm=0.139)
        self.assertTrue(r.ok)
        self.assertIn("DRV-12", failed(c.motor(load_Nm=0.5, ratio=2, efficiency=0.9, motor_Nm=0.4, kind="stepper")))

    def test_spring(self):
        r = c.spring(wire_mm=0.8, coil_mm=8, turns=8)
        self.near(r, rate_N_mm=0.99)


class TestSteppers(Near):
    """The skill's example motor is Schneider's M-1715-1.5. Its datasheet (R060210) prints torque curves too."""
    MOTOR = dict(coil_ohm=2.1, coil_mH=5.0, rated_A=1.5, holding_Nm=0.42)
    # Torque in N·cm at full steps per second, read off the six curves, which were measured at 1.5 A RMS
    CURVES = {
        ("M-1713", 1.3, 2.1, 0.23): {
            24: {1000: 20.7, 2000: 19.9, 3000: 16.2, 4000: 13.3, 5000: 10.3, 6000: 8.3, 7000: 7.0},
            48: {1000: 19.6, 2000: 18.8, 3000: 18.4, 4000: 18.1, 5000: 17.7, 6000: 15.6, 7000: 14.2}},
        ("M-1715", 2.1, 5.0, 0.42): {
            24: {500: 34.1, 1000: 32.5, 1500: 27.6, 2000: 20.6, 3000: 13.5, 4000: 9.3, 5000: 6.1},
            48: {1000: 34.8, 2000: 34.0, 3000: 26.7, 4000: 20.0, 5000: 15.0, 6000: 11.9, 7000: 10.4}},
        ("M-1719", 2.0, 3.85, 0.53): {
            24: {500: 42.2, 1000: 41.0, 2000: 27.8, 3000: 18.7, 4000: 13.3, 5000: 9.2, 6000: 6.8},
            48: {1000: 40.9, 2000: 40.2, 3000: 34.1, 4000: 27.9, 5000: 22.3, 6000: 18.8, 7000: 14.1}},
    }

    def test_the_supply_gives_much_less_than_the_coils_carry(self):
        r = c.stepper(limit_A=1.0, supply_V=12, coil_ohm=2.1)
        self.near(r, coils_W=2.1, driver_W=0.86, standing_A=0.247, meter_A=0.707)
        self.assertNotIn("turning_A", r.numbers)
        self.assertNotIn("torque_Nm", r.numbers)  # nobody gave the motor's torque
        self.assertEqual(r.checks, [])

    def test_turning_adds_the_work(self):
        r = c.stepper(limit_A=1.0, supply_V=12, load_Nm=0.05, rpm=120, driver_A=1.5, **self.MOTOR)
        self.near(r, standing_A=0.247, turning_A=0.299, full_torque_rpm=242, torque_Nm=0.148)
        self.assertTrue(r.ok, r.render())
        self.assertEqual({"LOAD-13", "DRV-12"}, set(r.rules()))

    def test_torque_at_speed_matches_the_published_curves(self):
        """Never over by more than 10%, never under by more than 30%: DRV-12's margin of 2 covers both."""
        for (name, ohm, mH, holding), curves in self.CURVES.items():
            for supply, points in curves.items():
                for steps_s, measured in points.items():
                    with self.subTest(motor=name, supply=supply, steps_s=steps_s):
                        r = c.stepper(limit_A=1.5 * 2 ** 0.5, supply_V=supply, coil_ohm=ohm, coil_mH=mH, rated_A=1.5,
                                      holding_Nm=holding, rpm=steps_s * 60 / 200)
                        share = 100 * r.value("torque_Nm") / measured
                        self.assertGreater(share, 0.70)
                        self.assertLess(share, 1.10)

    def test_a_jam_pulls_harder_than_the_torque_to_count_on(self):
        """The belt and the shaft see the most the motor can give, so that number has no allowance taken off (DRV-13)."""
        r = c.stepper(limit_A=1.0, supply_V=12, load_Nm=0.05, rpm=600, **self.MOTOR)
        self.near(r, jam_Nm=0.198)
        belt = dict(small_teeth=20, big_teeth=60, centre_mm=60, shaft_limit_N=28)
        self.assertEqual(failed(c.belt(torque_Nm=r.value("jam_Nm"), **belt)), ["DRV-3"])
        self.assertEqual(failed(c.belt(torque_Nm=c.stepper(limit_A=0.44, supply_V=12, **self.MOTOR).value("jam_Nm"), **belt)), [])

    def test_a_higher_supply_keeps_its_torque_to_a_higher_speed(self):
        low, high = (c.stepper(limit_A=1.0, supply_V=v, **self.MOTOR).value("full_torque_rpm") for v in (12, 24))
        self.assertGreater(high, 1.9 * low)

    def test_the_limit_stays_under_the_motors_and_the_drivers_rating(self):
        r = c.stepper(limit_A=1.8, supply_V=24, driver_A=1.5, **self.MOTOR)
        self.assertEqual(failed(r), ["LOAD-13", "LOAD-13"])
        fixes = " ".join(ch.fix for ch in r.checks if not ch.ok)
        self.assertIn("1.5 A", fixes)   # the motor's rating
        self.assertIn("1.05 A", fixes)  # 70% of the driver's

    def test_too_little_torque_says_what_would_give_it(self):
        slow = c.stepper(limit_A=0.5, supply_V=24, load_Nm=0.05, rpm=60, **self.MOTOR)
        self.assertEqual(failed(slow), ["DRV-12"])
        self.assertIn("0.68 A", next(ch.fix for ch in slow.checks if not ch.ok))
        fast = c.stepper(limit_A=1.0, supply_V=12, load_Nm=0.05, rpm=600, **self.MOTOR)
        self.assertEqual(failed(fast), ["DRV-12"])
        self.assertIn("20 V", next(ch.fix for ch in fast.checks if not ch.ok))  # past 242 rpm, volts help
        weak = c.stepper(limit_A=1.5, supply_V=24, load_Nm=0.2, rpm=60, **self.MOTOR)
        self.assertIn("gear", next(ch.fix for ch in weak.checks if not ch.ok))  # already at its rating

    def test_every_fix_it_names_works(self):
        tried = {"limit": 0, "supply": 0, "gear": 0}
        for limit in (0.4, 0.8, 1.5):
            for supply in (12, 24):
                for load in (0.03, 0.07, 0.12, 0.2):
                    for rpm in (60, 250, 500):
                        case = dict(limit_A=limit, supply_V=supply, load_Nm=load, rpm=rpm)
                        r = c.stepper(**case, **self.MOTOR)
                        fix = next((ch.fix for ch in r.checks if ch.rule == "DRV-12" and not ch.ok), None)
                        if fix is None:
                            continue
                        for word, key in (("limit", "limit_A"), ("supply", "supply_V")):
                            if m := re.search(rf"raise the {word} to ([\d.]+)", fix):
                                case[key] = float(m.group(1))
                                tried[word] += 1
                        if m := re.search(r"gear it down ([\d.]+) times", fix):
                            case.update(load_Nm=load / float(m.group(1)), rpm=rpm * float(m.group(1)))
                            tried["gear"] += 1
                        if "raise the" in fix or "gear it down" in fix:
                            with self.subTest(limit=limit, supply=supply, load=load, rpm=rpm, fix=fix):
                                self.assertNotIn("DRV-12", failed(c.stepper(**case, **self.MOTOR)))
        self.assertTrue(all(tried.values()), tried)

    def test_a_driver_can_hold_only_so_little(self):
        """The TMC2209 datasheet's example, 6.3.1: 24 clocks of 12 MHz, switching at 2/1024 of it, 24 V and 5 ohms give 225 mA."""
        tmc = dict(supply_V=24, coil_ohm=5.0, blank_us=2.0, chop_kHz=23.4375)
        gentle = c.stepper(limit_A=0.45, **tmc)                # 0.318 A RMS, 1.41 times that
        self.assertTrue(gentle.ok, gentle.render())
        self.assertAlmostEqual(next(ch.limit for ch in gentle.checks if ch.rule == "LOAD-14"), 0.225, places=4)
        self.assertEqual(failed(c.stepper(limit_A=0.35, **tmc)), ["LOAD-14"])  # 0.247 A RMS: over it, with no room
        self.assertNotIn("LOAD-14", c.stepper(limit_A=0.35, supply_V=24, coil_ohm=5.0).rules())  # nobody gave the driver's times

    def test_every_fix_for_too_gentle_a_current_works(self):
        case = dict(limit_A=0.488, supply_V=12, coil_ohm=1.5, blank_us=4 / 3, chop_kHz=35.14)  # a 1.7 A motor, run gently
        fix = next(ch.fix for ch in c.stepper(**case).checks if ch.rule == "LOAD-14" and not ch.ok)
        for pattern, key in ((r"limit to ([\d.]+) A", "limit_A"), (r"at ([\d.]+) kHz", "chop_kHz"), (r"supply to ([\d.]+) V", "supply_V")):
            with self.subTest(key, fix=fix):
                self.assertEqual(failed(c.stepper(**{**case, key: float(re.search(pattern, fix).group(1))})), [])

    def test_what_cannot_be_worked_out(self):
        for bad in (dict(limit_A=0.5, supply_V=12, coil_ohm=33),                        # 12 V can't push 0.5 A through it
                    dict(limit_A=1.0, supply_V=12, coil_ohm=2.1, load_Nm=0.05),         # at what speed?
                    dict(limit_A=1.0, supply_V=12, coil_ohm=2.1, blank_us=2.0),         # how often does it switch?
                    dict(limit_A=1.0, supply_V=12, coil_ohm=2.1, rated_A=1.5, holding_Nm=0.42, rpm=300),  # no inductance
                    dict(limit_A=0.0, supply_V=12, coil_ohm=2.1)):
            with self.subTest(bad), self.assertRaises(ValueError):
                c.stepper(**bad)


class TestFitsAndSurroundings(Near):
    def test_iso_fits(self):
        r = c.fit(size_mm=8, shaft="g6")
        self.near(r, clearance_min_mm=0.005, clearance_max_mm=0.029)
        r = c.fit(size_mm=8, shaft="p6")
        self.assertAlmostEqual(r.value("clearance_min_mm"), -0.024)
        self.assertAlmostEqual(r.value("clearance_max_mm"), 0.0)

    def test_closed_box(self):
        r = c.heat(watts=2, size_mm=[90, 60, 40], ambient_C=30, inside_max_C=50)
        self.near(r, area_mm2=17_400, wall_rise_C=11.5, inside_C=53)
        self.assertIn("ENV-2", failed(r))
        self.assertTrue(c.heat(watts=1, size_mm=[90, 60, 40], ambient_C=30, inside_max_C=50).ok)

    def test_lid_on_a_seal(self):
        args = dict(ring_mm=1.78, material="PLA")
        self.near(c.seal(plate_mm=2.5, span_mm=60, **args), bow_mm=1.127)
        self.near(c.seal(plate_mm=4, span_mm=60, **args), bow_mm=0.275)
        r = c.seal(plate_mm=2.5, span_mm=30, **args)
        self.near(r, bow_mm=0.0704)
        self.assertTrue(r.ok)
        self.assertIn("FAST-9", failed(c.seal(plate_mm=2.5, span_mm=60, **args)))


# --------------------------------------------------------------------------
# Electrical: the skills' worked examples
# --------------------------------------------------------------------------
class TestPower(Near):
    AP2112 = dict(vout_V=3.3, load_A=0.3, theta_ja_C_W=184, ambient_C=40, tj_max_C=150)

    def test_ap2112_on_usb_overheats(self):
        r = c.ldo(vin_max_V=5.0, **self.AP2112)
        self.near(r, power_W=0.51, junction_C=134, max_load_A=0.272)
        self.assertIn("PROOF-2", failed(r))

    def test_ap2112_on_a_cell_is_fine(self):
        r = c.ldo(vin_max_V=4.2, vin_min_V=3.6, dropout_V=0.25, vin_abs_max_V=6.5, **self.AP2112)
        self.near(r, junction_C=89.7)
        self.assertTrue(r.ok)

    def test_ap2112_rating_on_usb(self):
        cool = dict(self.AP2112, load_A=0.05)
        self.assertIn("PSU-13", failed(c.ldo(vin_max_V=5.5, vin_abs_max_V=6.5, **cool)))

    def test_dropout(self):
        cool = dict(self.AP2112, load_A=0.05)
        self.assertIn("PSU-3", failed(c.ldo(vin_max_V=4.2, vin_min_V=3.4, dropout_V=0.25, **cool)))

    def test_buck(self):
        r = c.buck(vin_V=12, vout_V=5, load_A=2, freq_kHz=500)
        self.near(r, inductor_exact_uH=9.72, inductor_uH=10, ripple_A=0.583, peak_A=2.29, isat_min_A=2.98,
                  output_uF=14.6, input_rms_A=0.986, loss_W=1.11)
        self.assertIn("PSU-5", failed(c.buck(vin_V=12, vout_V=5, load_A=2, freq_kHz=500, isat_A=2.5)))

    def test_a_chips_temperature(self):
        """That buck at 90% makes 1.11 W: fine in a package of 45 °C/W, too hot in one of 110."""
        r = c.junction(vout_V=5, load_A=2, efficiency=0.9, theta_ja_C_W=45)
        self.near(r, heat_W=1.11, junction_C=90)
        self.assertEqual([(ch.kind, ch.ok) for ch in r.checks], [("junction_temp", True)])
        self.assertAlmostEqual(r.proofs("P-ELEC-1", "electronics.regulators#u1")[0]["inputs"]["heat_W"], 1.11, places=2)
        hot = c.junction(heat_W=1.11, theta_ja_C_W=110)
        self.near(hot, junction_C=162, max_heat_W=0.773)
        self.assertEqual(failed(hot), ["PROOF-2"])

    def test_a_chips_heat_is_given_or_worked_out(self):
        for wrong in ({}, {"heat_W": 1, "load_A": 2}, {"vout_V": 5, "load_A": 2}, {"vout_V": 5, "load_A": 2, "efficiency": 90}):
            with self.subTest(wrong), self.assertRaisesRegex(ValueError, "heat_W|efficiency"):
                c.junction(theta_ja_C_W=45, **wrong)

    MCP73831 = dict(charge_A=0.15, cell_mAh=2000, theta_ja_C_W=130, tj_max_C=125)  # SOT-23-5 with plenty of copper

    def test_a_charger_is_hottest_on_an_empty_cell(self):
        """Microchip works out the MCP73831's worst case as (5.5 - 2.7) V x 550 mA = 1.54 W."""
        self.near(c.charger(charge_A=0.55, cell_mAh=2000), heat_W=1.54)
        r = c.charger(**self.MCP73831)
        self.near(r, heat_W=0.42, junction_C=94.6, max_charge_A=0.165, c_rate=0.075)
        self.assertTrue(r.ok)
        self.near(c.charger(**{**self.MCP73831, "theta_ja_C_W": 230}), max_charge_A=0.093)  # without it
        self.near(c.charger(**{**self.MCP73831, "theta_ja_C_W": 76}), max_charge_A=0.282)   # the DFN package
        hot = c.charger(**{**self.MCP73831, "charge_A": 0.5})
        self.near(hot, junction_C=222)
        self.assertEqual(failed(hot), ["PROOF-2"])
        self.assertIn("0.16 A", hot.checks[1].fix)

    def test_what_a_package_lets_a_charger_carry(self):
        """Top Power's TP4056X datasheet: 125 °C/W, 5 V in, a cell at 3.75 V, 25 °C, its junction at 145 °C: 768 mA."""
        r = c.charger(charge_A=0.5, cell_mAh=2000, vin_max_V=5, cell_min_V=3.75, theta_ja_C_W=125, ambient_C=25,
                      tj_max_C=145 + 25)  # the sheet runs it to the limit; PROOF-2 stops 25 °C short
        self.near(r, max_charge_A=0.768)

    def test_a_switching_charger_runs_cool(self):
        self.near(c.charger(charge_A=2, cell_mAh=5000, efficiency=0.9, theta_ja_C_W=45), heat_W=0.933, junction_C=82)

    def test_the_cell_sets_the_charge_current(self):
        r = c.charger(charge_A=1.0, cell_mAh=500)  # a TP4056 board as it's sold, on a small pouch cell
        self.assertEqual(failed(r), ["PSU-14"])
        self.assertIn("0.25 A", r.checks[0].fix)
        self.assertTrue(c.charger(charge_A=0.5, cell_mAh=500, cell_charge_max_mA=500).ok)
        self.assertEqual(failed(c.charger(charge_A=0.5, cell_mAh=2000, cell_charge_max_mA=400)), ["PSU-14"])

    def test_how_long_a_charge_takes(self):
        """Two makers' charge curves: 1000 mAh at 1 A takes 1.8 h (TP4056X), 180 mAh at 100 mA takes 2.9 h (MCP73831)."""
        for amps, cell, hours in ((1.0, 1000, 1.8), (0.1, 180, 2.9)):
            with self.subTest(amps=amps):
                r = c.charger(charge_A=amps, cell_mAh=cell, cell_charge_max_mA=cell)
                self.assertAlmostEqual(r.value("hours"), hours, delta=0.25)
        slow = c.charger(charge_A=0.2, cell_mAh=2600, need_h=12)  # 14 h
        self.assertEqual(failed(slow), ["PROOF-1"])
        self.assertIn("0.236 A", slow.checks[-1].fix)
        self.assertTrue(c.charger(charge_A=0.24, cell_mAh=2600, need_h=12).ok)
        self.assertIn("3 hours", c.charger(charge_A=1, cell_mAh=2000, need_h=1).checks[-1].fix)  # the cell takes no more

    def test_a_chargers_input(self):
        full = dict(self.MCP73831, dropout_V=0.2)
        self.assertTrue(c.charger(vin_min_V=4.4, **full).ok)
        self.assertEqual(failed(c.charger(vin_min_V=4.3, **full)), ["PSU-3"])
        self.assertTrue(c.charger(vin_min_V=4.3, efficiency=0.9, **full).ok)  # a switching one may step up
        self.assertEqual(failed(c.charger(vin_abs_max_V=6.5, **self.MCP73831)), ["PSU-13"])

    def test_a_charger_with_a_wrong_number(self):
        for wrong in ({"vin_max_V": 2.5}, {"efficiency": 90}, {"cell_mAh": 0}, {"charge_A": -1}, {"cell_min_V": 4.3}):
            with self.subTest(wrong), self.assertRaises(ValueError):
                c.charger(**{**self.MCP73831, **wrong})

    def test_buck_cannot_step_up(self):
        with self.assertRaises(ValueError):
            c.buck(vin_V=5, vout_V=12, load_A=1, freq_kHz=500)

    RAIL = {"loads_mA": ["esp32=350/100", "sensor=1", "led=39/19"]}

    def test_a_rail_adds_up_every_load_at_its_peak(self):
        r = c.rail(capacity_mA=600, **self.RAIL)
        self.near(r, total_peak_mA=390, total_avg_mA=120, source_min_mA=507, margin_pct=53.8)
        self.assertEqual(r.inputs, {"capacity_mA": 600, "loads_peak_mA": {"esp32": 350, "sensor": 1, "led": 39}})
        self.assertTrue(r.ok)

    def test_a_rail_says_one_number_for_its_source(self):
        r = c.rail(loads_mA=["esp32=361"])  # x 1.3 is 469.3
        self.assertEqual(r.value("source_min_mA"), 470)
        self.assertIn("470 mA", r.answer)

    def test_a_rail_with_too_little_to_spare(self):
        r = c.rail(capacity_mA=2000, loads_mA=["pump=1500/300", "buck=133/41"])
        self.assertEqual(failed(r), ["ELEC-2"])
        self.assertIn("2,123 mA", r.checks[0].fix)
        self.assertTrue(c.rail(capacity_mA=2123, loads_mA=["pump=1500/300", "buck=133/41"]).ok)

    def test_what_a_rail_asks_of_the_one_above_it(self):
        r = c.rail(rail_V=3.3, from_V=11.4, efficiency=0.85, **self.RAIL)
        self.near(r, above_peak_mA=132.8, above_avg_mA=40.9, source_min_mA=507)
        self.assertEqual(r.checks, [], "no source is chosen yet, so there's nothing to judge")

    def test_a_rail_that_cannot_be_added_up(self):
        for loads in (["esp32"], ["esp32=lots"], ["=100"], ["esp32=100/350"], ["led=39", "led=39"], ["led=-5"], []):
            with self.subTest(loads=loads), self.assertRaises(ValueError):
                c.rail(loads_mA=loads)
        for part in ({"rail_V": 3.3}, {"rail_V": 3.3, "from_V": 12}, {"rail_V": 3.3, "from_V": 12, "efficiency": 85}):
            with self.subTest(part=part), self.assertRaises(ValueError):
                c.rail(**self.RAIL, **part)

    def test_the_example_designs_rail_proofs_are_what_it_prints(self):
        for path in ("spec/design_spec.template.json", "examples/esp32-sensor-node/design/design_spec.json"):
            spec = json.loads((REPO / path).read_text())
            records = {p["decision"]: p for p in spec["proofs"]["2"] if p["kind"] == "power_rail"}
            for rail in spec["architecture"]["power_budget"]:
                with self.subTest(path=path, rail=rail["rail"]):
                    loads = [f"{name}={i['peak']}/{i.get('avg', i['peak'])}" for name, i in rail["loads_mA"].items()]
                    r = c.rail(capacity_mA=rail["capacity_mA"], loads_mA=loads)
                    record = records[f"architecture.power_budget#{rail['rail']}"]
                    self.assertAlmostEqual(record["margin"], r.proofs("P-ELEC-1", record["decision"])[0]["margin"], places=2)
                    self.assertAlmostEqual(rail["margin_pct"], r.value("margin_pct"), delta=1)

    def test_battery(self):
        r = c.battery(capacity_mAh=2000, awake_mA=120, awake_s=10, asleep_mA=0.075, period_s=600)
        self.near(r, average_mA=2.07, hours=772, days=32)
        awake = c.battery(capacity_mAh=2000, awake_mA=90, need_h=24)
        self.near(awake, hours=17.8)
        self.assertIn("PROOF-1", failed(awake))


class TestSignals(Near):
    def test_four_modules_on_one_bus(self):
        r = c.i2c(pullups_ohm=[10_000, 10_000, 4_700, 4_700], devices=5, wire_cm=100, vdd_V=3.3, speed_kHz=400)
        self.near(r, parallel_ohm=1_599, min_ohm=967, max_ohm=2_360, capacitance_pF=150)
        self.assertTrue(r.ok)

    def test_too_many_pull_ups(self):
        self.assertIn("BUS-4", failed(c.i2c(pullups_ohm=[4_700] * 5, capacitance_pF=100)))

    def test_too_weak_for_the_speed(self):
        self.assertIn("BUS-4", failed(c.i2c(pullups_ohm=[10_000], capacitance_pF=100, speed_kHz=400)))
        self.assertTrue(c.i2c(pullups_ohm=[10_000], capacitance_pF=100, speed_kHz=100).ok)

    def test_table_of_largest_pull_ups(self):
        for pF, slow, fast in ((50, 23_600, 7_080), (100, 11_800, 3_540), (200, 5_900, 1_770), (400, 2_950, 885)):
            self.assertAlmostEqual(el.i2c_max_ohm(pF, 100), slow, delta=slow * 0.01)
            self.assertAlmostEqual(el.i2c_max_ohm(pF, 400), fast, delta=fast * 0.01)

    def test_divider(self):
        r = c.divider(vin_max_V=4.2, adc_max_V=1.4, r2_ohm=100_000)
        self.assertGreaterEqual(r.value("r1_ohm"), 200_000)
        self.assertLessEqual(r.value("vout_max_V"), 1.4)
        self.assertIn("ANA-5", failed(c.divider(vin_max_V=4.2, adc_max_V=1.4, r1_ohm=100_000, r2_ohm=100_000)))


class TestCopper(Near):
    def test_servo_wire(self):
        r = c.wire(awg=22, load_A=2, length_mm=500, supply_V=5)
        self.near(r, drop_V=0.106, drop_pct=2.11)
        self.assertIn("WIRE-2", failed(r))
        self.assertEqual(r.value("thinnest_awg"), 20)

    def test_wire_is_chosen_when_none_is_given(self):
        r = c.wire(load_A=2, length_mm=500, supply_V=5)
        self.assertEqual(r.value("awg"), 20)
        self.assertTrue(r.ok)

    def test_connector_rating(self):
        self.assertEqual(failed(c.wire(awg=18, load_A=3, length_mm=100, supply_V=12, connector="XT30")), [])
        self.assertEqual(failed(c.wire(awg=22, load_A=2.5, length_mm=100, supply_V=12, connector="JST XH")), ["MOD-6", "WIRE-3"])

    def test_a_wire_too_thick_for_the_crimp(self):
        self.assertEqual(failed(c.wire(awg=20, load_A=2, length_mm=500, supply_V=5, connector="JST-XH")), ["WIRE-3"])
        self.assertEqual(failed(c.wire(awg=22, load_A=1.5, length_mm=500, supply_V=5, connector="JST-XH")), [])

    def test_a_track_warms_as_ipc_2152_measured(self):
        """The rises Brooks and Adam's paper gives in words for its fit to the standard's curves (2015)."""
        for rise, amps, mils, oz, inner in ((25, 1, 5, 1, False), (98, 2, 5, 1, False), (39.5, 10, 100, 2, False),
                                            (33, 10, 100, 2, True), (100, 25, 500 / 2.756, 2, True)):
            with self.subTest(amps=amps, mils=mils, oz=oz, inner=inner):
                self.assertAlmostEqual(el.track_rise_C(amps, mils * 0.0254, oz, inner), rise, delta=0.03 * rise)

    def test_the_width_asked_for_warms_by_just_what_is_allowed(self):
        for amps, oz, inner, allowed in itertools.product((0.5, 2, 5), (0.5, 1, 2, 3), (False, True), (10, 20)):
            with self.subTest(amps=amps, oz=oz, inner=inner, allowed=allowed):
                mm = el.track_width_mm(amps, allowed, oz, inner)
                self.assertAlmostEqual(el.track_rise_C(amps, mm, oz, inner), allowed)

    def test_a_plane_cools_a_track(self):
        """Table 5-1 of the same paper: 94.7 °C alone, 47.9 over a plane across the board, 33.7 with one 0.25 mm under it."""
        alone, across, near = (c.trace(load_A=5, width_mm=4.6, plane=p).value("warms_C") for p in el.PLANE_SHARE)
        self.assertAlmostEqual(across / alone, 47.9 / 94.7, places=2)
        self.assertAlmostEqual(near / alone, 33.7 / 94.7, places=2)
        with self.assertRaises(ValueError):  # simulated for outer tracks only
            c.trace(load_A=2, inner=True, plane="next_layer")

    def test_track(self):
        r = c.trace(load_A=2, length_mm=50, width_mm=1.0, supply_V=5)
        self.near(r, needed_mm=0.925, warms_C=9.15, resistance_mohm=24.5, drop_V=0.049)
        self.assertEqual((r.ok, r.notes), (True, []))
        thin = c.trace(load_A=3, width_mm=1.0)
        self.assertEqual(failed(thin), ["ROUTE-2"])
        self.assertTrue(c.trace(load_A=3, width_mm=float(re.search(r"([\d.]+) mm wide", thin.checks[0].fix)[1])).ok)
        self.assertTrue(c.trace(load_A=3, width_mm=1.05, plane="other_side").ok)
        self.assertIn("5 mm", c.trace(load_A=8).notes[0], "the standard's curves stop there")

    def test_mosfet(self):
        r = c.mosfet(rds_on_mohm=48, hot_factor=1.43, load_A=2, theta_ja_C_W=125, ambient_C=40, tj_max_C=150)
        self.near(r, conduction_W=0.274, rise_C=34.3)
        pwm = c.mosfet(rds_on_mohm=48, hot_factor=1.43, load_A=2, theta_ja_C_W=125, ambient_C=40, tj_max_C=150,
                       supply_V=12, freq_kHz=20, qgd_nC=1.8, gate_ohm=100, gate_V=3.3)
        self.near(pwm, switching_W=0.066)
        slow = c.mosfet(rds_on_mohm=48, hot_factor=1.43, load_A=2, theta_ja_C_W=125, ambient_C=40, tj_max_C=150,
                        supply_V=12, freq_kHz=20, qgd_nC=1.8, gate_ohm=10_000, gate_V=3.3)
        self.assertFalse(slow.ok)

    def test_led(self):
        self.near(c.led(supply_V=5, led_V=2.0, current_mA=10), resistor_ohm=330)
        self.assertFalse(c.led(supply_V=3.3, led_V=3.0, current_mA=10).ok)  # blue from 3.3 V: too little left


class TestPins(unittest.TestCase):
    def test_names(self):
        for part, chip in (("ESP32-WROOM-32E", "ESP32"), ("ESP32-S3-WROOM-1-N16R8", "ESP32-S3"),
                           ("esp32-c3-mini-1", "ESP32-C3"), ("ESP32-C6-WROOM-1", "ESP32-C6"),
                           ("ESP32-S2-SOLO", "ESP32-S2"), ("Raspberry Pi Pico W", "RP2040 on a Pico"),
                           ("RP2040", "RP2040"), ("ESP32-DevKitC", "ESP32")):
            self.assertEqual(c.mcu_pins.find(part).name, chip, part)
        for part in ("ESP32-P4", "ESP32-H2-MINI-1", "STM32G431", ""):
            self.assertIsNone(c.mcu_pins.find(part), part)

    def test_judging_pins(self):
        judge = c.mcu_pins.judge
        self.assertEqual([p.level for p in judge("ESP32-WROOM-32E", "GPIO21", "out")], [])
        self.assertEqual([p.level for p in judge("ESP32-WROOM-32E", "GPIO6", "out")], ["error"])
        self.assertEqual([p.level for p in judge("ESP32-WROOM-32E", "GPIO34", "out")], ["error"])
        self.assertEqual([p.level for p in judge("ESP32-WROOM-32E", "GPIO34", "in")], [])
        self.assertEqual([p.level for p in judge("ESP32-WROOM-32E", "IO12", "out")], ["strapping"])
        self.assertEqual([p.level for p in judge("ESP32-WROOM-32E", "GPIO24", "out")], ["error"])
        self.assertEqual([p.level for p in judge("ESP32-S3-WROOM-1-N16R8", "GPIO35", "out")], ["error"])
        self.assertEqual([p.level for p in judge("ESP32-S3-WROOM-1-N8", "GPIO35", "out")], ["warning"])
        self.assertEqual([p.level for p in judge("Raspberry Pi Pico", "GP23", "out")], ["error"])
        self.assertEqual([p.level for p in judge("RP2040", "GPIO23", "out")], [])

    def test_calculator(self):
        r = c.pins(mcu="ESP32-S3-WROOM-1", use=["GPIO4", "GPIO45"])
        self.assertIn("ELEC-6", failed(r))
        self.assertTrue(c.pins(mcu="ESP32-S3-WROOM-1", use=["GPIO4", "GPIO5"]).ok)
        with self.assertRaises(ValueError):
            c.pins(mcu="STM32G431")


# --------------------------------------------------------------------------
# What every calculator owes its caller
# --------------------------------------------------------------------------
class TestCheck(unittest.TestCase):
    def test_margins_both_ways(self):
        least = Check("a_mm", "a", 6.0, 3.0, rule="X-1", at_least=True, need=1.5, claim="")
        most = Check("b_C", "b", 50.0, 100.0, rule="X-2", at_least=False, claim="")
        self.assertEqual((least.margin, least.ok, most.margin, most.ok), (2.0, True, 2.0, True))
        self.assertFalse(Check("a_mm", "a", 4.0, 3.0, rule="X-1", at_least=True, need=1.5, claim="").ok)

    def test_a_check_against_zero(self):
        self.assertTrue(Check("a_mm", "a", 0.0, 5.0, rule="X-1", at_least=False, claim="").ok)
        self.assertFalse(Check("a_mm", "a", -0.1, 0.0, rule="X-1", at_least=True, claim="").ok)


class TestRegistry(unittest.TestCase):
    def test_every_calculator_is_documented_and_its_example_runs(self):
        self.assertGreaterEqual(len(c.REGISTRY), 25)
        skills = {p.parent.name for p in (REPO / "skills").glob("*/SKILL.md")}
        for name, calc in c.REGISTRY.items():
            with self.subTest(name):
                self.assertIn(calc.skill, skills)
                self.assertTrue(calc.summary)
                self.assertEqual(set(calc.args), set(calc.help), "each argument has help text")
                code, out, err = call(name, *shlex.split(calc.example))
                self.assertEqual(code, 0, f"{calc.example}\n{out}{err}")
                self.assertIn("Rules:", out)

    def test_a_proof_says_what_the_calculator_chose(self):
        """Left to choose a size, it proves that size. Without it in the record, nobody can tell a stale proof (PROOF-9)."""
        chosen = 0
        for name, calc in c.REGISTRY.items():
            values = calc.parse(shlex.split(calc.example))
            r = calc.fn(**values)
            for key in (k for k, given in values.items() if given is None and k in r.numbers):
                with self.subTest(calculator=name, key=key):
                    chosen += 1
                    self.assertEqual(r.inputs.get(key), r.numbers[key])
        self.assertGreaterEqual(chosen, 7)

    def test_the_templates_proofs_are_what_they_print(self):
        """The briefs show an agent these records as the ones to write, so they have every input the sum needs."""
        template = json.loads((REPO / "spec" / "design_spec.template.json").read_text())
        made_by = {"P-ELEC-4": c.ldo, "P-MECH-1": c.beam, "P-ELEC-5": c.wire, "P-ELEC-6": c.trace, "P-MECH-2": c.stack}
        proofs = {p["id"]: p for ps in template["proofs"].values() for p in ps}
        for pid, fn in made_by.items():
            with self.subTest(pid):
                shown = proofs[pid]
                printed = next(p for p in fn(**shown["inputs"]).proofs(pid, shown["decision"]) if p["kind"] == shown["kind"])
                for key in ("basis", "inputs", "result", "limit", "margin", "required_margin"):
                    self.assertEqual(shown[key], printed[key], key)

    def test_every_example_gives_valid_proof_records(self):
        """Each record matches the schema, meets PROOF-2's least margin and passes the proofs gate's own judge."""
        spec = {"mechanical": {}, "electronics": {}, "interfaces": {}, "wiring": {}, "architecture": {}}
        for name, calc in c.REGISTRY.items():
            with self.subTest(name):
                result = calc.fn(**calc.parse(shlex.split(calc.example)))
                records = result.proofs("P-MECH-7", decision="mechanical", test="load it to 1.5 times and look")
                self.assertEqual(validate({"4b": records}, {**SCHEMA["properties"]["proofs"], "$defs": SCHEMA["$defs"]}), [])
                gate = GateResult("t")
                for p in records:
                    proofs_complete.judge(gate, spec, REPO, "4b", p, {})
                self.assertEqual([f.message for f in gate.findings], [])


class TestCli(unittest.TestCase):
    SCREW = ("screw", "--size", "M3", "--grip", "2.5", "--into", "heat_set_insert")

    def test_list(self):
        code, out, _ = call()
        self.assertEqual(code, 0)
        for name in c.REGISTRY:
            self.assertIn(name, out)
        self.assertEqual(call("--list")[1], out)

    def test_prints_the_answer_and_its_rules(self):
        code, out, _ = call(*self.SCREW)
        self.assertEqual(code, 0)
        self.assertIn("M3x8", out)
        self.assertIn("FAST-10", out)

    def test_a_failed_check_exits_1_and_says_what_would_fix_it(self):
        code, out, _ = call("ldo", "--vin-max", "5", "--vout", "3.3", "--load", "0.3", "--theta-ja", "184")
        self.assertEqual(code, 1)
        self.assertIn("FAILED", out)
        self.assertIn("0.27", out)

    def test_usage_errors_exit_2(self):
        self.assertEqual(call("nosuch")[0], 2)
        self.assertEqual(call("screw", "--size", "M7", "--grip", "2")[0], 2)
        self.assertEqual(call("screw")[0], 2)

    def test_json(self):
        code, out, _ = call(*self.SCREW, "--json")
        data = json.loads(out)
        self.assertEqual((code, data["ok"], data["numbers"]["length_mm"]), (0, True, 8))
        self.assertTrue(all({"rule", "margin", "ok"} <= set(ch) for ch in data["checks"]))

    def test_proof_records(self):
        code, out, _ = call(*self.SCREW, "--proof", "P-MECH-5", "--decision", "mechanical.joints#lid")
        records = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(records[0]["id"], "P-MECH-5")
        self.assertEqual(records[0]["decision"], "mechanical.joints#lid")
        self.assertEqual(records[0]["method"], "hand_calc")

    def test_a_record_names_its_own_discipline_and_its_rule_once(self):
        ldo = c.ldo(vin_max_V=4.2, vin_min_V=3.6, vin_abs_max_V=6.5, vout_V=3.3, dropout_V=0.25, load_A=0.12, theta_ja_C_W=184)
        self.assertEqual([(p["kind"], p["discipline"]) for p in ldo.proofs("P-ELEC-3", "electronics.regulators#reg")],
                         [("junction_temp", "thermal"), ("requirement", "electrical"), ("voltage", "electrical")])
        for p in c.wire(awg=24, load_A=0.35, length_mm=80, supply_V=3.3).proofs("P-ELEC-6", "wiring.harness"):
            self.assertEqual(p["basis"].count("MOD-6"), 1, p["basis"])

    def test_no_proof_for_a_design_that_fails(self):
        code, out, err = call("ldo", "--vin-max", "5", "--vout", "3.3", "--load", "0.3", "--theta-ja", "184",
                              "--proof", "P-ELEC-5")
        self.assertEqual(code, 1)
        self.assertEqual(out.strip(), "")
        self.assertIn("change the design", err)

    def test_works_from_another_folder(self):
        """The orchestrator's agents run in the project folder with the repo on PYTHONPATH."""
        import os
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            p = subprocess.run([sys.executable, "-m", "calc", *self.SCREW], cwd=tmp, capture_output=True, text=True,
                               env={**os.environ, "PYTHONPATH": str(REPO)})
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("M3x8", p.stdout)


if __name__ == "__main__":
    unittest.main()
