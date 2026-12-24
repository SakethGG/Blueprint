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


# ---------------------------------------------------------------------------
# Stage 2 proof gates
# ---------------------------------------------------------------------------
def rail_proof(rail: str, margin: float, **over) -> dict:
    p = proof(id=f"P-ELEC-{abs(hash(rail)) % 90 + 10}", decision=f"architecture.power_budget#{rail}", kind="power_rail",
              claim=f"The {rail} rail supplies its peak load with margin", margin=margin, required_margin=1.3)
    p.update(over)
    return p


def with_rail_proofs(spec: dict) -> dict:
    spec["proofs"] = {"2": [rail_proof("5V_USB", 500 / 371, id="P-ELEC-1"),
                            rail_proof("3V3", 500 / 371, id="P-ELEC-2")]}
    return spec


def run_gate(gate, spec, **opts):
    from argparse import Namespace
    return gate.run(spec, EXAMPLE, Namespace(**opts))


def errors(result) -> list[str]:
    return [f.rule for f in result.findings if f.severity == "error"]


class TestProofsComplete(unittest.TestCase):
    def test_stage_with_its_proofs_passes(self):
        from gates import proofs_complete
        from gates.common import PASS
        result = run_gate(proofs_complete, with_rail_proofs(example_spec()), stage="2")
        self.assertEqual(result.status, PASS, result.render())

    def test_a_rail_without_a_proof_fails(self):
        from gates import proofs_complete
        spec = with_rail_proofs(example_spec())
        spec["proofs"]["2"].pop()
        result = run_gate(proofs_complete, spec, stage="2")
        self.assertIn("PROOF-1", errors(result))
        self.assertIn("3V3", result.render())

    def test_margin_under_the_required_one_fails(self):
        from gates import proofs_complete
        spec = with_rail_proofs(example_spec())
        spec["proofs"]["2"][0]["margin"] = 1.1
        self.assertIn("PROOF-2", errors(run_gate(proofs_complete, spec, stage="2")))

    def test_required_margin_below_the_rule_fails(self):
        from gates import proofs_complete
        spec = with_rail_proofs(example_spec())
        spec["proofs"]["2"][0]["required_margin"] = 1.0  # PROOF-2 says 1.3 for a power rail
        self.assertIn("PROOF-2", errors(run_gate(proofs_complete, spec, stage="2")))

    def test_a_proof_must_say_its_kind(self):
        from gates import proofs_complete
        spec = with_rail_proofs(example_spec())
        del spec["proofs"]["2"][0]["kind"]
        self.assertIn("PROOF-2", errors(run_gate(proofs_complete, spec, stage="2")))

    def test_rail_proof_must_match_the_power_budget(self):
        from gates import proofs_complete
        spec = with_rail_proofs(example_spec())
        spec["proofs"]["2"][0]["margin"] = 2.0  # the budget gives 500 / 371 = 1.35
        self.assertIn("PROOF-9", errors(run_gate(proofs_complete, spec, stage="2")))

    def test_a_battery_rails_run_time_is_its_own_proof(self):
        """PROOF-1 asks for both: what the cell can give at the peak, and how long it lasts."""
        from gates import proofs_complete
        from gates.common import PASS
        spec = with_rail_proofs(example_spec())
        rail = spec["architecture"]["power_budget"][0]["rail"]
        run_time = proof(id="P-ELEC-8", decision=f"architecture.power_budget#{rail}", kind="requirement", margin=8.66,
                         required_margin=1.0)
        spec["proofs"]["2"].append(run_time)
        self.assertEqual(run_gate(proofs_complete, spec, stage="2").status, PASS)
        spec["proofs"]["2"] = [p for p in spec["proofs"]["2"] if p is run_time or not p["decision"].endswith(f"#{rail}")]
        result = run_gate(proofs_complete, spec, stage="2")
        self.assertEqual(errors(result), ["PROOF-1"], "how long it lasts doesn't show that it carries the peak")
        self.assertIn("power_rail", result.render())

    def test_simulation_needs_an_agreeing_hand_calc(self):
        from gates import proofs_complete
        from gates.common import PASS
        spec = with_rail_proofs(example_spec())
        fea = proof(id="P-MECH-1", decision="mechanical.parts", discipline="mechanical", method="fea", kind="strength",
                    margin=2.4, required_margin=1.5, evidence="design/design_spec.json")
        spec["proofs"]["4b"] = [fea]
        self.assertIn("PROOF-3", errors(run_gate(proofs_complete, spec, stage="4b")))   # no cross-check
        fea["cross_check"] = "P-MECH-1h"
        hand = proof(id="P-MECH-1h", decision="mechanical.parts", discipline="mechanical", kind="strength",
                     margin=1.5, required_margin=1.5)
        spec["proofs"]["4b"].append(hand)
        self.assertIn("PROOF-3", errors(run_gate(proofs_complete, spec, stage="4b")))   # 2.4 vs 1.5: 38% apart
        hand["margin"] = 2.1                                                              # 12.5% apart
        self.assertEqual(run_gate(proofs_complete, spec, stage="4b").status, PASS)

    def test_evidence_file_must_exist(self):
        from gates import proofs_complete
        spec = with_rail_proofs(example_spec())
        spec["proofs"]["2"][0]["evidence"] = "proofs/missing.txt"
        self.assertIn("PROOF-4", errors(run_gate(proofs_complete, spec, stage="2")))

    def test_decision_must_be_a_spec_path(self):
        from gates import proofs_complete
        spec = with_rail_proofs(example_spec())
        spec["proofs"]["2"].append(proof(id="P-ELEC-7", decision="architecture.motors", kind="requirement",
                                         required_margin=1.0))
        self.assertIn("PROOF-9", errors(run_gate(proofs_complete, spec, stage="2")))

    def decided(self, path, record, name=None, **inputs):
        """The findings on a proof about one record of the spec, that was worked out from these inputs."""
        from gates import proofs_complete
        spec = with_rail_proofs(example_spec())
        section, key = path.split(".")
        records = record if isinstance(record, list) else [record]
        spec[section][key] = records
        spec["proofs"]["5"] = [proof(id="P-MECH-9", decision=f"{path}#{name or records[0]['id']}", kind="requirement",
                                     required_margin=1.0, inputs=inputs)]
        return run_gate(proofs_complete, spec, stage="5")

    def test_a_decision_names_something_that_is_there(self):
        arm = {"id": "arm", "material": "PETG"}
        self.assertEqual(errors(self.decided("mechanical.parts", arm)), [])
        result = self.decided("mechanical.parts", arm, name="armm")
        self.assertEqual(errors(result), ["PROOF-9"])
        self.assertIn("mechanical.parts has no 'armm'", result.render())

    def test_a_proof_goes_stale_when_the_spec_changes(self):
        """Its inputs repeat the record it's about, so a number that differs there was changed since."""
        regulator = {"id": "u2", "vin_max_V": 5.0, "vout_V": 3.3, "theta_ja_C_W": 184, "kind": "ldo", "i_avg_mA": 120}
        bearing = {"id": "top", "designation": "608-2RS", "radial_N": 80, "kind": "ball", "shaft": "spindle", "length_mm": 7}
        joint = {"id": "lid", "into": "nut", "grip_mm": 2.5}
        arm = {"id": "arm", "material": "PETG, black"}
        for path, record, inputs, stale in (
            ("electronics.regulators", regulator, {"vin_max_V": 5.0, "vout_V": 3.3, "theta_ja_C_W": 184.0}, None),
            ("electronics.regulators", regulator, {"vin_max_V": 4.95}, None),  # rounding
            ("electronics.regulators", regulator, {"vin_max_V": 4.2}, "vin_max_V 4.2"),
            ("electronics.regulators", regulator, {"load_A": 0.12}, None),
            ("electronics.regulators", regulator, {"load_A": 0.3}, None),  # proved for more than it carries
            ("electronics.regulators", regulator, {"load_A": 0.1}, "load_A 0.1"),
            ("electronics.regulators", dict(regulator, kind="charger"), {"charge_A": 0.1}, "charge_A 0.1"),
            ("mechanical.bearings", bearing, {"designation": "608", "radial_N": 80}, None),
            ("mechanical.bearings", bearing, {"designation": "608", "radial_N": 40}, "radial_N 40"),
            ("mechanical.bearings", bearing, {"designation": "625"}, "designation 625"),
            # the same word for something else: a motor's kind, a fit's shaft, a beam's length
            ("mechanical.bearings", bearing, {"kind": "steady", "shaft": "g6", "length_mm": 40}, None),
            ("mechanical.joints", joint, {"into": "nut", "grip_mm": 2.5}, None),
            ("mechanical.joints", joint, {"into": "heat_set_insert"}, "into heat_set_insert"),
            ("mechanical.parts", arm, {"material": "petg", "load_N": 10}, None),
            ("mechanical.parts", arm, {"material": "PLA"}, "material PLA"),
            ("mechanical.parts", {"id": "arm", "material": "PA12"}, {"material": "nylon"}, None),  # no data on PA12
            ("electronics.i2c_buses", {"id": "main", "devices": ["imu", "display"]}, {"devices": 2}, None),
        ):
            with self.subTest(path=path, inputs=inputs):
                result = self.decided(path, record, **inputs)
                self.assertEqual(errors(result), ["PROOF-9"] if stale else [], result.render())
                self.assertIn(stale or "PASSED", result.render())

    def test_a_board_with_two_jobs_has_two_records(self):
        """A charger and a boost on one ready-made board share its id. A proof is about the one its numbers fit."""
        board = [{"id": "power", "kind": "charger", "vin_max_V": 5.5, "i_avg_mA": 500},
                 {"id": "power", "kind": "boost", "vin_max_V": 4.2, "i_avg_mA": 100}]
        for inputs, stale in (({"vin_max_V": 5.5, "charge_A": 0.5}, None), ({"vin_max_V": 4.2, "load_A": 0.1}, None),
                              ({"vin_max_V": 12}, "vin_max_V 12"), ({"vin_max_V": 5.5, "charge_A": 0.2}, "charge_A 0.2")):
            with self.subTest(inputs=inputs):
                result = self.decided("electronics.regulators", board, **inputs)
                self.assertEqual(errors(result), ["PROOF-9"] if stale else [], result.render())
                self.assertIn(stale or "PASSED", result.render())

    def test_an_id_names_one_proof(self):
        """A cross-check finds its proof by id, and a calculator numbers on from whatever id it's given."""
        from gates import proofs_complete
        from gates.common import PASS
        spec = with_rail_proofs(example_spec())
        taken = spec["proofs"]["2"][0]
        spec["proofs"]["4a"] = [dict(taken, decision="electronics")]
        result = run_gate(proofs_complete, spec, stage="4a")
        self.assertEqual(errors(result), ["PROOF-9"])
        self.assertIn(f"{taken['id']} is already a proof of stage 2", result.render())
        self.assertIn("P-ELEC-3", result.render())  # the next free number
        self.assertEqual(run_gate(proofs_complete, spec, stage="2").status, PASS, "the stage that had it first keeps it")
        spec["proofs"]["4a"] = [dict(taken, id="P-ELEC-3", decision="electronics")] * 2
        self.assertEqual(errors(run_gate(proofs_complete, spec, stage="4a")), ["PROOF-9"], "twice in one stage")

    def test_high_risk_proof_needs_a_bench_test(self):
        from gates import proofs_complete
        spec = with_rail_proofs(example_spec())
        p = proof(id="P-MECH-2", decision="mechanical.parts", discipline="mechanical", kind="strength_critical",
                  margin=2.5, required_margin=2.0)
        spec["proofs"]["4b"] = [p]
        self.assertIn("PROOF-8", errors(run_gate(proofs_complete, spec, stage="4b")))
        p["test"] = "Hang 1.5 x the limit load from the arm tip: no permanent bend"
        self.assertNotIn("PROOF-8", errors(run_gate(proofs_complete, spec, stage="4b")))

    # -- stage 4a: the heat of each regulator the design adds
    LDO = {"id": "u2", "part": "AP2112K-3.3", "kind": "ldo", "vin_min_V": 3.6, "vin_max_V": 4.2, "vout_V": 3.3, "theta_ja_C_W": 184}

    def at_4a(self, regulators, *proofs):
        from gates import proofs_complete
        spec = with_rail_proofs(example_spec())
        spec["electronics"]["regulators"] = regulators
        spec["proofs"]["4a"] = list(proofs)
        return run_gate(proofs_complete, spec, stage="4a")

    def test_a_regulators_heat_needs_a_proof(self):
        from gates.common import PASS
        result = self.at_4a([self.LDO])
        self.assertEqual(errors(result), ["PROOF-1"])
        self.assertIn("electronics.regulators#u2", result.render())
        self.assertIn("calc ldo", result.render())
        heat = proof(id="P-ELEC-3", decision="electronics.regulators#u2", kind="junction_temp", margin=4.2,
                     required_margin=1.0, test="Run it at full load and measure it: under 115 °C")
        self.assertEqual(self.at_4a([self.LDO], heat).status, PASS)

    def test_a_switching_regulators_heat_has_its_own_calculator(self):
        """And a proof about its inductor says nothing about its heat."""
        buck = dict(self.LDO, kind="buck", efficiency=0.9)
        inductor = proof(id="P-ELEC-3", decision="electronics.regulators#u2", kind="requirement", margin=1.5, required_margin=1.0)
        result = self.at_4a([buck], inductor)
        self.assertEqual(errors(result), ["PROOF-1"])
        self.assertIn("calc junction", result.render())
        self.assertIn("junction_temp", result.render())

    def test_a_chargers_heat_has_its_own_calculator(self):
        charger = {"id": "u4", "kind": "charger", "theta_ja_C_W": 130}
        result = self.at_4a([charger])
        self.assertEqual(errors(result), ["PROOF-1"])
        self.assertIn("calc charger", result.render())

    def test_a_ready_made_converter_is_covered_by_its_rail(self):
        from gates.common import PASS
        module = {k: v for k, v in self.LDO.items() if k != "theta_ja_C_W"} | {"kind": "buck"}
        self.assertEqual(self.at_4a([module]).status, PASS)

    def test_a_design_that_adds_no_regulator_says_so(self):
        from gates.common import PASS, UNDECIDED
        self.assertEqual(self.at_4a([]).status, PASS)
        self.assertEqual(self.at_4a(None).status, UNDECIDED)

    # -- stage 4b: every part says what it carries, and one that carries something is proved to hold it
    def at_4b(self, load, material="PETG", **over):
        from gates import proofs_complete
        spec = example_spec()
        spec["mechanical"]["parts"] = [{"id": "case", "material": "PLA", "load": "none"},
                                       {"id": "arm", "material": material, **({"load": load} if load else {})}]
        spec["proofs"] = {"4b": [proof(**{"id": "P-MECH-1", "decision": "mechanical.parts#arm", "discipline": "mechanical",
                                          "test": "Hang 1.5 kg on it: it springs back", **over})] if over else []}
        return run_gate(proofs_complete, spec, stage="4b")

    LAMP = "the lamp, 10 N at the tip"

    def test_a_part_that_carries_something_needs_a_proof(self):
        from gates.common import PASS
        self.assertEqual(self.at_4b("none").status, PASS)
        self.assertEqual(self.at_4b("None: it only covers the board").status, PASS)
        result = self.at_4b(self.LAMP)
        self.assertEqual(errors(result), ["PROOF-1"])
        self.assertIn("mechanical.parts#arm", result.render())
        self.assertEqual(errors(self.at_4b(self.LAMP, kind="deflection", margin=1.2, required_margin=1.0)), ["PROOF-1"],
                         "how far it sags doesn't show that it holds")
        self.assertEqual(self.at_4b(self.LAMP, kind="brittle", margin=4.0, required_margin=3.0).status, PASS)

    def test_plastic_is_proved_as_brittle(self):
        from gates.common import PASS
        metal = {"kind": "strength", "margin": 2.0, "required_margin": 1.5}
        self.assertEqual(self.at_4b(self.LAMP, "6061-T6", **metal).status, PASS)
        self.assertEqual(errors(self.at_4b(self.LAMP, "PETG", **metal)), ["PROOF-2"])

    def test_a_part_that_does_not_say_what_it_carries_is_not_checked(self):
        from gates.common import UNDECIDED
        result = self.at_4b("")
        self.assertEqual(result.status, UNDECIDED)
        self.assertIn("PROOF-6", result.render())
        self.assertIn("arm", result.render())

    # -- stage 5 with a custom PCB: the copper of each rail that carries real current
    def at_5(self, peak_mA, mode="custom_pcb", **over):
        from gates import proofs_complete
        spec = example_spec()
        spec["meta"]["workflow"]["electronics_mode"] = mode
        spec["architecture"]["power_budget"] = [{"rail": "5V", "source": "USB", "capacity_mA": 3000,
                                                 "loads_mA": {"motor": {"peak": peak_mA, "avg": 100}}}]
        spec["proofs"] = {"5": [proof(**{"id": "P-ELEC-9", "decision": "architecture.power_budget#5V", "kind": "pcb_copper",
                                         "required_margin": 1.0, **over})] if over else []}
        return run_gate(proofs_complete, spec, stage="5")

    def test_a_rail_that_carries_real_current_needs_its_copper_proved(self):
        from gates.common import PASS
        result = self.at_5(2000)
        self.assertEqual(errors(result), ["PROOF-1"])
        self.assertIn("architecture.power_budget#5V", result.render())
        self.assertIn("calc trace", result.render())
        self.assertEqual(self.at_5(2000, inputs={"load_A": 2.0, "width_mm": 1.5}).status, PASS)
        self.assertEqual(self.at_5(499).status, PASS)
        self.assertEqual(errors(self.at_5(2000, kind="power_rail", margin=1.5, required_margin=1.3)), ["PROOF-1"],
                         "what the source can give says nothing about the track")

    def test_the_copper_is_proved_at_the_rails_peak(self):
        result = self.at_5(2000, inputs={"load_A": 0.5, "width_mm": 0.5})
        self.assertEqual(errors(result), ["PROOF-9"])
        self.assertIn("2 A", result.render())

    def test_wires_are_the_wiring_gates_job(self):
        from gates.common import UNDECIDED
        self.assertEqual(self.at_5(2000, mode="modules").status, UNDECIDED)

    def test_under_that_current_any_track_will_do(self):
        from calc.electrical import track_rise_C
        from gates.proofs_complete import COPPER_MA
        self.assertLess(track_rise_C(COPPER_MA / 1000, 0.127, 1.0), 10)
        self.assertGreater(track_rise_C(2 * COPPER_MA / 1000, 0.127, 1.0), 20)

    def test_the_final_review_judges_every_stage(self):
        """Stage 9 names no stage: a stage that wrote no proofs is judged too."""
        from gates import proofs_complete
        from gates.common import PASS
        spec = with_rail_proofs(example_spec())
        self.assertEqual(run_gate(proofs_complete, spec).status, PASS)
        spec["mechanical"]["parts"][0]["load"] = self.LAMP
        self.assertEqual(errors(run_gate(proofs_complete, spec)), ["PROOF-1"])

    def test_nothing_to_judge_is_not_checked(self):
        from gates import proofs_complete
        from gates.common import UNDECIDED
        spec = example_spec()
        del spec["architecture"]["power_budget"]
        spec.pop("proofs", None)
        self.assertEqual(run_gate(proofs_complete, spec, stage="2").status, UNDECIDED)

    def test_multirotor_stage_2_needs_its_flight_proofs(self):
        from gates import proofs_complete
        spec = with_rail_proofs(example_spec())
        spec["meta"]["domain"] = "multirotor"
        result = run_gate(proofs_complete, spec, stage="2")
        self.assertIn("PROOF-1", errors(result))
        self.assertIn("thrust_to_weight", result.render())


