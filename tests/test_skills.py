"""The design skills: well formed, every link and rule ID real, their tables the ones the gates use.

    python -m unittest tests.test_skills

A skill is read by an agent and its numbers are enforced by a gate, so the two
must not drift. Each table that has a copy in calc/ is compared with it here.
"""
from __future__ import annotations

import argparse
import collections
import contextlib
import io
import json
import re
import shlex
import unittest
from pathlib import Path

from calc import electrical as el
from calc import mcu_pins
from calc import mechanical as me
from calc.__main__ import main as calc_main
from calc.calculators import REGISTRY
from gates import (bearings, coverage, electronics_values, feasibility, intake_complete, joints, multirotor_performance,
                   power_budget, proofs_complete, requirements_testable, wiring_complete, wiring_pins, workflow_fit)
from gates.schema import Validator
from orchestrator import pipeline

try:
    import yaml
except ImportError:
    yaml = None

REPO = Path(__file__).resolve().parent.parent
SKILLS = REPO / "skills"
FILES = sorted(SKILLS.glob("*/SKILL.md"))
NAMES = [p.parent.name for p in FILES]
SECTIONS = ("## Design thinking", "## Rules", "## Common mistakes", "## Sources", "## Your rules")
RULE = re.compile(r"\b([A-Z]{2,5}-\d+)\b")
DEFINITION = re.compile(r"^\s*(?:-\s*)?\**([A-Z]{1,5}-?\d+)[.*]", re.M)
NOT_RULES = {"ISO", "IEC", "DIN", "RP", "PA", "PC", "IPC", "AWG", "USB", "EN", "UL", "SOT", "SOIC", "DO", "M", "IP",
             "LM", "RS", "FR", "AN", "WROOM"}


def text_of(name: str) -> str:
    return (SKILLS / name / "SKILL.md").read_text()


