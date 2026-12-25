"""Tests for the Blueprint gates.

Each gate is run on a design that should pass, then on copies with one fault
planted, to prove the gate catches it. Run from the repo root:

    python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

import contextlib
import copy
import http.server
import io
import json
import re
import shutil
import socketserver
import tempfile
import threading
import unittest
from argparse import Namespace
from pathlib import Path

from gates import (board_interfaces, cnc_drawings, coverage, feasibility, module_listings, pin_map_match, power_budget,
                   requirements_testable, spec_schema, wiring_complete, wiring_pins)
from gates.schema import SchemaError, validate
from gates.common import FAIL, PASS, UNDECIDED, USAGE, GateResult, SpecError, load_spec, main
from gates.kicad import parse_sexpr

REPO = Path(__file__).resolve().parent.parent
EXAMPLE = REPO / "examples" / "esp32-sensor-node"
PCB = REPO / "tests" / "fixtures" / "pcb_project"


def example_spec() -> dict:
    return load_spec(EXAMPLE / "design" / "design_spec.json")


def pcb_spec() -> dict:
    return load_spec(PCB / "design" / "design_spec.json")


def run(gate, spec, project=EXAMPLE, **opts):
    return gate.run(spec, project, Namespace(**opts))


def rules(result, severity="error"):
    return [f.rule for f in result.findings if f.severity == severity]


def module(spec, mid):
    return next(m for m in spec["wiring"]["modules"] if m["id"] == mid)


def pin(spec, ref):
    mid, name = ref.split(":")
    return next(p for p in module(spec, mid)["pins"] if p["name"] == name)


class TestSpecSchema(unittest.TestCase):
    SCHEMA = json.loads((REPO / "spec" / "design_spec.schema.json").read_text())
    VALID = [REPO / "spec" / "design_spec.template.json", EXAMPLE / "design" / "design_spec.json",
             PCB / "design" / "design_spec.json"]

    def faults(self, spec):
        return [w for w, _ in validate(spec, self.SCHEMA)]

    def test_template_example_and_fixture_pass(self):
        for f in self.VALID:
            self.assertEqual(validate(json.loads(f.read_text()), self.SCHEMA), [], f.name)
        self.assertEqual(run(spec_schema, example_spec()).status, PASS)

    def test_unknown_workflow_fails(self):
        spec = example_spec()
        spec["meta"]["workflow"]["mechanical_process"] = "sla"
        self.assertEqual(self.faults(spec), ["meta.workflow.mechanical_process"])

    def test_typo_in_a_closed_section_fails(self):
        spec = example_spec()
        spec["interfaces"]["pinmap"] = spec["interfaces"].pop("pin_map")
        self.assertEqual(self.faults(spec), ["interfaces.pinmap"])

    def test_unknown_top_level_section_fails(self):
        spec = example_spec()
        spec["wirring"] = {}
        self.assertEqual(self.faults(spec), ["wirring"])

    def test_bad_pin_kind_fails_and_says_where(self):
        spec = example_spec()
        module(spec, "bme")["pins"][2]["kind"] = "gpio"
        self.assertEqual(self.faults(spec), ["wiring.modules[1].pins[2].kind"])

    def test_string_where_a_number_belongs_fails(self):
        spec = example_spec()
        spec["architecture"]["power_budget"][0]["capacity_mA"] = "500"
        self.assertEqual(self.faults(spec), ["architecture.power_budget[0].capacity_mA"])

    def test_bad_pin_reference_fails(self):
        spec = example_spec()
        spec["wiring"]["connections"][0]["pins"][1] = "bme SDA"
        self.assertEqual(self.faults(spec), ["wiring.connections[0].pins[1]"])

    def test_pin_map_accepts_both_forms(self):
        spec = example_spec()
        spec["interfaces"]["pin_map"]["LED"] = "GPIO5"
        spec["interfaces"]["pin_map"]["BTN"] = {"pin": "GPIO4", "dir": "in"}
        self.assertEqual(self.faults(spec), [])
        spec["interfaces"]["pin_map"]["BTN"]["dir"] = "input"
        self.assertEqual(self.faults(spec), ["interfaces.pin_map.BTN"])

    JOINT = {"id": "lid", "parts": ["case_top", "case_bottom"], "screw": "M3x8", "count": 4, "into": "heat_set_insert",
             "into_material": "PLA", "grip_mm": 2.5, "thread_length_mm": 5.7, "hole_depth_mm": 6.7,
             "edge_distance_mm": 4.0, "longest_span_mm": 80, "clamped_thickness_mm": 2.5, "gasket": False,
             "duty": "retention", "vibration": False, "located_by": "the lip", "hardware": ["M3x8 screw"]}
    BEARING = {"id": "arm_near", "shaft": "arm", "kind": "ball", "designation": "608-2RS", "role": "locating",
               "radial_N": 120, "axial_N": 5, "rpm": 300, "life_h": 3000, "branded": True, "sets": 4,
               "hardware": "608-2RS"}
    REGULATOR = {"id": "u2", "part": "AP2112K-3.3", "kind": "ldo", "rail": "3V3", "vin_min_V": 3.6, "vin_max_V": 4.2,
                 "vin_abs_max_V": 6.5, "vout_V": 3.3, "dropout_V": 0.25, "i_avg_mA": 120, "i_max_mA": 600,
                 "theta_ja_C_W": 184, "ambient_C": 40, "tj_max_C": 150}
    BUS = {"id": "main", "speed_kHz": 400, "vdd_V": 3.3, "capacitance_pF": 90, "pullups_ohm": [4700, 10000],
           "sda": "I2C_SDA", "scl": "I2C_SCL", "devices": [{"ref": "bme", "address": "0x76"}]}

    def test_a_joint_and_its_faults(self):
        self.check_records("mechanical", "joints", self.JOINT, [
            ("screw", "M3 x 8 mm", "screw"), ("screw", "1/4-20", "screw"), ("into", "wood", "into"),
            ("count", 0, "count"), ("count", 2.5, "count"), ("duty", "holds", "duty"), ("locking", "split washer", "locking"),
            ("grip_mm", "2.5", "grip_mm"), ("hole_depth_mm", 0, "hole_depth_mm"), ("edge_mm", 4, "edge_mm"),
            ("vibration", "no", "vibration"), ("proof", "MECH-1", "proof")], missing="grip_mm")

    def test_a_bearing_and_its_faults(self):
        self.check_records("mechanical", "bearings", self.BEARING, [
            ("kind", "roller", "kind"), ("role", "fixed", "role"), ("rpm", -1, "rpm"), ("radial_N", "40", "radial_N"),
            ("sets", 0, "sets"),
            ("load_N", 40, "load_N")], missing="shaft")

    def test_what_turns_and_its_faults(self):
        self.check_records("mechanical", "turning", {
            "id": "platter", "motion": "turns", "axis": {"dir": "z", "at": [0, 0]}, "parts": ["platter", "screw_platter_*"],
            "touches": ["spindle"], "shift_mm": 2.16, "source": "P-MECH-26: the sags, the tilt and the play"}, [
            ("motion", "slides", "motion"), ("axis", {"dir": "up", "at": [0, 0]}, "axis.dir"),
            ("axis", {"dir": "z", "at": [0]}, "axis.at"), ("parts", [], "parts"), ("shift_mm", -1, "shift_mm"),
            ("shift", 2, "shift")], missing="shift_mm")
        spec = example_spec()
        spec["mechanical"]["cables"] = [4]
        self.assertEqual(self.faults(spec), ["mechanical.cables[0]"])

    def test_a_regulator_and_its_faults(self):
        self.check_records("electronics", "regulators", self.REGULATOR, [
            ("kind", "linear", "kind"), ("vin_max_V", "5", "vin_max_V"), ("efficiency", 90, "efficiency"),
            ("theta_ja", 184, "theta_ja")], missing="kind")
        charger = {**self.REGULATOR, "kind": "charger", "cell_mAh": 2000, "cell_min_V": 2.7, "cell_charge_max_mA": 1000}
        self.check_records("electronics", "regulators", charger, [
            ("cell_mAh", 0, "cell_mAh"), ("cell_min_V", "2.7", "cell_min_V"), ("cell_charge_max_mA", -1, "cell_charge_max_mA")],
            missing="kind")

    def test_an_i2c_bus_and_its_faults(self):
        self.check_records("electronics", "i2c_buses", self.BUS, [
            ("speed_kHz", 0, "speed_kHz"), ("pullups_ohm", [0], "pullups_ohm[0]"),
            ("devices", [{"ref": "bme", "address": "76"}], "devices[0].address"),
            ("devices", [{"ref": "bme"}], "devices[0]")], missing="devices")

    def test_mcu_part_and_pins(self):
        spec = example_spec()
        spec["electronics"] = {**(spec.get("electronics") or {}), "mcu_part": "STM32G431KB",
                               "mcu_pins": {"strapping": ["PB8"], "input_only": [], "reserved": ["PA13"],
                                            "source": "datasheet, page 60"}}
        self.assertEqual(self.faults(spec), [])
        spec["electronics"]["mcu_pins"]["boot"] = ["PB8"]
        del spec["electronics"]["mcu_pins"]["source"]
        self.assertEqual(self.faults(spec), ["electronics.mcu_pins", "electronics.mcu_pins.boot"])

    def check_records(self, section, field, good, bad, missing):
        """`good` passes; each (key, value, fault path) breaks it at that path; so does leaving `missing` out."""
        def faults(record):
            spec = example_spec()
            spec.setdefault(section, {})[field] = [record]
            return self.faults(spec)

        where = f"{section}.{field}[0]."
        self.assertEqual(faults(good), [])
        for key, value, path in bad:
            with self.subTest(key=key, value=value):
                self.assertEqual(faults({**good, key: value}), [where + path])
        self.assertEqual(faults({k: v for k, v in good.items() if k != missing}), [where[:-1]])

    def test_bool_is_not_a_number(self):
        spec = example_spec()
        spec["wiring"]["modules"][0]["qty"] = True
        self.assertEqual(self.faults(spec), ["wiring.modules[0].qty"])

    def test_gate_reports_errors_with_rule(self):
        spec = example_spec()
        spec["meta"]["workflow"]["electronics_mode"] = "breadboard"
        result = run(spec_schema, spec)
        self.assertEqual(result.status, FAIL)
        self.assertEqual(rules(result), ["SPEC"])

    def test_unsupported_keyword_raises(self):
        with self.assertRaises(SchemaError):
            validate("x", {"format": "uri"})

    def test_matches_jsonschema(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema not installed")
        jsonschema.Draft202012Validator.check_schema(self.SCHEMA)
        checker = jsonschema.Draft202012Validator(self.SCHEMA)
        bad = example_spec()
        bad["meta"]["workflow"]["mechanical_process"] = "sla"
        bad["wiring"]["modules"][1]["pins"][0]["kind"] = "gpio"
        bad["wiring"]["harness"][0]["awg"] = 5
        bad["interfaces"]["pin_map"]["X"] = {"pin": "GPIO1", "dir": "sideways"}
        bad["requirements"]["functional"][0]["id"] = "req-1"
        for spec in [json.loads(f.read_text()) for f in self.VALID] + [bad]:
            ours = sorted({w for w, _ in validate(spec, self.SCHEMA)})
            theirs = sorted({".".join(str(p) for p in e.absolute_path) or "(root)" for e in checker.iter_errors(spec)})
            theirs = sorted({re.sub(r"\.(\d+)", r"[\1]", t) for t in theirs})
            self.assertEqual(ours, theirs)


class TestRequirements(unittest.TestCase):
    def test_example_passes(self):
        self.assertEqual(run(requirements_testable, example_spec()).status, PASS)

    def test_missing_verify_by_fails(self):
        s = example_spec()
        s["requirements"]["functional"][0]["verify_by"] = ""
        self.assertEqual(run(requirements_testable, s).status, FAIL)

    def test_unknown_workflow_fails(self):
        s = example_spec()
        s["meta"]["workflow"]["mechanical_process"] = "laser"
        self.assertIn("R15", rules(run(requirements_testable, s)))

    def test_assumption_without_reason_fails(self):
        s = example_spec()
        s["assumptions"][0]["reason"] = ""
        self.assertIn("R2", rules(run(requirements_testable, s)))

    def test_duplicate_id_fails(self):
        s = example_spec()
        s["requirements"]["functional"][1]["id"] = "F1"
        self.assertEqual(run(requirements_testable, s).status, FAIL)


class TestMisshapenSpec(unittest.TestCase):
    """A field of the wrong shape breaks a gate's reading, so the gate names the field and never prints a traceback."""

    def call(self, gate, spec, *flags):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "design_spec.json"
            f.write_text(json.dumps(spec))
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = main(gate, "feasibility", "doc", argv=["--spec", str(f), *flags])
        return code, out.getvalue(), err.getvalue()

    def test_it_names_the_field(self):
        spec = example_spec()
        spec["architecture"]["cost_inr"] = [900, 1600]
        code, out, err = self.call(feasibility.run, spec)
        self.assertEqual((code, out), (USAGE, ""))
        self.assertIn("architecture.cost_inr", err)
        self.assertIn("USAGE ERROR", err)
        self.assertNotIn("Traceback", err)
        code, out, _ = self.call(feasibility.run, spec, "--json")
        self.assertEqual((code, json.loads(out)["status"]), (USAGE, USAGE))
        self.assertIn("architecture.cost_inr", json.loads(out)["error"])

    def test_a_generator_names_it_too(self):
        from generators import wiring_docs
        from generators.common import main as generator_main
        spec = example_spec()
        spec["wiring"]["harness"] = "mcu:GPIO21 to bme:SDA"
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "design_spec.json"
            f.write_text(json.dumps(spec))
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code = generator_main(wiring_docs.generate, "wiring_docs", "doc", ["--spec", str(f)])
        self.assertEqual(code, USAGE)
        self.assertIn("wiring.harness", err.getvalue())

    def test_a_gates_own_bug_still_shows(self):
        def buggy(spec, project, args) -> GateResult:
            return spec["no such key"]
        with self.assertRaises(KeyError):
            self.call(buggy, example_spec())


