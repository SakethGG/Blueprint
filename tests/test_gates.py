"""Tests for the Blueprint gates.

Each gate is run on a design that should pass, then on copies with one fault
planted, to prove the gate catches it. Run from the repo root:

    python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

import copy
import http.server
import json
import re
import shutil
import socketserver
import tempfile
import threading
import unittest
from argparse import Namespace
from pathlib import Path

from gates import (board_interfaces, cnc_drawings, coverage, module_listings, pin_map_match, power_budget,
                   requirements_testable, spec_schema, wiring_complete, wiring_pins)
from gates.schema import SchemaError, validate
from gates.common import FAIL, PASS, UNDECIDED, load_spec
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
