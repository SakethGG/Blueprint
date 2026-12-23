"""Tests for engineering proofs: proof records in the spec, the domain choice, and the proof gates.

See plans/2026-12-23-engineering-proofs.md. Each stage writes its own proofs
under spec["proofs"][<stage id>]; a proof names the decision it backs, the
method and basis, its numbers, and its margin against a required one.
"""
from __future__ import annotations

import copy
import json
import unittest

from gates.common import load_spec
from gates.schema import validate
from tests.test_gates import EXAMPLE, REPO

SCHEMA = json.loads((REPO / "spec" / "design_spec.schema.json").read_text())


def example_spec() -> dict:
    return load_spec(EXAMPLE / "design" / "design_spec.json")


def proof(**over) -> dict:
    p = {
        "id": "P-ELEC-1",
        "claim": "The 3.3 V regulator supplies the peak load with margin",
        "decision": "architecture.power_budget",
        "discipline": "electrical",
        "method": "hand_calc",
        "basis": "Sum of datasheet peak currents against the AMS1117 rating (ELEC-2)",
        "inputs": {"peak_mA": 260},
        "result": {"capacity_mA": 800},
        "limit": {"capacity_mA": 800},
        "margin": 3.08,
        "required_margin": 1.3,
        "evidence": "design/design_spec.json",
    }
    p.update(over)
    return p


def faults(spec: dict) -> list[str]:
    return [where for where, _ in validate(spec, SCHEMA)]


class TestProofSchema(unittest.TestCase):
    def test_a_proof_record_validates(self):
        spec = example_spec()
        spec["proofs"] = {"2": [proof()]}
        self.assertEqual(faults(spec), [])

    def test_unknown_method_fails(self):
        spec = example_spec()
        spec["proofs"] = {"2": [proof(method="gut_feel")]}
        self.assertEqual(faults(spec), ["proofs.2[0].method"])

    def test_unknown_discipline_fails(self):
        spec = example_spec()
        spec["proofs"] = {"2": [proof(discipline="vibes")]}
        self.assertEqual(faults(spec), ["proofs.2[0].discipline"])

    def test_bad_proof_id_fails(self):
        spec = example_spec()
        spec["proofs"] = {"2": [proof(id="proof one")]}
        self.assertEqual(faults(spec), ["proofs.2[0].id"])

    def test_margin_must_be_a_number(self):
        spec = example_spec()
        spec["proofs"] = {"2": [proof(margin="plenty")]}
        self.assertEqual(faults(spec), ["proofs.2[0].margin"])

    def test_proof_needs_its_method_and_numbers(self):
        spec = example_spec()
        p = proof()
        del p["basis"], p["margin"]
        spec["proofs"] = {"2": [p]}
        self.assertEqual(set(faults(spec)), {"proofs.2[0]"})  # one fault per missing key, at the record

    def test_proofs_are_keyed_by_a_real_stage(self):
        spec = example_spec()
        spec["proofs"] = {"4z": [proof()]}
        self.assertEqual(faults(spec), ["proofs.4z"])

    def test_domain_is_a_known_one(self):
        spec = example_spec()
        spec["meta"]["domain"] = "multirotor"
        self.assertEqual(faults(spec), [])
        spec["meta"]["domain"] = "submarine"
        self.assertEqual(faults(spec), ["meta.domain"])

    def test_report_page_limit_is_a_positive_integer(self):
        spec = example_spec()
        spec["requirements"]["constraints"]["report_pages"] = 5
        self.assertEqual(faults(spec), [])
        spec["requirements"]["constraints"]["report_pages"] = 0
        self.assertEqual(faults(spec), ["requirements.constraints.report_pages"])

    def test_fea_studies_and_spice_simulations_validate(self):
        spec = example_spec()
        spec["mechanical"]["studies"] = [{"id": "arm_crash", "part": "case_bottom", "step": "mechanical/step/arm.step",
                                          "study": "proofs/mech/arm_crash/study.json", "proof": "P-MECH-3"}]
        spec.setdefault("electronics", {})["simulations"] = [{"id": "buck_ripple", "deck": "proofs/spice/buck.cir", "proof": "P-ELEC-4",
                                               "measures": {"vripple": {"max": 0.05, "unit": "V"}}}]
        self.assertEqual(faults(spec), [])
        spec["electronics"]["simulations"][0]["measures"]["vripple"]["max"] = "small"
        self.assertEqual(faults(spec), ["electronics.simulations[0].measures.vripple.max"])


class TestProofOwnership(unittest.TestCase):
    """Each stage may write only its own proofs (the interfaces contract, R1)."""

    def test_each_designing_stage_writes_its_own_proofs(self):
        from orchestrator.pipeline import BY_ID
        for sid in ("2", "4a", "4b", "4c", "5", "6", "7"):
            self.assertIn(f"proofs.{sid}", BY_ID[sid].writes, sid)
        self.assertNotIn("proofs", BY_ID["4b"].writes)  # not the whole section

    def test_review_depends_on_every_proof(self):
        from orchestrator.pipeline import BY_ID
        self.assertIn("proofs", BY_ID["9"].depends_on)


if __name__ == "__main__":
    unittest.main()


try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False


@unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
class TestDomainsAndProofPacks(unittest.TestCase):
    """A domain (meta.domain) adds its own rule packs and gates; every designing stage gets the proofs pack."""

    def setUp(self):
        from gates.run import DEFAULT_WORKFLOWS, load_workflows
        self.wf = load_workflows(DEFAULT_WORKFLOWS)

    def brief(self, spec, sid):
        from pathlib import Path
        from orchestrator import brief
        return brief.build(Path("/p"), spec, self.wf, sid, 1, None)

    def test_every_designing_stage_gets_the_proofs_pack(self):
        for sid in ("2", "4a", "4b", "4c", "5", "6", "7", "9"):
            self.assertIn("<!-- rules/proofs/common.md -->", self.brief(example_spec(), sid), sid)
        self.assertNotIn("<!-- rules/proofs/common.md -->", self.brief(example_spec(), "1"))

    def test_multirotor_domain_adds_its_pack(self):
        self.assertNotIn("<!-- rules/domains/multirotor.md -->", self.brief(example_spec(), "2"))
        spec = example_spec()
        spec["meta"]["domain"] = "multirotor"
        for sid in ("2", "4a", "4b", "5", "6", "8", "9"):
            self.assertIn("<!-- rules/domains/multirotor.md -->", self.brief(spec, sid), sid)

    def test_domain_gates_join_the_stage(self):
        from gates.run import gates_for
        wf = {"shared": {2: {"gates": [{"id": "coverage", "script": "gates/coverage.py"}]}},
              "domains": {"multirotor": {"stages": {2: {"gates": [{"id": "flight", "script": "gates/coverage.py"}]}}}}}
        spec = example_spec()
        self.assertEqual([g["id"] for _, g in gates_for(wf, spec, "2")], ["coverage"])
        spec["meta"]["domain"] = "multirotor"
        self.assertEqual([g["id"] for _, g in gates_for(wf, spec, "2")], ["coverage", "flight"])

    def test_changing_the_domain_reruns_the_design(self):
        from orchestrator.pipeline import BY_ID
        for sid in ("2", "4a", "4b", "4c", "5", "6", "8"):
            self.assertTrue(any(d in ("meta", "meta.domain") for d in BY_ID[sid].depends_on), sid)

    def test_every_rule_pack_in_workflows_exists(self):
        import re
        text = (REPO / "workflows" / "workflows.yaml").read_text()
        packs = re.findall(r"^\s*-\s*(rules/\S+\.md)", text, re.M)
        self.assertIn("rules/domains/multirotor.md", packs)
        for p in packs:
            self.assertTrue((REPO / p).exists(), f"workflows.yaml names {p}, which does not exist")


class TestElevatedHazards(unittest.TestCase):
    """Aircraft, spinning blades and big packs aren't refused: they get their domain's rules and a person's OK (R17)."""

    def setUp(self):
        from tests.test_phase5 import Timer
        self.timer = Timer()
        self.timer.setUp()

    def tearDown(self):
        self.timer.tearDown()

    def run_safety(self, spec):
        from gates import safety_screen
        return self.timer.run_gate(safety_screen, spec)

    def drone_spec(self, domain=None):
        spec = self.timer.spec()
        spec["requirements"]["summary"] = "A hexacopter drone that carries a 1 kg payload for 15 minutes"
        if domain:
            spec["meta"]["domain"] = domain
        return spec

    def test_hazard_classes_are_recognised(self):
        from gates import safety_screen
        self.assertEqual(safety_screen.elevated("A quadcopter with 15 inch propellers on a 6S LiPo pack"),
                         ["aircraft", "spinning blades", "high-energy battery"])
        self.assertEqual(safety_screen.elevated("A desk timer on USB with 4 s of buzzer"), [])
        self.assertEqual(safety_screen.hits("A hexacopter drone that carries a 1 kg payload"), [])  # not refused

    def test_a_drone_without_its_domain_fails(self):
        result = self.run_safety(self.drone_spec())
        self.assertIn("R17", [f.rule for f in result.findings if f.severity == "error"])
        self.assertIn("meta.domain", result.render())

    def test_a_drone_in_its_domain_waits_for_a_person(self):
        from gates.common import UNDECIDED
        result = self.run_safety(self.drone_spec("multirotor"))
        self.assertEqual([f.rule for f in result.findings if f.severity == "error"], [])
        self.assertEqual(result.status, UNDECIDED)
        self.assertIn("orchestrator confirm --stage 1 --gate safety_screen", result.render())
        self.assertIn("MR-21", result.render())

    def test_the_users_own_words_count(self):
        from gates.common import UNDECIDED
        (self.timer.project / "design" / "idea.md").write_text("I want a drone that can carry 1 kg.\n")
        result = self.run_safety(self.timer.spec())  # intake wrote a desk timer: the idea still says drone
        self.assertIn("R17", [f.rule for f in result.findings if f.severity == "error"])

    def test_still_refuses_weapons_on_a_drone(self):
        spec = self.drone_spec("multirotor")
        spec["requirements"]["functional"][0]["text"] = "Drop explosives on a target"
        self.assertIn("R9", [f.rule for f in self.run_safety(spec).findings if f.severity == "error"])