class TestCoverage(unittest.TestCase):
    def test_example_passes(self):
        self.assertEqual(run(coverage, example_spec()).status, PASS)

    def test_uncovered_requirement_fails(self):
        s = example_spec()
        for b in s["architecture"]["blocks"]:
            b["covers"] = [c for c in b["covers"] if c != "F3"]
        r = run(coverage, s)
        self.assertEqual(r.status, FAIL)
        self.assertTrue(any("F3" in f.message for f in r.findings))

    def test_unknown_requirement_fails(self):
        s = example_spec()
        s["architecture"]["blocks"][0]["covers"].append("F99")
        self.assertEqual(run(coverage, s).status, FAIL)


class TestPowerBudget(unittest.TestCase):
    def test_example_passes(self):
        self.assertEqual(run(power_budget, example_spec()).status, PASS)

    def test_low_margin_fails(self):
        s = example_spec()
        s["architecture"]["power_budget"][1]["capacity_mA"] = 400  # 371 mA peak needs 483 mA
        self.assertIn("ELEC-2", rules(run(power_budget, s)))

    def test_custom_margin(self):
        s = example_spec()
        self.assertEqual(run(power_budget, s, min_margin=50).status, FAIL)

    def test_missing_capacity_is_not_checked(self):
        s = example_spec()
        del s["architecture"]["power_budget"][0]["capacity_mA"]
        self.assertEqual(run(power_budget, s).status, UNDECIDED)

    def test_stale_margin_warns(self):
        s = example_spec()
        s["architecture"]["power_budget"][1]["margin_pct"] = 80
        r = run(power_budget, s)
        self.assertEqual(r.status, PASS)
        self.assertIn("ELEC-2", rules(r, "warning"))


