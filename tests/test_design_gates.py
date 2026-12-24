"""Tests for the gates that do a design's arithmetic again: joints and bearings (4b), electronics_values (4a).

Each starts from a design that passes, plants one fault and expects the rule
that catches it. The last tests of each class are the NOT CHECKED cases: a
number the spec doesn't give is never a pass (R14).
"""
from __future__ import annotations

import copy
import unittest

from gates import bearings, electronics_values, joints
from gates.common import FAIL, PASS, UNDECIDED
from tests.test_gates import example_spec, module, pcb_spec, rules, run


class GateCase(unittest.TestCase):
    gate = None

    def judge(self, spec):
        return run(self.gate, spec)

    def passes(self, spec, warning=None):
        r = self.judge(spec)
        self.assertEqual(r.status, PASS, r.render())
        self.assertGreater(r.checked, 0)
        if warning:
            self.assertIn(warning, rules(r, "warning"), r.render())
        return r

    def fails(self, spec, *expected):
        """FAILED, with exactly these rules (each may be found more than once)."""
        r = self.judge(spec)
        self.assertEqual(r.status, FAIL, r.render())
        self.assertEqual(sorted(set(rules(r))), sorted(set(expected)), r.render())
        return r

    def not_checked(self, spec, *expected):
        r = self.judge(spec)
        self.assertEqual(r.status, UNDECIDED, r.render())
        self.assertEqual(sorted(set(rules(r, "unverified"))), sorted(set(expected)), r.render())
        return r


# --------------------------------------------------------------------------
# joints
# --------------------------------------------------------------------------
MOTOR = "NEMA 17 stepper motor"
MOTOR_PROOF = {
    "id": "P-MECH-1", "claim": "Each motor screw holds six times the belt's pull", "decision": "mechanical.joints#motor",
    "discipline": "mechanical", "method": "hand_calc", "kind": "fastener",
    "basis": "Pull on the furthest screw, F a y / sum(y^2), against the thread's strength (FAST-18)",
    "inputs": {"belt_N": 60}, "result": {"pull_N": 180}, "limit": {"thread_N": 1080}, "margin": 6.0,
    "required_margin": 2.0,
}


def joint(spec, jid):
    return next(j for j in spec["mechanical"]["joints"] if j["id"] == jid)


def item(spec, name):
    return next(h for h in spec["mechanical"]["hardware"] if h["item"] == name)


def lid(**over):
    """The reference build with its lid joint changed; None takes a field out."""
    s = example_spec()
    j = joint(s, "lid")
    j.update(over)
    for k in [k for k, v in over.items() if v is None]:
        del j[k]
    if over.get("screw"):  # keep the hardware list in step, so only the planted fault shows
        item(s, "M3x8 screw")["item"] = f"{over['screw']} screw"
        j["hardware"] = [f"{over['screw']} screw", *j["hardware"][1:]]
    return s


def motor_spec(proof=None, **over):
    """The reference build plus a motor on a printed bracket: a joint that carries load and shakes."""
    s = example_spec()
    s["mechanical"]["parts"].append({"id": "bracket", "process": "fdm", "material": "PETG"})
    s["mechanical"]["hardware"] += [{"item": MOTOR, "qty": 1}, {"item": "M3x8 screw, A2-70, nylon patch", "qty": 4}]
    s["mechanical"]["joints"].append({
        "id": "motor", "parts": ["bracket", MOTOR], "screw": "M3x8", "count": 4, "into": "tapped",
        "into_material": "aluminium", "grip_mm": 4.5, "thread_length_mm": 4.5, "edge_distance_mm": 6.0,
        "duty": "structural", "vibration": True, "locking": "nylon_patch", "proof": "P-MECH-1", "sized_by": MOTOR,
        "hardware": ["M3x8 screw, A2-70, nylon patch"], **over})
    s["proofs"]["4b"] = [{**MOTOR_PROOF, **(proof or {})}]
    return s


def plate_spec(**over):
    """The reference build plus a printed foot bolted to it with M4 screws and nuts."""
    s = motor_spec()
    s["mechanical"]["parts"].append({"id": "foot", "process": "fdm", "material": "PETG"})
    s["mechanical"]["hardware"] += [{"item": "M4x12 screw", "qty": 2}, {"item": "M4 nut", "qty": 2}]
    s["mechanical"]["joints"].append({
        "id": "foot", "parts": ["foot", "bracket"], "screw": "M4x12", "count": 2, "into": "nut", "into_material": "PETG",
        "grip_mm": 8.0, "edge_distance_mm": 8.0, "longest_span_mm": 60, "clamped_thickness_mm": 4.0,
        "duty": "structural", "vibration": False, "proof": "P-MECH-2", "hardware": ["M4x12 screw", "M4 nut"], **over})
    s["proofs"]["4b"].append({**MOTOR_PROOF, "id": "P-MECH-2", "decision": "mechanical.joints#foot"})
    return s


