"""Tests for Phase 3: the fit check (stage 6) and the BOM (stage 7).

The fit check runs against the fake cad from test_phase2, fed the JSON that
`cad model interference --json` prints. Set BLUEPRINT_REAL_TOOLS=1 to also
run the real cad on the reference build.
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest import mock

from gates import bom_complete, bom_docs, fit_check
from gates.common import FAIL, PASS, UNDECIDED, load_spec
from generators import bom_docs as bom_gen
from generators import fit_check_py
from gates.common import SpecError
from tests.test_phase2 import EXAMPLE, Project, rules, run


def overlaps(*pairs, status="failed", unmeasured=()):
    return json.dumps({"status": status, "summary": f"{status.upper()} fit_check", "measurements": {
        "parts": 14, "overlaps": [{"between": [f"fit_check/{a}", f"fit_check/{b}"], "volume_mm3": 3.0} for a, b in pairs],
        "unmeasured": [{"between": list(p), "reason": "over_time"} for p in unmeasured]}})


class TestFitCheck(Project):
    def test_clear_fit_passes_and_declares_each_modules_access(self):
        result = run(fit_check, self.spec(), self.project)
        self.assertEqual(result.status, PASS)
        calls = self.cad_log.read_text()
        self.assertIn("--fit mcu.* access.mcu.*", calls)
        self.assertIn("--fit oled.* access.oled.*", calls)
        self.assertNotIn("access.bme", calls)  # no access boxes, no fit to declare

    def judge(self, *pairs, **kw):
        self.setenv(FAKE_INTERFERENCE=overlaps(*pairs, **kw))
        return run(fit_check, self.spec(), self.project)

    def test_board_in_the_case_fails(self):
        result = self.judge(("assembly/case_bottom", "bme.pcb"))
        self.assertEqual(rules(result), ["MECH-15"])
        self.assertIn("closer than its clearance", result.findings[0].message)  # the pcb body is grown

    def test_part_without_clearance_says_collision(self):
        result = self.judge(("bme.components", "assembly/case_top"))
        self.assertIn("collides with it (", result.findings[0].message)

    def test_blocked_plug_fails(self):
        result = self.judge(("assembly/case_bottom", "access.mcu.usb_plug"))
        self.assertEqual(rules(result), ["MECH-10"])
        self.assertIn("usb_plug is blocked by case_bottom", result.findings[0].message)

    def test_view_blocked_by_another_module_fails(self):
        self.assertEqual(rules(self.judge(("bme.components", "access.oled.view"))), ["MECH-10"])

    def test_modules_colliding_fail(self):
        self.assertEqual(rules(self.judge(("mcu.header_wiring_back", "oled.header_wiring"))), ["MECH-15"])

    def test_case_parts_colliding_fail(self):
        self.assertEqual(rules(self.judge(("assembly/case_bottom", "assembly/case_top"))), ["MECH-11"])

    def test_a_modules_own_boxes_may_overlap(self):
        """A connector's box drawn into its board's component box is one module, not a clash."""
        result = self.judge(("bme.components", "bme.header_wiring"))
        self.assertEqual(result.status, PASS)
        self.assertIn("bme", result.render())
        result = self.judge(("bme.components", "bme.header_wiring"), ("assembly/case_bottom", "bme.pcb"))
        self.assertEqual(rules(result), ["MECH-15"])

    def test_an_imported_board_is_one_module(self):
        """KiCad's STEP nests each part under the board. A pin in its own hole is no clash; a part in the case is."""
        jack, pcb = "assembly/board.pcb/BarrelJack_Horizontal/BarrelJack", "assembly/board.pcb/turntable_PCB"
        self.assertEqual(self.judge((jack, pcb)).status, PASS)
        result = self.judge((jack, pcb), ("assembly/case_bottom", jack))
        self.assertEqual(rules(result), ["MECH-15"])
        self.assertIn("board.BarrelJack and case_bottom", result.render())
        self.assertEqual(rules(self.judge((jack, "mcu.components"))), ["MECH-15"])
        self.assertEqual(rules(self.judge((pcb, "access.mcu.usb_plug"))), ["MECH-10"])

    def test_only_the_board_brings_its_parts_along(self):
        """A dot in the label of the whole case must not hide its parts running into each other."""
        self.assertEqual(rules(self.judge(("assembly/case.v2/bottom", "assembly/case.v2/lid"))), ["MECH-11"])

    def test_unmeasured_pair_is_not_checked(self):
        result = self.judge(status="not_checked", unmeasured=[("fit_check/mcu.pcb", "fit_check/assembly/case_bottom")])
        self.assertEqual(result.status, UNDECIDED)

    def test_stale_fit_model_fails(self):
        (self.project / fit_check_py.PATH).write_text("# edited\n")
        self.assertEqual(rules(run(fit_check, self.spec(), self.project)), ["MECH-3"])

    def test_module_without_bodies_fails(self):
        spec = self.spec()
        del spec["wiring"]["modules"][1]["bodies"]
        self.assertIn("MECH-15", rules(run(fit_check, spec, self.project)))

    def test_generator_needs_the_assembly(self):
        spec = self.spec()
        del spec["mechanical"]["assembly"]
        with self.assertRaises(SpecError):
            fit_check_py.generate(spec)
        self.assertIn("from assembly import assembly", fit_check_py.generate(self.spec())[fit_check_py.PATH])