class TestWiringPins(unittest.TestCase):
    def test_example_passes(self):
        self.assertEqual(run(wiring_pins, example_spec()).status, PASS)

    def test_five_volt_into_three_volt_fails(self):
        s = example_spec()
        pin(s, "bme:SDA").update(v=5.0, max_v=5.5)  # a 5 V sensor on the 3.3 V MCU's bus
        r = run(wiring_pins, s)
        self.assertEqual(r.status, FAIL)
        self.assertIn("ELEC-3", rules(r))

    def test_three_volt_into_five_volt_input_warns(self):
        s = example_spec()
        pin(s, "oled:SCL").update(kind="input", v=5.0, max_v=5.5)
        r = run(wiring_pins, s)
        self.assertIn("ELEC-3", rules(r, "warning"))

    def test_pin_used_twice_fails(self):
        s = example_spec()
        s["interfaces"]["pin_map"]["I2C_SCL"] = "GPIO21"
        self.assertIn("ELEC-1", rules(run(wiring_pins, s)))

    def test_strapping_pin_needs_a_reason(self):
        s = example_spec()
        s["interfaces"]["pin_map"]["BUTTON"] = {"pin": "GPIO0", "dir": "in"}
        s["wiring"]["connections"].append({"signal": "BUTTON", "pins": ["mcu:GPIO0", "mcu:GND"]})
        # GND is its own net, so use a dedicated button module instead
        s["wiring"]["connections"].pop()
        s["wiring"]["modules"].append({"id": "btn", "name": "button", "pins": [{"name": "OUT", "kind": "output", "v": 3.3}]})
        s["wiring"]["connections"].append({"signal": "BUTTON", "pins": ["mcu:GPIO0", "btn:OUT"]})
        self.assertIn("ELEC-6", rules(run(wiring_pins, s)))
        s["interfaces"]["pin_notes"]["BUTTON"] = "Button is open at reset; GPIO0 is pulled up on the DevKitC"
        r = run(wiring_pins, s)
        self.assertEqual(r.status, PASS)
        self.assertIn("ELEC-6", rules(r, "warning"))

    def test_output_on_input_only_pin_fails(self):
        s = example_spec()
        s["interfaces"]["pin_map"]["I2C_SCL"] = {"pin": "GPIO34", "dir": "out"}
        s["wiring"]["connections"][1]["pins"][0] = "mcu:GPIO34"
        self.assertIn("ELEC-6", rules(run(wiring_pins, s)))

    def test_ground_shorted_to_power_fails(self):
        s = example_spec()
        s["wiring"]["connections"][3]["pins"].append("mcu:5V")
        self.assertIn("MOD-4", rules(run(wiring_pins, s)))

    def test_supply_out_of_range_fails(self):
        s = example_spec()
        module(s, "oled")["supply_v"] = [4.5, 5.5]  # a 5 V-only display on the 3.3 V rail
        self.assertIn("MOD-4", rules(run(wiring_pins, s)))

    def test_ungrounded_module_fails(self):
        s = example_spec()
        s["wiring"]["connections"][3]["pins"].remove("oled:GND")
        self.assertIn("MOD-7", rules(run(wiring_pins, s)))

    def test_pin_on_two_nets_fails(self):
        s = example_spec()
        s["wiring"]["connections"][1]["pins"].append("bme:SDA")
        self.assertIn("ELEC-1", rules(run(wiring_pins, s)))

    def test_unknown_pin_fails(self):
        s = example_spec()
        s["wiring"]["connections"][0]["pins"].append("oled:SDA2")
        self.assertEqual(run(wiring_pins, s).status, FAIL)