def flight(**over) -> dict:
    """A plausible quadcopter: illustrative numbers for the tests, not a design."""
    f = {
        "motors": 4,
        "cells": 6,
        "mass_budget_g": {"frame": 900, "motors": 800, "escs": 160, "props": 120, "battery": 1600,
                          "avionics": 350, "landing_gear": 200, "payload": 1000},
        "contingency_pct": 10,
        "mtow_g": 5643,
        "payload_g": 1000,
        "battery": {"capacity_mAh": 12000, "c_rating": 25},
        "motor": {"max_current_A": 40},
        "esc": {"continuous_A": 50, "burst_A": 60, "cells_max": 6},
        "prop": {"diameter_in": 15},
        "thrust_table": {"voltage_V": 22.2, "source": "https://example.com/motor-test",
                         "points": [{"throttle_pct": 40, "thrust_g": 900, "current_A": 4.5},
                                    {"throttle_pct": 50, "thrust_g": 1250, "current_A": 6.8},
                                    {"throttle_pct": 60, "thrust_g": 1650, "current_A": 9.8},
                                    {"throttle_pct": 70, "thrust_g": 2050, "current_A": 13.5},
                                    {"throttle_pct": 80, "thrust_g": 2450, "current_A": 18.0},
                                    {"throttle_pct": 90, "thrust_g": 2850, "current_A": 23.0},
                                    {"throttle_pct": 100, "thrust_g": 3300, "current_A": 28.0, "rpm": 8000}]},
        "avionics_current_A": 1.5,
        "usable_fraction": 0.8,
        "required_flight_time_min": 15,
    }
    f.update(over)
    return f