class TestJoints(GateCase):
    gate = joints

    def test_reference_build_passes(self):
        r = self.passes(example_spec())
        self.assertGreaterEqual(r.checked, 3)
        self.assertEqual(rules(r, "warning"), [])

    def test_a_motor_and_a_bolted_foot_pass(self):
        self.passes(motor_spec())
        self.passes(plate_spec())

    # ---- size and length ----
    def test_screw_too_short_for_its_thread(self):
        r = self.fails(lid(screw="M3x6"), "FAST-10")
        self.assertIn("M3x8", " ".join(f.message for f in r.findings if f.severity == "error"))  # says what would fit

    def test_screw_that_never_reaches_its_thread(self):
        self.fails(lid(grip_mm=9.0), "FAST-10")

    def test_length_no_shop_stocks(self):
        self.fails(lid(screw="M3x9", hole_depth_mm=8.0), "MECH-8")

    def test_the_tip_bottoms_out(self):
        s = example_spec()
        joint(s, "oled")["hole_depth_mm"] = 3.0  # 2.4 mm of screw leaves 0.6, needs 0.8
        self.fails(s, "FAST-11")
        joint(s, "oled")["through"] = True  # nothing to hit
        self.passes(s)

    def test_a_tapped_hole_is_judged_by_its_thread(self):
        self.fails(motor_spec(thread_length_mm=4.0, hole_depth_mm=9.0), "FAST-11")

    def test_it_says_whether_the_thread_or_the_hole_is_short(self):
        tapped = dict(sized_by=None, into_material="6061-T6", grip_mm=2.5, screw="M3x8", longest_span_mm=31.0)
        r = self.fails(self.without_none(motor_spec(**tapped, thread_length_mm=6.0, hole_depth_mm=8.0)), "FAST-11")
        self.assertIn("tap it 6.5 mm deep", r.render())
        r = self.fails(self.without_none(motor_spec(**tapped, thread_length_mm=6.0, hole_depth_mm=6.0)), "FAST-11")
        self.assertIn("6.5 mm deep", r.render())
        self.passes(self.without_none(motor_spec(**tapped, thread_length_mm=6.5, hole_depth_mm=8.0)))

    def test_the_insert_needs_room_under_it(self):
        self.fails(lid(hole_depth_mm=6.5), "FDM-12")
        r = self.fails(lid(hole_depth_mm=5.0), "FAST-11", "FDM-12")
        self.assertNotIn("6.5 mm", r.render())  # one depth to drill, not two

    def test_nobody_deepens_a_motors_holes(self):
        r = self.fails(motor_spec(grip_mm=4.0), "FAST-11")
        self.assertNotIn("hole 5 mm deep", r.render())
        self.assertIn("0.5 mm washer", r.render())
        self.assertIn("4.5 to 5 mm with an M3x8", r.render())

    def test_a_motors_hole_that_no_stock_screw_suits(self):
        """5.5 mm of grip: an M3x8 fills too little thread and an M3x10 bottoms out, so the grip has to change."""
        for screw, rule in (("M3x8", "FAST-10"), ("M3x10", "FAST-11")):
            s = motor_spec(grip_mm=5.5, screw=screw, hardware=[f"{screw} screw, A2-70, nylon patch"])
            item(s, "M3x8 screw, A2-70, nylon patch")["item"] = f"{screw} screw, A2-70, nylon patch"
            r = self.fails(s, rule)
            self.assertIn("4.5 to 5 mm with an M3x8", r.render())
            self.assertIn("6.5 to 7 mm with an M3x10", r.render())
            self.assertNotIn("use M3x10", r.render())

    def test_a_motors_thread_needs_no_material(self):
        self.passes(self.without_none(motor_spec(into_material=None)))  # 1 x D in any metal (FAST-10)

    def test_material_sets_the_thread(self):
        steel = dict(sized_by=None, into_material="steel 1018", grip_mm=5.0, thread_length_mm=10.0,
                     longest_span_mm=31.0)
        self.passes(self.without_none(motor_spec(**steel)))
        self.fails(self.without_none(motor_spec(**{**steel, "into_material": "6061-T6"})), "FAST-10")  # 3.0 of 4.5 mm

    @staticmethod
    def without_none(spec):
        for j in spec["mechanical"]["joints"]:
            for k in [k for k, v in j.items() if v is None]:
                del j[k]
        return spec

    def test_a_motors_own_thread_needs_one_diameter(self):
        self.fails(motor_spec(grip_mm=5.5), "FAST-10")  # 2.5 mm of an M3

    def test_multirotor_motor_screws_need_the_full_length(self):
        s = motor_spec()
        s["meta"]["domain"] = "multirotor"
        for j in s["mechanical"]["joints"]:
            j.update(vibration=True, locking="nylon_patch")
        self.fails(s, "FAST-10")  # MR-12 keeps 1.5 x D

    def test_a_nut_takes_its_whole_height(self):
        self.fails(plate_spec(grip_mm=9.5), "FAST-10")  # 2.5 of 3.2 mm
        self.fails(plate_spec(locking="nylon_insert_nut"), "FAST-10")  # 4 of 5 mm: they're taller
        self.passes(plate_spec(locking="nylon_insert_nut", grip_mm=7.0))

    def test_size_outside_r7(self):
        s = plate_spec()
        self.passes(s)
        del joint(s, "foot")["proof"]
        joint(s, "foot")["duty"] = "retention"
        self.fails(s, "R7")
        joint(s, "foot")["sized_by"] = MOTOR
        self.passes(s)
        for size in ("M10x20", "M1.6x4"):
            s = plate_spec(screw=size, grip_mm=2.0 if size == "M1.6x4" else 8.0)
            s["mechanical"]["hardware"][-2]["item"] = f"{size} screw"
            joint(s, "foot")["hardware"][0] = f"{size} screw"
            self.assertIn("R7", rules(self.judge(s)), size)

    def test_more_than_two_sizes(self):
        s = plate_spec()  # M3 and M4; the display's M2 is the display's own choice
        self.passes(s)
        del joint(s, "oled")["sized_by"]
        joint(s, "oled")["longest_span_mm"] = 24
        self.fails(s, "MECH-8")

    def test_three_lengths_of_one_size_warn(self):
        s = example_spec()
        for jid, screw in (("oled", "M2x4"), ("bme", "M2x5")):
            j = joint(s, jid)
            del j["sized_by"]
            j.update(screw=screw, hardware=[f"{screw} self-tapping screw"], longest_span_mm=24)
        item(s, "M2x4 self-tapping screw")["qty"] = 4
        s["mechanical"]["hardware"].append({"item": "M2x5 self-tapping screw", "qty": 1})
        self.assertNotIn("FAST-2", rules(self.passes(s), "warning"))
        s["mechanical"]["joints"].append({**copy.deepcopy(joint(s, "bme")), "id": "third", "screw": "M2x6",
                                          "hardware": ["M2x6 self-tapping screw"]})
        s["mechanical"]["hardware"].append({"item": "M2x6 self-tapping screw", "qty": 1})
        self.passes(s, warning="FAST-2")

    # ---- where the screws are ----
    def test_too_near_an_edge(self):
        self.fails(lid(edge_distance_mm=3.5), "FAST-6")

    def test_metal_edge_between_the_least_and_the_normal(self):
        s = plate_spec(into_material="6061-T6", edge_distance_mm=7.0)
        for pid in ("foot", "bracket"):
            next(p for p in s["mechanical"]["parts"] if p["id"] == pid).update(process="cnc", material="6061-T6")
        self.passes(s, warning="FAST-6")
        joint(s, "foot")["edge_distance_mm"] = 5.0
        self.fails(s, "FAST-6")

    def test_the_lid_gapes(self):
        self.fails(lid(longest_span_mm=120), "FAST-9")
        self.fails(lid(gasket=True), "FAST-9")
        self.passes(lid(longest_span_mm=120, clamped_thickness_mm=4.0))

    def test_one_screw_is_a_pivot(self):
        s = example_spec()
        del joint(s, "bme")["located_by"]
        self.fails(s, "FAST-5")

    # ---- what it bites into ----
    def test_an_insert_in_metal(self):
        self.fails(lid(into_material="6061-T6"), "FAST-3")

    def test_an_insert_in_a_machined_part(self):
        s = lid(into_material="POM")
        next(p for p in s["mechanical"]["parts"] if p["id"] == "case_bottom").update(process="cnc", material="POM")
        self.fails(s, "CNC-10")

    def test_a_tapped_hole_in_a_print(self):
        self.fails(lid(into="tapped", thread_length_mm=9.0, hole_depth_mm=9.0, hardware=["M3x8 screw"]), "FAST-3")

    def test_a_self_cut_thread_that_carries_load_warns(self):
        s = plate_spec(screw="M4x16", into="self_cut", grip_mm=4.0, hole_depth_mm=14.0, hardware=["M4x16 screw"])
        s["mechanical"]["hardware"][-2]["item"] = "M4x16 screw"
        del s["mechanical"]["hardware"][-1]  # no nut
        s["proofs"]["4b"][1].update(kind="brittle", required_margin=3.0, test="Hang 100 N from the foot for an hour")
        self.passes(s, warning="FAST-3")

    # ---- locking ----
    def test_a_joint_that_shakes_is_locked(self):
        for locking in ("none", None):
            s = self.without_none(lid(vibration=True, locking=locking) if locking else lid(vibration=True))
            self.fails(s, "FAST-14")
        self.passes(lid(vibration=True, locking="nylon_patch"))

    def test_threadlocker_on_plastic(self):
        self.fails(lid(vibration=True, locking="threadlocker"), "FAST-15")
        self.passes(motor_spec(locking="threadlocker"), warning="FAST-15")  # the bracket is plastic, the thread isn't

    def test_a_nylon_insert_nut_is_a_nut(self):
        self.fails(lid(vibration=True, locking="nylon_insert_nut"), "FAST-14")

    def test_everything_on_a_multirotor_shakes(self):
        s = example_spec()
        s["meta"]["domain"] = "multirotor"
        self.fails(s, "MR-12")

    # ---- proof ----
    def test_a_loaded_joint_needs_its_proof(self):
        s = motor_spec()
        del joint(s, "motor")["proof"]
        self.fails(s, "PROOF-1")
        s = motor_spec()
        s["proofs"]["4b"] = []
        self.fails(s, "PROOF-1")
        self.fails(lid(duty=None), "PROOF-1")  # not said: it carries load until the spec says it doesn't

    def test_the_proof_fits_the_joint(self):
        self.fails(motor_spec(proof={"margin": 1.6}), "PROOF-2")
        self.fails(motor_spec(proof={"kind": "strength", "required_margin": 1.5}), "PROOF-2")
        self.fails(motor_spec(proof={"decision": "mechanical.joints#lid"}), "PROOF-9")
        self.fails(motor_spec(proof={"decision": "mechanical.parts"}), "PROOF-9")
        self.passes(motor_spec(proof={"decision": "mechanical.joints"}))  # one proof for several joints alike

    def test_plastic_threads_need_the_brittle_margin(self):
        s = lid(duty="structural", proof="P-MECH-3")
        s["proofs"]["4b"] = [{**MOTOR_PROOF, "id": "P-MECH-3", "decision": "mechanical.joints#lid"}]
        self.fails(s, "PROOF-2")  # a fastener's 2.0 is for metal threads
        s["proofs"]["4b"][0].update(kind="brittle", required_margin=3.0, test="Hang 60 N from the lid for an hour")
        self.passes(s)

    # ---- the hardware list ----
    def test_screws_and_hardware_agree(self):
        for qty in (3, 5):
            s = example_spec()
            item(s, "M3x8 screw")["qty"] = qty
            self.fails(s, "SRC-1")

    def test_screws_no_joint_uses(self):
        s = example_spec()
        s["mechanical"]["hardware"].append({"item": "M2.5x6 screw", "qty": 4})
        self.fails(s, "SRC-1")

    def test_too_few_inserts_or_nuts(self):
        s = example_spec()
        item(s, "M3 heat-set insert")["qty"] = 3
        self.fails(s, "SRC-1")
        s = plate_spec()
        item(s, "M4 nut")["qty"] = 1
        self.fails(s, "SRC-1")

    def test_a_name_the_list_does_not_have(self):
        self.fails(lid(hardware=["M3x8 screw", "M3 insert"]), "SRC-1")

    def test_the_named_screw_is_the_joints_screw(self):
        s = lid(hardware=["M2x4 self-tapping screw", "M3 heat-set insert"])
        self.fails(s, "SRC-1")

    def test_two_washers_per_screw(self):
        s = lid(hardware=["M3x8 screw", "M3 heat-set insert", "M3 washer", "M3 washer"])
        s["mechanical"]["hardware"].append({"item": "M3 washer", "qty": 4})
        self.fails(s, "SRC-1")
        item(s, "M3 washer")["qty"] = 8
        self.passes(s)

    def test_standoffs_and_set_screws_are_not_joint_screws(self):
        s = example_spec()
        s["mechanical"]["hardware"] += [{"item": "M3x10 brass standoff", "qty": 4}, {"item": "M3x4 set screw", "qty": 1},
                                        {"item": "M3x5.7 threaded insert", "qty": 2}]
        self.passes(s, warning="SRC-1")  # two inserts more than the joints use

    # ---- names ----
    def test_a_part_the_spec_does_not_have(self):
        self.fails(lid(parts=["case_top", "case_botom"]), "MECH-16")
        self.fails(lid(sized_by="the motor"), "MECH-16")

    def test_two_joints_with_one_id(self):
        s = example_spec()
        joint(s, "bme")["id"] = "oled"
        self.fails(s, "MECH-16")

    def test_the_modules_own_holes(self):
        s = example_spec()
        module(s, "oled")["holes"] = module(s, "oled")["holes"][:3]
        self.fails(s, "MOD-9")  # four screws, three holes
        s = example_spec()
        for h in module(s, "oled")["holes"]:
            h["d"] = 1.8
        self.fails(s, "FAST-4")  # an M2 doesn't go through

    def test_the_boards_own_holes(self):
        s = motor_spec()
        s["meta"]["workflow"]["electronics_mode"] = "custom_pcb"
        s["interfaces"]["mounting_holes"] = [{"x": 3, "y": 3, "d": 3.2}, {"x": 40, "y": 3, "d": 3.2}]
        joint(s, "lid")["parts"] = ["pcb", "case_bottom"]
        self.fails(s, "MOD-9")
        s["interfaces"]["mounting_holes"] *= 2
        self.passes(s)

    # ---- not checked ----
    def test_no_joints_field(self):
        s = example_spec()
        del s["mechanical"]["joints"]
        self.not_checked(s, "MECH-16")

    def test_an_empty_list_is_a_statement(self):
        s = example_spec()
        s["mechanical"]["joints"] = []
        self.not_checked(s, "MECH-16")  # the hardware list still has screws
        s["mechanical"]["hardware"] = [{"item": "M3x4 set screw", "qty": 1}]
        self.passes(s)
        del s["mechanical"]["hardware"]
        self.passes(s)

    def test_numbers_the_joint_does_not_give(self):
        for field, rule in (("vibration", "FAST-14"), ("edge_distance_mm", "FAST-6"), ("hole_depth_mm", "FAST-11"),
                            ("longest_span_mm", "FAST-9")):
            with self.subTest(field=field):
                self.not_checked(lid(**{field: None}), rule)
        ours = dict(into_material=None, sized_by=None, longest_span_mm=31.0)  # a hole we tap: 1, 1.5 or 2 x D?
        self.not_checked(self.without_none(motor_spec(**ours)), "FAST-10")
        self.not_checked(self.without_none(motor_spec(thread_length_mm=None)), "FAST-10", "FAST-11")

    def test_the_material_comes_from_the_parts(self):
        self.passes(lid(into_material=None))  # both halves are PLA


