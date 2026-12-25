"""Tests for Phase 2: generators, the gates that run cad and PlatformIO, user confirmation, presets.

The tool gates run against small fake `cad` and `pio` programs that print what
the real tools print, so every outcome (OK, FAILED, NOT CHECKED, server down,
a build error, a warning in your code or a library's) is tested in seconds.
Set BLUEPRINT_REAL_TOOLS=1 to also run the real tools on the reference build.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import textwrap
import unittest
import xml.etree.ElementTree as ET
from argparse import Namespace
from pathlib import Path
from unittest import mock

from gates import cad, fdm_dfm, firmware_build, firmware_pins, mech_envelope, mech_interfaces, wiring_docs
from gates.common import FAIL, PASS, UNDECIDED, USAGE, load_spec
from generators import interfaces_py, pins_h
from generators import wiring_docs as wiring_gen
from generators.common import compare, write

REPO = Path(__file__).resolve().parent.parent
EXAMPLE = REPO / "examples" / "esp32-sensor-node"

try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False

FAKE_CAD = '''
import json, os, sys
args = sys.argv[1:]
if os.environ.get("FAKE_CAD_SERVER_DOWN"):
    print("cad run: the cad server is not running: run `cad server start`"); sys.exit(1)
if args[0] == "run":
    script = args[1]
    if script.endswith("running_gaps_probe.py"):
        with open(os.environ["FAKE_CAD_LOG"], "a") as f:
            f.write(" ".join(args) + "\\n")
        gaps = os.environ.get("FAKE_GAPS")
        print("RUNNING_GAPS " + gaps if gaps else "Traceback: no model"); sys.exit(0 if gaps else 1)
    if os.environ.get("FAKE_CAD_BUILD_FAIL"):
        print("Traceback (the model's frames):\\nValueError: boom\\nfailed " + script); sys.exit(1)
    name = os.environ.get("FAKE_CAD_MODEL") or os.path.splitext(os.path.basename(script))[0]
    bounds = os.environ.get("FAKE_CAD_BOUNDS", "90 × 60 × 39.5")
    print(f"built {script}::{name} cold in 1.0s: bodies 1 run")
    print(f"  parts 1 · bounds {bounds} mm · joints 0 · sequences 0")
    print("  id: 16b49c73-977b-5c08-98b8-ae8dbc292042")
    sys.exit(0)
if args[:2] == ["model", "interference"]:
    with open(os.environ["FAKE_CAD_LOG"], "a") as f:
        f.write(" ".join(args) + "\\n")
    result = json.loads(os.environ.get("FAKE_INTERFERENCE") or
                        '{"status": "ok", "summary": "OK fit_check", "measurements": {"parts": 14, "overlaps": []}}')
    print(json.dumps(result))
    sys.exit({"ok": 0, "failed": 1, "not_checked": 3}[result["status"]])
if args[:2] == ["model", "dfm"]:
    with open(os.environ["FAKE_CAD_LOG"], "a") as f:
        f.write(" ".join(args) + "\\n")
    status = os.environ.get("FAKE_DFM_STATUS", "ok")
    findings = [{"severity": "info", "rule": "rules_general", "message": "general rules"}]
    if status == "failed":
        findings.append({"severity": "error", "rule": "printing.wall_thickness", "message": "wall 0.4 mm", "refs": ["a"]})
    result = {"status": status, "ok": status == "ok", "reason": "rays_unintersected" if status == "not_checked" else None,
              "summary": status.upper() + " id: printing fdm", "findings": findings}
    print(json.dumps(result))
    sys.exit({"ok": 0, "failed": 1, "not_checked": 3}[status])
sys.exit(2)
'''

FAKE_PIO = '''
import os, sys
if "clean" in sys.argv:
    print("Removing .pio/build"); sys.exit(0)
print(os.environ.get("FAKE_PIO_OUTPUT", "Compiling src/main.cpp.o\\n[SUCCESS]"))
sys.exit(int(os.environ.get("FAKE_PIO_EXIT", "0")))
'''


def fake_tool(folder: Path, name: str, body: str) -> Path:
    path = folder / name
    path.write_text(f"#!{sys.executable}\n" + textwrap.dedent(body))
    path.chmod(0o755)
    return path


def run(gate, spec, project):
    return gate.run(spec, project, Namespace())


def rules(result, severity="error"):
    return [f.rule for f in result.findings if f.severity == severity]


class Project(unittest.TestCase):
    """A temporary copy of the reference build, with fake tools on hand."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.project = self.tmp / "node"
        shutil.copytree(EXAMPLE, self.project, ignore=shutil.ignore_patterns(".pio", "logs", "gate_log.json",
                                                                              "run_state.json"))
        self.cad_log = self.tmp / "cad_calls.txt"
        self.env = mock.patch.dict(os.environ, {
            "CAD_BIN": str(fake_tool(self.tmp, "cad", FAKE_CAD)),
            "PIO_BIN": str(fake_tool(self.tmp, "pio", FAKE_PIO)),
            "FAKE_CAD_LOG": str(self.cad_log)})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.tmp)

    def spec(self) -> dict:
        return load_spec(self.project / "design" / "design_spec.json")

    def setenv(self, **values):
        os.environ.update({k: str(v) for k, v in values.items()})


