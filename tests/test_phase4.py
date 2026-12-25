"""Tests for Phase 4: the assembly guide (stage 8), and packaging and review (stage 9).

The reference build's guide passes; each planted fault (a step that skips a
screw, a hot tool without its warning, a wire done twice, a display added
before the lid it mounts on...) fails with its rule.
"""
from __future__ import annotations

import json
import shutil
import unittest
import zipfile
from argparse import Namespace

from gates import guide_complete, package_complete, traceability
from gates.common import FAIL, PASS, UNDECIDED
from generators import guide_docs, guide_renders, kit_zip
from tests.test_phase2 import HAVE_YAML, Project, rules, run


def step(spec, sid):
    return next(s for s in spec["assembly"]["steps"] if s["id"] == sid)


class TestGuide(Project):
    def gate(self, spec):
        return run(guide_complete, spec, self.project)

    def test_reference_guide_passes(self):
        result = self.gate(self.spec())
        self.assertEqual(result.status, PASS, result.render())
        self.assertEqual(result.checked, 18)

    def test_unused_bom_line_and_short_hardware_fail(self):
        spec = self.spec()
        spec["assembly"]["steps"] = [s for s in spec["assembly"]["steps"] if s["id"] != "S2"]  # no inserts
        self.assertIn("GUIDE-3", rules(self.gate(spec)))
        spec = self.spec()
        step(spec, "S5")["parts"][1]["qty"] = 3  # three display screws, not four
        result = self.gate(spec)
        self.assertIn("M2x4 self-tapping screw: the steps use 4, the design needs 5", result.render())

    def test_unknown_bom_ref_fails(self):
        spec = self.spec()
        step(spec, "S4")["parts"].append({"bom": "GLUE", "qty": 1})
        self.assertIn("GUIDE-3", rules(self.gate(spec)))

    def test_hot_tool_without_warning_fails(self):
        spec = self.spec()
        del step(spec, "S3")["hazards"]
        result = self.gate(spec)
        self.assertIn("GUIDE-5", rules(result))
        self.assertIn("soldering iron", result.render())

    def test_machined_part_needs_a_sharp_warning(self):
        spec = self.spec()
        spec["mechanical"]["parts"][0]["process"] = "cnc"
        self.assertIn("GUIDE-5", rules(self.gate(spec)))

    def test_wire_twice_or_never_fails(self):
        spec = self.spec()
        step(spec, "S7")["wires"] = ["W1"]  # W1 again, W2 never
        result = self.gate(spec)
        self.assertEqual(rules(result).count("GUIDE-4"), 2)

    def test_wire_before_its_module_fails(self):
        spec = self.spec()
        step(spec, "S6")["show"] = {}  # W1 needs mcu and bme; mcu only arrives in S14
        self.assertIn("before mcu is in", self.gate(spec).render())

    def test_module_before_its_mounting_part_fails(self):
        spec = self.spec()
        step(spec, "S5")["adds"] = ["oled"]
        step(spec, "S15")["adds"] = ["case_top"]
        self.assertIn("before case_top", self.gate(spec).render())

    def test_missing_part_fails(self):
        spec = self.spec()
        step(spec, "S14")["adds"] = []
        self.assertIn("no step adds module mcu", self.gate(spec).render())

    def test_must_end_with_the_self_test(self):
        spec = self.spec()
        spec["assembly"]["steps"] = spec["assembly"]["steps"][:-1]
        self.assertIn("GUIDE-7", rules(self.gate(spec)))

    def test_wordy_step_fails(self):
        spec = self.spec()
        step(spec, "S4")["text"] = "Do this. Then do that. And then the other thing."
        self.assertIn("GUIDE-1", rules(self.gate(spec)))

    def test_stale_render_fails(self):
        spec = self.spec()
        step(spec, "S4")["show"] = {"camera": "top"}
        self.assertIn("GUIDE-6", rules(self.gate(spec)))
        (self.project / "guide" / "renders" / "S1.png").unlink()
        self.assertIn("S1.png is missing", self.gate(self.spec()).render())

    def test_part_script_change_makes_renders_stale(self):
        f = self.project / "mechanical" / "src" / "case_top.py"
        f.write_text(f.read_text() + "\n# a change\n")
        self.assertIn("part scripts changed", self.gate(self.spec()).render())

    def test_hand_edited_guide_fails(self):
        (self.project / guide_docs.MD).write_text("# my guide\n")
        self.assertIn("GUIDE-8", rules(self.gate(self.spec())))

    def test_render_plan(self):
        plan = guide_renders.plan(self.spec())
        s1 = plan["S1"]["display"]
        self.assertEqual(s1["isolated"], ["assembly/case_bottom", "assembly/case_top"])
        self.assertNotIn("assembly/case_top", s1["hidden"])  # on the bench, so drawn
        self.assertEqual(s1["exploded"], {"enabled": True, "amount": 0.6})
        self.assertIn("mcu.*", plan["S2"]["display"]["hidden"])  # not in yet
        self.assertIn("assembly/case_top", plan["S14"]["display"]["hidden"])  # the lid is held open
        self.assertNotIn("mcu.*", plan["S14"]["display"]["hidden"])
        self.assertTrue(all("access.*" in e["display"]["hidden"] for e in plan.values()))
        self.assertEqual(plan["S5"]["camera"], "-30:-40")

    def test_render_plan_hides_only_what_the_model_has(self):
        """cad refuses to draw when a pattern matches nothing, so a plan names only what's in the fit model."""
        def patterns(spec):
            return {h for e in guide_renders.plan(spec).values() for h in e["display"]["hidden"] if "*" in h}

        spec = self.spec()
        spec["meta"]["workflow"]["electronics_mode"] = "custom_pcb"  # its model has no modules, access boxes or jumpers
        self.assertEqual(patterns(spec), set())
        spec = self.spec()
        for m in spec["wiring"]["modules"]:
            m["access"] = []
        self.assertNotIn("access.*", patterns(spec))
        self.assertIn("*header_wiring*", patterns(spec))
        for m in spec["wiring"]["modules"]:
            m["bodies"] = [b for b in m.get("bodies") or [] if "header_wiring" not in b["name"]]
        self.assertNotIn("*header_wiring*", patterns(spec))

    def test_guide_documents(self):
        out = guide_docs.generate(self.spec())
        md, html = out[guide_docs.MD], out[guide_docs.HTML]
        self.assertIn("## What you need", md)
        self.assertIn("### Step 18: Check the self-test", md)
        self.assertIn("W1: mcu:GPIO21 → bme:SDA, blue wire", md)
        self.assertIn("⚠ Hot", md)
        self.assertIn("## Troubleshooting", md)
        self.assertEqual(html.count('<section class="step">'), 18)

    def test_the_electrical_warning_fits_any_supply(self):
        """A device on a 12 V adapter stays live with its USB cable out, so the warning can't name one cable."""
        spec = self.spec()
        spec["assembly"]["steps"][-1]["hazards"] = ["electrical"]
        md = guide_docs.generate(spec)[guide_docs.MD]
        self.assertIn("⚠ Disconnect the power before you touch the wiring.", md)
        self.assertNotIn("Unplug the USB cable", md)


@unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
class TestReview(Project):
    def record_everything_passed(self):
        """A gate log and run record as the orchestrator would leave them after every stage passed."""
        from orchestrator.state import RunState
        log = [{"stage": "x", "gate": g, "status": PASS, "verdict": "PASSED"}
               for g in ("firmware_build", "fit_check", "power_budget", "mech_envelope")]
        (self.project / "design" / "gate_log.json").write_text(json.dumps(log))
        st = RunState(self.project)
        for sid in traceability.REVIEWED:
            st.passed(sid, self.spec())
        st.save()

    def test_unrun_project_is_not_checked(self):
        self.assertEqual(run(traceability, self.spec(), self.project).status, UNDECIDED)

    def test_traced_and_passed(self):
        self.record_everything_passed()
        result = run(traceability, self.spec(), self.project)
        self.assertEqual(result.status, PASS, result.render())

    def test_failed_gate_and_missing_evidence_fail(self):
        self.record_everything_passed()
        log = json.loads((self.project / "design" / "gate_log.json").read_text())
        log.append({"gate": "fit_check", "status": FAIL, "verdict": "FAILED"})  # the latest result counts
        (self.project / "design" / "gate_log.json").write_text(json.dumps(log))
        spec = self.spec()
        del spec["traceability"]["F3"]
        spec["traceability"]["F4"] = ["file:nope.step"]
        result = run(traceability, spec, self.project)
        text = result.render()
        self.assertIn("fit_check's latest result is FAILED", text)
        self.assertIn("F3 has no evidence", text)
        self.assertIn("nope.step does not exist", text)

    def test_stale_stage_fails(self):
        self.record_everything_passed()
        spec = self.spec()
        spec["interfaces"]["placements"]["bme"]["x"] = 20  # moved after the stages passed
        result = run(traceability, spec, self.project)
        self.assertIn("R12", rules(result))

    def test_package(self):
        self.assertEqual(run(package_complete, self.spec(), self.project).status, PASS)
        (self.project / "guide" / "assembly_guide.html").unlink()
        readme = self.project / "README.md"
        readme.write_text(readme.read_text().replace("## Known limitations", "## Notes"))
        text = run(package_complete, self.spec(), self.project).render()
        self.assertIn("assembly_guide.html is missing", text)
        self.assertIn("no 'Known Limitations' section", text)

    def test_the_readmes_links_must_work(self):
        readme = self.project / "README.md"
        fine = ("\n[web](https://example.com/images/a.png) [below](#known-limitations) [repo](../../AGENTS.md)"
                "\n[a part's section](mechanical/print_settings.md#fits)\n")   # none of these is a missing file here
        readme.write_text(readme.read_text() + fine)
        self.assertEqual(run(package_complete, self.spec(), self.project).status, PASS)
        readme.write_text(readme.read_text() + '\n![the inside](images/inside%20view.png)\n<img src="images/hero.png">\n')
        result = run(package_complete, self.spec(), self.project)
        self.assertEqual(rules(result), ["PKG", "PKG"])
        self.assertIn("README.md links to images/inside view.png, which isn't there", result.render())
        self.assertIn("README.md links to images/hero.png, which isn't there", result.render())

    def test_the_kit_holds_what_the_readme_shows(self):
        """Pictures the README shows from a folder of its own would be broken in the builder's copy."""
        for name in ("inside view.png", "hero.png", "unused.png"):
            (self.project / "images").mkdir(exist_ok=True)
            (self.project / "images" / name).write_bytes(b"a picture")
        readme = self.project / "README.md"
        readme.write_text(readme.read_text() + '\n![the inside](images/inside%20view.png)\n<img src="images/hero.png">\n')
        self.assertEqual(kit_zip.main(["--spec", str(self.project / "design" / "design_spec.json")]), 0)
        with zipfile.ZipFile(self.project / "package" / "esp32-sensor-node-kit.zip") as z:
            pictures = sorted(n for n in z.namelist() if "/images/" in n)
        self.assertEqual(pictures, ["esp32-sensor-node/images/hero.png", "esp32-sensor-node/images/inside view.png"])
        shutil.rmtree(self.project / "package")

    def test_the_kit_leaves_out_board_backups(self):
        """KiCAD-MCP-Server and KiCad each keep old copies of the board next to it."""
        spec = self.spec()
        spec["meta"]["workflow"]["electronics_mode"] = "custom_pcb"
        board = self.project / "pcb" / "kicad"
        for name in ("node.kicad_pcb", ".mcp-backups/node.kicad_pcb.20261225", "node-backups/node-2026-12-25.zip"):
            (board / name).parent.mkdir(parents=True, exist_ok=True)
            (board / name).write_text("a board")
        packed = [p.relative_to(board).as_posix() for p in kit_zip.files(spec, self.project) if p.is_relative_to(board)]
        self.assertEqual(packed, ["node.kicad_pcb"])

    def test_kit_zip(self):
        (self.project / "logs").mkdir(exist_ok=True)
        (self.project / "logs" / "x.txt").write_text("tool output")
        self.assertEqual(kit_zip.main(["--spec", str(self.project / "design" / "design_spec.json")]), 0)
        names = zipfile.ZipFile(self.project / "package" / "esp32-sensor-node-kit.zip").namelist()
        self.assertIn("esp32-sensor-node/README.md", names)
        self.assertIn("esp32-sensor-node/guide/renders/S17.png", names)
        self.assertIn("esp32-sensor-node/firmware/src/main.cpp", names)
        self.assertFalse([n for n in names if "/logs/" in n or ".pio" in n])
        shutil.rmtree(self.project / "package")


if __name__ == "__main__":
    unittest.main()