# --------------------------------------------------------------------------
# bearings
# --------------------------------------------------------------------------
B608 = "608-2RS ball bearing"


def arm_spec(near=None, far=None, qty=2):
    """The reference build plus an arm on two 608s, the bearings skill's worked example."""
    s = example_spec()
    s["mechanical"]["hardware"].append({"item": B608, "qty": qty})
    base = {"shaft": "arm", "kind": "ball", "designation": "608-2RS", "rpm": 300, "life_h": 3000, "hardware": B608}
    s["mechanical"]["bearings"] = [
        {"id": "arm_near", **base, "role": "locating", "radial_N": 120, "axial_N": 5, **(near or {})},
        {"id": "arm_far", **base, "role": "floating", "radial_N": 40, "axial_N": 0, **(far or {})}]
    for b in s["mechanical"]["bearings"]:
        for k in [k for k, v in b.items() if v is None]:
            del b[k]
    return s


BUSHING = {"kind": "bushing", "designation": None, "life_h": None, "bore_mm": 8, "length_mm": 10, "radial_N": 40,
           "axial_N": 0, "rpm": 60, "max_p_MPa": 20, "max_v_m_s": 1.0, "max_pv": 0.4, "source": "the maker's datasheet",
           "hardware": "8 mm flanged bushing"}