def without_comments(text: str) -> str:
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def slug(heading: str) -> str:
    """GitHub's anchor for a heading."""
    plain = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", re.sub(r"[*`]", "", heading.strip()))
    return re.sub(r"[^\w\- ]", "", plain.lower()).replace(" ", "-")


def anchors(path: Path) -> set[str]:
    return {slug(h) for h in re.findall(r"^#+ (.+)$", path.read_text(), re.M)}


def tables(text: str) -> list[list[list[str]]]:
    """Every Markdown table as rows of cells, without bold marks; the first row is its header."""
    out, rows = [], []
    for line in [*text.splitlines(), ""]:
        if line.startswith("|"):
            cells = [c.strip().replace("**", "") for c in line.strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                rows.append(cells)
        elif rows:
            out.append(rows)
            rows = []
    return out


def table(skill: str, *header: str) -> list[list[str]]:
    """The body of the one table of a skill whose header has these words."""
    found = [t for t in tables(text_of(skill)) if all(any(h in c for c in t[0]) for h in header)]
    assert len(found) == 1, f"{skill} has {len(found)} tables with the header {header}"
    return found[0][1:]


def numbers(cell: str) -> list[float]:
    """The numbers in a cell: '80 000' is one, and a minus sign may be typographic."""
    text = re.sub(r"(?<=\d) (?=\d{3}\b)", "", cell.replace("−", "-"))
    return [float(n) for n in re.findall(r"(?<![\d.])-?\d+(?:\.\d+)?", text)]


def spans(cell: str) -> set[int]:
    """The pins in 'GPIO26–32, 45'."""
    out: set[int] = set()
    for a, b in re.findall(r"(\d+)(?:[–-](\d+))?", re.sub(r"\([^)]*\)", "", cell)):
        out |= set(range(int(a), int(b or a) + 1))
    return out


class TestForm(unittest.TestCase):
    def test_frontmatter(self):
        for p in FILES:
            with self.subTest(skill=p.parent.name):
                m = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", p.read_text())
                self.assertTrue(m, "starts with a name and a one-line description")
                self.assertEqual(m.group(1), p.parent.name)
                self.assertLessEqual(len(m.group(2)), 1024)
                self.assertIn("ead", m.group(2), "the description says when to read it")

    def test_sections(self):
        for p in FILES:
            for section in SECTIONS:
                with self.subTest(skill=p.parent.name, section=section):
                    self.assertIn(f"\n{section}\n", p.read_text())

    def test_links_and_anchors_resolve(self):
        for p in [*FILES, SKILLS / "README.md"]:
            for link in re.findall(r"\]\(([^)]+)\)", without_comments(p.read_text())):
                if link.startswith("http"):
                    continue
                with self.subTest(file=str(p.relative_to(REPO)), link=link):
                    target, _, anchor = link.partition("#")
                    q = (p.parent / target).resolve() if target else p
                    self.assertTrue(q.exists())
                    if anchor and q.suffix == ".md":
                        self.assertIn(anchor, anchors(q))

    def test_every_skill_is_in_the_index(self):
        index = (SKILLS / "README.md").read_text()
        for name in NAMES:
            with self.subTest(skill=name):
                self.assertIn(f"]({name}/SKILL.md)", index)
        self.assertEqual(int(re.search(r"There are (\d+) of them", index).group(1)), len(FILES))


class TestRuleIds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.defined: dict[str, list[str]] = collections.defaultdict(list)
        for p in [*FILES, *sorted((REPO / "rules").rglob("*.md")), REPO / "prompts" / "master_prompt.md"]:
            for rule in DEFINITION.findall(without_comments(p.read_text())):
                cls.defined[rule].append(str(p.relative_to(REPO)))

    def test_no_id_is_used_twice(self):
        twice = {k: v for k, v in self.defined.items() if len(v) > 1 and any(x.startswith("skills") for x in v)}
        self.assertEqual(twice, {})

    def test_each_skill_numbers_its_rules_from_one(self):
        for p in FILES:
            rules = [r for r, where in self.defined.items() if str(p.relative_to(REPO)) in where]
            with self.subTest(skill=p.parent.name):
                self.assertEqual(len({r.split("-")[0] for r in rules}), 1, "one prefix per skill")
                self.assertEqual([int(r.split("-")[1]) for r in rules], list(range(1, len(rules) + 1)))

    def test_every_cited_id_exists(self):
        for p in [*FILES, SKILLS / "README.md"]:
            for rule in sorted(set(RULE.findall(without_comments(p.read_text())))):
                if rule.split("-")[0] in NOT_RULES:
                    continue
                with self.subTest(file=str(p.relative_to(REPO)), rule=rule):
                    self.assertTrue(rule in self.defined, f"no pack or skill defines {rule}")

    def test_every_rule_the_calculators_and_gates_cite_exists(self):
        for p in [*sorted((REPO / "calc").glob("*.py")), *sorted((REPO / "gates").glob("*.py"))]:
            for rule in sorted(set(re.findall(r"[\"(]([A-Z]{2,5}-\d+)\b", p.read_text()))):
                if rule.split("-")[0] in NOT_RULES:
                    continue
                with self.subTest(file=p.name, rule=rule):
                    self.assertTrue(rule in self.defined, f"no pack or skill defines {rule}")


@unittest.skipUnless(yaml, "PyYAML not installed")
class TestWorkflowList(unittest.TestCase):
    """workflows.yaml says which stage reads which skill; the folder and the index agree with it."""

    @classmethod
    def setUpClass(cls):
        cls.skills = yaml.safe_load((REPO / "workflows" / "workflows.yaml").read_text())["design_skills"]
        cls.plans = {"both modes": cls.skills["stages"], **cls.skills["modes"]}

    def test_every_skill_is_listed(self):
        self.assertEqual(sorted(self.skills["list"]), NAMES)

    def test_rule_prefixes(self):
        for name, entry in self.skills["list"].items():
            with self.subTest(skill=name):
                self.assertRegex(text_of(name), rf"\*\*{entry['rules']}-1\.")
                self.assertTrue(entry["when"].strip())

    def test_stage_lists_name_real_stages_and_skills(self):
        for mode, stages in self.plans.items():
            for sid, lists in stages.items():
                with self.subTest(mode=mode, stage=sid):
                    self.assertIn(str(sid), pipeline.ORDER)
                    self.assertFalse(pipeline.stage(str(sid)).human)
                    self.assertLessEqual(set(lists), {"first", "last", "if_needed"})
                    for name in sum(lists.values(), []):
                        self.assertIn(name, self.skills["list"])

    def test_no_skill_is_named_twice_at_a_stage(self):
        for mode, extra in self.skills["modes"].items():
            for sid in {*self.skills["stages"], *extra}:
                named = [n for plan in (self.skills["stages"], extra) for names in (plan.get(sid) or {}).values() for n in names]
                with self.subTest(mode=mode, stage=sid):
                    self.assertEqual([n for n, k in collections.Counter(named).items() if k > 1], [])

    def test_each_description_names_its_stages(self):
        """An agent that finds a skill by its description gets it at the same stages as one that reads a brief."""
        listed = collections.defaultdict(set)
        for stages in self.plans.values():
            for sid, lists in stages.items():
                for name in sum(lists.values(), []):
                    listed[name].add(str(sid))
        for name, stages in listed.items():
            description = re.search(r"^description: (.+)$", text_of(name), re.M).group(1)
            said = set(re.findall(r"\b\d[abc]?\b", " ".join(re.findall(r"stages? ((?:\d[abc]?(?:, | and )?)+)", description))))
            with self.subTest(skill=name):
                self.assertEqual(said, stages)

    def test_every_skill_reaches_a_stage(self):
        named = {n for stages in self.plans.values() for lists in stages.values() for names in lists.values() for n in names}
        self.assertEqual(sorted(named), NAMES)

    def test_the_index_matches(self):
        index = [row for t in tables((SKILLS / "README.md").read_text()) if t[0][:2] == ["Skill", "Rule IDs"] for row in t[1:]]
        got = {re.match(r"\[([\w-]+)\]", name).group(1): (rules, when) for name, rules, when in index}
        self.assertEqual(got, {n: (e["rules"], e["when"]) for n, e in self.skills["list"].items()})

    def test_the_index_by_stage_matches(self):
        rows = next(t for t in tables((SKILLS / "README.md").read_text()) if t[0][0] == "Stage")[1:]
        seen = set()
        for stage, *cells in rows:
            sid = stage.split()[0]
            mode = "custom_pcb" if "custom PCB" in stage else "modules" if "modules" in stage else None
            seen.add((sid, mode))
            want = {str(k): v for k, v in (self.skills["modes"][mode] if mode else self.skills["stages"]).items()}[sid]
            for key, cell in zip(("first", "if_needed", "last"), cells):
                with self.subTest(stage=stage, column=key):
                    self.assertEqual([n.strip() for n in cell.split(",") if n.strip()], want.get(key) or [])
        self.assertEqual(seen, {(str(sid), mode) for mode, plan in [(None, self.skills["stages"]), *self.skills["modes"].items()]
                                for sid in plan})


class TestMechanicalTables(unittest.TestCase):
    def test_screws_from_load(self):
        rows = table("fasteners", "Pitch", "Stress area")
        self.assertEqual([r[0] for r in rows], list(me.SCREWS))
        for size, pitch, area, strong, stainless in rows:
            with self.subTest(size=size):
                s = me.SCREWS[size]
                self.assertEqual(float(pitch), s.pitch)
                self.assertAlmostEqual(float(area), s.stress_area, delta=0.006 * s.stress_area)
                for cell, grade in ((strong, "8.8"), (stainless, "A2-70")):
                    proof, design = numbers(cell)
                    self.assertAlmostEqual(proof * 1000, me.proof_load(size, grade), delta=0.01 * me.proof_load(size, grade))
                    self.assertAlmostEqual(design * 1000, me.proof_load(size, grade) / 2, delta=0.01 * me.proof_load(size, grade))

    def test_holes(self):
        for size, clearance, drill, counterbore, pilot in table("fasteners", "Clearance", "Tap drill"):
            with self.subTest(size=size):
                s = me.SCREWS[size]
                self.assertEqual(tuple(numbers(clearance)), s.clearance)
                self.assertEqual(float(drill), s.tap_drill)
                self.assertEqual(float(counterbore), s.counterbore)
                self.assertEqual(numbers(pilot), [s.pilot] if s.pilot else [])

    def test_heads_nuts_washers(self):
        for size, socket, _, nut, washer in table("fasteners", "Socket cap", "Hex nut"):
            with self.subTest(size=size):
                s = me.SCREWS[size]
                self.assertEqual(tuple(numbers(socket)[:2]), s.head)
                self.assertEqual(tuple(numbers(nut)), s.nut)
                self.assertEqual(tuple(numbers(washer)), s.washer)

    def test_inserts(self):
        rows = table("fasteners", "Insert length", "Boss OD")
        self.assertEqual([r[0] for r in rows], list(me.INSERTS))
        for size, length, od, hole, wall, boss in rows:
            with self.subTest(size=size):
                i = me.INSERTS[size]
                self.assertEqual(numbers(length)[:2], [i.length, i.short])
                self.assertEqual([float(x) for x in (od, hole, wall, boss)], [i.od, i.hole, i.wall, i.boss_od])

    def test_insert_pullout(self):
        for insert, holds, design in table("fasteners", "Estimated pull-out"):
            with self.subTest(insert=insert):
                size, length = re.match(r"(M[\d.]+) × ([\d.]+)", insert).groups()
                got = me.insert_pullout(size, float(length))
                self.assertAlmostEqual(numbers(holds)[0], got, delta=0.04 * got)
                self.assertAlmostEqual(numbers(design)[0], got / 3, delta=0.04 * got)

    def test_tapped_threads_that_strip(self):
        materials = {"6061-T6": "6061-T6", "Die-cast": "die-cast aluminium", "Mild steel": "1018"}
        rows = table("fasteners", "Thread filled", "Strips at")
        self.assertEqual(len(rows), 4)
        for name, filled, strips, verdict in rows:
            with self.subTest(material=name, thread=filled):
                metal = me.material_of(next(v for k, v in materials.items() if name.startswith(k)))
                got = me.thread_strip("M3", numbers(filled)[0], metal.strength)
                self.assertAlmostEqual(numbers(strips)[0] * 1000, got, delta=0.03 * got)
                self.assertEqual(verdict.startswith("The thread"), got < me.proof_load("M3"))

    def test_grips_for_a_motors_holes(self):
        fits = dict(me.grips("M3", depth_mm=4.5, need_mm=3.0))
        for screw, grip in table("fasteners", "Grip it suits"):
            with self.subTest(screw=screw):
                self.assertEqual(tuple(numbers(grip.replace("–", " "))), fits[int(numbers(screw)[-1])])

    def test_stock_lengths(self):
        m = re.search(r"stock length: \*\*([\d, ]+) mm\*\*", text_of("fasteners"))
        self.assertEqual(tuple(int(n) for n in m.group(1).split(",")), me.STOCK_LENGTHS)

    def test_bearings(self):
        rows = table("bearings", "C₀ kN", "Limit rpm")
        self.assertEqual([r[0].split()[0] for r in rows], list(me.BEARINGS))
        for name, dims, c, c0, rpm, shaft, housing, fillet, _ in rows:
            with self.subTest(bearing=name):
                b = me.BEARINGS[name.split()[0]]
                self.assertEqual(numbers(dims), [b.bore, b.od, b.width])
                self.assertAlmostEqual(float(c) * 1000, b.C)
                self.assertAlmostEqual(float(c0) * 1000, b.C0)
                self.assertEqual(numbers(rpm), [b.limit_rpm])
                self.assertEqual([float(x) for x in (shaft, housing, fillet)], [b.shaft_shoulder, b.housing_shoulder, b.fillet])

    def test_axial_factors(self):
        t = next(t for t in tables(text_of("bearings")) if t[0][0].startswith("f₀"))
        columns = list(zip(*[[float(x) for x in row[1:]] for row in t]))
        self.assertEqual([tuple(c) for c in columns], [tuple(r) for r in me._AXIAL_TABLE])

    def test_shaft_stress(self):
        names = {"Plain": "plain", "Shoulder with a good": "shoulder", "Shoulder with a sharp": "sharp_shoulder",
                 "Milled keyway": "keyway", "Circlip groove": "circlip"}
        for where, bending, torsion in table("shafts-and-drives", "K_b bending"):
            key = next(v for k, v in names.items() if where.startswith(k))
            self.assertEqual((float(bending), float(torsion)), me.SHAFT_STRESS[key])
        m = re.search(r"standard bore: \*\*([\d, ]+) mm\*\*", text_of("shafts-and-drives"))
        self.assertEqual(tuple(int(n) for n in m.group(1).split(",")), me.SHAFT_SIZES)

    def test_snap_strain(self):
        for name, once, again in table("joints", "Closed once"):
            key = next((k for k in ("PC/ABS", "PLA", "PETG") if name.startswith(k)), "PC" if "carbonate" in name else None)
            if key:
                self.assertEqual((numbers(once)[0], numbers(again)[0]), me.SNAP_STRAIN[key], name)

    def test_printed_fits(self):
        keys = {"Snug": "snug", "Sliding": "sliding", "Free": "free", "Loose": "loose", "Printed in place": "printed_in_place"}
        seen = set()
        for fit, gap, _ in table("tolerances-and-fits", "Gap per side"):
            key = next((v for k, v in keys.items() if fit.startswith(k)), None)
            if key:
                seen.add(key)
                self.assertEqual(numbers(gap)[0], me.PRINT_FITS[key], fit)
        self.assertEqual(seen, set(me.PRINT_FITS))

    def test_iso_fits(self):
        for size, hole, *shafts in table("tolerances-and-fits", "H7 hole", "g6"):
            with self.subTest(size=size):
                row = me.ISO_FITS[int(size.split("–")[1])]
                self.assertEqual(numbers(hole), [0, row["H7"]])
                for name, cell in zip(("g6", "h6", "k6", "p6"), shafts):
                    self.assertEqual(tuple(sorted(numbers(cell))), row[name], name)

    def test_orings(self):
        rows = table("environment", "Groove depth")
        self.assertEqual({float(r[0]): (tuple(numbers(r[1].replace("–", " "))), tuple(numbers(r[2].replace("–", " "))))
                          for r in rows}, me.ORINGS)

    def test_ribs(self):
        rule = next(line for line in text_of("structure").splitlines() if line.startswith("- **STR-5."))
        self.assertIn(f"Rib thickness 0.5–0.8 × the wall on prints (at least {me.RIB_LEAST:g} mm)", rule)
        self.assertTrue(0.5 <= me.RIB_SHARE <= 0.8)
        self.assertIn(f"Height up to {me.RIB_TALLEST_PRINT:g} × the wall on prints and {me.RIB_TALLEST_METAL:g} × the rib's "
                      f"thickness on CNC", rule)
        self.assertIn(f"Spacing at least {me.RIB_GAP:g} × the wall", rule)

    def test_metals(self):
        names = {"Aluminium 6061-T6": "6061-t6", "Aluminium 7075-T6": "7075-t6", "Aluminium 5052-H32": "5052-h32",
                 "Aluminium, die cast (ADC12, A380)": "die-cast aluminium",
                 "Mild steel, cold drawn (1018)": "1018", "Stainless 304": "304"}
        seen = set()
        for name, _, stiffness, strength, *_ in table("materials", "E, GPa", "Yield, MPa"):
            if name in names:
                seen.add(name)
                m = me.MATERIALS[names[name]]
                self.assertEqual((float(stiffness) * 1000, float(strength)), (m.E, m.strength), name)
        self.assertEqual(seen, set(names))


class TestElectricalTables(unittest.TestCase):
    def test_wire(self):
        rows = table("wiring", "AWG", "Resistance", "Limit")
        self.assertEqual({int(r[0]): numbers(r[3])[0] * 1000 for r in rows}, el.GAUGE_LIMIT_MA)
        for awg, area, milliohm, limit, *reach in rows:
            with self.subTest(awg=awg):
                g, amps = int(awg), numbers(limit)[0]
                self.assertAlmostEqual(float(area), el.wire_area(g), delta=0.03 * el.wire_area(g) + 0.005)
                self.assertAlmostEqual(float(milliohm), 1000 * el.wire_ohm_per_m(g), delta=0.04 * float(milliohm))
                for cell, volts in zip(reach, (5, 12)):
                    metres = el.WIRE_DROP_PCT / 100 * volts / (2 * amps * el.wire_ohm_per_m(g))
                    self.assertAlmostEqual(numbers(cell)[0], metres, delta=0.05 * metres)

    def test_connectors(self):
        rows = {r[0]: numbers(r[3]) for r in table("wiring", "Family", "Use at most")}
        for c in el.CONNECTORS:
            with self.subTest(connector=c.name):
                row = next(v for k, v in rows.items() if el.connector_of(k) == c or c.name in k)
                self.assertIn(c.amps, row)

    def test_track_widths(self):
        rows = table("pcb-routing", "Current", "No plane near")
        self.assertGreaterEqual(len(rows), 6)
        for amps, *cells in rows:
            for cell, plane in zip(cells, el.PLANE_SHARE, strict=True):
                with self.subTest(amps=amps, plane=plane):
                    need = max(0.25, el.track_width_mm(numbers(amps)[0], plane=plane))
                    self.assertAlmostEqual(numbers(cell)[0], need, delta=0.03 * need)

    def test_resistor_packages(self):
        rows = table("components", "Usual power rating")
        self.assertEqual({r[0]: numbers(r[1])[0] for r in rows}, el.RESISTOR_W)

    def test_a_chargers_packages(self):
        """The skill's worked example: what each package of an MCP73831 lets it charge a 2000 mAh cell at."""
        rows = table("power", "Package", "The most it may charge at", "A full charge")
        self.assertEqual(len(rows), 3)
        for (package, most, hours), theta in zip(rows, (230, 130, 76)):
            with self.subTest(package=package):
                r = REGISTRY["charger"].fn(charge_A=0.05, cell_mAh=2000, theta_ja_C_W=theta)
                self.assertEqual(numbers(most)[0], round(1000 * r.value("max_charge_A")))
                full = REGISTRY["charger"].fn(charge_A=r.value("max_charge_A"), cell_mAh=2000).value("hours")
                self.assertAlmostEqual(numbers(hours)[0], full, delta=0.6)

    def test_i2c_limits(self):
        for bus, slow, fast in table("digital-interfaces", "Bus capacitance"):
            pf = numbers(bus)[0]
            for cell, speed in ((slow, 100), (fast, 400)):
                with self.subTest(pF=pf, kHz=speed):
                    self.assertAlmostEqual(numbers(cell)[0] * 1000, el.i2c_max_ohm(pf, speed), delta=0.03 * el.i2c_max_ohm(pf, speed))


class TestPinTables(unittest.TestCase):
    """The microcontrollers skill prints one row per chip; each cell is the pin set the gate uses."""

    def test_pins(self):
        rows = {r[0]: r[1:] for r in table("microcontrollers", "Chip", "Strapping", "Memory")}
        self.assertEqual(set(rows), {c.name for c in mcu_pins.CHIPS if c is not mcu_pins.RP2040})
        for chip in mcu_pins.CHIPS:
            if chip is mcu_pins.RP2040:
                continue  # the bare chip: the Pico's row without the pins its board takes
            strapping, memory, input_only, usb, console, adc = rows[chip.name]
            with self.subTest(chip=chip.name):
                self.assertEqual(spans(strapping), chip.strapping)
                self.assertEqual(spans(memory.split(";")[0]), chip.memory)
                self.assertEqual(spans(";".join(memory.split(";")[1:])), chip.memory_sometimes)
                self.assertEqual(spans(input_only), chip.input_only)
                self.assertEqual(spans(usb), set(chip.usb))
                self.assertEqual(spans(console), set(chip.console))
                self.assertEqual(spans(adc), chip.adc)


class TestRecordsInSkills(unittest.TestCase):
    """An agent copies the records the skills and the template show, so each fits the schema and passes its own gate."""

    # skill -> what each of its blocks holds, in order
    RECORDS = {"fasteners": ["joint"], "bearings": ["bearing"], "power": ["regulator", "regulator"],
               "digital-interfaces": ["i2c_bus"], "wiring": ["module"], "layout": ["turning"]}

    @staticmethod
    def blocks(skill):
        return [json.loads(b) for b in re.findall(r"```json\n(.*?)```", text_of(skill), re.S)]

    def test_each_record_fits_the_schema(self):
        schema = json.loads((REPO / "spec" / "design_spec.schema.json").read_text())
        for skill, kinds in self.RECORDS.items():
            found = self.blocks(skill)
            self.assertGreaterEqual(len(found), len(kinds), skill)
            for kind, block in zip(kinds, found):
                for record in block if isinstance(block, list) else [block]:
                    with self.subTest(skill=skill, record=record["id"]):
                        self.assertEqual(Validator(schema).errors(record, schema["$defs"][kind]), [])

    def test_the_power_skills_records_pass_the_gate(self):
        """Its regulator and its charger, on a board that runs from one cell and charges over USB."""
        rails = [{"rail": "VUSB", "source": "USB-C port", "capacity_mA": 500, "loads_mA": {"charger": {"peak": 150, "avg": 150}}},
                 {"rail": "VBAT", "source": "18650 cell", "capacity_mA": 2000, "loads_mA": {"u2": {"peak": 350, "avg": 120}}},
                 {"rail": "3V3", "source": "AP2112K-3.3", "capacity_mA": 600, "loads_mA": {"mcu": {"peak": 350, "avg": 120}}}]
        spec = {"meta": {"workflow": {"mechanical_process": "fdm", "electronics_mode": "custom_pcb"}},
                "architecture": {"power_budget": rails},
                "interfaces": {"mcu": {"ref": "U1"}, "pin_map": {"LED": {"pin": "GPIO5", "dir": "out"}}},
                "electronics": {"mcu_part": "ESP32-S3-WROOM-1", "regulators": self.blocks("power"), "i2c_buses": []}}
        r = electronics_values.run(spec, REPO, argparse.Namespace())
        self.assertEqual((r.verdict, [f for f in r.findings if f.severity != "info"]), ("PASSED", []), r.render())

    def test_the_wiring_skills_records_pass_the_gates(self):
        """Its knob, button, LED, motor and pump, wired to a supply, a board, a motor driver and a switch."""
        parts, wire = self.blocks("wiring")
        schema = json.loads((REPO / "spec" / "design_spec.schema.json").read_text())
        self.assertEqual(Validator(schema).errors([wire], schema["properties"]["wiring"]["properties"]["harness"]), [])

        def pin(name, kind, v=None):
            return {"name": name, "kind": kind, **({"v": v} if v else {})}

        others = [
            {"id": "supply", "name": "12 V jack", "pins": [pin("V+", "power_out", 12), pin("V-", "gnd")]},
            {"id": "mcu", "role": "mcu", "name": "Board", "pins": [pin("3V3", "power_out", 3.3), pin("GND", "gnd"),
                                                                    *(pin(f"GPIO{n}", "io", 3.3) for n in (4, 5, 6))]},
            {"id": "driver", "name": "Motor driver", "pins": [pin(n, "output", 12) for n in ("A1", "A2", "B1", "B2")]},
            {"id": "switch", "name": "MOSFET board", "pins": [pin("OUT", "output", 12), pin("GND", "gnd")]}]
        nets = {"3V3": ["mcu:3V3", "knob:HIGH"], "12V": ["supply:V+", "pump:+"], "PUMP": ["switch:OUT", "pump:-"],
                "GND": ["supply:V-", "mcu:GND", "switch:GND", "knob:LOW", "button:B", "led:K"],
                "KNOB": ["mcu:GPIO4", "knob:WIPER"], "BUTTON": ["mcu:GPIO5", "button:A"], "LED": ["mcu:GPIO6", "led:A"],
                **{f"COIL_{n}": [f"driver:{n}", f"motor:{n}"] for n in ("A1", "A2", "B1", "B2")}}
        used = {p for pins in nets.values() for p in pins}
        self.assertEqual([f"{m['id']}:{p['name']}" for m in parts for p in m["pins"] if f"{m['id']}:{p['name']}" not in used], [])
        spec = {"meta": {"workflow": {"mechanical_process": "fdm", "electronics_mode": "modules"}},
                "interfaces": {"mcu": {"module": "mcu"}, "pin_map": {
                    "KNOB": {"pin": "GPIO4", "dir": "in"}, "BUTTON": {"pin": "GPIO5", "dir": "in"},
                    "LED": {"pin": "GPIO6", "dir": "out"}}},
                "wiring": {"modules": [*others, *parts],
                           "connections": [{"signal": s, "pins": pins} for s, pins in nets.items()],
                           "harness": [{**wire, "from": pins[0], "to": to, "signal": s,
                                        "current_mA": 1 if s in ("3V3", "KNOB", "BUTTON", "LED") else wire["current_mA"]}
                                       for s, pins in nets.items() for to in pins[1:]]}}
        for gate in (wiring_pins, wiring_complete):
            with self.subTest(gate=gate.NAME):
                r = gate.run(spec, REPO, argparse.Namespace())
                self.assertEqual((r.verdict, r.findings), ("PASSED", []), r.render())

    def test_the_template_passes_the_gates_it_is_an_example_for(self):
        """Every brief shows a stage its part of the template, so the template has to be right."""
        spec = json.loads((REPO / "spec" / "design_spec.template.json").read_text())
        for gate in (intake_complete, requirements_testable, coverage, feasibility, power_budget, workflow_fit, wiring_pins,
                     wiring_complete, electronics_values, joints, bearings):
            with self.subTest(gate=gate.NAME):
                r = gate.run(spec, REPO, argparse.Namespace())
                self.assertEqual(r.verdict, "PASSED", r.render())
        spec["meta"]["domain"] = "multirotor"
        r = multirotor_performance.run(spec, REPO, argparse.Namespace())
        self.assertEqual([f.message for f in r.findings if f.rule.startswith("MR-") and f.severity == "error"], [])

    def test_the_templates_proofs_hold_up(self):
        spec = json.loads((REPO / "spec" / "design_spec.template.json").read_text())
        r = proofs_complete.run(spec, REPO, argparse.Namespace(stage=None))
        self.assertEqual((r.verdict, r.findings), ("PASSED", []), r.render())


class TestCalculatorsInSkills(unittest.TestCase):
    """An agent finds each calculator in the skill it belongs to, and every command shown there runs."""

    COMMAND = re.compile(r"python3 -m calc ([a-z][^`\n]*)")

    def test_each_calculator_is_in_its_skill(self):
        for c in REGISTRY.values():
            with self.subTest(calculator=c.name):
                self.assertIn(c.skill, NAMES)
                self.assertRegex(text_of(c.skill), rf"python3 -m calc {c.name}\b")

    def test_the_calculators_readme_lists_each_one(self):
        rows = next(t for t in tables((REPO / "calc" / "README.md").read_text()) if t[0][0] == "Calculator")[1:]
        got = {re.sub("`", "", name): (summary, re.search(r"/skills/([\w-]+)/", skill).group(1)) for name, summary, skill in rows}
        self.assertEqual(got, {c.name: (c.summary, c.skill) for c in REGISTRY.values()})

    def test_every_command_shown_runs(self):
        count = 0
        for p in [*FILES, REPO / "calc" / "README.md", REPO / "README.md"]:
            for command in self.COMMAND.findall(p.read_text()):
                argv = shlex.split(command, comments=True)
                with self.subTest(file=str(p.relative_to(REPO)), command=command):
                    count += 1
                    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                        try:
                            code = calc_main(argv)
                        except SystemExit as e:  # argparse
                            code = e.code
                    self.assertIn(code, (0, 1), "0 every check holds, 1 one doesn't; 2 is a usage error")
        self.assertGreaterEqual(count, len(REGISTRY))


if __name__ == "__main__":
    unittest.main()
