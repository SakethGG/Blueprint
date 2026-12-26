"""Tests for the orchestrator.

A project is walked through the pipeline with the example spec standing in for
the agents: each test copies in only the fields a stage owns, as its agent
would, then checks the stage with the real gates. Needs PyYAML.
"""
from __future__ import annotations

import contextlib
import io
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from gates.common import FAIL, PASS, UNDECIDED, USAGE
from orchestrator import agent_sdk, pipeline
from orchestrator import brief as briefs
from orchestrator.state import RunState

REPO = Path(__file__).resolve().parent.parent
EXAMPLE = json.loads((REPO / "examples" / "esp32-sensor-node" / "design" / "design_spec.json").read_text())

try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False


def tool_free_workflows(folder: Path) -> Path:
    """workflows.yaml with 4b's and 4c's tool gates swapped for agent-run ones.

    The walkthrough tests the orchestrator, not cad or PlatformIO; test_phase2
    covers those gates.
    """
    import yaml
    wf = yaml.safe_load((REPO / "workflows" / "workflows.yaml").read_text())
    wf["mechanical_process"]["fdm"]["gates"]["4b"] = [
        {"id": "fdm_dfm", "run": "cad model dfm", "pass": "OK"},
        {"id": "fdm_slice", "run": "slicer", "pass": "sliced"}]
    wf["shared"]["4c"]["gates"] = [{"id": "firmware_build", "run": "pio run", "pass": "builds"}]
    out = folder / "workflows.yaml"
    out.write_text(yaml.safe_dump(wf, sort_keys=False))
    return out


def cli(*argv: str) -> int:
    from orchestrator.cli import main
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return main(list(argv))


@unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
class Walkthrough(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.project = self.tmp / "node"
        self.workflows = tool_free_workflows(self.tmp)
        self.assertEqual(cli("init", str(self.project), "--idea", "A desk weather display", "--name", "node"), PASS)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    # -- helpers ---------------------------------------------------------------
    @property
    def spec_file(self) -> Path:
        return self.project / "design" / "design_spec.json"

    def spec(self) -> dict:
        return json.loads(self.spec_file.read_text())

    def edit(self, fn) -> None:
        spec = self.spec()
        fn(spec)
        self.spec_file.write_text(json.dumps(spec, indent=2))

    def put(self, *paths: str) -> None:
        """Copy fields from the example, as the stage's agent would write them."""
        def fn(spec):
            for p in paths:
                head, _, tail = p.partition(".")
                if tail:
                    spec.setdefault(head, {})[tail] = json.loads(json.dumps(EXAMPLE[head][tail]))
                else:
                    spec[head] = json.loads(json.dumps(EXAMPLE[head]))
        self.edit(fn)

    def status(self) -> dict[str, str]:
        return RunState(self.project).statuses(self.spec())

    def p(self, *argv: str) -> int:
        return cli(argv[0], "--project", str(self.project), "--workflows", str(self.workflows), *argv[1:])

    def stage(self, sid: str, *paths: str, check_args: tuple = ()) -> int:
        self.assertEqual(self.p("brief", "--stage", sid), PASS)
        self.put(*paths)
        if sid == "2":
            self.write_concept()
        return self.p("check", "--stage", sid, *check_args)

    def write_concept(self) -> None:
        """The architect writes the concept the user approves (generators.concept_docs)."""
        from generators import concept_docs
        from generators.common import write
        write(self.project, concept_docs.generate(self.spec()))

    def through_approval(self) -> None:
        self.assertEqual(self.stage("1", "meta", "requirements", "assumptions", "intake"), PASS)
        self.assertEqual(self.stage("2", "architecture", "interfaces", "proofs.2"), PASS)
        self.assertEqual(self.p("approve", "--note", "go"), PASS)

    # -- tests -----------------------------------------------------------------
    def test_new_project(self):
        st = self.status()
        self.assertEqual(st["1"], "ready")
        self.assertTrue(all(v == "waiting" for k, v in st.items() if k != "1"))
        self.assertTrue((self.project / "design" / "idea.md").exists())
        self.assertEqual(cli("init", str(self.project), "--idea", "again"), USAGE)  # never overwrites

    def test_cannot_skip_ahead(self):
        self.assertEqual(self.p("brief", "--stage", "2"), USAGE)
        self.assertEqual(self.p("check", "--stage", "1"), USAGE)  # not briefed yet
        self.assertEqual(self.p("approve", "--note", "ok"), USAGE)

    def test_happy_path_to_parallel_stages(self):
        self.assertEqual(self.stage("1", "meta", "requirements", "assumptions", "intake"), PASS)
        self.assertEqual(self.status()["2"], "ready")
        self.assertEqual(self.stage("2", "architecture", "interfaces", "proofs.2"), PASS)
        self.assertEqual(self.status()["3"], "awaiting_approval")
        self.assertEqual(self.p("approve", "--note", "Approved: FDM + modules"), PASS)
        st = self.status()
        self.assertEqual([st[s] for s in ("4a", "4b", "4c", "5")], ["ready", "ready", "ready", "waiting"])
        log = json.loads((self.project / "design" / "gate_log.json").read_text())
        self.assertEqual(log[-1]["gate"], "concept_approval")
        self.assertEqual(log[-1]["source"], "user")

    def test_external_results_from_handover_file(self):
        self.through_approval()
        self.assertEqual(self.p("brief", "--stage", "4b"), PASS)
        self.put("mechanical")
        self.assertEqual(self.p("check", "--stage", "4b"), UNDECIDED)  # cad results pending
        self.assertEqual(self.status()["4b"], "unproven")
        logs = self.project / "logs"
        logs.mkdir()
        (logs / "dfm.txt").write_text("case_bottom ... OK\n")
        ext = self.project / "design" / "external"
        ext.mkdir()
        (ext / "4b.json").write_text(json.dumps({"fdm_dfm": {"exit": 0, "log": "logs/dfm.txt"},
                                                  "fdm_slice": {"exit": 0, "log": "logs/dfm.txt"}}))
        self.assertEqual(self.p("check", "--stage", "4b"), PASS)
        evidence = [e for e in json.loads((self.project / "design" / "gate_log.json").read_text())
                    if e["gate"] == "fdm_dfm" and e.get("status") == 0]
        self.assertIn("OK", evidence[-1]["evidence"])

    def test_contract_blocks_writes_outside_the_stage(self):
        self.through_approval()
        self.assertEqual(self.p("brief", "--stage", "4a"), PASS)
        self.put("wiring.modules", "wiring.connections")
        self.edit(lambda s: s["interfaces"]["pin_map"].update(LED={"pin": "GPIO4", "dir": "out"}))
        self.assertEqual(self.p("check", "--stage", "4a", "--offline"), FAIL)
        self.assertIn("interfaces.pin_map.LED", RunState(self.project).record("4a")["feedback"])

    def test_a_stage_writes_only_its_own_proofs(self):
        proof = {"id": "P-ELEC-9", "claim": "c", "decision": "wiring.modules", "discipline": "electrical",
                 "method": "hand_calc", "basis": "b", "result": {}, "margin": 2.0, "required_margin": 1.3}
        self.through_approval()
        self.assertEqual(self.p("brief", "--stage", "4a"), PASS)
        self.put("wiring.modules", "wiring.connections")
        self.edit(lambda s: s.setdefault("proofs", {}).update({"4a": [proof]}))
        self.p("check", "--stage", "4a", "--offline")
        self.assertNotIn("contract", RunState(self.project).record("4a").get("feedback", ""))
        self.assertEqual(self.p("brief", "--stage", "4a"), PASS)
        self.edit(lambda s: s["proofs"].update({"4b": [proof]}))  # 4b's proofs, written by 4a's agent
        self.assertEqual(self.p("check", "--stage", "4a", "--offline"), FAIL)
        self.assertIn("proofs.4b", RunState(self.project).record("4a")["feedback"])

    def test_parallel_stages_may_write_their_own_fields(self):
        self.through_approval()
        self.assertEqual(self.p("brief", "--stage", "4a"), PASS)
        self.assertEqual(self.p("brief", "--stage", "4b"), PASS)
        self.put("mechanical")                              # 4b's agent
        self.put("wiring.modules", "wiring.connections")    # 4a's agent
        self.p("check", "--stage", "4a", "--offline")
        self.assertNotIn("contract", RunState(self.project).record("4a").get("feedback", ""))

    def contract(self, sid: str) -> str:
        """What the contract check held against the stage, or nothing."""
        feedback = RunState(self.project).record(sid).get("feedback", "")
        return feedback.split("gates:")[0] if feedback.startswith("contract") else ""

    def side_by_side(self) -> None:
        """4a, 4b and 4c briefed together, and every one has written its fields."""
        self.through_approval()
        for sid in ("4a", "4b", "4c"):
            self.assertEqual(self.p("brief", "--stage", sid), PASS)
        self.put("wiring.modules", "wiring.connections", "electronics", "mechanical", "firmware")
        self.edit(lambda s: s["proofs"].update({"4a": [{"id": "P-ELEC-3"}], "4b": [{"id": "P-MECH-1"}]}))

    def judge(self, sid: str, state: str) -> None:
        """A stage beside the others is judged: its gates need tools this test doesn't have."""
        st, spec = RunState(self.project), self.spec()
        st.passed(sid, spec) if state == "passed" else st.failed(sid, "a gate failed", spec)
        st.save()

    def test_parallel_stages_finish_in_any_order(self):
        for state in ("passed", "failed"):
            for first, second, last in (("4a", "4b", "4c"), ("4c", "4b", "4a"), ("4b", "4a", "4c")):
                with self.subTest(state=state, first=first):
                    self.tearDown()
                    self.setUp()
                    self.side_by_side()
                    self.judge(first, state)
                    self.p("check", "--stage", second, "--offline")
                    self.assertEqual(self.contract(second), "")
                    self.judge(second, state)
                    self.p("check", "--stage", last, "--offline")
                    self.assertEqual(self.contract(last), "")

    def test_a_judged_stages_fields_are_closed_again(self):
        """4b may not touch 4a's fields once 4a has passed, or failed and waits for its next brief."""
        for state in ("passed", "failed"):
            with self.subTest(state=state):
                self.tearDown()
                self.setUp()
                self.side_by_side()
                self.judge("4a", state)
                self.edit(lambda s: s["wiring"].update(modules=[]))
                self.assertEqual(self.p("check", "--stage", "4b", "--offline"), FAIL)
                self.assertIn("wiring.modules", self.contract("4b"))

    def test_a_stage_beside_others_answers_only_for_its_own_fields(self):
        """4a passes on to the others what it may write, never what it broke."""
        self.side_by_side()
        self.edit(lambda s: s["interfaces"]["pin_map"].update(LED={"pin": "GPIO4", "dir": "out"}))
        self.assertEqual(self.p("check", "--stage", "4a", "--offline"), FAIL)
        self.assertEqual(self.p("check", "--stage", "4b", "--offline"), FAIL)
        self.assertIn("interfaces.pin_map.LED", self.contract("4b"))
        self.assertNotIn("electronics", self.contract("4b"))

    def test_a_section_of_the_wrong_shape_fails_and_never_crashes(self):
        self.side_by_side()
        self.edit(lambda s: s.update(wiring=None, proofs="4a is in the notes"))
        self.assertEqual(self.p("check", "--stage", "4a", "--offline"), FAIL)
        self.assertEqual(self.status()["4a"], "repair")
        self.assertEqual(self.p("check", "--stage", "4b", "--offline"), FAIL)
        self.assertEqual(self.status()["4b"], "repair")

    def test_a_reopened_or_reset_stage_leaves_the_others_their_work(self):
        for how in ("reopened", "reset"):
            with self.subTest(how=how):
                self.tearDown()
                self.setUp()
                self.side_by_side()
                if how == "reset":
                    self.assertEqual(self.p("reset", "--stage", "4a"), PASS)
                else:
                    self.edit(lambda s: s.setdefault("change_requests", []).append(
                        {"from": "4b", "field": "wiring.modules", "proposed": [], "reason": "r", "status": "open"}))
                    self.assertEqual(self.p("cr", "accept", "0", "--note", "yes"), PASS)
                self.p("check", "--stage", "4b", "--offline")
                self.assertEqual(self.contract("4b"), "")

    def test_reopening_a_stage_that_passed_hides_no_change_to_its_fields(self):
        self.side_by_side()
        self.judge("4a", "passed")
        self.edit(lambda s: s["wiring"].update(modules=[]))          # 4b's agent, after 4a passed
        st = RunState(self.project)
        st.reopen("4a", "again", by="test", spec=self.spec())
        st.save()
        self.assertEqual(self.p("check", "--stage", "4b", "--offline"), FAIL)
        self.assertIn("wiring.modules", self.contract("4b"))

    def test_a_brief_from_before_its_input_changed_is_not_good_enough(self):
        """2 runs again while 4b is briefed: 4b was told the old interfaces, so it needs a new brief."""
        self.through_approval()
        self.assertEqual(self.p("brief", "--stage", "4b"), PASS)
        self.edit(lambda s: s["requirements"]["functional"][0].update(text="Measure every 30 s"))
        self.assertEqual(self.p("brief", "--stage", "2"), PASS)
        self.edit(lambda s: s["interfaces"].update(enclosure_mm={**s["interfaces"]["enclosure_mm"], "z": 41}))
        self.write_concept()
        self.judge("2", "passed")
        self.assertEqual(self.p("approve", "--note", "go"), PASS)
        self.assertEqual(self.p("check", "--stage", "4b", "--offline"), FAIL)
        self.assertIn("interfaces.enclosure_mm.z", self.contract("4b"))

    def test_three_failures_need_a_person(self):
        def no_verify(spec):
            del spec["requirements"]["functional"][0]["verify_by"]
        for attempt in range(3):
            self.assertEqual(self.p("brief", "--stage", "1"), PASS)
            self.put("meta", "requirements", "assumptions", "intake")
            self.edit(no_verify)
            self.assertEqual(self.p("check", "--stage", "1"), FAIL)
        self.assertEqual(self.status()["1"], "needs_user")
        self.assertEqual(self.p("brief", "--stage", "1"), USAGE)
        self.assertIn("verify_by", RunState(self.project).record("1")["feedback"])
        self.assertEqual(self.p("reset", "--stage", "1"), PASS)
        self.assertEqual(self.status()["1"], "repair")
        brief = self.project / "design" / "briefs" / "1.md"
        self.assertEqual(self.p("brief", "--stage", "1"), PASS)
        self.assertIn("## Fix this first", brief.read_text())

    def test_upstream_change_makes_stages_stale(self):
        self.through_approval()
        self.assertEqual(self.stage("4c"), UNDECIDED)  # firmware_build is the agent's to hand in
        self.edit(lambda s: s["requirements"]["functional"][0].update(text="Measure every 30 s"))
        st = self.status()
        self.assertEqual(st["2"], "stale")
        self.assertEqual(st["3"], "waiting")
        self.assertEqual(st["4a"], "waiting")
        self.assertEqual(self.p("brief", "--stage", "2"), PASS)
        self.write_concept()
        self.assertEqual(self.p("check", "--stage", "2"), PASS)
        self.assertEqual(self.status()["3"], "awaiting_approval")  # the user sees the change

    def test_status_keys_do_not_make_stages_stale(self):
        self.through_approval()
        self.edit(lambda s: s.setdefault("architecture", {}).update(status="done"))
        self.edit(lambda s: s["assumptions"].append({"id": "A9", "text": "x", "reason": "y"}))
        self.assertEqual(self.status()["3"], "passed")

    def test_workflow_change_reruns_from_stage_2(self):
        self.through_approval()
        self.assertEqual(self.p("set-workflow", "--mechanical", "cnc"), PASS)
        st = self.status()
        self.assertEqual(st["1"], "passed")
        self.assertEqual(st["2"], "stale")
        self.assertEqual(st["3"], "waiting")

    def test_change_at_approval_reopens_architect(self):
        self.assertEqual(self.stage("1", "meta", "requirements", "assumptions", "intake"), PASS)
        self.assertEqual(self.stage("2", "architecture", "interfaces", "proofs.2"), PASS)
        self.assertEqual(self.p("change", "--note", "Use a bigger screen"), PASS)
        self.assertEqual(self.status()["2"], "repair")
        self.assertEqual(self.p("brief", "--stage", "2"), PASS)
        self.assertIn("Use a bigger screen", (self.project / "design" / "briefs" / "2.md").read_text())

    def test_change_request_goes_to_the_owner(self):
        self.through_approval()
        self.edit(lambda s: s["change_requests"].append(
            {"from": "4b", "field": "interfaces.pin_map.I2C_SDA", "proposed": "GPIO18", "reason": "trace", "status": "open"}))
        self.assertEqual(self.p("cr", "accept", "0"), USAGE)  # needs a reason
        self.assertEqual(self.p("cr", "accept", "0", "--note", "fine"), PASS)
        self.assertEqual(self.spec()["change_requests"][0]["status"], "accepted")
        self.assertEqual(self.status()["2"], "repair")
        self.assertEqual(self.p("brief", "--stage", "2"), PASS)
        self.assertIn("Change requests for your fields", (self.project / "design" / "briefs" / "2.md").read_text())

    def test_broken_spec_json_fails_the_check(self):
        self.assertEqual(self.p("brief", "--stage", "1"), PASS)
        self.spec_file.write_text("{ not json")
        self.assertEqual(self.p("check", "--stage", "1"), FAIL)


@unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
class Briefs(unittest.TestCase):
    def setUp(self):
        from gates.run import DEFAULT_WORKFLOWS, load_workflows
        self.wf = load_workflows(DEFAULT_WORKFLOWS)

    def build(self, spec, sid):
        return briefs.build(Path("/p"), spec, self.wf, sid, 1, None)

    def test_every_stage_has_a_prompt(self):
        for s in pipeline.STAGES:
            self.assertTrue(briefs.stage_prompt(s.id).startswith(("ROLE", "IF")), s.id)

    def test_rule_packs_follow_the_workflow(self):
        text = self.build(EXAMPLE, "4b")
        self.assertIn("<!-- rules/mechanical/fdm.md -->", text)
        self.assertNotIn("<!-- rules/mechanical/cnc.md -->", text)
        self.assertIn("R14", text)  # hard rules from the master prompt
        spec = json.loads(json.dumps(EXAMPLE))
        spec["mechanical"]["parts"][0]["process"] = "cnc"  # one machined part brings in the CNC pack too
        text = self.build(spec, "4b")
        self.assertIn("<!-- rules/mechanical/cnc.md -->", text)
        self.assertIn("cnc_drawing", text)

    def test_a_custom_pcb_proves_its_copper(self):
        """The wiring gate judges every wire by itself, so with modules stage 5 has no proofs gate."""
        for spec, wanted in ((self.pcb_example(), True), (EXAMPLE, False)):
            with self.subTest(custom_pcb=wanted):
                self.assertEqual("- `proofs`: gates/proofs_complete.py" in self.build(spec, "5"), wanted)

    def test_you_check_yourself_the_way_the_orchestrator_does(self):
        """Without its --stage, proofs_complete at 4a would tell the electronics engineer about the mechanical parts."""
        for sid in ("2", "4a", "4b", "9"):
            with self.subTest(stage=sid):
                finish = self.build(EXAMPLE, sid).split("## When you finish", 1)[1]
                own = f" --stage {sid}" if sid != "9" else ""
                self.assertIn(f"`python -m gates.proofs_complete --spec /p/design/design_spec.json{own}`", finish)

    # -- design skills ---------------------------------------------------------
    def skills(self, spec, sid) -> str:
        """The brief's "Design skills" section, or "" when it has none."""
        text = self.build(spec, sid)
        return text.split("\n## Design skills\n", 1)[1].split("\n## ", 1)[0] if "\n## Design skills\n" in text else ""

    @staticmethod
    def pcb_example() -> dict:
        spec = json.loads(json.dumps(EXAMPLE))
        spec["meta"]["workflow"]["electronics_mode"] = "custom_pcb"
        return spec

    def test_skills_are_listed_with_paths_that_open(self):
        for sid, wanted in {"2": "layout", "4a": "power", "4b": "fasteners", "4c": "bring-up", "5": "wiring",
                            "6": "tolerances-and-fits", "7": "components", "8": "bring-up", "9": "design-review"}.items():
            with self.subTest(stage=sid):
                section = self.skills(EXAMPLE, sid)
                self.assertIn(f"{REPO}/skills/{wanted}/SKILL.md", section)
                paths = re.findall(r"`(/[^`]+SKILL\.md)`", section)
                self.assertTrue(paths)
                self.assertEqual(len(paths), len(set(paths)))
                for p in paths:
                    self.assertTrue(Path(p).is_file(), p)

    def test_stages_that_design_nothing_get_no_skills(self):
        self.assertEqual(self.skills(EXAMPLE, "1"), "")
        self.assertEqual(self.skills(EXAMPLE, "3"), "")

    def test_skills_follow_the_electronics_mode(self):
        for sid, only_pcb in {"4a": "schematics", "5": "pcb-routing", "7": "pcb-manufacturing"}.items():
            with self.subTest(stage=sid):
                self.assertNotIn(f"skills/{only_pcb}/", self.skills(EXAMPLE, sid))
                self.assertIn(f"skills/{only_pcb}/", self.skills(self.pcb_example(), sid))

    def test_skills_say_when_to_read_them(self):
        section = self.skills(EXAMPLE, "4b")
        first, last = section.index("Read before you start"), section.index("Go through last")
        needed = section.index("Open when")
        self.assertLess(first, section.index("skills/hardware-design/"))
        self.assertLess(section.index("skills/hardware-design/"), needed)
        self.assertLess(needed, section.index("skills/bearings/"))
        self.assertLess(section.index("skills/bearings/"), last)
        self.assertLess(last, section.index("skills/design-review/"))
        self.assertIn("(BRG)", section)  # the prefix of its rule ids

    def test_skills_name_their_calculators(self):
        section = self.skills(EXAMPLE, "4b")
        self.assertIn("python3 -m calc", section)
        line = next(li for li in section.splitlines() if "skills/fasteners/" in li)
        self.assertIn("`screw`", line)
        self.assertNotIn("Calculators", next(li for li in section.splitlines() if "skills/design-review/" in li))

    def test_no_prompt_or_pack_gives_a_path_that_only_works_from_the_repo(self):
        """An agent run by `orchestrator run` starts in the project folder, where skills/ doesn't exist."""
        for spec in (EXAMPLE, self.pcb_example()):
            for s in pipeline.STAGES:
                text = self.build(spec, s.id)
                with self.subTest(stage=s.id, mode=spec["meta"]["workflow"]["electronics_mode"]):
                    self.assertEqual(re.findall(r"(?<![\w/])skills/[\w-]+/SKILL\.md", text), [])

    # -- the fields a stage writes ---------------------------------------------
    TEMPLATE = json.loads((REPO / "spec" / "design_spec.template.json").read_text())
    UNUSED = {"modules": ("pcb", "interfaces.board_outline_mm", "interfaces.mounting_holes", "interfaces.connectors"),
              "custom_pcb": ("wiring.modules", "wiring.harness", "interfaces.placements")}

    def shape(self, spec, sid) -> dict:
        """The JSON example in the brief's "The spec" section."""
        section = self.build(spec, sid).split("\n## The spec\n", 1)[1].split("\n## ", 1)[0]
        return json.loads(re.search(r"```json\n(.*?)```", section, re.S).group(1))

    def test_the_template_has_every_field_a_stage_writes(self):
        for s in pipeline.STAGES:
            for path in s.writes:
                if not path.startswith("proofs."):
                    with self.subTest(stage=s.id, field=path):
                        self.assertTrue(pipeline.get_path(self.TEMPLATE, path))

    def test_a_brief_shows_the_shape_of_what_its_stage_writes(self):
        """An agent copies field names from its brief. It shouldn't have to dig them out of the schema, or guess."""
        from gates.schema import validate
        schema = json.loads((REPO / "spec" / "design_spec.schema.json").read_text())
        for spec in (EXAMPLE, self.pcb_example()):
            mode = spec["meta"]["workflow"]["electronics_mode"]
            for s in pipeline.STAGES:
                if s.human:
                    continue
                shape = self.shape(spec, s.id)
                with self.subTest(stage=s.id, mode=mode):
                    self.assertEqual(validate({"meta": spec["meta"], **shape}, schema), [])
                    for path in s.writes:
                        used = not any(path == p or path.startswith(p + ".") for p in self.UNUSED[mode]) and not (
                            mode == "custom_pcb" and path.startswith("wiring"))
                        self.assertEqual(pipeline.get_path(shape, path) is not None, used, path)
                    owned = [k for k in shape if not any(w.partition(".")[0] == k for w in s.writes)]
                    self.assertEqual(owned, [], "nothing it may not write")

    def test_the_shape_follows_the_workflow(self):
        for spec in (EXAMPLE, self.pcb_example()):
            mode = spec["meta"]["workflow"]["electronics_mode"]
            interfaces = {"interfaces": self.shape(spec, "2")["interfaces"]}
            for other, unused in self.UNUSED.items():
                for path in (p for p in unused if p.startswith("interfaces.")):
                    with self.subTest(mode=mode, field=path):
                        self.assertEqual(pipeline.get_path(interfaces, path) is None, mode == other)

    def test_a_proof_is_shown_under_the_stages_own_list(self):
        for sid in ("2", "4a", "4b", "4c", "5", "6", "7"):
            self.assertEqual(list(self.shape(EXAMPLE, sid)["proofs"]), [sid])

    def test_the_proof_shown_is_one_that_stage_would_write(self):
        kinds = {"2": "power_rail", "4a": "junction_temp", "4b": "brittle", "5": "pcb_copper", "6": "clearance"}
        for sid, kind in kinds.items():
            with self.subTest(stage=sid):
                self.assertEqual({p["kind"] for p in self.shape(EXAMPLE, sid)["proofs"][sid]}, {kind})
        for spec, decision in ((EXAMPLE, "wiring.harness"), (self.pcb_example(), "architecture.power_budget#3V3")):
            self.assertEqual([p["decision"] for p in self.shape(spec, "5")["proofs"]["5"]], [decision])
        self.assertEqual(len(self.shape(EXAMPLE, "7")["proofs"]["7"]), 1, "one is enough to show the form")

    def test_flight_data_is_only_for_a_multirotor(self):
        self.assertNotIn("flight", self.shape(EXAMPLE, "2")["architecture"])
        spec = json.loads(json.dumps(EXAMPLE))
        spec["meta"]["domain"] = "multirotor"
        self.assertIn("thrust_table", self.shape(spec, "2")["architecture"]["flight"])

    def test_the_example_values_say_what_they_are(self):
        section = self.build(EXAMPLE, "4a").split("\n## The spec\n", 1)[1]
        self.assertIn("examples", section)
        self.assertNotRegex(json.dumps(self.TEMPLATE), r"https?://(?!example\.com)")  # no link to copy by mistake (R3)

    # -- gates -----------------------------------------------------------------
    def gate_ids(self, spec, sid) -> list[str]:
        from gates.run import gates_for
        return [g["id"] for _, g in gates_for(self.wf, spec, sid)]

    def test_the_sums_are_checked_in_every_workflow(self):
        cnc = json.loads(json.dumps(EXAMPLE))
        cnc["meta"]["workflow"]["mechanical_process"] = "cnc"
        for p in cnc["mechanical"]["parts"]:
            p["process"] = "cnc"
        for spec in (EXAMPLE, self.pcb_example()):
            self.assertIn("values", self.gate_ids(spec, "4a"))
            self.assertIn("power", self.gate_ids(spec, "4a"))  # the real parts' currents, not the architect's guess
        for spec in (EXAMPLE, self.pcb_example(), cnc):
            for sid in ("2", "4a", "4b", "9"):
                self.assertIn("proofs", self.gate_ids(spec, sid))
        for spec in (EXAMPLE, cnc):
            self.assertIn("joints", self.gate_ids(spec, "4b"))
            self.assertIn("bearings", self.gate_ids(spec, "4b"))

    def test_external_gates_get_a_handover(self):
        pcb = json.loads(json.dumps(EXAMPLE))
        pcb["meta"]["workflow"]["electronics_mode"] = "custom_pcb"
        text = self.build(pcb, "5")
        self.assertIn("design/external/5.json", text)
        self.assertIn('"drc"', text)

    def test_kicad_config_per_mode(self):
        pcb = json.loads(json.dumps(EXAMPLE))
        pcb["meta"]["workflow"]["electronics_mode"] = "custom_pcb"
        kc = briefs.kicad_config(self.wf, pcb, "4a")
        self.assertIn("schematic", kc["toolboxes"])
        self.assertFalse(kc["optional"])
        self.assertEqual(briefs.kicad_config(self.wf, pcb, "9")["operating_mode"], "readonly")
        self.assertIsNone(briefs.kicad_config(self.wf, EXAMPLE, "4a"))
        self.assertTrue(briefs.kicad_config(self.wf, EXAMPLE, "5")["optional"])

    def test_the_schematic_stage_can_export_what_its_pin_map_gate_reads(self):
        """pin_map_match needs a netlist file, and the server keeps export_netlist in its export toolbox."""
        pcb = json.loads(json.dumps(EXAMPLE))
        pcb["meta"]["workflow"]["electronics_mode"] = "custom_pcb"
        self.assertIn("export", briefs.kicad_config(self.wf, pcb, "4a")["toolboxes"].split(","))

    def test_the_kicad_guide_lists_the_same_toolboxes(self):
        guide = (REPO / "integrations" / "kicad-mcp" / "README.md").read_text()
        rows = dict(re.findall(r"^\| (4a Schematic|5 PCB layout|5 Wiring diagram \(modules\)) \| `([\w,]+)` \|", guide, re.M))
        modes = self.wf["electronics_mode"]
        self.assertEqual(rows, {
            "4a Schematic": modes["custom_pcb"]["stages"]["4a"]["kicad_mcp"]["toolboxes"],
            "5 PCB layout": modes["custom_pcb"]["stages"][5]["kicad_mcp"]["toolboxes"],
            "5 Wiring diagram (modules)": modes["modules"]["stages"][5]["kicad_mcp"]["toolboxes"],
        })

    def test_the_routed_gate_reads_the_copper(self):
        """get_ratsnest joins pads by position and never looks at a track: an empty board and a finished one read the same."""
        gates = {g["id"]: g for g in self.wf["electronics_mode"]["custom_pcb"]["stages"][5]["gates"]}
        self.assertEqual(gates["routed"]["tool"], "run_drc")
        self.assertIn("0 unconnected pads", gates["routed"]["pass"])
        for doc in ("README.md", "gates/README.md", "prompts/agents.md", "rules/electronics/custom_pcb.md"):
            self.assertNotIn("get_ratsnest", (REPO / doc).read_text(), f"{doc} still sends the agent to an estimate")


class Pipeline(unittest.TestCase):
    def test_graph(self):
        for s in pipeline.STAGES:
            for n in s.needs:
                self.assertLess(pipeline.ORDER.index(n), pipeline.ORDER.index(s.id))
        self.assertEqual(pipeline.downstream("4b"), ["5", "6", "7", "8", "9"])

    def test_owner_of(self):
        self.assertEqual(pipeline.owner_of("interfaces.pin_map.LED"), "2")
        self.assertEqual(pipeline.owner_of("wiring.harness"), "5")
        self.assertEqual(pipeline.owner_of("mechanical.parts"), "4b")
        self.assertIsNone(pipeline.owner_of("nonsense"))

    def test_changed_paths(self):
        before = {"a": {"b": 1, "c": [1]}, "status": "todo"}
        after = {"a": {"b": 2, "c": [1], "d": {"e": 1}}, "status": "done", "f": 1}
        self.assertEqual(pipeline.changed_paths(before, after), ["a.b", "a.d.e", "f"])


class AgentOptions(unittest.TestCase):
    def test_tools_follow_the_stage(self):
        kw = agent_sdk.option_kwargs(Path("/p"), "4b", "brief", None)
        self.assertIn("Bash(cad *)", kw["allowed_tools"])
        self.assertNotIn("WebSearch", kw["allowed_tools"])
        self.assertEqual(kw["permission_mode"], "dontAsk")
        self.assertEqual(kw["setting_sources"], [])
        self.assertEqual(kw["system_prompt"]["append"], "brief")
        self.assertEqual(kw["model"], "claude-opus-5-6")
        self.assertIn("WebSearch", agent_sdk.option_kwargs(Path("/p"), "4a", "b", None)["allowed_tools"])

    def test_every_stage_may_run_the_calculators(self):
        for s in pipeline.STAGES:
            tools = agent_sdk.option_kwargs(Path("/p"), s.id, "b", None)["allowed_tools"]
            for tool in ("Bash(python -m calc *)", "Bash(python3 -m calc *)", "Bash(python3 -m calc)"):
                self.assertIn(tool, tools)

    def test_required_kicad_server_must_exist(self):
        kc = {"toolboxes": "schematic", "operating_mode": "write", "optional": False}
        if agent_sdk.KICAD_ENTRY.exists():
            kw = agent_sdk.option_kwargs(Path("/p"), "4a", "b", kc)
            self.assertEqual(kw["mcp_servers"]["kicad"]["env"]["KICAD_MCP_TOOLBOXES"], "schematic")
            self.assertIn("mcp__kicad", kw["allowed_tools"])
        else:
            with self.assertRaises(agent_sdk.RunnerError):
                agent_sdk.option_kwargs(Path("/p"), "4a", "b", kc)
            kw = agent_sdk.option_kwargs(Path("/p"), "5", "b", dict(kc, optional=True))
            self.assertEqual(kw["mcp_servers"], {})


if __name__ == "__main__":
    unittest.main()