RATED = {"designation": "NN-12", "C_kN": 5.0, "C0_kN": 2.0, "limit_rpm": 10000, "source": "the maker's datasheet, page 2"}


class TestBearings(GateCase):
    gate = bearings

    def test_nothing_turns(self):
        self.passes(example_spec())

    def test_two_bearings_on_an_arm_pass(self):
        r = self.passes(arm_spec())
        self.assertEqual(rules(r, "warning"), [])

    # ---- how many, and which one locates ----
    def test_one_bearing_wobbles(self):
        s = arm_spec(qty=1)
        del s["mechanical"]["bearings"][1]
        self.fails(s, "BRG-1")
        s["mechanical"]["bearings"][0]["why_not_two"] = "the motor's own bearings carry the other end"
        self.passes(s)

    def test_three_bearings_never_line_up(self):
        s = arm_spec(qty=3)
        s["mechanical"]["bearings"].append({**s["mechanical"]["bearings"][1], "id": "arm_mid"})
        self.fails(s, "BRG-1")

    def test_exactly_one_locates(self):
        self.fails(arm_spec(far={"role": "locating"}), "BRG-3")
        self.fails(arm_spec(near={"role": "floating"}), "BRG-3")
        self.fails(arm_spec(near={"role": "trapped"}), "BRG-3")
        self.passes(arm_spec(near={"role": "trapped"}, far={"role": "trapped"}))

    # ---- load, life and speed ----
    def test_life(self):
        r = self.fails(arm_spec(near={"radial_N": 1200, "rpm": 300}), "BRG-5")
        self.assertRegex(r.render(), r"\d+ h")
        self.passes(arm_spec(near={"radial_N": 500}))

    def test_standing_load(self):
        still = {"rpm": 0, "life_h": None}
        self.fails(arm_spec(near={"radial_N": 700, **still}, far=still), "BRG-5")
        self.passes(arm_spec(near={"radial_N": 700, "branded": True, **still}, far=still))  # its full rating counts

    def test_axial_load(self):
        self.fails(arm_spec(near={"axial_N": 300}), "BRG-5")

    def test_speed(self):
        fast = {"rpm": 30000, "radial_N": 10, "axial_N": 0, "life_h": 100}
        self.fails(arm_spec(near=fast, far=fast), "BRG-5")  # rubber seals halve a 608's 48 000

    def test_a_bearing_the_table_does_not_have(self):
        self.not_checked(arm_spec(near={"designation": "NN-12"}), "BRG-5")
        self.passes(arm_spec(near=RATED))
        self.fails(arm_spec(near={**RATED, "C0_kN": 0.1}), "BRG-5")
        self.not_checked(arm_spec(near={**RATED, "source": None}), "PROOF-4")

    # ---- bushings and thrust bearings ----
    def bushed(self, near=None, far=None):
        s = arm_spec(near={**BUSHING, **(near or {})}, far={**BUSHING, **(far or {})}, qty=2)
        item(s, B608)["item"] = BUSHING["hardware"]
        return s

    def test_bushings(self):
        self.passes(self.bushed())
        self.fails(self.bushed(near={"max_pv": 0.02}), "BRG-15")      # 0.0126 needs 2 x margin
        self.fails(self.bushed(near={"radial_N": 2000}), "BRG-15")    # 25 MPa
        self.fails(self.bushed(near={"rpm": 3000, "radial_N": 1}), "BRG-15")  # 1.26 m/s
        self.passes(self.bushed(near={"length_mm": 30}), warning="BRG-15")
        s = self.bushed(near={"axial_N": 20})  # its flange takes the push
        self.assertEqual(rules(self.passes(s), "warning"), [])
        s["mechanical"]["bearings"][0]["hardware"] = item(s, BUSHING["hardware"])["item"] = "8 mm sleeve bushing"
        s["mechanical"]["bearings"][1]["hardware"] = "8 mm sleeve bushing"
        self.passes(s, warning="BRG-15")
        self.not_checked(self.bushed(near={"max_pv": None}), "BRG-15")
        self.not_checked(self.bushed(near={"source": None}), "PROOF-4")

    def test_a_thrust_bearing_locates(self):
        s = arm_spec(near={"role": "floating", "axial_N": 0})
        s["mechanical"]["hardware"].append({"item": "8 x 16 x 5 thrust bearing", "qty": 1})
        push = {"id": "arm_push", "shaft": "arm", "kind": "thrust", "role": "locating", "axial_N": 200, "rpm": 300,
                "life_h": 3000, **RATED, "hardware": "8 x 16 x 5 thrust bearing"}
        s["mechanical"]["bearings"].append(push)
        self.passes(s)  # two radial bearings that float, and one that takes the push
        push["radial_N"] = 30
        self.fails(s, "BRG-5")
        push["radial_N"] = 0
        del push["C0_kN"]
        self.not_checked(s, "BRG-5")

    # ---- the hardware list ----
    def test_hardware_agrees(self):
        self.fails(arm_spec(qty=1), "SRC-1")
        self.fails(arm_spec(qty=4), "SRC-1")
        self.fails(arm_spec(near={"hardware": "608 bearing"}, far={"hardware": "608 bearing"}), "SRC-1")
        self.passes(arm_spec(near={"hardware": None}, far={"hardware": None}))  # found by its number

    def test_the_item_is_the_same_bearing(self):
        s = arm_spec()
        item(s, B608)["item"] = "625-2RS ball bearing"
        for b in s["mechanical"]["bearings"]:
            b["hardware"] = "625-2RS ball bearing"
        self.fails(s, "SRC-1")

    def test_a_bearing_nobody_recorded(self):
        s = arm_spec()
        s["mechanical"]["hardware"].append({"item": "625ZZ bearing", "qty": 2})
        self.fails(s, "MECH-16")

    def test_four_wheels_alike(self):
        s = arm_spec(near={"sets": 4}, far={"sets": 4}, qty=8)
        self.passes(s)
        del s["mechanical"]["bearings"][1]["sets"]
        self.fails(s, "MECH-16")

    def test_two_records_with_one_id(self):
        self.fails(arm_spec(far={"id": "arm_near"}), "MECH-16")

    # ---- not checked ----
    def test_no_bearings_field(self):
        s = example_spec()
        del s["mechanical"]["bearings"]
        self.not_checked(s, "MECH-16")

    def test_an_empty_list_with_bearings_in_the_hardware(self):
        s = example_spec()
        s["mechanical"]["hardware"].append({"item": "608ZZ bearing", "qty": 2})
        self.not_checked(s, "MECH-16")
        s["mechanical"]["hardware"][-1]["item"] = "LM8UU linear bearing"  # a slide: its own checks are in the skill
        self.passes(s)

    def test_loads_the_record_does_not_give(self):
        for field in ("radial_N", "axial_N", "rpm", "life_h"):
            with self.subTest(field=field):
                self.not_checked(arm_spec(near={field: None}), "BRG-5")