# --------------------------------------------------------------------------
# Generators and the gates that keep their files current
# --------------------------------------------------------------------------
class TestGenerators(Project):
    def test_pin_header(self):
        text = pins_h.generate(self.spec())["firmware/include/pins.h"]
        self.assertIn("#define PIN_I2C_SDA 21", text)
        self.assertIn("#define PIN_I2C_SCL 22", text)
        self.assertEqual([pins_h.gpio_number(p) for p in ("GPIO21", "IO5", "mcu:GPIO0", "A0")], [21, 5, 0, None])

    def test_interfaces_module_is_python_with_the_spec_numbers(self):
        text = interfaces_py.generate(self.spec())[interfaces_py.PATH]
        scope: dict = {}
        exec(text, scope)  # noqa: S102 - our own generated constants
        self.assertEqual(scope["MODULES"]["mcu"]["outline"], (55.0, 28.0))
        self.assertEqual(scope["MODULES"]["oled"]["placement"]["part"], "case_top")
        self.assertEqual(scope["ENCLOSURE"], {"x": 90.0, "y": 60.0, "z": 39.5})
        self.assertIsNone(scope["BOARD"])

    def test_wiring_documents(self):
        out = wiring_gen.generate(self.spec())
        rows = out["electronics/harness.csv"].strip().splitlines()
        self.assertEqual(len(rows) - 1, len(self.spec()["wiring"]["harness"]))
        svg = ET.fromstring(out["electronics/wiring_diagram.svg"])
        labels = {t.text for t in svg.iter("{http://www.w3.org/2000/svg}text")}
        self.assertTrue({f"W{i}" for i in range(1, 9)} <= labels)  # every wire is numbered on the drawing
        self.assertIn("robu.in", out["electronics/modules.md"])

    def test_check_mode_sees_missing_and_stale(self):
        outputs = pins_h.generate(self.spec())
        rel = next(iter(outputs))
        (self.project / rel).unlink()
        self.assertEqual(compare(self.project, outputs), {rel: "missing"})
        write(self.project, outputs)
        self.assertEqual(compare(self.project, outputs), {rel: "current"})
        (self.project / rel).write_text("#define PIN_I2C_SDA 4\n")
        self.assertEqual(compare(self.project, outputs), {rel: "stale"})

    def test_reference_files_are_current(self):
        for gate in (mech_interfaces, firmware_pins, wiring_docs):
            self.assertEqual(run(gate, self.spec(), self.project).status, PASS, gate.NAME)

    def test_hand_edit_fails_its_gate(self):
        f = self.project / "mechanical" / "src" / "interfaces.py"
        f.write_text(f.read_text().replace("55.0", "56.0"))
        result = run(mech_interfaces, self.spec(), self.project)
        self.assertEqual(result.status, FAIL)
        self.assertEqual(rules(result), ["MECH-3"])

    def test_spec_change_makes_documents_stale(self):
        spec = self.spec()
        spec["wiring"]["harness"][0]["colour"] = "green"
        result = run(wiring_docs, spec, self.project)
        self.assertEqual(result.status, FAIL)
        self.assertEqual(set(rules(result)), {"MOD-11"})