class TestWiringComplete(unittest.TestCase):
    def test_example_passes(self):
        self.assertEqual(run(wiring_complete, example_spec()).status, PASS)

    def test_missing_wire_fails(self):
        s = example_spec()
        s["wiring"]["harness"] = [w for w in s["wiring"]["harness"] if w["to"] != "oled:SDA"]
        self.assertIn("MOD-8", rules(run(wiring_complete, s)))

    def test_short_between_nets_fails(self):
        s = example_spec()
        s["wiring"]["harness"].append({"from": "bme:SDA", "to": "bme:SCL", "awg": 26, "current_mA": 1,
                                       "connector": "Dupont", "length_mm": 10})
        r = run(wiring_complete, s)
        self.assertTrue(any("short" in f.message for f in r.findings))

    def test_over_current_fails(self):
        s = example_spec()
        s["wiring"]["harness"][4].update(awg=28, current_mA=300)
        self.assertIn("MOD-6", rules(run(wiring_complete, s)))

    def test_custom_gauge_table(self):
        s = example_spec()
        s["wiring"]["harness"][4].update(awg=28, current_mA=300)
        s["wiring"]["gauge_table_mA"] = {"26": 500, "28": 400}
        self.assertEqual(run(wiring_complete, s).status, PASS)

    def test_power_wire_without_current_is_not_checked(self):
        s = example_spec()
        del s["wiring"]["harness"][4]["current_mA"]
        self.assertEqual(run(wiring_complete, s).status, UNDECIDED)

    def test_stray_wire_fails(self):
        s = example_spec()
        s["wiring"]["harness"].append({"from": "mcu:GPIO0", "to": "bme:SDA", "awg": 26, "current_mA": 1,
                                       "connector": "Dupont", "length_mm": 10})
        self.assertEqual(run(wiring_complete, s).status, FAIL)

    # the reference harness: wires 4 and 5 carry 3.3 V to the sensor and on to the display, 6 and 7 bring it back
    def harness(self, **wires):
        s = example_spec()
        for key, change in wires.items():
            s["wiring"]["harness"][int(key[1:])].update(change)
        return s

    def test_a_long_thin_supply_wire_fails(self):
        r = run(wiring_complete, self.harness(w4=dict(length_mm=3000, current_mA=200)))  # 80 mV of 3.3 V: 2.4%
        self.assertEqual(sorted(set(rules(r))), ["WIRE-2"])
        self.assertIn("24 AWG", r.render())  # says which gauge would do
        self.assertEqual(run(wiring_complete, self.harness(w4=dict(length_mm=3000, current_mA=200, awg=22))).status, PASS)

    def test_the_way_back_counts(self):
        r = run(wiring_complete, self.harness(w6=dict(length_mm=3000, current_mA=200)))
        self.assertEqual(sorted(set(rules(r))), ["WIRE-2"])
        half = dict(length_mm=1500, current_mA=200)  # 1.2% each way
        self.assertEqual(run(wiring_complete, self.harness(w4=half)).status, PASS)
        self.assertEqual(run(wiring_complete, self.harness(w4=half, w6=half)).status, FAIL)

    def test_a_load_down_the_chain_loses_the_most(self):
        half = dict(length_mm=1500, current_mA=200)
        r = run(wiring_complete, self.harness(w4=half, w5=half))
        self.assertEqual([f.message.split()[0] for f in r.findings if f.rule == "WIRE-2"], ["oled:VCC"])

    def test_a_ground_it_cannot_follow_counts_twice(self):
        s = self.harness(w5=dict(length_mm=1500, current_mA=200))
        module(s, "oled")["pins"] = [p for p in module(s, "oled")["pins"] if p["name"] != "GND"]
        s["wiring"]["harness"].pop(7)
        s["wiring"]["connections"][3]["pins"].remove("oled:GND")
        self.assertIn("WIRE-2", rules(run(wiring_complete, s)))

    def test_what_a_voltage_drop_needs(self):
        for i in (4, 6):  # the supply's wire, and the ground's
            s = self.harness()
            del s["wiring"]["harness"][i]["length_mm"]
            r = run(wiring_complete, s)
            self.assertEqual((r.status, rules(r, "unverified")), (UNDECIDED, ["WIRE-2"]))
        s = self.harness()
        del pin(s, "mcu:3V3")["v"]
        self.assertEqual(rules(run(wiring_complete, s), "unverified"), ["WIRE-2"])
        s = self.harness()
        del s["wiring"]["harness"][0]["length_mm"]  # a signal wire: a reminder, not a fault
        self.assertEqual(run(wiring_complete, s).status, PASS)

    def test_connector_over_its_rating(self):
        r = run(wiring_complete, self.harness(w4=dict(awg=22, current_mA=600)))  # a Dupont contact takes 500
        self.assertEqual(rules(r), ["WIRE-3"])
        self.assertIn("JST-XH", r.render())  # the first that takes the current and the wire

    def test_wire_too_thick_for_its_crimp(self):
        self.assertEqual(rules(run(wiring_complete, self.harness(w4=dict(awg=22, connector="JST-PH")))), ["WIRE-3"])

    def test_wires_thicker_than_22_awg(self):
        motor = dict(awg=16, current_mA=8000, connector="XT30")
        self.assertEqual(run(wiring_complete, self.harness(w4=motor)).status, PASS)
        self.assertIn("MOD-6", rules(run(wiring_complete, self.harness(w4={**motor, "current_mA": 9000}))))

    def test_two_plugs_on_one_pin(self):
        s = self.harness()
        del s["wiring"]["harness"][1]["from_end"]  # the display's SDA wire, soldered to the sensor's pin, gets a plug
        r = run(wiring_complete, s)
        self.assertEqual(rules(r), ["WIRE-13"])
        self.assertIn("bme:SDA", r.render())
        for how in ("soldered", "splice", "lever connector"):
            s["wiring"]["harness"][1]["from_end"] = how
            self.assertEqual(run(wiring_complete, s).status, PASS, how)

    def test_a_board_with_several_pins_of_one_name(self):
        s = self.harness()
        s["wiring"]["harness"][7].update({"from": "mcu:GND", "to": "oled:GND"})  # the display's ground goes to the MCU as well
        del s["wiring"]["harness"][7]["from_end"]
        r = run(wiring_complete, s)
        self.assertEqual(rules(r), ["WIRE-13"])
        self.assertIn("count", r.render())  # how to say the board has more than one
        pin(s, "mcu:GND")["count"] = 3
        self.assertEqual(run(wiring_complete, s).status, PASS)

    def test_wires_under_a_screw_or_solder_may_share(self):
        s = example_spec()
        for w in s["wiring"]["harness"]:
            w.pop("from_end", None)
            w["connector"] = "screw terminal"
        self.assertEqual(run(wiring_complete, s).status, PASS)

    # a load with no supply pin of its own takes all its current through what looks like a signal wire
    def with_load(self, name="5 V mini pump", volts=5.0, supply=False, source="drv:OUT", **wire):
        s = example_spec()
        s["wiring"]["modules"] += [
            {"id": "drv", "name": "DRV8833 board", "pins": [{"name": "OUT", "kind": "output", "v": volts}]},
            {"id": "load", "name": name, "pins": [{"name": "IN", "kind": "input", "v": volts},
                                                  *([{"name": "V+", "kind": "power_in"}, {"name": "GND", "kind": "gnd"}]
                                                    if supply else [])]}]
        s["wiring"]["connections"].append({"signal": "DRIVE", "pins": [source, "load:IN"]})
        s["wiring"]["harness"].append({"from": source, "to": "load:IN", "signal": "DRIVE", "awg": 26, "connector": "JST-XH",
                                       "length_mm": 100, **wire})
        return s

    def test_a_motors_wire_says_what_it_carries(self):
        for name in ("5 V mini pump", "NEMA 17 stepper motor", "8 ohm speaker", "Cooling fan, 40 mm", "PTC heater"):
            r = run(wiring_complete, self.with_load(name))
            self.assertEqual((r.status, rules(r, "unverified")), (UNDECIDED, ["MOD-6"]), name)
        self.assertEqual(run(wiring_complete, self.with_load(current_mA=400)).status, PASS)
        r = run(wiring_complete, self.with_load(current_mA=1200, awg=28))
        self.assertIn("MOD-6", rules(r))

    def test_a_load_switched_in_its_ground_wire(self):
        """Its + is a supply pin, but it has no ground pin: all its current comes back through the wire to the switch."""
        for current, status in ((None, UNDECIDED), (400, PASS)):
            s = self.with_load(**({"current_mA": current} if current else {}))
            module(s, "load")["pins"].append({"name": "+", "kind": "power_in"})
            self.assertEqual(run(wiring_complete, s).status, status)

    def test_so_does_any_wire_over_logic_voltage(self):
        self.assertEqual(rules(run(wiring_complete, self.with_load("Thing", volts=12.0)), "unverified"), ["MOD-6"])
        self.assertEqual(run(wiring_complete, self.with_load("Thing", volts=5.0)).status, PASS)

    def test_a_signal_to_a_load_is_still_a_signal(self):
        self.assertEqual(run(wiring_complete, self.with_load("SG90 servo", supply=True)).status, PASS)  # it has its own V+
        s = self.with_load("Buzzer", volts=3.3, source="mcu:GPIO25")  # what a pin can give is another gate's job
        module(s, "mcu")["pins"].append({"name": "GPIO25", "kind": "io", "v": 3.3})
        self.assertEqual(run(wiring_complete, s).status, PASS)

    def test_a_net_in_pieces_names_them(self):
        s = example_spec()
        s["wiring"]["harness"] = [w for w in s["wiring"]["harness"] if w["to"] != "oled:SDA"]
        s["wiring"]["modules"].append({"id": "rtc", "name": "Clock", "pins": [{"name": "SDA", "kind": "io", "v": 3.3}]})
        next(c for c in s["wiring"]["connections"] if c["signal"] == "I2C_SDA")["pins"].append("rtc:SDA")
        s["wiring"]["harness"].append({"from": "oled:SDA", "to": "rtc:SDA", "awg": 26, "current_mA": 1, "connector": "Dupont",
                                       "length_mm": 50})
        text = run(wiring_complete, s).render()
        self.assertIn("2 separate pieces", text)
        self.assertIn("mcu:GPIO21 + bme:SDA", text)
        self.assertIn("oled:SDA + rtc:SDA", text)

    def with_buck(self, name="MP1584EN buck module", ground="GND"):
        """The display's ground comes from a buck converter's output side, and the MCU's goes to its input side."""
        s = example_spec()
        s["wiring"]["modules"].append({"id": "buck", "name": name, "pins": [{"name": "IN-", "kind": "gnd"},
                                                                             {"name": "OUT-", "kind": "gnd"}]})
        nets = {c["signal"]: c["pins"] for c in s["wiring"]["connections"]}
        nets["GND"].append("buck:IN-")
        if ground in nets:
            nets[ground].append("buck:OUT-")
        else:
            nets["GND"].remove("oled:GND")
            s["wiring"]["connections"].append({"signal": ground, "pins": ["buck:OUT-", "oled:GND"]})
        plug = {"awg": 26, "current_mA": 20, "length_mm": 80, "connector": "soldered"}
        s["wiring"]["harness"] = [w for w in s["wiring"]["harness"] if w["to"] != "oled:GND"]
        s["wiring"]["harness"] += [{"from": "bme:GND", "to": "buck:IN-", **plug}, {"from": "buck:OUT-", "to": "oled:GND", **plug}]
        return s

    def test_a_modules_grounds_meet_on_its_board(self):
        self.assertEqual(run(wiring_complete, self.with_buck()).status, PASS)
        self.assertEqual(run(wiring_complete, self.with_buck("Non-isolated buck module")).status, PASS)
        r = run(wiring_complete, self.with_buck("Isolated DC-DC module"))
        self.assertEqual(rules(r), ["MOD-8"])
        self.assertIn("oled:GND + buck:OUT-", r.render())

    def test_two_ground_nets_that_meet_on_a_board_are_no_short(self):
        self.assertEqual(run(wiring_complete, self.with_buck(ground="PGND")).status, PASS)

    def test_a_connector_with_no_rating_here(self):
        r = run(wiring_complete, self.harness(w4=dict(awg=22, current_mA=1500, connector="Molex SL")))
        self.assertEqual((r.status, rules(r, "warning")), (PASS, ["WIRE-3"]))
        r = run(wiring_complete, self.harness(w4=dict(awg=22, current_mA=1500, connector="soldered")))
        self.assertEqual((r.status, rules(r, "warning")), (PASS, []))