class TestBom(Project):
    """The reference BOM with prices and stock filled in, as a person would after opening the listings."""

    def priced(self) -> dict:
        spec = self.spec()
        for line in spec["bom"]:
            line.update(unit_price_inr=100, stock=50, checked_at="2026-12-22", alt_url=line.get("alt_url") or "https://example.org/alt")
        return spec

    def gate(self, spec, links=("ok", "")):
        with mock.patch.object(bom_complete, "check_url", return_value=links):
            return bom_complete.run(spec, self.project, Namespace(offline=False))

    def test_reference_bom_needs_prices(self):
        result = bom_complete.run(self.spec(), self.project, Namespace(offline=True))
        self.assertEqual(result.status, FAIL)
        self.assertEqual(set(rules(result)), {"SRC-3"})  # coverage is complete; only prices are missing

    def test_complete_bom_passes(self):
        result = self.gate(self.priced())
        self.assertEqual(result.status, PASS, result.render())
        self.assertIn("₹800", next(f.message for f in result.findings if f.rule == "SRC-5"))

    def test_over_budget_fails(self):
        spec = self.priced()
        spec["meta"]["budget_inr"] = 500
        self.assertEqual(rules(self.gate(spec)), ["SRC-5"])

    def test_missing_coverage_fails(self):
        spec = self.priced()
        spec["bom"] = [ln for ln in spec["bom"] if ln["ref"] != "INSERTS"]
        result = self.gate(spec)
        self.assertEqual(rules(result), ["SRC-1"])
        self.assertIn("hardware:M3 heat-set insert", result.findings[0].message)

    def test_too_few_in_the_pack_fails(self):
        spec = self.priced()
        next(ln for ln in spec["bom"] if ln["ref"] == "INSERTS")["pack_qty"] = 2
        self.assertEqual(rules(self.gate(spec)), ["SRC-1"])

    def test_low_stock_fails(self):
        spec = self.priced()
        spec["bom"][0]["stock"] = 0
        self.assertEqual(rules(self.gate(spec)), ["SRC-3"])

    def test_dead_link_fails_and_blocked_is_not_checked(self):
        self.assertIn("SRC-2", rules(self.gate(self.priced(), ("dead", "HTTP 404"))))
        self.assertEqual(self.gate(self.priced(), ("blocked", "HTTP 403")).status, UNDECIDED)

    def test_missing_second_source_warns(self):
        spec = self.priced()
        del spec["bom"][0]["alt_url"]
        result = self.gate(spec)
        self.assertEqual(result.status, PASS)
        self.assertEqual(rules(result, "warning"), ["SRC-4"])

    def test_cnc_part_needs_a_machining_quote(self):
        spec = self.priced()
        spec["mechanical"]["parts"][0]["process"] = "cnc"
        self.assertIn("machining:case_bottom", self.gate(spec).findings[0].message)

    def test_documents(self):
        out = bom_gen.generate(self.priced())
        rows = out["sourcing/BOM.csv"].strip().splitlines()
        self.assertEqual(len(rows) - 1, len(self.spec()["bom"]))
        shop = out["sourcing/shopping_list.md"]
        self.assertIn("## robu.in", shop)
        self.assertIn("## Prusa Research", shop)
        self.assertIn("₹800, against a budget of ₹2,000", shop)
        self.assertIn("prices still to check", bom_gen.generate(self.spec())["sourcing/shopping_list.md"])
        self.assertEqual(run(bom_docs, self.spec(), self.project).status, PASS)  # the reference's files are current

    def test_the_shopping_list_carries_the_notes(self):
        """The buyer has only the list, so "an estimate, not a quote" has to be on it, under the order it belongs to."""
        spec = self.priced()
        for line in spec["bom"]:
            line.pop("note", None)
        self.assertNotIn("**Before you order**", bom_gen.generate(spec)["sourcing/shopping_list.md"])
        inserts = next(ln for ln in spec["bom"] if ln["supplier"] == "Prusa Research")
        inserts["note"] = "The page says it's in stock, without a count"
        orders = bom_gen.generate(spec)["sourcing/shopping_list.md"].split("\n## ")
        order = next(o for o in orders if o.startswith("Prusa Research"))
        self.assertIn(f"**Before you order**\n\n- {inserts['item']}: The page says it's in stock, without a count.\n", order)
        self.assertEqual(sum("Before you order" in o for o in orders), 1)


@unittest.skipUnless(os.environ.get("BLUEPRINT_REAL_TOOLS"), "set BLUEPRINT_REAL_TOOLS=1 to run cad for real")
class TestReferenceFitWithRealCad(unittest.TestCase):
    def test_fit_check(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(EXAMPLE, tmp / "node", ignore=shutil.ignore_patterns(".pio", "logs"))
            with mock.patch.dict(os.environ):
                os.environ.pop("CAD_BIN", None)
                spec = load_spec(tmp / "node" / "design" / "design_spec.json")
                result = fit_check.run(spec, tmp / "node", Namespace())
            self.assertEqual(result.status, PASS, result.render())
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