class TestWiringDiagram(unittest.TestCase):
    """The builder solders from this drawing, so every number, name and wire in it has to be readable."""

    SVG = "{http://www.w3.org/2000/svg}"

    def crowded(self) -> dict:
        """A motor drive: supply and ground pins that several wires share, a chain between modules, long names."""
        names = {"mcu": "Espressif ESP32-DevKitC V4", "jack": "Panel DC jack, 5.5 x 2.1 mm, with screw terminals",
                 "buck": "MP1584EN buck converter module", "driver": "TMC2209 stepper driver module",
                 "motor": "NEMA 17 stepper motor, 1.2 A", "knob": "10k linear potentiometer", "button": "Panel push button"}
        nets = {"12V": ["jack:V+", "driver:VM", "buck:IN+"], "5V": ["buck:OUT+", "mcu:5V"],
                "GND": ["jack:V-", "driver:GND", "buck:IN-"], "GND2": ["mcu:GND", "buck:OUT-", "knob:LOW", "button:B"],
                "3V3": ["mcu:3V3", "driver:VIO", "knob:HIGH"], "STEP": ["mcu:GPIO26", "driver:STEP"],
                "DIR": ["mcu:GPIO27", "driver:DIR"], "EN": ["mcu:GPIO25", "driver:EN"], "KNOB": ["mcu:GPIO34", "knob:WIPER"],
                "BUTTON": ["mcu:GPIO32", "button:A"],
                **{f"COIL_{n}": [f"driver:{n}", f"motor:{n}"] for n in ("A1", "A2", "B1", "B2")}}
        return {"meta": {"name": "crowded"}, "interfaces": {"mcu": {"module": "mcu"}},
                "wiring": {"modules": [{"id": i, "name": n} for i, n in names.items()],
                           "harness": [{"from": pins[0], "to": to, "signal": s, "awg": 26, "colour": "red"}
                                       for s, pins in nets.items() for to in pins[1:]]}}

    def specs(self) -> dict[str, dict]:
        return {"reference build": load_spec(EXAMPLE / "design" / "design_spec.json"),
                "template": load_spec(REPO / "spec" / "design_spec.template.json"), "motor drive": self.crowded()}

    def drawing(self, spec: dict) -> ET.Element:
        return ET.fromstring(wiring_gen.generate(spec)["electronics/wiring_diagram.svg"])

    def texts(self, svg: ET.Element) -> list[tuple[str, float, float, float, float]]:
        """Each text with the box it fills: left, right, top, bottom. A letter is about 0.56 of its size wide."""
        out = []
        for e in svg.iter(f"{self.SVG}text"):
            size = float(e.get("font-size") or svg.get("font-size"))
            x, y, wide = float(e.get("x")), float(e.get("y")), 0.56 * size * len(e.text or "")
            left = x - wide if e.get("text-anchor") == "end" else x
            out.append((e.text or "", left, left + wide, y - 0.75 * size, y))
        return out

    def test_no_text_covers_another(self):
        for name, spec in self.specs().items():
            texts = self.texts(self.drawing(spec))
            clashes = [(a[0], b[0]) for i, a in enumerate(texts) for b in texts[i + 1:]
                       if min(a[2], b[2]) - max(a[1], b[1]) > 1 and min(a[4], b[4]) - max(a[3], b[3]) > 1]
            with self.subTest(spec=name):
                self.assertEqual(clashes, [])

    def test_every_name_fits_its_box(self):
        for name, spec in self.specs().items():
            svg = self.drawing(spec)
            boxes = [tuple(float(r.get(k)) for k in ("x", "y", "width", "height")) for r in svg.iter(f"{self.SVG}rect") if r.get("y")]
            for text, left, right, top, bottom in self.texts(svg):
                for x, y, w, h in boxes:
                    if y < bottom < y + h and x < (left + right) / 2 < x + w:
                        with self.subTest(spec=name, text=text):
                            self.assertTrue(x < left and right < x + w, "it runs over the edge")

    def test_two_wires_never_share_a_line(self):
        """Where they do, nobody can tell which of the two goes where. Wires that leave one pin may start together."""
        for name, spec in self.specs().items():
            wires = [[tuple(map(float, p.split(","))) for p in e.get("points").split()]
                     for e in self.drawing(spec).iter(f"{self.SVG}polyline")]
            lines = [(i, a, b, {pts[0], pts[-1]} & {a, b}) for i, pts in enumerate(wires) for a, b in zip(pts, pts[1:])]
            for n, (i, a, b, pin) in enumerate(lines):
                for j, c, d, other in lines[n + 1:]:
                    if i == j or pin & other:
                        continue
                    for along, across in ((0, 1), (1, 0)):
                        if abs(a[across] - b[across]) + abs(c[across] - d[across]) + abs(a[across] - c[across]) >= 3:
                            continue
                        ends = [sorted((p[along], q[along])) for p, q in ((a, b), (c, d))]
                        shared = min(ends[0][1], ends[1][1]) - max(ends[0][0], ends[1][0])
                        with self.subTest(spec=name, wires=(f"W{i + 1}", f"W{j + 1}")):
                            self.assertLessEqual(shared, 0)

    def test_every_wire_is_numbered_at_both_ends(self):
        """Wires that share a pin share a label: 'W8–W10', 'W1, W3'."""
        for name, spec in self.specs().items():
            seen: dict[int, int] = {}
            for text in (e.text or "" for e in self.drawing(spec).iter(f"{self.SVG}text")):
                for part in re.findall(r"W\d+(?:–W\d+)?", text if text.startswith("W") and not text.startswith("Wiring") else ""):
                    first, _, last = part.replace("W", "").partition("–")
                    for n in range(int(first), int(last or first) + 1):
                        seen[n] = seen.get(n, 0) + 1
            with self.subTest(spec=name):
                self.assertEqual(seen, {n: 2 for n in range(1, len(spec["wiring"]["harness"]) + 1)})

    def test_a_straight_run_stays_straight(self):
        """The reference build's first module lines up with the board, so its four wires are straight lines."""
        svg = self.drawing(self.specs()["reference build"])
        flat = [e for e in svg.iter(f"{self.SVG}polyline") if len({p.split(",")[1] for p in e.get("points").split()}) == 1]
        self.assertEqual(len(flat), 4)