class _Handler(http.server.BaseHTTPRequestHandler):
    def _reply(self):
        code = {"/ok": 200, "/gone": 404, "/blocked": 403}.get(self.path.split("#")[0], 404)
        self.send_response(code)
        self.end_headers()

    do_HEAD = do_GET = _reply

    def log_message(self, *a):
        pass


class _Server(http.server.ThreadingHTTPServer):
    def server_bind(self):
        # skip HTTPServer's reverse-DNS lookup of its own address, which can take
        # tens of seconds on some machines
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


class TestModuleListings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = _Server(("127.0.0.1", 0), _Handler)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def spec_with(self, path):
        s = example_spec()
        for m in s["wiring"]["modules"]:
            m["url"] = m["pinout_url"] = self.base + path
            m.update(stock=10, checked_at="2026-12-22")  # as a live lookup would record it
        return s

    def test_live_links_pass(self):
        self.assertEqual(run(module_listings, self.spec_with("/ok")).status, PASS)

    def test_dead_link_fails(self):
        self.assertEqual(run(module_listings, self.spec_with("/gone")).status, FAIL)

    def test_blocked_link_is_not_checked(self):
        self.assertEqual(run(module_listings, self.spec_with("/blocked")).status, UNDECIDED)

    def test_offline_is_not_checked(self):
        self.assertEqual(run(module_listings, self.spec_with("/ok"), offline=True).status, UNDECIDED)

    def test_low_stock_fails(self):
        s = self.spec_with("/ok")
        module(s, "bme").update(stock=0)
        self.assertIn("ELEC-4", rules(run(module_listings, s)))