# --------------------------------------------------------------------------
# electronics_values
# --------------------------------------------------------------------------
LDO = {"id": "u2", "part": "AP2112K-3.3", "kind": "ldo", "rail": "3V3", "vin_min_V": 3.6, "vin_max_V": 4.2,
       "vin_abs_max_V": 6.5, "vout_V": 3.3, "dropout_V": 0.25, "i_avg_mA": 120, "i_max_mA": 600, "theta_ja_C_W": 184,
       "ambient_C": 40, "tj_max_C": 150}


def cell_spec(**over):
    """A custom board: one lithium cell, an AP2112K-3.3, an ESP32 and a sensor."""
    s = pcb_spec()
    s["architecture"] = {"power_budget": [
        {"rail": "VBAT", "source": "18650 cell with protection", "capacity_mA": 2000, "loads_mA": {"u2": {"peak": 360, "avg": 110}}},
        {"rail": "3V3", "source": "AP2112K-3.3 (u2)", "capacity_mA": 600,
         "loads_mA": {"esp32": {"peak": 350, "avg": 100}, "bme280": {"peak": 1, "avg": 0.1}}}]}
    s["electronics"] = {
        "mcu_part": "ESP32-WROOM-32E", "regulators": [{**LDO, **over}],
        "i2c_buses": [{"id": "main", "speed_kHz": 400, "vdd_V": 3.3, "capacitance_pF": 30, "pullups_ohm": [4700],
                       "sda": "I2C_SDA", "scl": "I2C_SCL", "devices": [{"ref": "U3", "address": "0x76"}]}]}
    for k in [k for k, v in over.items() if v is None]:
        del s["electronics"]["regulators"][0][k]
    return s


CHARGER = {"id": "u4", "part": "MCP73831T-2ACI/OT", "kind": "charger", "rail": "VBAT", "vin_min_V": 4.4,
           "vin_max_V": 5.5, "vin_abs_max_V": 7.0, "vout_V": 4.2, "dropout_V": 0.2, "cell_min_V": 2.7,
           "cell_mAh": 1000, "i_avg_mA": 150, "i_max_mA": 500, "theta_ja_C_W": 130, "ambient_C": 40, "tj_max_C": 125}
MODULE = {"theta_ja_C_W": None, "tj_max_C": None, "ambient_C": None, "id": "charger"}


def charging_spec(**over):
    """The same board, with a charger that fills its cell from USB."""
    s, amps = cell_spec(), over.get("i_avg_mA") or CHARGER["i_avg_mA"]
    s["architecture"]["power_budget"].append(
        {"rail": "VUSB", "source": "USB-C port, 1.5 A", "capacity_mA": 1500, "loads_mA": {"u4": {"peak": amps, "avg": amps}}})
    s["electronics"]["regulators"].append({k: v for k, v in {**CHARGER, **over}.items() if v is not None})
    return s


def charger_module(**over):
    """A bought charger board on the reference build's wiring: no thermal resistance to give."""
    s = example_spec()
    s["architecture"]["power_budget"].append({"rail": "VBAT", "source": "LiPo cell", "capacity_mA": 1000, "loads_mA": {}})
    s["wiring"]["modules"].append({"id": "charger", "name": "TP4056 charger module", "qty": 1, "pins": [
        {"name": "BAT+", "kind": "power_out", "v": 4.2}, {"name": "IN+", "kind": "power_in", "v_range": [4.5, 5.5]}]})
    s["electronics"]["regulators"] = [{k: v for k, v in {
        **CHARGER, **MODULE, "part": "TP4056 module", "vin_abs_max_V": 8, "cell_min_V": 2.8, "i_avg_mA": 1000, "i_max_mA": 1000,
        "cell_mAh": 2500, **over}.items() if v is not None}]
    return s


def pinned(signal, pin, direction="in", part=None, note=None):
    s = example_spec()
    s["interfaces"]["pin_map"][signal] = {"pin": pin, "dir": direction}
    if part:
        s["electronics"]["mcu_part"] = part
    if note:
        s["interfaces"]["pin_notes"][signal] = note
    return s


def bus_spec(**over):
    s = example_spec()
    s["electronics"]["i2c_buses"][0].update(over)
    for k in [k for k, v in over.items() if v is None]:
        del s["electronics"]["i2c_buses"][0][k]
    return s


