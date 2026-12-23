"""Tests for the orchestrator.

A project is walked through the pipeline with the example spec standing in for
the agents: each test copies in only the fields a stage owns, as its agent
would, then checks the stage with the real gates. Needs PyYAML.
"""
from __future__ import annotations

import contextlib
import io
import json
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
        self.assertEqual(kw["model"], "claude-opus-5-5")
        self.assertIn("WebSearch", agent_sdk.option_kwargs(Path("/p"), "4a", "b", None)["allowed_tools"])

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