class TestPinMapMatch(unittest.TestCase):
    def test_fixture_passes(self):
        self.assertEqual(run(pin_map_match, pcb_spec(), PCB).status, PASS)

    def test_swapped_pin_fails_and_says_where(self):
        s = pcb_spec()
        s["interfaces"]["pin_map"]["I2C_SDA"] = "GPIO22"
        r = run(pin_map_match, s, PCB)
        self.assertEqual(r.status, FAIL)
        self.assertTrue(any("I2C_SCL" in f.message for f in r.findings))

    def test_missing_net_fails(self):
        s = pcb_spec()
        s["interfaces"]["pin_map"]["LED"] = "GPIO5"
        self.assertEqual(run(pin_map_match, s, PCB).status, FAIL)

    def test_pin_number_matches(self):
        s = pcb_spec()
        s["interfaces"]["pin_map"]["I2C_SDA"] = "33"
        self.assertEqual(run(pin_map_match, s, PCB).status, PASS)

    def xml_netlist(self, edit=lambda text: text):
        """A project whose netlist is KiCad's XML, which is what KiCAD-MCP-Server's export_netlist writes."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        kicad = Path(folder.name) / "pcb" / "kicad"
        kicad.mkdir(parents=True)
        (kicad / "board.net").write_text(edit("""<?xml version="1.0" encoding="UTF-8"?>
<export version="E">
  <design><source>board.kicad_sch</source><tool>Eeschema 10.0.9</tool></design>
  <components><comp ref="U1"><value>ESP32-WROOM-32E</value></comp></components>
  <nets>
    <net code="1" name="/I2C_SDA" class="Default">
      <node ref="U1" pin="33" pinfunction="IO21" pintype="bidirectional"/>
      <node ref="J2" pin="3" pintype="passive"/>
    </net>
    <net code="2" name="/I2C_SCL" class="Default">
      <node ref="U1" pin="36" pinfunction="IO22" pintype="bidirectional"/>
    </net>
  </nets>