# --------------------------------------------------------------------------
# Gates that run text-to-cad's cad
# --------------------------------------------------------------------------
class TestCadGates(Project):
    def test_ok_parts_pass_and_get_their_material(self):
        result = run(fdm_dfm, self.spec(), self.project)
        self.assertEqual(result.status, PASS)
        self.assertEqual(result.checked, 2)
        calls = self.cad_log.read_text()
        self.assertIn("--process printing --technology fdm --material pla", calls)
        self.assertIn("--nozzle 0.4", calls)
        self.assertTrue((self.project / "logs" / "4b_fdm_dfm_case_bottom.txt").exists())

    def test_failed_check_fails_with_the_rule(self):
        self.setenv(FAKE_DFM_STATUS="failed")
        result = run(fdm_dfm, self.spec(), self.project)
        self.assertEqual(result.status, FAIL)
        self.assertIn("printing.wall_thickness", result.findings[0].message)

    def test_not_checked_is_never_a_pass(self):
        self.setenv(FAKE_DFM_STATUS="not_checked")
        self.assertEqual(run(fdm_dfm, self.spec(), self.project).status, UNDECIDED)

    def test_server_down_is_not_checked(self):
        self.setenv(FAKE_CAD_SERVER_DOWN=1)
        result = run(fdm_dfm, self.spec(), self.project)
        self.assertEqual(result.status, UNDECIDED)
        self.assertIn("cad server start", result.findings[0].message)

    def test_no_cad_is_not_checked(self):
        with mock.patch.object(cad, "cad_bin", side_effect=cad.CadUnavailable("not installed")):
            self.assertEqual(run(fdm_dfm, self.spec(), self.project).status, UNDECIDED)

    def test_build_error_fails(self):
        self.setenv(FAKE_CAD_BUILD_FAIL=1)
        result = run(fdm_dfm, self.spec(), self.project)
        self.assertEqual(result.status, FAIL)
        self.assertEqual(set(rules(result)), {"MECH-1"})

    def test_missing_script_fails(self):
        (self.project / "mechanical" / "src" / "case_top.py").unlink()
        result = run(fdm_dfm, self.spec(), self.project)
        self.assertEqual(rules(result), ["MECH-1"])

    def test_model_named_unlike_the_part_fails(self):
        self.setenv(FAKE_CAD_MODEL="enclosure")
        spec = self.spec()
        spec["mechanical"]["parts"] = spec["mechanical"]["parts"][:1]
        with mock.patch.object(cad, "parse_build", return_value=({"a": "1", "b": "2"}, {})):
            self.assertEqual(rules(run(fdm_dfm, spec, self.project)), ["MECH-4"])

    def test_no_parts_of_the_process_is_not_checked(self):
        spec = self.spec()
        for p in spec["mechanical"]["parts"]:
            p["process"] = "cnc"
        self.assertEqual(run(fdm_dfm, spec, self.project).status, UNDECIDED)

    def test_envelope(self):
        self.assertEqual(run(mech_envelope, self.spec(), self.project).status, PASS)
        self.setenv(FAKE_CAD_BOUNDS="95 × 60 × 39.5")
        result = run(mech_envelope, self.spec(), self.project)
        self.assertEqual(result.status, FAIL)
        self.assertIn("95 > 90", result.findings[0].message)

    def test_envelope_allows_any_orientation(self):
        self.setenv(FAKE_CAD_BOUNDS="39.5 × 90 × 60")
        self.assertEqual(run(mech_envelope, self.spec(), self.project).status, PASS)

    def test_material_names(self):
        self.assertEqual([cad.material_name(m) for m in ("PLA", "PETG", "Aluminium 6061-T6", "unobtainium")],
                         ["pla", "petg", "aluminum", None])


