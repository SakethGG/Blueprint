"""Tests for Phase 5: open ideas through intake (1), the architect (2) and concept approval (3).

The desk timer (examples/desk-timer) is an open idea taken through stages 1-3:
its spec passes, and each planted fault fails with its rule.
"""
from __future__ import annotations

import contextlib
import io
import json
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET
from argparse import Namespace
from pathlib import Path

from gates import feasibility, intake_complete, safety_screen, workflow_fit
from gates.common import FAIL, PASS, UNDECIDED, USAGE, load_spec
from tests.test_phase2 import HAVE_YAML

REPO = Path(__file__).resolve().parent.parent
TIMER = REPO / "examples" / "desk-timer"


def rules(result, severity="error"):
    return [f.rule for f in result.findings if f.severity == severity]


class Timer(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.project = self.tmp / "timer"
        shutil.copytree(TIMER, self.project, ignore=shutil.ignore_patterns("run_state.json", "gate_log.json", "briefs"))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def spec(self):
        return load_spec(self.project / "design" / "design_spec.json")

    def run_gate(self, gate, spec=None):
        return gate.run(spec or self.spec(), self.project, Namespace())


class TestIntake(Timer):
    def test_answered_intake_passes(self):
        self.assertEqual(self.run_gate(intake_complete).status, PASS)

    def test_unanswered_question_waits_for_the_user(self):
        spec = self.spec()
        spec["intake"]["questions"][2]["answer"] = None
        result = self.run_gate(intake_complete, spec)
        self.assertEqual(result.status, UNDECIDED)
        self.assertIn("orchestrator answer", result.render())

    def test_one_round_of_five(self):
        spec = self.spec()
        spec["intake"]["questions"].append(dict(spec["intake"]["questions"][4], id="Q6"))
        self.assertIn("R13", rules(self.run_gate(intake_complete, spec)))

    def test_workflow_questions_are_always_asked(self):
        spec = self.spec()
        spec["intake"]["questions"] = spec["intake"]["questions"][1:]
        self.assertIn("mechanical process", self.run_gate(intake_complete, spec).render())

    def test_answer_must_agree_with_the_workflow(self):
        spec = self.spec()
        spec["intake"]["questions"][0]["answer"] = "CNC machined, please"
        self.assertIn("R15", rules(self.run_gate(intake_complete, spec)))
        self.assertEqual(intake_complete.option_in("CNC machined, please", ("fdm", "cnc")), "cnc")
        self.assertEqual(intake_complete.option_in("off-the-shelf modules", ("custom_pcb", "modules")), "modules")

    def test_assumed_answer_needs_its_assumption(self):
        spec = self.spec()
        spec["intake"]["questions"][4]["answered_by"] = "assumption"
        self.assertIn("R2", rules(self.run_gate(intake_complete, spec)))


class TestSafety(Timer):
    def test_clean_idea_passes(self):
        self.assertEqual(self.run_gate(safety_screen).status, PASS)

    def test_refused_requirements_fail(self):
        for text in ("Switch a 230V lamp on and off", "A taser for self-defence", "Diagnose heart rhythm with ECG",
                     "Trigger the airbag"):
            spec = self.spec()
            spec["requirements"]["functional"][0]["text"] = text
            self.assertEqual(rules(self.run_gate(safety_screen, spec)), ["R9"], text)

    def test_idea_mention_asks_a_person(self):
        (self.project / "design" / "idea.md").write_text("A battery timer, not mains powered.\n")
        result = self.run_gate(safety_screen)
        self.assertEqual(result.status, UNDECIDED)
        self.assertIn("orchestrator confirm", result.render())

    def test_usb_five_volt_is_not_mains(self):
        self.assertEqual(safety_screen.hits("Runs from USB 5 V and a 3.7 V cell"), [])


class TestWorkflowFit(Timer):
    def caps(self, **caps):
        spec = self.spec()
        spec["requirements"]["user_capabilities"] = caps
        return spec

    def test_reference_fits(self):
        self.assertEqual(self.run_gate(workflow_fit).status, PASS)

    def test_print_without_printer_fails_unless_a_service(self):
        self.assertEqual(rules(self.run_gate(workflow_fit, self.caps(soldering=True))), ["R5"])
        self.assertEqual(self.run_gate(workflow_fit, self.caps(soldering=True, print_service=True)).status, PASS)

    def test_cnc_needs_a_service(self):
        spec = self.caps(fdm_printer=True, soldering=True)
        spec["meta"]["workflow"]["mechanical_process"] = "cnc"
        self.assertEqual(rules(self.run_gate(workflow_fit, spec)), ["R5"])

    def test_pcb_without_smd_needs_factory_assembly(self):
        spec = self.caps(fdm_printer=True, soldering=True)
        spec["meta"]["workflow"]["electronics_mode"] = "custom_pcb"
        self.assertEqual(rules(self.run_gate(workflow_fit, spec)), ["R5"])
        spec["pcb"] = {"assembly": "JLCPCB economic"}
        self.assertEqual(self.run_gate(workflow_fit, spec).status, PASS)

    def test_intake_can_record_factory_assembly(self):
        # Stage 1 may not write pcb: the builder's willingness to order assembled boards is a capability
        spec = self.caps(fdm_printer=True, soldering=True, factory_assembly=True)
        spec["meta"]["workflow"]["electronics_mode"] = "custom_pcb"
        self.assertEqual(self.run_gate(workflow_fit, spec).status, PASS)


class TestFeasibility(Timer):
    def test_reference_is_feasible(self):
        result = self.run_gate(feasibility)
        self.assertEqual(result.status, PASS, result.render())

    def test_enclosure_over_the_limit_fails(self):
        spec = self.spec()
        spec["interfaces"]["enclosure_mm"]["z"] = 50
        self.assertEqual(rules(self.run_gate(feasibility, spec)), ["ARCH-1"])

    def test_block_too_big_fails(self):
        spec = self.spec()
        spec["architecture"]["blocks"][1]["size_mm"] = [90, 90, 4]
        self.assertIn("ARCH-2", rules(self.run_gate(feasibility, spec)))

    def test_too_full_fails(self):
        spec = self.spec()
        spec["architecture"]["blocks"][3]["size_mm"] = [70, 70, 30]
        self.assertIn("fill", self.run_gate(feasibility, spec).render())

    def test_concept_must_be_complete(self):
        spec = self.spec()
        for k in ("cost_inr", "build", "links"):
            del spec["architecture"][k]
        self.assertEqual(rules(self.run_gate(feasibility, spec)).count("ARCH-3"), 3)

    def test_over_budget_is_for_the_user(self):
        spec = self.spec()
        spec["meta"]["budget_inr"] = 1000
        result = self.run_gate(feasibility, spec)
        self.assertEqual(result.status, PASS)
        self.assertEqual(rules(result, "warning"), ["ARCH-3"])

    def test_lithium_needs_charger_and_protection(self):
        spec = self.spec()
        spec["requirements"]["functional"][4]["text"] = "Run for a day from an 18650 cell"
        self.assertEqual(rules(self.run_gate(feasibility, spec)), ["R10", "R10"])
        spec["architecture"]["blocks"].append({"id": "power", "function": "charger and protection",
                                               "choice": "TP4056 module with DW01 protection", "covers": ["F5"]})
        self.assertEqual(self.run_gate(feasibility, spec).status, PASS)


@unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
class TestConcept(Timer):
    def test_concept_documents(self):
        from generators import concept_docs
        out = concept_docs.generate(self.spec())
        md = out[concept_docs.MD]
        for heading in ("## What it does", "## How it's built", "## Block diagram", "## Power", "## Cost and time",
                        "## Alternatives weighed", "## Open assumptions", "## Decide"):
            self.assertIn(heading, md)
        self.assertIn("Lead time: 2–7 days", md)
        svg = ET.fromstring(out[concept_docs.SVG])
        labels = {t.text for t in svg.iter("{http://www.w3.org/2000/svg}text")}
        self.assertTrue({"mcu", "leds", "level", "knob", "buzzer"} <= labels)

    def test_a_link_between_two_blocks_of_one_column(self):
        """Power feeds the motor driver, and both hang off the MCU: the line runs between them, whichever is on top."""
        from generators import concept_docs
        for order in (("power", "driver"), ("driver", "power")):
            with self.subTest(top=order[0]):
                spec = {"architecture": {
                    "blocks": [{"id": b, "function": b} for b in ("mcu", *order)],
                    "links": [{"from": "mcu", "to": "power"}, {"from": "mcu", "to": "driver"},
                              {"from": "power", "to": "driver", "signal": "12 V"}]}}
                svg = ET.fromstring(concept_docs.diagram(spec))
                ns = "{http://www.w3.org/2000/svg}"
                x1, y1, x2, y2 = (float(list(svg.iter(f"{ns}line"))[-1].get(k)) for k in ("x1", "y1", "x2", "y2"))
                boxes = {float(b.get("y")): float(b.get("height")) for b in svg.iter(f"{ns}rect") if b.get("y")}
                upper, lower = min(boxes), max(boxes)  # the MCU sits in its own column, halfway between them
                self.assertEqual(x1, x2)
                self.assertEqual((min(y1, y2), max(y1, y2)), (upper + boxes[upper], lower))

    def test_reference_concept_is_current(self):
        from gates import concept_current
        self.assertEqual(self.run_gate(concept_current).status, PASS)


def quiet(*argv):
    from orchestrator.cli import main
    with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
        code = main(list(argv))
    return code, out.getvalue()


@unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
class TestOpenIdeaFlow(unittest.TestCase):
    """An open idea through the orchestrator: questions, the user's answers, the architect, the concept."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.proj = self.tmp / "timer"
        self.ref = load_spec(TIMER / "design" / "design_spec.json")
        self.p = ["--project", str(self.proj)]

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def write(self, **sections):
        f = self.proj / "design" / "design_spec.json"
        spec = json.loads(f.read_text())
        spec.update(sections)
        f.write_text(json.dumps(spec))

    def test_questions_answers_and_approval(self):
        self.assertEqual(quiet("init", str(self.proj), "--idea", (TIMER / "design" / "idea.md").read_text())[0], PASS)
        self.assertEqual(quiet("brief", *self.p, "--stage", "1")[0], PASS)
        self.assertIn("## Your questions", (self.proj / "design" / "briefs" / "1.md").read_text())
        # intake's first pass: questions unanswered, draft requirements
        intake = json.loads(json.dumps(self.ref["intake"]))
        for q in intake["questions"]:
            q.update(answer=None)
            q.pop("answered_by", None)
        self.write(intake=intake, requirements=self.ref["requirements"], meta=self.ref["meta"])
        code, out = quiet("check", *self.p, "--stage", "1")
        self.assertEqual(code, UNDECIDED)
        self.assertIn("answer intake's questions", out)
        self.assertEqual(quiet("approve", *self.p, "--note", "x")[0], USAGE)
        # the user answers one in their own words and takes the rest as recommended
        self.assertEqual(quiet("answer", *self.p, "Q5", "Small: under 80 mm square")[0], PASS)
        code, out = quiet("answer", *self.p, "--accept-recommended")
        self.assertIn("brief --stage 1", out)
        spec = json.loads((self.proj / "design" / "design_spec.json").read_text())
        self.assertEqual([q["answered_by"] for q in spec["intake"]["questions"]],
                         ["recommendation"] * 4 + ["user"])
        self.assertEqual(quiet("brief", *self.p, "--stage", "1")[0], PASS)
        self.assertIn("## The user's answers", (self.proj / "design" / "briefs" / "1.md").read_text())
        self.assertEqual(quiet("check", *self.p, "--stage", "1")[0], PASS)
        # the architect, then the concept the user reads
        self.assertEqual(quiet("brief", *self.p, "--stage", "2")[0], PASS)
        self.write(architecture=self.ref["architecture"], interfaces=self.ref["interfaces"],
                   proofs={"2": self.ref["proofs"]["2"]})  # the architect proves its rails (PROOF-1)
        self.assertEqual(quiet("check", *self.p, "--stage", "2")[0], FAIL)   # no concept written yet
        from generators import concept_docs
        from generators.common import write
        write(self.proj, concept_docs.generate(load_spec(self.proj / "design" / "design_spec.json")))
        self.assertEqual(quiet("brief", *self.p, "--stage", "2")[0], PASS)
        self.assertEqual(quiet("check", *self.p, "--stage", "2")[0], PASS)
        # approval needs the concept to match the spec
        (self.proj / concept_docs.MD).write_text("edited\n")
        code, _ = quiet("approve", *self.p, "--note", "go")
        self.assertEqual(code, USAGE)
        write(self.proj, concept_docs.generate(load_spec(self.proj / "design" / "design_spec.json")))
        self.assertEqual(quiet("approve", *self.p, "--note", "Approved after reading the concept")[0], PASS)


if __name__ == "__main__":
    unittest.main()