</export>
"""))
        return Path(folder.name)

    def test_xml_netlist_is_read(self):
        r = run(pin_map_match, pcb_spec(), self.xml_netlist())
        self.assertEqual((r.status, r.checked), (PASS, 2), r.findings)

    def test_swapped_pin_in_an_xml_netlist_fails(self):
        swap = lambda text: text.replace("I2C_SDA", "x").replace("I2C_SCL", "I2C_SDA").replace('"/x"', '"/I2C_SCL"')
        r = run(pin_map_match, pcb_spec(), self.xml_netlist(swap))
        self.assertEqual((r.status, rules(r)), (FAIL, ["ELEC-1", "ELEC-1"]))

    def test_pin_numbers_glued_to_the_names_are_taken_off(self):
        """KiCad 10 writes pin 33, IO21, as 'IO21_33' in both of its formats."""
        glue = lambda text: text.replace('"IO21"', '"IO21_33"').replace('"IO22"', '"IO22_36"')
        self.assertEqual(run(pin_map_match, pcb_spec(), self.xml_netlist(glue)).status, PASS)
        wrong = lambda text: glue(text).replace("IO21_33", "IO23_33")
        self.assertEqual(rules(run(pin_map_match, pcb_spec(), self.xml_netlist(wrong))), ["ELEC-1"])
        glued = {"USB_DN": ("13", "USB_D-_13"), "USB_DP": ("14", "USB_D+_14"), "TX": ("37", "TXD0_37"),
                 "RX": ("36", "RXD0_36"), "LED": ("4", "IO4_4")}
        self.assertEqual(run(pin_map_match, *self.usb_board(self.USB, **glued)).status, PASS)

    def test_a_name_that_ends_in_its_own_number_is_kept(self):
        """Older versions glue nothing on, so there 'GPIO_4' on pin 4 is the pin's whole name."""
        r = run(pin_map_match, *self.usb_board(self.USB, LED=("4", "GPIO_4")))
        self.assertEqual((r.status, r.checked), (PASS, 5), r.findings)

    def test_unreadable_xml_netlist_is_a_usage_error(self):
        for name, edit in (("cut short", lambda text: text[:400]),
                           ("another tool's XML", lambda text: "<project><nets/></project>")):
            with self.subTest(name), self.assertRaises(SpecError):
                run(pin_map_match, pcb_spec(), self.xml_netlist(edit))

    def usb_board(self, pin_map, part="ESP32-S3-WROOM-1-N8R2", **swap):
        """(spec, project) of an ESP32-S3 board drawn with KiCad's own symbol, whose USB and serial pins have no GPIO in
        their names. `swap` puts a net on another pin's name."""
        names = {"USB_DN": ("13", "USB_D-"), "USB_DP": ("14", "USB_D+"), "TX": ("37", "TXD0"), "RX": ("36", "RXD0"),
                 "LED": ("4", "IO4")} | swap
        nets = "".join(f'(net (code "{i}") (name "/{net}") (node (ref "U1") (pin "{number}") (pinfunction "{name}")))'
                       for i, (net, (number, name)) in enumerate(names.items(), 1))
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        kicad = Path(folder.name) / "pcb" / "kicad"
        kicad.mkdir(parents=True)
        (kicad / "board.net").write_text(f'(export (version "E") (components (comp (ref "U1") (value "x"))) (nets {nets}))')
        spec = pcb_spec()
        spec["interfaces"]["pin_map"] = pin_map
        spec.setdefault("electronics", {})["mcu_part"] = part
        return spec, Path(folder.name)

    USB = {"USB_DN": "GPIO19", "USB_DP": "GPIO20", "TX": "GPIO43", "RX": "GPIO44", "LED": "GPIO4"}

    def test_usb_and_serial_pins_are_known_by_their_names(self):
        r = run(pin_map_match, *self.usb_board(self.USB))
        self.assertEqual((r.status, r.checked), (PASS, 5), r.findings)

    def test_crossed_usb_pair_fails(self):
        r = run(pin_map_match, *self.usb_board(self.USB, USB_DN=("14", "USB_D+"), USB_DP=("13", "USB_D-")))
        self.assertEqual((r.status, rules(r)), (FAIL, ["ELEC-1", "ELEC-1"]))

    def test_usb_net_on_another_pin_fails(self):
        r = run(pin_map_match, *self.usb_board(self.USB, USB_DN=("15", "IO3")))
        self.assertEqual((r.status, rules(r)), (FAIL, ["ELEC-1"]))

    def test_usb_pin_names_follow_the_chip(self):
        """On the ESP32-C3 the same names are GPIO18 and 19, so the S3's numbers are wrong there."""
        c3 = self.USB | {"USB_DN": "GPIO18", "USB_DP": "GPIO19", "TX": "GPIO21", "RX": "GPIO20"}
        self.assertEqual(run(pin_map_match, *self.usb_board(c3, part="ESP32-C3-WROOM-02")).status, PASS)
        self.assertEqual(run(pin_map_match, *self.usb_board(self.USB, part="ESP32-C3-WROOM-02")).status, FAIL)

    def test_pin_with_several_names_is_known_by_each(self):
        """KiCad writes 'TXD0/IO1' on the ESP32-WROOM-32E, 'IO20/RXD' on the C3 and 'GPIO26/ADC0' on the RP2040."""
        for part, name, right, wrong in (("ESP32-WROOM-32E", "TXD0/IO1", "GPIO1", "GPIO3"),
                                         ("ESP32-C3-WROOM-02", "IO20/RXD", "GPIO20", "GPIO21"),
                                         ("ESP32-S3-WROOM-2", "USB_D-/IO19", "GPIO19", "GPIO20"),
                                         ("RP2040", "GPIO26/ADC0", "GP26", "GP27"),
                                         ("Raspberry Pi Pico", "GPIO26_ADC0", "GP26", "GPIO0")):
            for gpio, status in ((right, PASS), (wrong, FAIL)):
                r = run(pin_map_match, *self.usb_board({"LED": gpio}, part=part, LED=("9", name)))
                self.assertEqual(r.status, status, (part, name, gpio))

    def test_usb_pin_names_mean_nothing_without_a_known_chip(self):
        for part in ("", "STM32F401"):
            self.assertEqual(run(pin_map_match, *self.usb_board(self.USB, part=part)).status, FAIL, part)


class TestBoardInterfaces(unittest.TestCase):
    def test_fixture_passes(self):
        self.assertEqual(run(board_interfaces, pcb_spec(), PCB).status, PASS)

    def test_wrong_size_fails(self):
        s = pcb_spec()
        s["interfaces"]["board_outline_mm"]["w"] = 51
        self.assertEqual(run(board_interfaces, s, PCB).status, FAIL)

    def test_moved_hole_fails(self):
        s = pcb_spec()
        s["interfaces"]["mounting_holes"][0]["x"] = 4.0
        self.assertEqual(run(board_interfaces, s, PCB).status, FAIL)

    def test_tolerance_option(self):
        s = pcb_spec()
        s["interfaces"]["mounting_holes"][0]["x"] = 4.0
        self.assertEqual(run(board_interfaces, s, PCB, tol=0.6).status, PASS)

    def test_wrong_drill_fails(self):
        s = pcb_spec()
        s["interfaces"]["mounting_holes"][1]["d"] = 2.7
        self.assertEqual(run(board_interfaces, s, PCB).status, FAIL)

    def test_wrong_edge_fails(self):
        s = pcb_spec()
        s["interfaces"]["connectors"][0]["edge"] = "right"
        self.assertEqual(run(board_interfaces, s, PCB).status, FAIL)

    def test_wrong_position_along_edge_fails(self):
        s = pcb_spec()
        s["interfaces"]["connectors"][1]["pos_mm"] = 31
        self.assertEqual(run(board_interfaces, s, PCB).status, FAIL)

    def test_extra_board_hole_warns(self):
        s = pcb_spec()
        s["interfaces"]["mounting_holes"].pop()
        r = run(board_interfaces, s, PCB)
        self.assertIn("PCB-6", rules(r, "warning"))