def drone(**over) -> dict:
    spec = example_spec()
    spec["meta"]["domain"] = "multirotor"
    spec["architecture"]["flight"] = flight(**over)
    return spec


class TestMultirotorPerformance(unittest.TestCase):
    def check(self, spec):
        from gates import multirotor_performance
        return run_gate(multirotor_performance, spec)

    def test_a_sound_quad_passes(self):
        from gates.common import PASS
        result = self.check(drone())
        self.assertEqual(result.status, PASS, result.render())

    def test_numbers(self):
        from gates import multirotor_performance
        n = multirotor_performance.numbers(flight())
        self.assertAlmostEqual(n["thrust_to_weight"], 2.093, places=2)   # 3300 x (21.0/22.2)^2 x 4 / 5643
        self.assertAlmostEqual(n["hover_throttle_pct"], 58.2, places=1)
        self.assertAlmostEqual(n["flight_time_min"], 16.3, places=1)    # 9.6 Ah over 35.4 A
        self.assertAlmostEqual(n["max_current_A"], 36.08, places=1)     # 28 A x (25.2/22.2)^2, full charge
        self.assertAlmostEqual(n["tip_speed_mps"], 181.2, places=0)

    def test_too_little_thrust_fails(self):
        f = flight()
        f["thrust_table"]["points"][-1]["thrust_g"] = 2800
        self.assertIn("MR-2", errors(self.check(drone(thrust_table=f["thrust_table"]))))

    def test_hovering_too_high_on_the_throttle_fails(self):
        f = flight()
        f["thrust_table"]["points"][1]["thrust_g"] = 1000
        f["thrust_table"]["points"][2]["thrust_g"] = 1300
        self.assertIn("MR-3", errors(self.check(drone(thrust_table=f["thrust_table"]))))

    def test_short_flight_fails(self):
        self.assertIn("MR-4", errors(self.check(drone(battery={"capacity_mAh": 9000, "c_rating": 25}))))

    def test_weak_battery_fails(self):
        self.assertIn("MR-5", errors(self.check(drone(battery={"capacity_mAh": 12000, "c_rating": 15}))))

    def test_small_esc_fails(self):
        self.assertIn("MR-6", errors(self.check(drone(esc={"continuous_A": 40, "burst_A": 60, "cells_max": 6}))))

    def test_fast_prop_tips_fail(self):
        f = flight()
        f["thrust_table"]["points"][-1]["rpm"] = 9500
        self.assertIn("MR-7", errors(self.check(drone(thrust_table=f["thrust_table"]))))

    def test_take_off_weight_must_match_the_mass_budget(self):
        self.assertIn("MR-1", errors(self.check(drone(mtow_g=5000))))

    def test_flight_proofs_must_match(self):
        spec = drone()
        spec["proofs"] = {"2": [proof(id="P-FLT-1", decision="architecture.flight", discipline="flight",
                                      kind="thrust_to_weight", margin=2.5, required_margin=2.0)]}
        self.assertIn("PROOF-9", errors(self.check(spec)))

    def test_no_flight_data_is_not_checked(self):
        from gates.common import UNDECIDED
        spec = example_spec()
        spec["meta"]["domain"] = "multirotor"
        self.assertEqual(self.check(spec).status, UNDECIDED)


@unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
class TestGateArgs(unittest.TestCase):
    """A gate entry in workflows.yaml may pass arguments to its script (args: [...])."""

    def test_args_reach_the_script(self):
        import tempfile
        from pathlib import Path
        import yaml
        from gates import run as runner
        from gates.common import FAIL, PASS
        with tempfile.TemporaryDirectory() as tmp:
            wf = Path(tmp) / "workflows.yaml"
            spec = str(EXAMPLE / "design" / "design_spec.json")
            gate = {"id": "power", "script": "gates/power_budget.py"}
            wf.write_text(yaml.safe_dump({"shared": {"2": {"gates": [gate]}}}))
            self.assertEqual(runner.main(["--spec", spec, "--stage", "2", "--workflows", str(wf), "--no-log"]), PASS)
            gate["args"] = ["--min-margin", "500"]
            wf.write_text(yaml.safe_dump({"shared": {"2": {"gates": [gate]}}}))
            self.assertEqual(runner.main(["--spec", spec, "--stage", "2", "--workflows", str(wf), "--no-log"]), FAIL)


class TestSeveralBoards(unittest.TestCase):
    """A design may have several custom PCBs (a flight controller and a power board): interfaces.boards."""

    def boards(self) -> dict:
        return {"fc": {"function": "flight controller", "outline_mm": {"shape": "rect", "w": 40, "h": 40, "thickness": 1.6},
                       "mounting_holes": [{"x": 4.75, "y": 4.75, "d": 3.2}], "mcu_ref": "U1",
                       "connectors": [{"ref": "J1", "type": "USB-C", "edge": "left", "pos_mm": 20}]},
                "pdb": {"function": "power distribution", "outline_mm": {"shape": "rect", "w": 90, "h": 60, "thickness": 2.0},
                        "mounting_holes": [{"x": 4, "y": 4, "d": 3.2}], "connectors": []}}

    def test_boards_validate(self):
        spec = example_spec()
        spec["interfaces"]["boards"] = self.boards()
        self.assertEqual(faults(spec), [])

    def test_bad_connector_edge_fails(self):
        spec = example_spec()
        b = self.boards()
        b["fc"]["connectors"][0]["edge"] = "middle"
        spec["interfaces"]["boards"] = b
        self.assertEqual(faults(spec), ["interfaces.boards.fc.connectors[0].edge"])

    def test_board_needs_an_outline(self):
        spec = example_spec()
        b = self.boards()
        del b["pdb"]["outline_mm"]
        spec["interfaces"]["boards"] = b
        self.assertEqual(faults(spec), ["interfaces.boards.pdb"])


class TestConceptShowsProofs(unittest.TestCase):
    """The user approves the concept knowing its proofs: each claim, margin and the least margin allowed."""

    def test_concept_lists_the_architects_proofs(self):
        from generators import concept_docs
        spec = with_rail_proofs(example_spec())
        spec["proofs"]["2"][1]["notes"] = "Thin margin: watch it"
        md = concept_docs.generate(spec)[concept_docs.MD]
        self.assertIn("## Engineering proofs", md)
        self.assertIn("The 3V3 rail supplies its peak load with margin", md)
        self.assertIn("1.35", md)          # the margin
        self.assertIn("1.3", md)           # the least margin allowed
        self.assertIn("Thin margin: watch it", md)

    def test_no_proofs_no_section(self):
        from generators import concept_docs
        spec = example_spec()
        spec.pop("proofs", None)
        self.assertNotIn("## Engineering proofs", concept_docs.generate(spec)[concept_docs.MD])