# --------------------------------------------------------------------------
# The firmware build gate
# --------------------------------------------------------------------------
class TestFirmwareBuild(Project):
    def test_clean_build_passes(self):
        self.assertEqual(run(firmware_build, self.spec(), self.project).status, PASS)
        self.assertTrue((self.project / "logs" / "4c_firmware_build.txt").exists())

    def test_warning_in_own_code_fails(self):
        self.setenv(FAKE_PIO_OUTPUT="src/main.cpp:82:7: warning: unused variable 'x' [-Wunused-variable]\n[SUCCESS]")
        result = run(firmware_build, self.spec(), self.project)
        self.assertEqual(result.status, FAIL)
        self.assertIn("src/main.cpp:82", result.findings[0].message)

    def test_warning_in_a_library_is_info(self):
        self.setenv(FAKE_PIO_OUTPUT=".pio/libdeps/esp32dev/Adafruit/lib.cpp:10:3: warning: deprecated\n[SUCCESS]")
        result = run(firmware_build, self.spec(), self.project)
        self.assertEqual(result.status, PASS)
        self.assertEqual(rules(result, "info"), ["FW-3"])

    def test_compile_error_fails(self):
        self.setenv(FAKE_PIO_OUTPUT="src/main.cpp:5:1: error: expected ';'\n[FAILED]", FAKE_PIO_EXIT=1)
        result = run(firmware_build, self.spec(), self.project)
        self.assertEqual(result.status, FAIL)
        self.assertIn("expected ';'", result.findings[0].message)

    def test_download_failure_is_not_checked(self):
        self.setenv(FAKE_PIO_OUTPUT="HTTPClientError: could not fetch platform", FAKE_PIO_EXIT=1)
        self.assertEqual(run(firmware_build, self.spec(), self.project).status, UNDECIDED)

    def test_missing_project_fails(self):
        (self.project / "firmware" / "platformio.ini").unlink()
        self.assertEqual(rules(run(firmware_build, self.spec(), self.project)), ["FW-2"])

    def test_no_platformio_is_not_checked(self):
        with mock.patch.object(firmware_build, "pio_bin", side_effect=firmware_build.PioUnavailable("missing")):
            self.assertEqual(run(firmware_build, self.spec(), self.project).status, UNDECIDED)


# --------------------------------------------------------------------------
# A person's check, and presets
# --------------------------------------------------------------------------
def quiet(fn, *argv):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return fn(list(argv))


@unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
class TestConfirmation(Project):
    def test_confirmation_settles_not_checked_only(self):
        from gates.run import main
        spec = str(self.project / "design" / "design_spec.json")
        self.assertEqual(quiet(main, "--spec", spec, "--stage", "4a", "--offline", "--no-log"), UNDECIDED)
        self.assertEqual(quiet(main, "--spec", spec, "--stage", "4a", "--offline", "--no-log",
                               "--confirmed", "modules_real=opened all three listings"), PASS)
        # a FAILED gate stays failed, confirmed or not
        data = json.loads(Path(spec).read_text())
        data["wiring"]["connections"][0]["pins"][1] = "bme:NOPE"
        Path(spec).write_text(json.dumps(data))
        self.assertEqual(quiet(main, "--spec", spec, "--stage", "4a", "--offline", "--no-log",
                               "--confirmed", "modules_real=ok", "--confirmed", "pins_and_levels=trust me"), FAIL)

    def test_confirm_through_the_orchestrator(self):
        from orchestrator.cli import main
        proj = self.tmp / "from-preset"
        self.assertEqual(quiet(main, "init", str(proj), "--preset", "esp32-sensor-node"), PASS)
        p = ["--project", str(proj)]
        self.assertEqual(quiet(main, "approve", *p, "--note", "go"), PASS)
        self.assertEqual(quiet(main, "confirm", *p, "--stage", "4a", "--gate", "modules_real", "--note", "x"), USAGE)
        self.assertEqual(quiet(main, "brief", *p, "--stage", "4a"), PASS)
        spec_file = proj / "design" / "design_spec.json"
        spec = json.loads(spec_file.read_text())
        spec["wiring"] = {k: self.spec()["wiring"][k] for k in ("modules", "connections")}
        spec["electronics"] = self.spec()["electronics"]
        spec_file.write_text(json.dumps(spec))
        self.assertEqual(quiet(main, "check", *p, "--stage", "4a", "--offline"), UNDECIDED)
        self.assertEqual(quiet(main, "confirm", *p, "--stage", "4a", "--gate", "no_such_gate", "--note", "x"), USAGE)
        self.assertEqual(quiet(main, "confirm", *p, "--stage", "4a", "--gate", "modules_real",
                               "--note", "opened the three robu.in listings: in stock"), PASS)
        self.assertEqual(quiet(main, "check", *p, "--stage", "4a", "--offline"), PASS)
        log = json.loads((proj / "design" / "gate_log.json").read_text())
        confirmed = [e for e in log if e.get("confirmed_by_user")]
        self.assertEqual([e["gate"] for e in confirmed], ["modules_real"])
        self.assertEqual(confirmed[0]["verdict"], "CONFIRMED BY USER")

    def test_preset_starts_at_approval(self):
        from orchestrator.cli import main
        from orchestrator.state import RunState
        proj = self.tmp / "preset"
        self.assertEqual(quiet(main, "init", str(proj), "--preset", "esp32-sensor-node", "--name", "mine"), PASS)
        spec = load_spec(proj / "design" / "design_spec.json")
        st = RunState(proj).statuses(spec)
        self.assertEqual([st[s] for s in ("1", "2", "3", "4a")], ["passed", "passed", "awaiting_approval", "waiting"])
        self.assertEqual(spec["meta"]["name"], "mine")
        self.assertNotIn("wiring", spec)  # stage 4a's work is not in the preset
        self.assertEqual(quiet(main, "init", str(self.tmp / "x"), "--preset", "nope"), USAGE)


# --------------------------------------------------------------------------
@unittest.skipUnless(os.environ.get("BLUEPRINT_REAL_TOOLS"), "set BLUEPRINT_REAL_TOOLS=1 to run cad and pio for real")
class TestReferenceBuildWithRealTools(unittest.TestCase):
    """The reference build passes stage 4b and 4c's tool gates with the real cad and PlatformIO."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.project = self.tmp / "node"
        shutil.copytree(EXAMPLE, self.project, ignore=shutil.ignore_patterns(".pio", "logs"))
        os.environ.pop("CAD_BIN", None)
        os.environ.pop("PIO_BIN", None)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_tool_gates(self):
        spec = load_spec(self.project / "design" / "design_spec.json")
        for gate in (fdm_dfm, mech_envelope, firmware_build):
            result = run(gate, spec, self.project)
            self.assertEqual(result.status, PASS, f"{gate.NAME}: {result.render()}")


if __name__ == "__main__":
    unittest.main()