def write_pdf(path: Path, lines: list[str]) -> None:
    """A one-page PDF with the given lines of Helvetica text."""
    def esc(s):
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    content = "BT /F1 11 Tf 72 740 Td " + " ".join(f"({esc(l)}) Tj 0 -16 Td" for l in lines) + " ET"
    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(content)} >>\nstream\n{content}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = b"%PDF-1.4\n", []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{body}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    path.write_bytes(out)


@unittest.skipUnless(shutil.which("pdftotext"), "pdftotext (poppler) not installed")
class TestCncDrawings(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "mechanical" / "drawings").mkdir(parents=True)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def drawing(self, lines):
        write_pdf(self.tmp / "mechanical" / "drawings" / "base.pdf", lines)

    def test_complete_drawing_passes(self):
        self.drawing(["BASE", "Material: Aluminium 6061-T6", "Finish: Bead blast",
                      "General tolerance ISO 2768-m", "4x M3x0.5 - 6 deep"])
        self.assertEqual(run(cnc_drawings, pcb_spec(), self.tmp).status, PASS)

    def test_missing_thread_callout_fails(self):
        self.drawing(["Material: Aluminium 6061-T6", "Finish: Bead blast", "General tolerance ISO 2768-m"])
        self.assertIn("CNC-8", rules(run(cnc_drawings, pcb_spec(), self.tmp)))

    def test_missing_tolerance_fails(self):
        self.drawing(["Material: Aluminium 6061-T6", "Finish: Bead blast", "M3x0.5"])
        self.assertIn("CNC-12", rules(run(cnc_drawings, pcb_spec(), self.tmp)))

    def test_missing_drawing_fails(self):
        self.assertEqual(run(cnc_drawings, pcb_spec(), self.tmp).status, FAIL)

    def test_no_cnc_parts_is_not_checked(self):
        s = pcb_spec()
        for p in s["mechanical"]["parts"]:
            p["process"] = "fdm"
        self.assertEqual(run(cnc_drawings, s, self.tmp).status, UNDECIDED)


class TestKicadParser(unittest.TestCase):
    def test_strings_and_escapes(self):
        node = parse_sexpr('(a "b c" (d "e\\"f") g)')
        self.assertEqual(node, ["a", "b c", ["d", 'e"f'], "g"])

    def test_unbalanced_raises(self):
        with self.assertRaises(ValueError):
            parse_sexpr("(a (b)")


class TestWorkflowsFile(unittest.TestCase):
    def test_every_script_gate_exists(self):
        text = (REPO / "workflows" / "workflows.yaml").read_text()
        scripts = re.findall(r"script:\s*(gates/\S+\.py)", text)
        self.assertTrue(scripts)
        for s in scripts:
            self.assertTrue((REPO / s).exists(), f"workflows.yaml names {s}, which does not exist")


class TestRunner(unittest.TestCase):
    def test_gate_selection(self):
        from gates.run import gates_for
        wf = {
            "shared": {2: {"gates": [{"id": "coverage", "script": "gates/coverage.py"}]}},
            "mechanical_process": {"fdm": {"gates": {"4b": [{"id": "fdm_dfm", "run": "cad"}]}},
                                   "cnc": {"gates": {"4b": [{"id": "cnc_drawing", "script": "gates/cnc_drawings.py"}]}}},
            "electronics_mode": {"modules": {"stages": {"4a": {"gates": [{"id": "pins", "script": "gates/wiring_pins.py"}]}}}},
        }
        spec = example_spec()
        self.assertEqual([g["id"] for _, g in gates_for(wf, spec, "2")], ["coverage"])
        self.assertEqual([g["id"] for _, g in gates_for(wf, spec, "4a")], ["pins"])
        self.assertEqual([g["id"] for _, g in gates_for(wf, spec, "4b")], ["fdm_dfm"])
        spec["mechanical"]["parts"][0]["process"] = "cnc"  # one machined part brings in the CNC gates
        self.assertEqual(sorted(g["id"] for _, g in gates_for(wf, spec, "4b")), ["cnc_drawing", "fdm_dfm"])

    def test_end_to_end(self):
        try:
            import yaml  # noqa: F401
        except ImportError:
            self.skipTest("PyYAML not installed")
        from gates.run import main
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(EXAMPLE, tmp / "proj")
            spec = tmp / "proj" / "design" / "design_spec.json"
            self.assertEqual(main(["--spec", str(spec), "--stage", "2"]), PASS)
            self.assertEqual(main(["--spec", str(spec), "--stage", "5"]), PASS)
            log = json.loads((tmp / "proj" / "design" / "gate_log.json").read_text())
            self.assertEqual([e["gate"] for e in log], ["spec_schema", "coverage", "power_budget", "workflow_fit",
                                                        "feasibility", "concept_current", "proofs", "spec_schema",
                                                        "wiring_complete", "wiring_docs", "wiring_erc"])
            self.assertEqual(log[-1]["verdict"], "PENDING")  # optional, so stage 5 still passes
            # an external gate (a tool the agent runs): pending means NOT CHECKED, never PASSED
            wf = tmp / "workflows.yaml"
            wf.write_text("shared:\n  8:\n    gates:\n      - id: tool_check\n        run: some tool\n        pass: exit 0\n")
            stage8 = ["--spec", str(spec), "--stage", "8", "--no-log", "--workflows", str(wf)]
            self.assertEqual(main(stage8), UNDECIDED)
            tool_log = tmp / "tool.txt"
            tool_log.write_text("all good\n")
            self.assertEqual(main(stage8 + ["--external", f"tool_check=0:{tool_log}"]), PASS)
            self.assertEqual(main(stage8 + ["--external", f"tool_check=1:{tool_log}"]), FAIL)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