class TestElectronicsValues(GateCase):
    gate = electronics_values

    def test_reference_build_and_a_custom_board_pass(self):
        self.assertEqual(rules(self.passes(example_spec()), "warning"), [])
        self.assertEqual(rules(self.passes(cell_spec()), "warning"), [])

    # ---- the MCU's pins ----
    def test_flash_and_memory_pins(self):
        self.fails(pinned("BUTTON", "GPIO6"), "ELEC-6")
        self.fails(pinned("BUTTON", "GPIO16"), "ELEC-6")  # a WROVER's memory
        self.passes(pinned("BUTTON", "GPIO16", part="ESP32-DevKitC-32E (ESP32-WROOM-32E module)"))

    def test_an_output_on_an_input_only_pin(self):
        self.fails(pinned("PUMP", "GPIO34", "out"), "ELEC-6")
        self.passes(pinned("BUTTON", "GPIO34"))

    def test_a_boot_pin_needs_its_reason(self):
        self.fails(pinned("PUMP", "GPIO12", "out"), "ELEC-6")
        self.passes(pinned("PUMP", "GPIO12", "out", note="the driver's own pull-down keeps it low at reset"))

    def test_a_pin_the_chip_does_not_have(self):
        self.fails(pinned("BUTTON", "GPIO24"), "ELEC-6")

    def test_pins_with_a_second_job_warn(self):
        self.passes(pinned("BUTTON", "GPIO3"), warning="MCU-2")  # the serial console

    def test_a_chip_without_a_table(self):
        s = pinned("PUMP", "PB3", "out", part="STM32G431KB")
        s["interfaces"]["pin_map"].update(I2C_SDA="PB7", I2C_SCL="PB6")
        self.not_checked(s, "ELEC-6")
        pins = s["electronics"]["mcu_pins"] = {"strapping": ["PB8"], "input_only": [], "reserved": ["PA13", "PA14"],
                                               "source": "the datasheet and its page"}
        self.passes(s)
        for field in ("reserved", "input_only", "strapping"):
            with self.subTest(field=field):
                pins[field].append("PB3")
                self.fails(s, "ELEC-6")
                pins[field].remove("PB3")
        pins["strapping"].append("PB3")
        s["interfaces"]["pin_notes"]["PUMP"] = "held low by the driver at reset"
        self.passes(s)

    def test_a_pin_named_another_way(self):
        self.passes(pinned("BUTTON", "IO25"))
        self.not_checked(pinned("BUTTON", "33A"), "ELEC-6")  # a pad's name, not a GPIO's
        s = pinned("STATUS", "expander:GPA0", "out")         # another chip's pin
        self.passes(s)

    # ---- regulators ----
    def test_dropout(self):
        self.fails(cell_spec(vin_min_V=3.4), "PSU-3")
        self.passes(cell_spec(vin_min_V=3.4, rail_min_V=3.0))

    def test_headroom_of_switching_regulators(self):
        buck = dict(kind="buck", efficiency=0.9, dropout_V=None)
        self.passes(cell_spec(**buck, vin_min_V=3.7))
        self.fails(cell_spec(**buck, vin_min_V=3.6), "PSU-3")         # 3.3 / 0.9 = 3.67 V
        self.fails(cell_spec(kind="boost", efficiency=0.9, dropout_V=None), "PSU-3")  # its input passes its output
        self.passes(cell_spec(kind="buck_boost", efficiency=0.9, dropout_V=None))

    def test_heat(self):
        r = self.fails(cell_spec(vin_max_V=12, vin_abs_max_V=18), "PROOF-2")
        self.assertIn("232 °C", r.render())  # 40 + 8.7 V x 0.12 A x 184
        self.fails(cell_spec(ambient_C=110), "PROOF-2")

    def test_rating_at_the_highest_input(self):
        self.fails(cell_spec(vin_abs_max_V=5.0), "PSU-13")

    def test_average_current(self):
        self.fails(cell_spec(i_avg_mA=450, theta_ja_C_W=40), "PROOF-2")  # over 70% of 600 mA

    def test_input_range_the_right_way_round(self):
        self.fails(cell_spec(vin_min_V=4.5), "ELEC-8")

    def test_regulator_and_power_budget_agree(self):
        self.fails(cell_spec(rail="3V3_RADIO"), "ELEC-2")
        s = cell_spec()
        s["architecture"]["power_budget"][1]["capacity_mA"] = 800  # its datasheet gives 600
        self.fails(s, "ELEC-2")
        self.fails(cell_spec(i_avg_mA=50), "PROOF-9")              # the budget's loads average 100
        self.fails(cell_spec(vout_V=3.0, rail_min_V=3.0), "ELEC-2")  # on a rail called 3V3

    def test_a_ready_made_buck_module(self):
        """A bought converter gives a current rating, not a thermal resistance. Its rating is what's judged."""
        s = example_spec()
        s["wiring"]["modules"].append({"id": "buck", "name": "MP1584 buck converter module", "qty": 1, "pins": [
            {"name": "VOUT", "kind": "power_out", "v": 5.0}, {"name": "VIN", "kind": "power_in", "v_range": [4.5, 28]}]})
        self.not_checked(s, "ELEC-8")  # a regulator the design adds, and doesn't list
        s["electronics"]["regulators"] = [{
            "id": "buck", "part": "MP1584 module", "kind": "buck", "rail": "5V_USB", "vin_min_V": 10.5, "vin_max_V": 12.6,
            "vin_abs_max_V": 28, "vout_V": 5.0, "i_avg_mA": 100, "i_max_mA": 1500, "efficiency": 0.88}]
        self.passes(s)
        s["electronics"]["regulators"][0]["i_avg_mA"] = 1200
        self.fails(s, "PROOF-2")

    def test_a_level_shifter_is_not_a_regulator(self):
        s = example_spec()
        s["wiring"]["modules"].append({"id": "shift", "name": "4-channel logic level converter", "qty": 1, "pins": [
            {"name": "HV", "kind": "power_in", "v_range": [3.0, 5.5]}, {"name": "OUT", "kind": "power_out", "v": 3.3}]})
        self.passes(s)

    def test_numbers_the_regulator_does_not_give(self):
        for field, rule in (("theta_ja_C_W", "PROOF-2"), ("tj_max_C", "PROOF-2"), ("i_avg_mA", "PROOF-2"),
                            ("dropout_V", "PSU-3"), ("vin_abs_max_V", "PSU-13"), ("i_max_mA", "PROOF-2"),
                            ("rail", "ELEC-8")):
            with self.subTest(field=field):
                self.assertIn(rule, rules(self.judge(cell_spec(**{field: None})), "unverified"))
                self.assertEqual(self.judge(cell_spec(**{field: None})).status, UNDECIDED)
        self.not_checked(cell_spec(kind="buck", vin_min_V=3.7, dropout_V=None), "PROOF-2")  # no efficiency

    def test_a_board_says_where_each_rail_comes_from(self):
        s = cell_spec()
        s["electronics"]["regulators"] = []
        self.not_checked(s, "ELEC-8")
        s["architecture"]["power_budget"][1]["source"] = "the ESP32 dev board's own regulator"
        self.passes(s)

    def asks_about(self, source, mode="custom_pcb", rail="3V3", mcu=None, regulators=()):
        """Does the gate ask for the regulator behind a rail with this source?"""
        s = example_spec()
        s["meta"]["workflow"]["electronics_mode"] = mode
        s["architecture"]["power_budget"] = [
            {"rail": rail, "source": source, "capacity_mA": 500, "loads_mA": {"mcu": {"peak": 300, "avg": 80}}},
            {"rail": "VBAT", "source": "18650 cell", "capacity_mA": 2000, "loads_mA": {}},
            {"rail": "5V", "source": "USB-C adapter", "capacity_mA": 2000, "loads_mA": {}}]
        s["electronics"]["regulators"] = list(regulators)
        if mcu:
            s["electronics"]["mcu_part"] = next(m for m in s["wiring"]["modules"] if m["id"] == "mcu")["name"] = mcu
        r = self.judge(s)
        return any(f.rule == "ELEC-8" and f.message.startswith(f"rail {rail} ") for f in r.findings)

    def test_a_rail_whose_source_names_its_regulator(self):
        """A battery or a USB plug in the text doesn't hide the regulator between it and the rail."""
        for source in ("LDO U2", "3.3 V LDO from the battery", "buck converter U3 from the 12 V jack",
                       "USB through a buck-boost", "TPS63020 from the battery", "U2 from the battery cell", "LM2596 module",
                       "a DC-DC module on the battery", "MT3608 module's output", "AMS1117 for the dev kit, from USB",
                       "LDO in the switched USB supply", "AMS1117 regulator for the ESP32", "from 5V", "", None):
            for mode in ("custom_pcb", "modules"):
                with self.subTest(source=source, mode=mode):
                    self.assertTrue(self.asks_about(source, mode))
        for source in ("the board's own LDO", "AP2112K LDO on the board, from USB 5 V", "ESP32 LDO"):
            with self.subTest(source=source):
                self.assertTrue(self.asks_about(source))              # the board is ours, and the LDO feeds the ESP32
                self.assertFalse(self.asks_about(source, "modules"))  # with modules, both are the MCU's bought board
        listing = "ESP32-S3 board with USB-C, battery charger and buck converter"  # none of these words mean the board
        for source in ("USB through an LDO", "battery through a 3.3 V LDO", "buck converter from 12 V"):
            with self.subTest(source=source, mcu=listing):
                self.assertTrue(self.asks_about(source, "modules", mcu=listing))

    def test_a_rail_nothing_of_ours_makes(self):
        for source in ("USB-C port, 1.5 A", "18650 cell with protection", "NCR18650B", "CR2032 coin cell", "2x AA alkaline",
                       "a 4S 5000 mAh pack, 45C (225 A)", "12 V 5 A adapter", "power bank", "VBAT through a P-FET",
                       "18650 through the FS8205 protection", "VBAT via a TPS22918 load switch"):
            for mode in ("custom_pcb", "modules"):
                with self.subTest(source=source, mode=mode):
                    self.assertFalse(self.asks_about(source, mode, rail="VSYS"))

    def test_a_bought_boards_own_regulator(self):
        """Its maker chose it. In modules mode the MCU's board is known by its name."""
        for source in ("the ESP32 dev board's own regulator", "DevKitC regulator", "3.3 V from the dev kit's LDO",
                       "LDO on the dev kit", "the XIAO module's regulator"):
            for mode in ("custom_pcb", "modules"):
                with self.subTest(source=source, mode=mode):
                    self.assertFalse(self.asks_about(source, mode))
        for source in ("XIAO ESP32C3 regulator", "the XIAO's 3V3 pin", "on-board regulator", "MCU board LDO",
                       "regulator on the XIAO"):
            with self.subTest(source=source):
                self.assertFalse(self.asks_about(source, "modules", mcu="Seeed Studio XIAO ESP32C3"))
        self.assertFalse(self.asks_about("nRF52840 Feather regulator", "modules", mcu="Adafruit Feather nRF52840"))

    def test_a_rail_from_a_recorded_charger(self):
        """A charger with a power path passes the cell or USB on to the rest of the design."""
        self.assertTrue(self.asks_about("BQ24074 OUT", rail="VSYS"))
        charger = {**CHARGER, "part": "BQ24074RGTR"}
        self.assertFalse(self.asks_about("BQ24074 OUT", rail="VSYS", regulators=[charger]))
        self.assertTrue(self.asks_about("TPS62840 buck after the BQ24074", regulators=[charger]))

    # ---- battery chargers ----
    def test_a_charger_on_a_board(self):
        r = self.passes(charging_spec())
        self.assertEqual(rules(r, "warning"), [])
        self.assertIn("95 °C", r.render())  # 40 + (5.5 - 2.7) V x 0.15 A x 130: an empty cell, not a full one

    def test_a_charger_is_not_what_its_cell_supplies(self):
        """The cell gives the rail its 2000 mA. The charger gives 150, and that's no fault."""
        s = charging_spec()
        self.assertGreater(s["architecture"]["power_budget"][0]["capacity_mA"], CHARGER["i_max_mA"])
        self.passes(s)
        self.fails(charging_spec(rail="VCELL"), "ELEC-2")  # a rail the budget doesn't have

    def test_a_linear_charger_is_a_heater(self):
        r = self.fails(charging_spec(i_avg_mA=500, cell_mAh=2000), "PROOF-2")
        self.assertIn("222 °C", r.render())
        self.assertIn("164 mA", r.render())   # what it may charge at here: 60 °C / 130 / 2.8 V
        self.passes(charging_spec(i_avg_mA=500, cell_mAh=2000, efficiency=0.9))  # a switching one: 0.23 W

    def test_the_cell_sets_the_charge_current(self):
        r = self.fails(charging_spec(cell_mAh=250), "PSU-14")
        self.assertIn("125 mA", r.render())
        self.passes(charging_spec(cell_mAh=250, cell_charge_max_mA=250))  # its datasheet allows 1 C
        self.fails(charging_spec(cell_mAh=2000, cell_charge_max_mA=100), "PSU-14")  # and another's less than half

    def test_a_charger_module_set_to_one_amp(self):
        self.assertEqual(rules(self.passes(charger_module()), "warning"), ["ELEC-2"])  # nothing says what USB gives it
        r = self.fails(charger_module(cell_mAh=500), "PSU-14")
        self.assertIn("250 mA", r.render())
        self.assertIn("2.7 W", self.passes(charger_module()).render())  # nobody gives its thermal resistance: say the heat

    def test_a_board_that_charges_and_boosts(self):
        """One ready-made board with two jobs has an entry for each, with its id. USB feeds the charger, not the boost."""
        s = charger_module()
        rails = s["architecture"]["power_budget"]
        rails[-1].update(capacity_mA=2000, loads_mA={"5V": {"peak": 1300, "avg": 200}})  # 5 V x 700 mA / (0.9 x 3 V)
        rails += [{"rail": "VUSB", "source": "USB-C adapter", "capacity_mA": 1500, "loads_mA": {"charger": {"peak": 1000, "avg": 1000}}},
                  {"rail": "5V", "source": "the same board", "capacity_mA": 1000, "loads_mA": {"servo": {"peak": 700, "avg": 100}}}]
        s["electronics"]["regulators"].append({
            "id": "charger", "part": "the same board", "kind": "boost", "rail": "5V", "vin_min_V": 3.0, "vin_max_V": 4.2,
            "vin_abs_max_V": 8, "vout_V": 5.0, "efficiency": 0.9, "i_avg_mA": 100, "i_max_mA": 1000})
        self.assertEqual(rules(self.passes(s), "warning"), [])
        rails[-3].update(capacity_mA=1500, loads_mA={"5V": {"peak": 700, "avg": 100}})  # what it gives, not what it draws
        self.assertIn("1296 mA from VBAT", self.fails(s, "ELEC-2").render())

    def test_the_charger_can_fill_the_cell(self):
        self.fails(charging_spec(vin_min_V=4.3), "PSU-3")
        self.fails(charging_spec(vin_min_V=4.1, dropout_V=None), "PSU-3")
        self.passes(charging_spec(vin_min_V=4.1, dropout_V=None, efficiency=0.9))  # a switching one may step up

    def test_a_chargers_ratings(self):
        self.fails(charging_spec(vin_abs_max_V=6.5), "PSU-13")                       # 5.5 V x 1.25 is 6.9
        self.fails(charging_spec(i_avg_mA=600, cell_mAh=2000, theta_ja_C_W=20), "PROOF-2")
        self.passes(charging_spec(i_avg_mA=500, cell_mAh=2000, theta_ja_C_W=30))     # it holds its own current: no 70%

    def test_numbers_the_charger_does_not_give(self):
        for field, rule in (("cell_mAh", "PSU-14"), ("cell_min_V", "PROOF-2"), ("theta_ja_C_W", "PROOF-2"),
                            ("i_avg_mA", "PSU-14"), ("i_max_mA", "PROOF-2"), ("tj_max_C", "PROOF-2"),
                            ("vin_abs_max_V", "PSU-13"), ("rail", "ELEC-8")):
            with self.subTest(field=field):
                self.not_checked(charging_spec(**{field: None}), rule)

    def test_a_charger_nobody_recorded(self):
        def battery(choice):
            s = cell_spec()
            s["architecture"]["blocks"] = [{"id": "power", "function": "One 18650 cell with protection", "choice": choice}]
            return s

        self.not_checked(battery("USB-C charger IC on the board"), "ELEC-8")
        self.passes(battery("charged off the board by an external balance charger"))
        s = battery("USB-C charger IC on the board")
        s["electronics"]["regulators"].append(CHARGER)
        self.passes(s)

    # ---- what a converter takes from the rail above ----
    def test_what_a_converter_draws_from_the_cell(self):
        """A boost at the end of the battery's charge draws far more than it gives: does the cell still have its margin?"""
        def boosted(counted, cell_mA=2000, key="boost"):
            s = cell_spec()
            s["architecture"]["power_budget"][0].update(
                capacity_mA=cell_mA, loads_mA={"u2": {"peak": 360, "avg": 110}, key: {"peak": counted, "avg": 100}})
            s["architecture"]["power_budget"].append(
                {"rail": "5V", "source": "boost converter (boost)", "capacity_mA": 1000, "loads_mA": {"pump": {"peak": 600, "avg": 100}}})
            s["electronics"]["regulators"].append({
                "id": "boost", "part": "a boost converter", "kind": "boost", "rail": "5V", "vin_min_V": 3.0, "vin_max_V": 4.2,
                "vin_abs_max_V": 6.0, "vout_V": 5.0, "efficiency": 0.88, "i_avg_mA": 100, "i_max_mA": 1000,
                "theta_ja_C_W": 120, "tj_max_C": 125})
            return s

        self.assertEqual(rules(self.passes(boosted(1140)), "warning"), [])  # 5 V x 600 mA / (0.88 x 3 V) = 1136 mA
        self.passes(boosted(600))                                           # miscounted, and the cell still has 30%
        r = self.fails(boosted(600, cell_mA=1500), "ELEC-2")                # 1136 + 360 = 1496 mA
        self.assertIn("1136 mA", r.render())
        self.fails(boosted(600, cell_mA=1500, key="5V"), "ELEC-2")          # named after the rail it feeds
        self.assertIn("ELEC-2", rules(self.passes(boosted(600, key="step-up")), "warning"))  # nobody can tell it's this one

    def test_a_linear_regulator_draws_what_it_gives(self):
        s = cell_spec()
        s["architecture"]["power_budget"][0].update(capacity_mA=400, loads_mA={"u2": {"peak": 100, "avg": 30}})
        self.assertIn("351 mA", self.fails(s, "ELEC-2").render())

    # ---- I2C ----
    def test_two_devices_on_one_address(self):
        s = bus_spec()
        s["electronics"]["i2c_buses"][0]["devices"][1]["address"] = "0x76"
        self.fails(s, "BUS-5")
        s = bus_spec()
        s["electronics"]["i2c_buses"][0]["devices"][1]["address"] = "0x03"  # reserved by the bus
        self.fails(s, "BUS-5")

    def test_devices_match_the_wiring(self):
        s = bus_spec()
        del s["electronics"]["i2c_buses"][0]["devices"][1]
        self.fails(s, "BUS-5")  # the display is on the bus and nobody checked its address
        s = bus_spec()
        s["electronics"]["i2c_buses"][0]["devices"].append({"ref": "clock", "address": "0x68"})
        self.fails(s, "BUS-5")

    def test_a_level_shifter_has_no_address(self):
        s = bus_spec()
        s["wiring"]["modules"].append({"id": "shift", "name": "I2C level shifter", "qty": 1,
                                       "pins": [{"name": "LV1", "kind": "io", "v": 3.3}]})
        s["wiring"]["connections"][0]["pins"].append("shift:LV1")
        self.passes(s)

    def test_pull_ups(self):
        self.fails(bus_spec(pullups_ohm=[1000, 1000]), "BUS-4")  # 500 ohm: more than a chip can pull down
        self.fails(bus_spec(speed_kHz=400), "BUS-4")             # 10 k is too weak at 400 kHz
        self.fails(bus_spec(pullups_ohm=[]), "BUS-4")
        self.fails(bus_spec(capacitance_pF=450, pullups_ohm=[2200]), "BUS-4")
        self.passes(bus_spec(speed_kHz=400, pullups_ohm=[10000, 10000]))

    def test_a_signal_the_pin_map_does_not_have(self):
        self.fails(bus_spec(sda="SDA0"), "ELEC-1")

    def test_numbers_the_bus_does_not_give(self):
        self.not_checked(bus_spec(pullups_ohm=None), "BUS-4")
        self.not_checked(bus_spec(capacitance_pF=None), "BUS-4")
        self.not_checked(bus_spec(speed_kHz=1000), "BUS-4")

    # ---- the statements ----
    def test_missing_fields(self):
        for field, rule in (("mcu_part", "ELEC-8"), ("regulators", "ELEC-8"), ("i2c_buses", "ELEC-8")):
            with self.subTest(field=field):
                s = example_spec()
                del s["electronics"][field]
                self.not_checked(s, rule)
        s = example_spec()
        del s["electronics"]
        self.assertEqual(rules(self.not_checked(s, "ELEC-8"), "unverified"), ["ELEC-8"] * 3)

    def test_i2c_signals_without_a_bus(self):
        s = example_spec()
        s["electronics"]["i2c_buses"] = []
        self.not_checked(s, "ELEC-8")
        s["interfaces"]["pin_map"] = {"SPI_SCLK": "GPIO18", "SPI_MOSI": "GPIO23"}  # SCLK isn't SCL
        self.passes(s)


if __name__ == "__main__":
    unittest.main()
