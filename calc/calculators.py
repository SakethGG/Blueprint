"""The calculators: `python -m calc <name>`.

Each one is a function with typed keyword arguments, registered with its help
text, the design skill it belongs to and an example. It reads the tables and
formulas in mechanical.py, electrical.py and mcu_pins.py, and returns a Result
(core.py). A bad input raises ValueError with what to give instead.
"""
from __future__ import annotations

import argparse
import inspect
import math
import re
import types
import typing
from dataclasses import dataclass
from typing import Any, Callable

from calc import electrical as el
from calc import mcu_pins
from calc import mechanical as me
from calc.core import MIN_MARGIN, Result, fmt


# --------------------------------------------------------------------------
# Registry
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Calculator:
    name: str
    fn: Callable[..., Result]
    summary: str
    skill: str
    help: dict[str, str]
    choices: dict[str, tuple[str, ...]]
    example: str

    @property
    def args(self) -> dict[str, inspect.Parameter]:
        return dict(inspect.signature(self.fn).parameters)

    def add_args(self, parser: argparse.ArgumentParser) -> None:
        hints = typing.get_type_hints(self.fn)
        for name, param in self.args.items():
            required = param.default is inspect.Parameter.empty
            text = self.help[name].replace("%", "%%")  # argparse formats help text
            kind = hints[name]
            if isinstance(kind, types.UnionType):  # float | None
                kind = next(t for t in typing.get_args(kind) if t is not type(None))
            flag = "--" + name.replace("_", "-")
            if kind is bool:
                parser.add_argument(flag, dest=name, action="store_true", help=text)
                continue
            if not required and param.default is not None:
                text += f" (default {fmt(param.default)})"
            many = typing.get_origin(kind) is list
            parser.add_argument(flag, dest=name, required=required, default=None if required else param.default,
                                type=typing.get_args(kind)[0] if many else kind, nargs="+" if many else None,
                                choices=self.choices.get(name), help=text,
                                metavar=None if name in self.choices else "X")

    def parse(self, argv: list[str]) -> dict[str, Any]:
        parser = argparse.ArgumentParser(prog=self.name)
        self.add_args(parser)
        return vars(parser.parse_args(argv))


REGISTRY: dict[str, Calculator] = {}


def calculator(summary: str, skill: str, example: str, help: dict[str, str],
               choices: dict[str, tuple[str, ...]] | None = None) -> Callable:
    def register(fn: Callable[..., Result]) -> Callable[..., Result]:
        def run(**kwargs: Any) -> Result:
            bound = inspect.signature(fn).bind(**kwargs)
            bound.apply_defaults()
            for name, allowed in (choices or {}).items():
                if bound.arguments[name] is not None and bound.arguments[name] not in allowed:
                    raise ValueError(f"{name} {bound.arguments[name]!r}: use one of {', '.join(map(str, allowed))}")
            result = fn(**kwargs)
            if not result.inputs:  # what it was given, and what it chose where it was left to choose
                used = {k: result.numbers.get(k) if v is None else v for k, v in bound.arguments.items()}
                result.inputs = {k: v for k, v in used.items() if v is not None and v is not False}
            return result

        run.__name__, run.__doc__ = fn.__name__, fn.__doc__
        run.__signature__ = inspect.signature(fn)
        run.__annotations__ = fn.__annotations__
        run.__wrapped__ = fn
        REGISTRY[fn.__name__] = Calculator(fn.__name__, run, summary, skill, help, choices or {}, example)
        return run

    return register


def _positive(**values: float | None) -> None:
    for name, v in values.items():
        if v is not None and v <= 0:
            raise ValueError(f"{name} must be more than 0, not {v:g}")


MATERIAL_HELP = "PLA, PETG, ASA, ABS, PC, nylon, POM, 6061-T6, 7075-T6, 5052-H32, die-cast aluminium, 1018 or 304"
SIZES = tuple(me.SCREWS)
_LOAD = re.compile(r"^([^=]*[^=\s])\s*=\s*(\d+(?:\.\d+)?)(?:/(\d+(?:\.\d+)?))?$")  # name=peak/average, in mA
SHAFT_MARGIN = 2.0       # DRV-3: a motor's own shaft carries a side load only with this much to spare


# --------------------------------------------------------------------------
# Screws and joints
# --------------------------------------------------------------------------
@calculator(
    "Length, thread engagement, hole sizes, edge distance and spacing for one screwed joint", "fasteners",
    "--size M3 --grip 2.5 --into heat_set_insert --hole 6.7 --edge 4 --plate 2.5 --span 80",
    {"size": "thread size", "grip_mm": "thickness clamped under the head: the lid plus any washer",
     "into": "what the thread bites into",
     "into_material": "what the far part is made of (default: aluminium when it's tapped, else plastic)",
     "thread_mm": "thread available: the insert's length, the nut's height or the tapped depth",
     "hole_mm": "depth of the hole in the far part, to check the tip", "through": "the hole goes right through",
     "length_mm": "a screw length to check, instead of choosing one",
     "duty": "retention: it only holds a board or cover in place. structural: it carries load",
     "edge_mm": "hole centre to the nearest free edge, to check it", "plate_mm": "thickness of the clamped plate",
     "span_mm": "longest distance between neighbouring screws, to check it", "gasket": "a seal sits under the plate",
     "bought": "the threaded hole is a bought part's own, such as a motor's: 1 x D of thread is enough"},
    {"size": SIZES, "into": me.INTO, "duty": ("structural", "retention")})
def screw(*, size: str = "M3", grip_mm: float, into: str = "heat_set_insert", into_material: str | None = None,
          thread_mm: float | None = None, hole_mm: float | None = None, through: bool = False,
          length_mm: float | None = None, duty: str = "structural", edge_mm: float | None = None,
          plate_mm: float | None = None, span_mm: float | None = None, gasket: bool = False,
          bought: bool = False) -> Result:
    _positive(grip_mm=grip_mm, thread_mm=thread_mm, hole_mm=hole_mm, length_mm=length_mm, plate_mm=plate_mm,
              span_mm=span_mm)
    s = me.SCREWS[size]
    into_material = into_material or ("6061-T6" if into == "tapped" else "PLA")
    if into == "heat_set_insert" and size not in me.INSERTS and not thread_mm:
        raise ValueError(f"no {size} insert in the table: give its length (--thread-mm)")
    thread = thread_mm or me.thread_length(size, into)
    need = me.engagement_needed(size, into, thread, into_material, duty, bought)
    tip = me.tip_clearance(size)

    def engaged_by(length: float) -> float:
        return max(0.0, min(length - grip_mm, thread) if thread else length - grip_mm)

    if length_mm is None:
        length = next((n for n in me.STOCK_LENGTHS if engaged_by(n) >= need - 1e-9), None)
        if length is None:
            raise ValueError(f"no stock {size} screw (up to {me.STOCK_LENGTHS[-1]} mm) clamps {grip_mm:g} mm and still "
                             f"fills {need:.3g} mm of thread: counterbore the head deeper, or change the joint")
    else:
        length = length_mm
    engaged, reach = engaged_by(length), length - grip_mm
    r = Result("screw", "FAST-6, FAST-9 to FAST-11; NASA RP-1228 and the insert makers' tables",
               answer=f"{size}x{length:g}, {engaged:.3g} mm of thread engaged")
    r.number("length_mm", length, "screw length")
    r.number("engaged_min_mm", need, "thread it must fill")
    if into == "nut":
        r.note(f"the tip stands {max(0.0, reach - thread):.3g} mm out of the nut")
        r.number("clearance_hole_mm", s.clearance[1], "clearance hole, both parts")
    else:
        end = reach + tip
        if into == "heat_set_insert":
            end = max(end, thread + me.INSERT_ROOM)
        r.number("hole_depth_min_mm", end, "hole depth this screw needs" if bought else "least hole depth")
        r.number("clearance_hole_mm", s.clearance[1], "clearance hole in the near part")
    if into == "heat_set_insert" and size in me.INSERTS:
        r.number("insert_hole_mm", me.INSERTS[size].hole, "hole for the insert (its datasheet wins)")
        r.number("boss_mm", me.INSERTS[size].boss_od, "boss outside diameter")
    elif into == "tapped" and not bought:
        r.number("tap_drill_mm", s.tap_drill, "tap drill")
    elif into == "self_cut":
        if s.pilot is None:
            raise ValueError(f"{size} is too big to cut its own thread in plastic: use an insert or a nut")
        r.number("pilot_mm", s.pilot, "pilot hole")
    r.number("counterbore_mm", s.counterbore, "counterbore for a socket head")

    own_hole = me.own_hole_fix(size, grip_mm, thread, need) if bought and thread and into != "nut" else ""
    r.check("engaged_mm", "thread engaged", engaged, need, "FAST-10", True,
            claim=f"Each {size}x{length:g} screw fills {engaged:.3g} mm of thread, and {need:.3g} mm is enough to hold",
            fix=own_hole or f"use a longer screw: at least {grip_mm + need:.3g} mm under the head")
    if length not in me.STOCK_LENGTHS:
        near = min(me.STOCK_LENGTHS, key=lambda n: abs(n - length))
        r.check("off_stock_mm", "difference from a stock length", abs(near - length), 0.0, "MECH-8", False,
                fix=f"shops stock {near:g} mm: change the counterbore, not the screw")
    if not through and into != "nut":
        room = thread if into == "tapped" and thread_mm else hole_mm
        if room is not None:
            r.check("tip_gap_mm", "room past the screw's tip", room - reach, tip, "FAST-11", True,
                    claim=f"The screw stops {room - reach:.3g} mm before the end of its hole, so it clamps before it "
                          f"bottoms", fix=own_hole or f"make the hole at least {reach + tip:.3g} mm deep")
        if into == "heat_set_insert" and hole_mm is not None:
            r.check("insert_hole_depth_mm", "hole depth for the insert", hole_mm, thread + me.INSERT_ROOM, "FAST-11",
                    True, claim=f"The {hole_mm:g} mm hole leaves room under the {thread:g} mm insert for the plastic "
                                f"it pushes down", fix=f"make the hole {thread + me.INSERT_ROOM:.3g} mm deep")
    if edge_mm is not None:
        least = me.edge_needed(size, into, duty, into_material)
        r.check("edge_mm", "hole centre to the nearest edge", edge_mm, least, "FAST-6", True,
                claim=f"Each screw sits {edge_mm:g} mm from the nearest edge, and {least:.3g} mm is enough not to split",
                fix=f"move it in, or widen the boss to {2 * least:.3g} mm")
    if plate_mm is not None:
        allowed = r.number("span_max_mm", me.span_allowed(plate_mm, gasket), "longest span between screws")
        if span_mm is not None:
            r.check("span_mm", "span between screws", span_mm, allowed, "FAST-9", False,
                    claim=f"Screws are at most {span_mm:g} mm apart, and a {plate_mm:g} mm plate stays shut up to "
                          f"{allowed:.3g} mm", fix="add a screw in the middle, or stiffen the plate with a rim")
    if me.is_plastic(into_material) or into in ("heat_set_insert", "self_cut"):
        r.note("tighten by hand until snug, then an eighth of a turn (FAST-13). No threadlocker on plastic (FAST-15)")
    if size in me.LARGER_SIZES:
        r.note(f"{size} needs a proof that M3 isn't enough, or a bought part whose holes take it (R7, FAST-1)")
    elif size not in me.DEFAULT_SIZES:
        r.note(f"{size} is outside R7, which stops at M8: ask the user")
    return r


@calculator(
    "Pull on the most loaded screw when a part is pulled or pried, against what it holds", "fasteners",
    "--pry 50 --arm 60 --rows 5 35 --per-row 2 --size M3 --into heat_set_insert",
    {"pull_N": "straight pull through the middle of the pattern", "pry_N": "force that pries the part off its mount",
     "arm_mm": "how far from the mount that force acts",
     "rows_mm": "height of each row of screws above the edge the part pivots on", "per_row": "screws in each row",
     "size": "thread size", "into": "what the thread bites into",
     "into_material": "tapped: what the thread is cut in (default 6061-T6; a motor's face is die-cast aluminium)",
     "thread_mm": "insert length, or the length of thread the screw fills (default: the least FAST-10 takes)",
     "grade": "screw strength class (4.8 is an unmarked hobby screw)",
     "layer_MPa": "strength between the plastic's layers"},
    {"size": SIZES, "into": me.INTO, "grade": tuple(me.PROOF_STRESS)})
def bolts(*, pull_N: float = 0.0, pry_N: float = 0.0, arm_mm: float = 0.0, rows_mm: list[float], per_row: int = 1,
          size: str = "M3", into: str = "heat_set_insert", into_material: str | None = None,
          thread_mm: float | None = None, grade: str = "A2-70", layer_MPa: float = me.LAYER_STRENGTH) -> Result:
    heights = [y for y in rows_mm for _ in range(per_row)]
    if not heights or max(heights) <= 0:
        raise ValueError("rows_mm needs each row's height above the pivot edge, more than 0")
    if pry_N and arm_mm <= 0:
        raise ValueError("a prying force needs arm_mm: how far from the mount it acts")
    pull = pull_N / len(heights) + (me.prying_pull(pry_N, arm_mm, heights) if pry_N else 0.0)
    if pull <= 0:
        raise ValueError("give pull_N, or pry_N with arm_mm")
    material = me.material_of(into_material or "6061-T6") if into == "tapped" else None
    plastic = into in ("heat_set_insert", "self_cut") or bool(material and material.plastic)
    what, strip = "one screw's proof load", None
    if into == "heat_set_insert":
        if size not in me.INSERTS:
            raise ValueError(f"no {size} insert in the table: use a through-bolt and a nut")
        holds, what = me.insert_pullout(size, thread_mm or me.INSERTS[size].length, layer_MPa), "one insert's pull-out"
    elif into == "self_cut":
        holds, what = me.self_cut_pullout(size, thread_mm or 2 * me.SCREWS[size].d, layer_MPa), "one thread's pull-out"
    else:
        holds = me.proof_load(size, grade)
        if material:  # a nut is made to outlast its bolt, a tapped hole isn't
            thread = thread_mm or me.engagement_needed(size, "tapped", None, into_material or "6061-T6")
            strip = me.thread_strip(size, thread, material.strength)
            if strip < holds:
                holds, what = strip, "one screw, before its thread strips"
    pull_out, stretch = "pull-out P = pi d tau L / 3 (NASA RP-1228)", "proof stress x stress area (ISO 898-1, ISO 3506)"
    r = Result("bolts", "Prying about the far edge, F a y_max / sum(y^2) (Shigley, bolt groups); "
               + (pull_out if material is None and plastic else f"the smaller of {stretch} and {pull_out}" if material
                  else stretch),
               answer=f"the most loaded of {len(heights)} screws pulls {pull:.3g} N, and each holds {holds:.3g} N")
    r.number("screws", len(heights), "screws")
    r.number("pull_N", pull, "pull on the most loaded screw")
    if strip:
        r.number("thread_mm", thread, "thread the screw fills")
        r.number("strip_N", strip, f"what strips that thread, in {material.name}")
        r.number("proof_N", me.proof_load(size, grade), f"proof load of the {grade} screw")
    r.number("capacity_N", holds, what)
    c = r.check("holds_N", "what one screw holds, against its pull", holds, pull, "FAST-18", True,
                kind="brittle" if plastic else "fastener",
                claim=f"The most loaded screw holds {holds / pull:.1f} times its pull of {pull:.3g} N",
                fix="spread the rows further apart, add screws on the pulled side, or shorten the arm",
                test=f"Load the finished part with 1.5 times its working load ({1.5 * (pull_N + pry_N):.3g} N) for ten "
                     f"minutes: nothing cracks, and no insert moves")
    r.number("allowed_N", holds / c.required, "allowed per screw at that margin")
    if plastic:
        r.note("a low estimate for a printed part: test one insert in your own plastic if you need more")
    r.note("give the sideways load to a lip or a pin, not to these screws (FAST-4)")
    return r


@calculator(
    "Strain and force of a snap-fit hook", "joints",
    "--thickness 1.6 --length 12 --width 6 --undercut 1.0 --material PETG --repeated",
    {"thickness_mm": "the hook's thickness at its root", "length_mm": "its length", "width_mm": "its width",
     "undercut_mm": "how far it must bend out of the way", "material": "plastic, printed so the hook bends along its layers",
     "repeated": "opened again and again, not once", "lead_in_deg": "angle of the ramp that pushes it aside"},
    {"material": tuple(me.SNAP_STRAIN)})
def snap(*, thickness_mm: float, length_mm: float, width_mm: float = 5.0, undercut_mm: float, material: str = "PETG",
         repeated: bool = False, lead_in_deg: float = 30.0) -> Result:
    _positive(thickness_mm=thickness_mm, length_mm=length_mm, width_mm=width_mm, undercut_mm=undercut_mm)
    allowed = me.SNAP_STRAIN[material][1 if repeated else 0]
    strain = 150 * thickness_mm * undercut_mm / length_mm ** 2
    E = me.material_of("PC" if material == "PC/ABS" else material).E
    bend = width_mm * thickness_mm ** 2 * E * strain / 100 / (6 * length_mm)
    slope = math.tan(math.radians(lead_in_deg))
    push = bend * (0.3 + slope) / (1 - 0.3 * slope)
    r = Result("snap", "Cantilever snap fit, strain = 1.5 t y / L^2 (Bayer's snap-fit method)",
               answer=f"{strain:.2g}% strain, against {allowed:g}% allowed")
    r.number("bend_N", bend, "force to bend one hook")
    r.number("push_on_N", push, "force to push it on")
    r.number("undercut_max_mm", allowed / 150 * length_mm ** 2 / thickness_mm, "largest undercut this hook takes")
    r.number("length_min_mm", math.sqrt(150 * thickness_mm * undercut_mm / allowed), "shortest hook for this undercut")
    r.check("strain_pct", "strain at the root", strain, allowed, "JOIN-6", False,
            claim=f"The hook stretches {strain:.2g}% when it opens, and {material} takes {allowed:g}%"
                  f"{' again and again' if repeated else ' once'}",
            fix=f"make it at least {math.sqrt(150 * thickness_mm * undercut_mm / allowed):.3g} mm long, or thinner")
    if length_mm / thickness_mm < 6:
        r.note("shorter than 6 x its thickness: the formula reads low, and the hook is stiff")
    r.note("fillet the root by half its thickness, on the stretched side. Never print it standing up (JOIN-5)")
    return r


# --------------------------------------------------------------------------
# Bearings, shafts, drives
# --------------------------------------------------------------------------
@calculator(
    "Life, static margin and speed of a ball bearing, with its shoulder sizes", "bearings",
    "--designation 608-2RS --radial 80 --overhang 15 --spacing 30 --rpm 300 --life 3000",
    {"designation": "bearing number: 608, 625ZZ, 6800-2RS", "radial_N": "sideways load", "axial_N": "load along the shaft",
     "rpm": "speed", "life_h": "hours it must last", "branded": "a known maker's, so use its full rating (else 70%)",
     "shock": "load factor: 1 smooth, 1.5 starts and stops, 2 to 3 impact",
     "overhang_mm": "the load hangs this far outside the bearings", "spacing_mm": "distance between the two bearings"})
def bearing(*, designation: str, radial_N: float, axial_N: float = 0.0, rpm: float, life_h: float = 3000.0,
            branded: bool = False, shock: float = 1.0, overhang_mm: float | None = None,
            spacing_mm: float | None = None) -> Result:
    b = me.bearing_of(designation)
    if b is None:
        raise ValueError(f"no data for bearing {designation!r}; known: {', '.join(me.BEARINGS)}")
    _positive(life_h=life_h, shock=shock, spacing_mm=spacing_mm)
    if (overhang_mm is None) != (spacing_mm is None):
        raise ValueError("an overhung load needs both overhang_mm and spacing_mm")
    share = 1.0 if branded else me.UNBRANDED
    C, C0 = b.C * share, b.C0 * share
    r = Result("bearing", "L10h = (C/P)^3 x 10^6 / (60 n), ISO 281; ratings from SKF's catalogue"
               + ("" if branded else ", at 70% for an unbranded bearing"))
    radial = radial_N
    if spacing_mm:
        radial, far = me.overhung(radial_N, overhang_mm, spacing_mm)
        r.number("near_N", radial, "load on the near bearing")
        r.number("far_N", far, "load on the far one, the other way")
    radial, axial = radial * shock, axial_N * shock
    P = me.equivalent_load(radial, axial, C0, b.bore)
    P0 = me.static_load(radial, axial)
    hours = me.life_hours(C, P, rpm)
    s0 = C0 / P0 if P0 else math.inf
    limit = b.limit_rpm * me.speed_factor(designation)
    r.answer = f"{b.name} ({b.bore:g} x {b.od:g} x {b.width:g} mm): {fmt(hours)} hours at {rpm:g} rpm"
    r.number("equivalent_N", P, "equivalent load")
    r.number("dynamic_N", C, "dynamic rating used")
    r.number("static_N", C0, "static rating used")
    r.number("shaft_shoulder_min_mm", b.shaft_shoulder, "smallest shaft shoulder")
    r.number("housing_shoulder_max_mm", b.housing_shoulder, "largest housing shoulder")
    r.number("fillet_max_mm", b.fillet, "largest corner fillet")
    r.check("life_h", "life", hours, life_h, "BRG-5", True,
            claim=f"The {b.name} bearing lasts {fmt(hours)} hours, and {life_h:,.0f} are needed",
            fix="space the bearings wider, bring the load closer, or go to a heavier series with the same bore")
    r.check("static_margin", "static margin", s0, me.STATIC_MARGIN, "BRG-5", True,
            claim=f"The {b.name} bearing carries {s0:.1f} times its largest load without denting",
            fix="use a bearing with a higher static rating")
    if axial:
        r.check("axial_N", "load along the shaft", axial, me.AXIAL_LIMIT * C0, "BRG-5", False,
                claim=f"The {axial:.3g} N along the shaft is within what the {b.name} takes sideways to its balls",
                fix="add a thrust bearing")
    if rpm:
        r.check("speed_rpm", "speed", rpm, limit, "BRG-5", False,
                claim=f"{rpm:g} rpm is under the {b.name}'s limit of {limit:,.0f}", fix="use metal shields or an open bearing")
    r.note("a rotating shaft has two, one that locates and one that floats (BRG-1, BRG-3)")
    return r


@calculator(
    "Shaft diameter from bending and torque", "shafts-and-drives",
    "--moment 1200 --torque 500 --yield 350 --feature shoulder",
    {"moment_Nmm": "largest bending moment: force x overhang", "torque_Nmm": "torque at stall, after any gearing",
     "yield_MPa": f"its yield strength ({me.SHAFT_YIELD:g} for ordinary steel rod, when you name no material)",
     "material": "instead of yield_MPa, for a printed or an aluminium one: " + MATERIAL_HELP,
     "feature": "what is cut into the shaft where it bends most",
     "margin": "factor of safety: at least 3 for a print, which bends across its layers",
     "diameter_mm": "a diameter to check, instead of choosing one"},
    {"feature": tuple(me.SHAFT_STRESS)})
def shaft(*, moment_Nmm: float, torque_Nmm: float = 0.0, yield_MPa: float | None = None, material: str | None = None,
          feature: str = "shoulder", margin: float = 2.0, diameter_mm: float | None = None) -> Result:
    if moment_Nmm <= 0 and torque_Nmm <= 0:
        raise ValueError("give a moment, a torque, or both")
    if yield_MPa and material:
        raise ValueError("give yield_MPa or material, not both")
    _positive(yield_MPa=yield_MPa, margin=margin, diameter_mm=diameter_mm)
    m = me.material_of(material) if material else None
    printed = bool(m and m.plastic)
    yield_MPa = yield_MPa or (m.strength * (me.ACROSS_LAYERS if printed else 1.0) if m else me.SHAFT_YIELD)
    margin = max(margin, MIN_MARGIN["brittle"]) if printed else margin
    need = me.shaft_diameter(moment_Nmm, torque_Nmm, yield_MPa, margin, feature)
    d = diameter_mm or next((s for s in me.SHAFT_SIZES if s >= need), None)
    if d is None:
        raise ValueError(f"it needs {need:.3g} mm, over the {me.SHAFT_SIZES[-1]} mm this covers")
    have = (d / me.shaft_diameter(moment_Nmm, torque_Nmm, yield_MPa, 1.0, feature)) ** 3
    r = Result("shaft", "Distortion-energy shaft equation with first-estimate stress concentrations (Shigley)",
               answer=f"{d:g} mm (it needs {need:.3g} mm)")
    r.number("needed_mm", need, "needed at that margin")
    r.number("diameter_mm", d, "shaft diameter")
    r.number("yield_MPa", yield_MPa, "strength used")
    r.check("strength_factor", "strength, times the load", have, 1.0, "DRV-1", True,
            kind="brittle" if printed else "strength_critical" if margin >= 2 else "strength", need=margin,
            claim=f"The {d:g} mm shaft holds {have:.1f} times its stall load before it bends for good",
            fix=f"use {next((s for s in me.SHAFT_SIZES if s >= need), need):g} mm",
            test="Stall the drive at full current five times: the shaft still runs true to 0.1 mm")
    if printed:
        r.note(f"it stands up on the bed, so it bends across its layers: {yield_MPa:g} MPa. A metal screw or rod through its "
               f"length takes the pull instead")
    bigger = next((s for s in me.SHAFT_SIZES if s > d), None)
    if bigger:
        r.note(f"{bigger:g} mm would be {(bigger / d) ** 3:.1f} times as strong and {(bigger / d) ** 4:.1f} times as stiff")
    r.note("check its bend as well (DRV-2), and its fatigue if it turns under a steady load (PROOF-1)")
    return r


@calculator(
    "Torque to push with a lead screw, and whether it holds with the power off", "shafts-and-drives",
    "--load 100 --lead 2 --motor 0.3",
    {"load_N": "force along the screw", "lead_mm": "travel per turn", "pitch_diameter_mm": "7 for a T8 screw",
     "friction": "nut on screw: 0.2 for dry brass on steel", "motor_Nm": "the motor's torque at the working speed, to check it",
     "length_mm": "unsupported length, if it pushes", "root_mm": "diameter at the thread's root, 5.5 for a T8",
     "ends": "how the screw's ends are held"}, {"ends": tuple(me.END_FIXITY)})
def leadscrew(*, load_N: float, lead_mm: float, pitch_diameter_mm: float = 7.0, friction: float = 0.2,
              motor_Nm: float | None = None, length_mm: float | None = None, root_mm: float = 5.5,
              ends: str = "pivoted") -> Result:
    _positive(load_N=load_N, lead_mm=lead_mm, pitch_diameter_mm=pitch_diameter_mm, friction=friction, motor_Nm=motor_Nm)
    lead = math.atan(lead_mm / (math.pi * pitch_diameter_mm))
    rub = math.atan(friction / math.cos(math.radians(15)))  # a trapezoidal thread's flank is at 15 degrees
    eff = math.tan(lead) / math.tan(lead + rub)
    torque = load_N * lead_mm / (2 * math.pi * eff) / 1000
    holds = lead < 0.75 * rub
    r = Result("leadscrew", "Power screw, T = F x lead / (2 pi x efficiency), trapezoidal thread (Shigley)",
               answer=f"{torque:.3g} N·m to push {load_N:g} N, and it {'holds' if holds else 'runs back'} with the power off")
    r.number("torque_Nm", torque, "torque to push")
    r.number("efficiency_pct", 100 * eff, "efficiency")
    r.number("lead_angle_deg", math.degrees(lead), "lead angle")
    r.number("friction_angle_deg", math.degrees(rub), "friction angle")
    r.number("holds", holds, "holds with the power off")
    if not holds:
        r.note("say what stops the load falling when the power goes (DRV-15)")
    if motor_Nm:
        r.check("motor_Nm", "motor torque at speed", motor_Nm, 2 * torque, "DRV-12", True,
                claim=f"The motor has {motor_Nm / torque:.1f} times the torque the screw needs",
                fix=f"use a motor with {2 * torque:.3g} N·m at the working speed, or a finer lead")
    if length_mm:
        rod = me.MATERIALS["1018"]
        crit = me.critical_load(rod.E, rod.strength, me.inertia_round(root_mm), me.area_round(root_mm), length_mm,
                                me.END_FIXITY[ends])
        r.check("buckles_at_N", "load it buckles at when it pushes", crit, load_N, "STR-11", True, kind="buckling",
                claim=f"Pushing, the screw takes {crit / load_N:.1f} times its load before it bows",
                fix="pull instead of push, shorten it, or use a thicker screw")
    r.note("its push goes into a bearing in the frame, not into the motor (DRV-17)")
    return r


@calculator(
    "Teeth engaged, pull and length of a toothed belt", "shafts-and-drives",
    "--small 20 --big 60 --centre 60 --torque 0.4",
    {"small_teeth": "teeth on the small pulley", "big_teeth": "teeth on the big one", "centre_mm": "distance between shafts",
     "torque_Nm": "torque on the small pulley", "pitch_mm": "2 for GT2",
     "shaft_limit_N": "side load the motor's datasheet allows on its shaft, if the small pulley sits on it"})
def belt(*, small_teeth: int, big_teeth: int, centre_mm: float, torque_Nm: float | None = None,
         pitch_mm: float = 2.0, shaft_limit_N: float | None = None) -> Result:
    if small_teeth > big_teeth:
        small_teeth, big_teeth = big_teeth, small_teeth
    _positive(small_teeth=small_teeth, centre_mm=centre_mm, pitch_mm=pitch_mm, shaft_limit_N=shaft_limit_N)
    if shaft_limit_N and not torque_Nm:
        raise ValueError("the side load comes from the belt's pull: give torque_Nm, the motor's at its current limit")
    d, D = small_teeth * pitch_mm / math.pi, big_teeth * pitch_mm / math.pi
    if centre_mm <= (d + D) / 2:
        raise ValueError(f"the pulleys touch: the centre distance must be over {(d + D) / 2:.3g} mm")
    wrap = me.belt_wrap(d, D, centre_mm)
    engaged = small_teeth * wrap / 360
    length = 2 * centre_mm + math.pi * (D + d) / 2 + (D - d) ** 2 / (4 * centre_mm)
    ratio = big_teeth / small_teeth
    r = Result("belt", "Pulley geometry; six teeth engaged is the belt makers' rule",
               answer=f"{engaged:.2g} teeth engaged, belt about {length:.0f} mm long")
    r.number("ratio", ratio, "ratio")
    r.number("small_diameter_mm", d, "small pulley's pitch diameter")
    r.number("big_diameter_mm", D, "big pulley's pitch diameter")
    r.number("wrap_deg", wrap, "wrap on the small pulley")
    r.number("engaged_teeth", engaged, "teeth engaged")
    r.number("length_mm", length, "belt length (buy the next size up)")
    r.number("tension_travel_mm", 0.03 * centre_mm, "least travel for tightening it (DRV-9)")
    if torque_Nm:
        r.number("pull_N", torque_Nm * 1000 / (d / 2), "belt pull, also the side load on the shaft")
    r.check("teeth_engaged", "teeth engaged on the small pulley", engaged, 6, "DRV-8", True,
            claim=f"{engaged:.2g} teeth of the belt hold the small pulley at once, and six are enough",
            fix="move the shafts apart, use more teeth, or add an idler on the slack side")
    r.check("stage_ratio", "ratio in one stage", ratio, 4, "DRV-11", False,
            claim=f"The belt stage's ratio of {ratio:.3g} is within what one stage can do", fix="use two stages")
    if shaft_limit_N:
        pull, most = torque_Nm * 1000 / (d / 2), shaft_limit_N / SHAFT_MARGIN
        teeth = math.ceil(2 * math.pi * torque_Nm * 1000 / most / pitch_mm)
        bigger = f"put {teeth} teeth on the small pulley, " if teeth < big_teeth else ""
        r.check("shaft_takes_N", "side load the motor's shaft takes, against the belt's pull", shaft_limit_N, pull, "DRV-3",
                True, need=SHAFT_MARGIN,
                claim=f"The motor's shaft takes {shaft_limit_N / pull:.1f} times the belt's pull of {pull:.3g} N",
                fix=f"lower the driver's current limit until the motor gives {math.floor(most * d / 2) / 1000:g} N·m, "
                    f"{bigger}or carry that pulley on its own bearings")
    return r


@calculator(
    "Centre distance, ratio and tooth stress of a pair of spur gears", "shafts-and-drives",
    "--module 1.0 --small 17 --big 60 --torque 0.1 --width 8 --strength 47",
    {"module_mm": "tooth size: 1.0 or more for prints", "small_teeth": "teeth on the small gear",
     "big_teeth": "teeth on the big gear", "torque_Nm": "torque on the small gear, at stall",
     "width_mm": "face width", "strength_MPa": "the material's strength", "backlash_mm": "play added to the centre distance"})
def gear(*, module_mm: float, small_teeth: int, big_teeth: int, torque_Nm: float | None = None,
         width_mm: float | None = None, strength_MPa: float | None = None, backlash_mm: float = 0.15) -> Result:
    if small_teeth > big_teeth:
        small_teeth, big_teeth = big_teeth, small_teeth
    _positive(module_mm=module_mm, small_teeth=small_teeth, width_mm=width_mm, strength_MPa=strength_MPa)
    ratio = big_teeth / small_teeth
    centre = module_mm * (small_teeth + big_teeth) / 2
    r = Result("gear", "Spur gear geometry, and Lewis bending with a form factor of 0.3 (Shigley)",
               answer=f"shafts {centre + backlash_mm:.4g} mm apart, ratio {ratio:.3g}")
    r.number("centre_mm", centre, "centre distance without play")
    r.number("centre_with_play_mm", centre + backlash_mm, "centre distance to build (DRV-10)")
    r.number("ratio", ratio, "ratio")
    r.number("small_diameter_mm", module_mm * small_teeth, "small gear's pitch diameter")
    r.number("big_diameter_mm", module_mm * big_teeth, "big gear's pitch diameter")
    r.check("stage_ratio", "ratio in one stage", ratio, 5, "DRV-11", False,
            claim=f"The gear stage's ratio of {ratio:.3g} is within what one stage can do", fix="use two stages")
    r.check("small_gear_teeth", "teeth on the small gear", small_teeth, 17, "DRV-10", True,
            claim=f"{small_teeth} teeth on the small gear leave its roots full", fix="use 17 teeth or more")
    if math.gcd(small_teeth, big_teeth) > 1:
        r.note("the tooth counts share a factor, so the same teeth keep meeting: one tooth more or less wears evenly")
    if torque_Nm and width_mm and strength_MPa:
        force = torque_Nm * 1000 / (module_mm * small_teeth / 2)
        stress = r.number("tooth_stress_MPa", force / (width_mm * module_mm * 0.3), "bending at a tooth's root")
        r.check("tooth_strength_MPa", "the material's strength, against a tooth's stress", strength_MPa, stress, "DRV-13",
                True, kind="brittle", need=4.0,
                claim=f"A tooth holds {strength_MPa / stress:.1f} times the stall load",
                fix="widen the gears, use a bigger module, or a metal small gear",
                test="Stall the drive ten times at full current: no tooth is cracked or bent")
    return r


@calculator(
    "Motor torque needed through a drive, against the motor you have", "shafts-and-drives",
    "--load 0.5 --ratio 4 --efficiency 0.9 --motor 0.4",
    {"load_Nm": "worst torque at the thing that moves", "ratio": "motor turns per output turn",
     "efficiency": "the drive's: belt 0.95, gears 0.9, printed gears 0.8", "motor_Nm": "the motor's torque at the working speed",
     "kind": "stepper and servo need 2 x, a motor with a published continuous rating 1.5 x"},
    {"kind": ("stepper", "servo", "rated")})
def motor(*, load_Nm: float, ratio: float = 1.0, efficiency: float = 0.9, motor_Nm: float | None = None,
          kind: str = "stepper") -> Result:
    _positive(load_Nm=load_Nm, ratio=ratio, efficiency=efficiency, motor_Nm=motor_Nm)
    if efficiency > 1:
        raise ValueError("efficiency is a fraction: 0.9, not 90")
    need = load_Nm / ratio / efficiency
    times = 1.5 if kind == "rated" else 2.0
    r = Result("motor", "Torque through the ratio and the drive's efficiency (Shigley)",
               answer=f"buy at least {times * need:.3g} N·m at the working speed")
    r.number("needed_Nm", need, "torque at the motor")
    r.number("buy_Nm", times * need, "torque to look for")
    r.number("stall_output_Nm", (motor_Nm or times * need) * ratio * efficiency, "what the output sees when it jams (DRV-13)")
    if motor_Nm:
        r.check("motor_Nm", "motor torque at speed", motor_Nm, times * need, "DRV-12", True,
                claim=f"The motor has {motor_Nm / need:.1f} times the torque the load needs",
                fix=f"use a motor with {times * need:.3g} N·m, or a ratio of {ratio * times * need / motor_Nm:.2g}")
    if kind == "stepper":
        r.note("a stepper's holding torque is its torque standing still, at full current in both coils: "
               "`python3 -m calc stepper` says what's left at your current limit and speed")
    return r


@calculator(
    "Rate and force of a compression spring", "shafts-and-drives",
    "--wire 0.8 --coil 8 --turns 8 --travel 5 --free 24",
    {"wire_mm": "wire diameter", "coil_mm": "mean coil diameter: outside minus one wire",
     "turns": "working turns, not counting the flat end ones",
     "travel_mm": "how far it is pressed", "free_mm": "its length with no load"})
def spring(*, wire_mm: float, coil_mm: float, turns: float, travel_mm: float | None = None,
           free_mm: float | None = None) -> Result:
    _positive(wire_mm=wire_mm, coil_mm=coil_mm, turns=turns, travel_mm=travel_mm, free_mm=free_mm)
    rate = me.STEEL_G * wire_mm ** 4 / (8 * coil_mm ** 3 * turns)
    index = coil_mm / wire_mm
    r = Result("spring", "k = G d^4 / (8 D^3 N), music wire (Shigley)", answer=f"{rate:.3g} N per mm")
    r.number("rate_N_mm", rate, "spring rate")
    r.check("coil_ratio", "coil diameter over wire", index, 4, "DRV-18", True,
            claim=f"A coil ratio of {index:.3g} can be wound", fix="use thinner wire or a wider coil")
    r.check("coil_ratio", "coil diameter over wire", index, 12, "DRV-18", False,
            claim=f"A coil ratio of {index:.3g} doesn't tangle", fix="use thicker wire or a narrower coil")
    if travel_mm:
        r.number("force_N", rate * travel_mm, "force at that travel")
    if travel_mm and free_mm:
        solid = (turns + 2) * wire_mm
        if free_mm <= solid:
            raise ValueError(f"{free_mm:g} mm is shorter than the spring pressed solid ({solid:.3g} mm)")
        used = 100 * travel_mm / (free_mm - solid)
        r.check("travel_used_pct", "travel used", used, 80, "DRV-18", False,
                claim=f"The spring uses {used:.0f}% of its travel, so it never goes solid",
                fix="use a longer spring, or press it less")
    return r


# --------------------------------------------------------------------------
# Structure
# --------------------------------------------------------------------------
@calculator(
    "Sag and stress of an arm or a beam, and the depth or the ribs it needs", "structure",
    "--case arm_tip --load 50 --length 150 --material PETG --width 20 --sag 1.0",
    {"case": "how it's held and loaded", "load_N": "total load", "length_mm": "length between supports, or of the arm",
     "material": MATERIAL_HELP, "width_mm": "section width", "depth_mm": "section depth, in the direction of the load",
     "diameter_mm": "a round bar's diameter, instead of width and depth", "inner_mm": "a tube's inside diameter",
     "ribs": "how many ribs stand on a plate of that width and depth, along the load",
     "rib_thickness_mm": "each rib's thickness (default: 0.7 of the plate's on a print and at least 1.2, the plate's in metal)",
     "rib_height_mm": "how far each rib stands out from the plate (default: what the sag needs)",
     "sag_mm": "largest sag allowed (default: length / 200)", "across_layers": "a print that bends across its layers",
     "critical": "if it fails, something falls, cuts or is thrown"}, {"case": tuple(me.BEAMS)})
def beam(*, case: str = "arm_tip", load_N: float, length_mm: float, material: str = "PETG", width_mm: float | None = None,
         depth_mm: float | None = None, diameter_mm: float | None = None, inner_mm: float = 0.0, ribs: int | None = None,
         rib_thickness_mm: float | None = None, rib_height_mm: float | None = None, sag_mm: float | None = None,
         across_layers: bool = False, critical: bool = False) -> Result:
    _positive(load_N=load_N, length_mm=length_mm, width_mm=width_mm, depth_mm=depth_mm, diameter_mm=diameter_mm,
              ribs=ribs, rib_thickness_mm=rib_thickness_mm, rib_height_mm=rib_height_mm, sag_mm=sag_mm)
    if not width_mm and not diameter_mm:
        raise ValueError("give width_mm (and depth_mm, or leave it out to have it worked out), or diameter_mm")
    if (ribs or rib_thickness_mm or rib_height_mm) and not (ribs and width_mm and depth_mm and not diameter_mm):
        raise ValueError("ribs stand on a plate: give how many (ribs), and the plate's width_mm and depth_mm")
    m = me.material_of(material)
    limit = sag_mm or length_mm / 200
    c_moment, c_sag = me.BEAMS[case]
    need_i = load_N * length_mm ** 3 / (c_sag * m.E * limit)
    r = Result("beam", "Elastic beam theory (Roark's Formulas for Stress and Strain)")
    r.number("inertia_needed_mm4", need_i, "second moment of area needed for that sag")
    if diameter_mm:
        inertia, half = me.inertia_round(diameter_mm, inner_mm), diameter_mm / 2
        shape = f"{diameter_mm:g} mm {'tube' if inner_mm else 'rod'}"
        stiffer = f"a diameter of {(64 * need_i / math.pi + inner_mm ** 4) ** (1 / 4):.3g} mm"
    elif ribs:
        r.number("depth_needed_mm", (12 * need_i / width_mm) ** (1 / 3), "depth a plain plate would need")
        inertia, half, shape = _ribbed(r, m, need_i, width_mm, depth_mm, ribs, rib_thickness_mm, rib_height_mm)
        stiffer = "taller ribs, more of them"
    else:
        need_depth = r.number("depth_needed_mm", (12 * need_i / width_mm) ** (1 / 3), "depth needed for that sag")
        depth = depth_mm or math.ceil(need_depth * 2 - 1e-9) / 2
        inertia, half = me.inertia_rect(width_mm, depth), depth / 2
        r.number("depth_mm", depth, "depth used")
        shape = f"{width_mm:g} mm wide, {depth:g} mm deep"
        stiffer = f"a depth of {need_depth:.3g} mm, ribs (--ribs 2)"
    sag = load_N * length_mm ** 3 / (c_sag * m.E * inertia)
    stress = load_N * length_mm * c_moment * half / inertia
    strength = m.strength * (me.ACROSS_LAYERS if across_layers and m.plastic else 1.0)
    r.answer = f"{shape}: sags {sag:.3g} mm at {stress:.3g} MPa"
    r.number("inertia_mm4", inertia, "second moment of area")
    r.number("stress_MPa", stress, "bending stress")
    r.number("strength_MPa", strength, "strength used")
    r.check("sag_mm", "sag", sag, limit, "STR-3", False, kind="deflection",
            claim=f"It sags {sag:.2g} mm under {load_N:g} N, and {limit:.3g} mm is allowed",
            fix=f"it needs a second moment of area of {need_i:,.0f} mm⁴: {stiffer}, or less length")
    kind = "brittle" if m.plastic else "strength_critical" if critical else "strength"
    r.check("holds_MPa", "strength, against the stress", strength, stress, "STR-2", True, kind=kind,
            claim=f"It holds {strength / stress:.1f} times {load_N:g} N before it bends or breaks for good",
            fix="more depth at the root, or a shorter arm",
            test=f"Hang {1.5 * load_N:.3g} N on it for ten minutes: it springs back to within 0.2 mm")
    if not sag_mm:
        r.note(f"{limit:.3g} mm is length / 200, for what a person sees or touches: another part has its own limit (--sag)")
    r.note("a real arm on plastic screws sags up to twice as much: its joint gives too")
    return r


def _ribbed(r: Result, m: me.Material, need_i: float, width: float, depth: float, ribs: int, rib_t: float | None,
            rib_h: float | None) -> tuple[float, float, str]:
    """A plate with ribs, judged by STR-5: its second moment of area, its outer edge's distance, and its shape in words."""
    thick = rib_t or (max(me.RIB_SHARE * depth, me.RIB_LEAST) if m.plastic else depth)
    tallest = me.RIB_TALLEST_PRINT * depth if m.plastic else me.RIB_TALLEST_METAL * thick
    high = rib_h or 0.5
    while not rib_h and high < 2 * tallest and me.inertia_ribbed(width, depth, ribs, thick, high)[0] < need_i:
        high += 0.5
    inertia, edge = me.inertia_ribbed(width, depth, ribs, thick, high)
    r.number("depth_mm", depth, "the plate's own depth")
    r.number("rib_thickness_mm", thick, "each rib's thickness")
    r.number("rib_height_mm", high, "each rib's height")
    r.check("rib_height_mm", "rib height", high, tallest, "STR-5", False,
            claim=f"The ribs stand {high:g} mm tall, and {tallest:g} mm is allowed", fix="use more ribs, or a thicker plate")
    if m.plastic:
        r.check("rib_thickness_mm", "rib thickness", thick, me.RIB_LEAST, "STR-5", True,
                claim=f"The ribs are {thick:g} mm thick, enough to print solid", fix="make them thicker")
    if ribs > 1:
        gap = width / ribs - thick
        r.check("rib_gap_mm", "room between the ribs", gap, me.RIB_GAP * depth, "STR-5", True, fix="use fewer ribs",
                claim=f"The ribs leave {gap:.3g} mm between them, and {me.RIB_GAP * depth:g} mm is needed")
    share = (width * depth + ribs * thick * high) / (width * (12 * inertia / width) ** (1 / 3))
    r.note(f"it takes {share:.0%} of the material that a plain plate as stiff would")
    r.note("run the ribs all the way from the support to the load (STR-6)")
    return inertia, edge, f"{width:g} x {depth:g} mm plate with {ribs} rib{'s' if ribs > 1 else ''} of {thick:g} x {high:g} mm"


@calculator(
    "Load at which a slender part in compression buckles", "structure",
    "--length 200 --diameter 6 --material 6061-T6 --ends pivoted --load 360",
    {"length_mm": "unsupported length", "diameter_mm": "a round strut's diameter", "inner_mm": "a tube's inside diameter",
     "width_mm": "a flat strut's width", "depth_mm": "a flat strut's thickness", "material": MATERIAL_HELP,
     "ends": "how its ends are held: pivoted, clamped, or clamped with the other end free (post)",
     "load_N": "the load it must carry"}, {"ends": tuple(me.END_FIXITY)})
def strut(*, length_mm: float, diameter_mm: float | None = None, inner_mm: float = 0.0, width_mm: float | None = None,
          depth_mm: float | None = None, material: str = "6061-T6", ends: str = "pivoted",
          load_N: float | None = None) -> Result:
    _positive(length_mm=length_mm, diameter_mm=diameter_mm, width_mm=width_mm, depth_mm=depth_mm, load_N=load_N)
    if diameter_mm:
        inertia, area = me.inertia_round(diameter_mm, inner_mm), me.area_round(diameter_mm, inner_mm)
    elif width_mm and depth_mm:
        inertia, area = me.inertia_rect(max(width_mm, depth_mm), min(width_mm, depth_mm)), width_mm * depth_mm
    else:
        raise ValueError("give diameter_mm, or width_mm and depth_mm")
    m = me.material_of(material)
    crit = me.critical_load(m.E, m.strength, inertia, area, length_mm, me.END_FIXITY[ends])
    r = Result("strut", "Euler's column formula, or Johnson's for a short one (Shigley)",
               answer=f"buckles at {crit:,.0f} N, so it may carry {crit / 3:,.0f} N")
    r.number("inertia_mm4", inertia, "least second moment of area")
    r.number("critical_N", crit, "buckling load")
    r.number("allowed_N", crit / 3, "allowed at a margin of 3")
    if load_N:
        r.check("buckles_at_N", "buckling load, against the load", crit, load_N, "STR-11", True, kind="buckling",
                claim=f"It takes {crit / load_N:.1f} times its load before it bows sideways",
                fix="shorten it, brace its middle, or make it thicker the thin way")
    return r


@calculator(
    "Worst-case and likely error of a chain of parts", "tolerances-and-fits",
    "--tolerances 0.2 0.2 0.2 0.1 --gap 0.7",
    {"tolerances_mm": "the ± of each link in the chain", "gap_mm": "the gap as drawn"})
def stack(*, tolerances_mm: list[float], gap_mm: float | None = None) -> Result:
    worst = sum(abs(t) for t in tolerances_mm)
    likely = math.sqrt(sum(t * t for t in tolerances_mm))
    r = Result("stack", "Worst case is the plain sum of the tolerances, likely is the root of the sum of squares",
               answer=f"±{worst:.3g} mm at worst, ±{likely:.2g} mm likely")
    r.number("links", len(tolerances_mm), "links")
    r.number("worst_mm", worst, "worst case, ±")
    r.number("likely_mm", likely, "likely, ±")
    if gap_mm is not None:
        r.check("gap_mm", "gap as drawn", gap_mm, worst, "TOL-8", True, kind="clearance",
                claim=f"The {gap_mm:g} mm gap stays open even if every part is off by its full tolerance",
                fix=f"open the gap to {worst:.3g} mm, or take a part out of the chain")
    return r


@calculator(
    "Clearance or grip of a machined hole and shaft, or the gap of a printed fit", "tolerances-and-fits",
    "--size 8 --shaft g6",
    {"size_mm": "nominal diameter, 3 to 50", "shaft": "ISO shaft in an H7 hole", "printed": "a printed fit instead"},
    {"shaft": tuple(me.FIT_USE), "printed": tuple(me.PRINT_FITS)})
def fit(*, size_mm: float, shaft: str = "g6", printed: str | None = None) -> Result:
    if printed:
        gap = me.PRINT_FITS[printed]
        r = Result("fit", "Blueprint defaults for a tuned 0.4 mm nozzle (TOL-2)",
                   answer=f"make the hole {size_mm + 2 * gap:g} mm for a {size_mm:g} mm part")
        r.number("gap_per_side_mm", gap, "gap per side")
        r.number("hole_mm", size_mm + 2 * gap, "hole")
        r.note("print a test coupon, then put your printer's own number in Your rules")
        return r
    if not 3 < size_mm <= 50:
        raise ValueError("the ISO table covers sizes over 3 and up to 50 mm")
    row = next(v for k, v in me.ISO_FITS.items() if size_mm <= k)
    low, high = row[shaft]
    r = Result("fit", "ISO 286, hole-basis fits", answer=f"H7/{shaft} at {size_mm:g} mm: {me.FIT_USE[shaft]}")
    r.number("hole_max_mm", size_mm + row["H7"] / 1000, "largest hole (smallest is the nominal size)")
    r.number("shaft_min_mm", size_mm + low / 1000, "smallest shaft")
    r.number("shaft_max_mm", size_mm + high / 1000, "largest shaft")
    r.number("clearance_min_mm", -high / 1000, "tightest clearance (below 0 it's pressed)")
    r.number("clearance_max_mm", (row["H7"] - low) / 1000, "loosest clearance")
    return r


# --------------------------------------------------------------------------
# Heat and seals
# --------------------------------------------------------------------------
@calculator(
    "How hot a closed box gets, and the vents or fan that would cool it", "environment",
    "--watts 1 --size 90 60 40 --ambient 30 --inside-max 50",
    {"watts": "heat made inside", "size_mm": "outside length, width and height", "ambient_C": "hottest air outside",
     "inside_max_C": "hottest the air inside may get (PLA 45, a lithium cell 45)",
     "h_W_m2K": "heat lost per m² and °C, by still air and radiation"})
def heat(*, watts: float, size_mm: list[float], ambient_C: float = 40.0, inside_max_C: float | None = None,
         h_W_m2K: float = 10.0) -> Result:
    if len(size_mm) != 3 or min(size_mm) <= 0:
        raise ValueError("size_mm is three numbers: length, width, height")
    _positive(watts=watts, h_W_m2K=h_W_m2K)
    x, y, z = size_mm
    area = x * y + 2 * (x + y) * z  # not the face it stands on
    rise = watts / (h_W_m2K * area * 1e-6)
    inside = ambient_C + 2 * rise
    r = Result("heat", "Closed box in still air: wall rise = P / (h A), and as much again to the air inside "
               "(Blueprint default)", discipline="thermal",
               answer=f"the walls reach {ambient_C + rise:.3g} °C, the air inside {inside:.3g} °C")
    r.number("area_mm2", area, "area that loses heat")
    r.number("wall_rise_C", rise, "wall above the air outside")
    r.number("wall_C", ambient_C + rise, "wall")
    r.number("inside_C", inside, "air inside")
    r.number("vent_area_mm2", 300 * watts, "vents, if you add them: this much in and again out (ENV-5)")
    r.check("touch_C", "wall, for a hand", ambient_C + rise, 60, "ENV-4", False,
            claim=f"The outside reaches {ambient_C + rise:.3g} °C, under the 60 °C that's safe to touch for a moment",
            fix="spread the heat into a bigger or metal wall")
    if inside_max_C is not None:
        allowed = inside_max_C - ambient_C
        r.check("inside_max_C", "air inside", inside, inside_max_C, "ENV-2", False,
                ratio=allowed / (2 * rise) if allowed > 0 else 0.0,
                claim=f"The air inside reaches {inside:.3g} °C on the hottest day, and {inside_max_C:g} °C is allowed",
                fix=f"make under {allowed / 2 * h_W_m2K * area * 1e-6:.2g} W, vent it, or make the box bigger")
        if allowed > 0:
            r.number("fan_m3_h", 2 * 3 * watts / allowed, "fan to buy, in free air (twice the flow needed)")
    r.note("parts sit hotter than the air inside: add each one's own rise (skills/power)")
    return r


@calculator(
    "O-ring groove, and how far the lid bows between screws", "environment",
    "--ring 1.78 --plate 2.5 --span 30 --material PLA",
    {"ring_mm": "ring thickness", "plate_mm": "lid thickness", "span_mm": "distance between neighbouring screws",
     "material": MATERIAL_HELP, "strip_mm": "width of lid that works between two screws",
     "push_N_mm": "the ring's push per mm of its length: about 1 for a thin soft one"}, {"ring_mm": tuple(me.ORINGS)})
def seal(*, ring_mm: float = 1.78, plate_mm: float, span_mm: float, material: str = "PLA", strip_mm: float = 10.0,
         push_N_mm: float = 1.0) -> Result:
    _positive(plate_mm=plate_mm, span_mm=span_mm, strip_mm=strip_mm, push_N_mm=push_N_mm)
    (d_lo, d_hi), (w_lo, w_hi) = me.ORINGS[ring_mm]
    m = me.material_of(material)
    bow = me.lid_bow(push_N_mm, span_mm, m.E, strip_mm, plate_mm)
    allowed = ring_mm / 10
    longest = (allowed * 384 * m.E * me.inertia_rect(strip_mm, plate_mm) / push_N_mm) ** 0.25
    r = Result("seal", "Parker O-Ring Handbook ORD 5700 (face groove); lid as a beam clamped at each screw, "
               "bow = q p^4 / (384 E I)", answer=f"groove {d_lo:g}-{d_hi:g} mm deep, {w_lo:g}-{w_hi:g} mm wide; the lid bows "
                                                f"{bow:.2g} mm")
    r.number("groove_depth_mm", [d_lo, d_hi], "groove depth, from and to")
    r.number("groove_width_mm", [w_lo, w_hi], "groove width, from and to")
    r.number("bow_mm", bow, "bow of the lid between screws")
    r.number("span_max_mm", longest, "widest screw spacing that seals")
    r.check("lid_bow_mm", "lid's bow between screws", bow, allowed, "FAST-9", False, kind="deflection",
            claim=f"Between screws the lid lifts {bow:.2g} mm, and the seal follows up to {allowed:.2g} mm",
            fix=f"put the screws {longest:.0f} mm apart or closer: spacing beats thickness")
    r.note("screws go outside the ring (ENV-7), and the groove's face is smooth (0.8 µm Ra)")
    return r


# --------------------------------------------------------------------------
# Power
# --------------------------------------------------------------------------
def _loads(texts: list[str]) -> tuple[dict[str, float], dict[str, float]]:
    """'esp32=350/100' for each load -> its peak and its average, by name. With no average, the peak counts."""
    peak, average = {}, {}
    for text in texts:
        m = _LOAD.match(text)
        if not m:
            raise ValueError(f"{text!r}: write a load as name=peak or name=peak/average, in mA: esp32=350/100")
        name, high = m[1].strip(), float(m[2])
        if name in peak:
            raise ValueError(f"two loads are called {name!r}: give each its own name")
        if m[3] and float(m[3]) > high:
            raise ValueError(f"{name} averages {m[3]} mA, over its peak of {m[2]}: write the peak first")
        peak[name], average[name] = high, float(m[3] or high)
    if not sum(peak.values()):
        raise ValueError("the loads add up to 0 mA: give each one's peak")
    return peak, average


@calculator(
    "What a rail's loads draw, against what its source gives, and what it asks of the rail above", "power",
    "--capacity 600 --loads esp32=350/100 sensor=1 led=39/19",
    {"loads_mA": "each load as name=peak or name=peak/average: esp32=350/100",
     "capacity_mA": "what the rail's source can give, to check it",
     "rail_V": "the rail's voltage, when a switching converter makes it", "from_V": "the lowest voltage of the rail above",
     "efficiency": "that converter's, at this load: 0.85 until you have its curve"})
def rail(*, loads_mA: list[str], capacity_mA: float | None = None, rail_V: float | None = None,
         from_V: float | None = None, efficiency: float | None = None) -> Result:
    _positive(capacity_mA=capacity_mA, rail_V=rail_V, from_V=from_V, efficiency=efficiency)
    if len({v is None for v in (rail_V, from_V, efficiency)}) > 1:
        raise ValueError("what a switching converter draws needs rail_V, from_V and efficiency, all three")
    if efficiency and efficiency > 1:
        raise ValueError(f"efficiency is a share of 1: {efficiency / 100:g}, not {efficiency:g}")
    peak, average = _loads(loads_mA)
    total, mean = sum(peak.values()), sum(average.values())
    need = math.ceil(MIN_MARGIN["power_rail"] * total - 1e-9)
    above = "; a switching converter draws Vout Iout / (efficiency Vin)" if efficiency else ""
    r = Result("rail", f"Every load's datasheet peak at once, against what the source can give{above}",
               discipline="electrical",
               answer=f"{fmt(total, 'peak_mA')} with every load at its peak, so the source must give {need:,} mA",
               inputs={**({"capacity_mA": capacity_mA} if capacity_mA else {}), "loads_peak_mA": peak})
    r.number("total_peak_mA", total, "every load at its peak")
    r.number("total_avg_mA", mean, "on average")
    r.number("source_min_mA", need, "what the source must give")
    if capacity_mA:
        r.number("margin_pct", 100 * (capacity_mA / total - 1), "spare: the spec's margin_pct")
        r.check("total_peak_mA", "every load at its peak at once", total, capacity_mA, "ELEC-2", False, kind="power_rail",
                claim=f"The rail's source can give {capacity_mA / total:.2f} times what every load on it draws at once",
                fix=f"use a source that gives at least {need:,} mA, or move a load to another rail")
    if efficiency:
        share = rail_V / (efficiency * from_V)
        r.number("above_peak_mA", total * share, "drawn from the rail above, peak")
        r.number("above_avg_mA", mean * share, "drawn from the rail above, average")
    else:
        r.note("a linear regulator draws these same currents from the rail above; for a switching converter give "
               "--rail-V, --from-V and --efficiency")
    guessed = [text for text in loads_mA if "/" not in text]
    if len(guessed) < len(loads_mA) and guessed:
        r.note(f"no average for {', '.join(t.partition('=')[0].strip() for t in guessed)}, so the peak was counted")
    return r


@calculator(
    "Heat, dropout and voltage rating of a linear regulator", "power",
    "--vin-min 3.6 --vin-max 4.2 --vin-abs-max 6.5 --vout 3.3 --dropout 0.25 --load 0.3 --theta-ja 184",
    {"vin_max_V": "highest input", "vin_min_V": "lowest input, at the end of the battery's charge", "vout_V": "output",
     "rail_min_V": "the lowest voltage the loads accept (default: the output)",
     "dropout_V": "the datasheet's dropout at your current", "load_A": "average load current",
     "theta_ja_C_W": "the package's junction-to-air thermal resistance", "ambient_C": "hottest air round it",
     "tj_max_C": "the datasheet's highest junction temperature", "vin_abs_max_V": "the datasheet's absolute maximum input"})
def ldo(*, vin_max_V: float, vin_min_V: float | None = None, vout_V: float, rail_min_V: float | None = None,
        dropout_V: float | None = None, load_A: float, theta_ja_C_W: float, ambient_C: float = 40.0,
        tj_max_C: float = 150.0, vin_abs_max_V: float | None = None) -> Result:
    _positive(vin_max_V=vin_max_V, vout_V=vout_V, load_A=load_A, theta_ja_C_W=theta_ja_C_W)
    if vin_max_V <= vout_V:
        raise ValueError("a linear regulator's input is above its output")
    watts = el.linear_heat(vin_max_V, vout_V, load_A)
    tj = el.junction(ambient_C, watts, theta_ja_C_W)
    limit = tj_max_C - el.JUNCTION_MARGIN_C
    most = max(0.0, (limit - ambient_C) / theta_ja_C_W / (vin_max_V - vout_V))
    r = Result("ldo", "Tj = Ta + (Vin - Vout) x I x theta_JA, with the datasheet's theta_JA", discipline="electrical",
               answer=f"{watts:.2g} W, junction at {tj:.0f} °C; it may carry {most:.2g} A here")
    r.number("power_W", watts, "heat it makes")
    r.number("max_load_A", most, "most it may carry in this package")
    _judge_junction(r, "the regulator's chip", tj, limit, ambient_C,
                    fix=f"carry at most {most:.2g} A, use a bigger package, or switch to a buck converter")
    if vin_min_V is not None and dropout_V is not None:
        floor = rail_min_V or vout_V
        r.check("regulates_from_V", "lowest input, less the dropout", vin_min_V - dropout_V, floor, "PSU-3", True,
                claim=f"The output stays at {floor:g} V or more even at the lowest input of {vin_min_V:g} V",
                fix=f"it needs {floor + dropout_V:.3g} V in: stop earlier, or use a buck-boost")
    _judge_rating(r, vin_abs_max_V, vin_max_V)
    return r


def _judge_rating(r: Result, vin_abs_max_V: float | None, vin_max_V: float) -> None:
    if vin_abs_max_V is not None:
        r.check("vin_abs_max_V", "absolute maximum input", vin_abs_max_V, vin_max_V, "PSU-13", True, kind="voltage",
                claim=f"The part survives {vin_abs_max_V / vin_max_V:.2f} times the highest input it can see",
                fix=f"use a part rated {el.RATING_MARGIN * vin_max_V:.3g} V or more")


def _judge_junction(r: Result, what: str, tj: float, limit: float, ambient: float, fix: str) -> None:
    r.check("junction_C", "junction temperature", tj, limit, "PROOF-2", False, kind="junction_temp",
            ratio=(limit - ambient) / (tj - ambient),
            claim=f"On a {ambient:g} °C day {what} runs at {tj:.0f} °C, {limit - tj:.0f} °C under its limit", fix=fix,
            test=f"Run it at full load for 30 minutes and measure the top of the package: under {limit - 10:.0f} °C")


@calculator(
    "Temperature of a chip from the heat it makes", "power",
    "--vout 5 --load 2 --efficiency 0.9 --theta-ja 45",
    {"theta_ja_C_W": "the package's junction-to-air thermal resistance",
     "heat_W": "the heat it makes, when you know it: a driver, an amplifier",
     "vout_V": "or, for a switching converter of any kind, its output", "load_A": "its average load current",
     "efficiency": "and its efficiency at that load, 0 to 1, from the datasheet's curve",
     "ambient_C": "hottest air round it", "tj_max_C": "the datasheet's highest junction temperature"})
def junction(*, theta_ja_C_W: float, heat_W: float | None = None, vout_V: float | None = None, load_A: float | None = None,
             efficiency: float | None = None, ambient_C: float = 40.0, tj_max_C: float = 150.0) -> Result:
    _positive(theta_ja_C_W=theta_ja_C_W, heat_W=heat_W, vout_V=vout_V, load_A=load_A, efficiency=efficiency)
    converter = (vout_V, load_A, efficiency)
    if (heat_W is None) == (None in converter) or (heat_W and any(converter)):
        raise ValueError("give heat_W, or vout_V, load_A and efficiency to have it worked out")
    if efficiency and efficiency >= 1:
        raise ValueError(f"efficiency is a part of 1: 0.9 for 90%, not {efficiency:g}")
    watts = heat_W or el.switching_heat(vout_V, load_A, efficiency)
    tj, limit = el.junction(ambient_C, watts, theta_ja_C_W), tj_max_C - el.JUNCTION_MARGIN_C
    most = max(0.0, (limit - ambient_C) / theta_ja_C_W)
    r = Result("junction", "Tj = Ta + heat x theta_JA, with the datasheet's theta_JA", discipline="electrical",
               answer=f"{watts:.2g} W, junction at {tj:.0f} °C")
    r.number("heat_W", watts, "heat it makes")
    r.number("max_heat_W", most, "most it may make in this package")
    _judge_junction(r, "the chip", tj, limit, ambient_C,
                    fix=f"make at most {most:.2g} W, use a bigger package, or give it more copper and vias")
    if efficiency:
        r.note("all the loss is counted as the chip's, though the inductor takes some: that's on the safe side")
    return r


@calculator(
    "Charge current, heat and time of a lithium cell's charger", "power",
    "--charge 0.15 --cell-mAh 2000 --theta-ja 130 --vin-min 4.4 --dropout 0.2 --vin-abs-max 7",
    {"charge_A": "the charge current it's set to", "cell_mAh": "the cell's capacity, or all of them in parallel",
     "cell_charge_max_mA": "the most the cell's datasheet allows (default: half its capacity in an hour)",
     "vin_max_V": "highest input", "vin_min_V": "lowest input", "vout_V": "voltage of the full cell",
     "cell_min_V": "the emptiest cell it charges at full current, from its datasheet: it's hottest there",
     "dropout_V": "what it needs over the full cell to go on charging", "efficiency": "a switching charger's, 0 to 1",
     "theta_ja_C_W": "the package's junction-to-air thermal resistance; a ready-made board has none to give",
     "ambient_C": "hottest air round it", "tj_max_C": "the datasheet's highest junction temperature",
     "vin_abs_max_V": "the datasheet's absolute maximum input", "need_h": "hours a full charge may take"})
def charger(*, charge_A: float, cell_mAh: float, cell_charge_max_mA: float | None = None, vin_max_V: float = 5.5,
            vin_min_V: float | None = None, vout_V: float = 4.2, cell_min_V: float = 2.7, dropout_V: float | None = None,
            efficiency: float | None = None, theta_ja_C_W: float | None = None, ambient_C: float = 40.0,
            tj_max_C: float = 125.0, vin_abs_max_V: float | None = None, need_h: float | None = None) -> Result:
    _positive(charge_A=charge_A, cell_mAh=cell_mAh, cell_charge_max_mA=cell_charge_max_mA, cell_min_V=cell_min_V,
              efficiency=efficiency, theta_ja_C_W=theta_ja_C_W, need_h=need_h)
    if cell_min_V >= vout_V:
        raise ValueError("an empty cell's voltage is below a full one's")
    if efficiency is None and vin_max_V <= vout_V:
        raise ValueError("a linear charger's input is above the full cell; a switching one gives its efficiency")
    if efficiency and efficiency >= 1:
        raise ValueError(f"efficiency is a part of 1: 0.9 for 90%, not {efficiency:g}")
    per_A = vin_max_V - cell_min_V if efficiency is None else el.switching_heat(vout_V, 1.0, efficiency)
    watts, allowed = per_A * charge_A, (cell_charge_max_mA or el.CHARGE_SHARE * cell_mAh) / 1000
    hours = cell_mAh / 1000 / charge_A + el.CHARGE_TAIL_H
    heat = "(Vin - empty cell) x I" if efficiency is None else "Vcell x I x (1 / efficiency - 1)"
    r = Result("charger", f"Heat = {heat}, times theta_JA; time = capacity / I + {el.CHARGE_TAIL_H:g} h",
               discipline="electrical",
               answer=f"{fmt(charge_A, 'charge_A')} fills the cell in about {hours:.2g} hours and makes up to {watts:.2g} W")
    r.number("c_rate", 1000 * charge_A / cell_mAh, "C rate: the current over the cell's capacity")
    r.number("hours", hours, "hours to fill an empty cell, about")
    r.number("heat_W", watts, "heat it makes on an empty cell")
    r.check("charge_A", "charge current", charge_A, allowed, "PSU-14", False,
            claim=f"The cell is charged at {1000 * charge_A:.0f} mA, and it may take {1000 * allowed:.0f}",
            fix=f"set it to {allowed:.3g} A or less")
    if theta_ja_C_W:
        tj, limit = el.junction(ambient_C, watts, theta_ja_C_W), tj_max_C - el.JUNCTION_MARGIN_C
        most = r.number("max_charge_A", max(0.0, (limit - ambient_C) / theta_ja_C_W / per_A),
                        "most it may charge at in this package")
        _judge_junction(r, "the charger's chip", tj, limit, ambient_C,
                        fix=f"charge at {most:.2g} A or less, use a bigger package, or a switching charger")
    else:
        r.note("without its thermal resistance its temperature isn't judged. A ready-made board slows itself down when it's "
               "hot: keep it clear of the cell and of printed walls (LAY-9)")
    if vin_min_V is not None and efficiency is None:
        needs = vout_V + (dropout_V or 0)
        r.check("vin_min_V", "lowest input", vin_min_V, needs, "PSU-3", True,
                claim=f"It still fills the cell to {vout_V:g} V from its lowest input, {vin_min_V:g} V",
                fix=f"it needs {needs:.3g} V: a shorter or thicker cable, or a switching charger")
    _judge_rating(r, vin_abs_max_V, vin_max_V)
    if need_h:
        faster = cell_mAh / 1000 / (need_h - el.CHARGE_TAIL_H) if need_h > el.CHARGE_TAIL_H else math.inf
        r.check("charge_h", "a full charge", hours, need_h, "PROOF-1", False,
                claim=f"An empty cell is full in about {hours:.2g} hours, and {need_h:g} are allowed",
                fix=f"charge at {faster:.3g} A" if faster <= allowed else
                    f"this cell takes {cell_mAh / 1000 / allowed + el.CHARGE_TAIL_H:.2g} hours at the most it may take: allow "
                    f"that, or find one whose datasheet allows a faster charge")
    return r


@calculator(
    "Inductor, capacitors, peak current and loss of a buck converter", "power",
    "--vin 12 --vout 5 --load 2 --freq 500 --isat 3.5",
    {"vin_V": "input (use the highest)", "vout_V": "output", "load_A": "load current", "freq_kHz": "switching frequency",
     "ripple": "ripple current, as a part of the load", "inductor_uH": "an inductor to check, instead of choosing one",
     "isat_A": "the inductor's saturation current, to check it", "ripple_mV": "output ripple allowed",
     "efficiency": "from the datasheet's curve at this load"})
def buck(*, vin_V: float, vout_V: float, load_A: float, freq_kHz: float, ripple: float = 0.3,
         inductor_uH: float | None = None, isat_A: float | None = None, ripple_mV: float = 10.0,
         efficiency: float = 0.9) -> Result:
    _positive(vin_V=vin_V, vout_V=vout_V, load_A=load_A, freq_kHz=freq_kHz, ripple=ripple, inductor_uH=inductor_uH,
              isat_A=isat_A, ripple_mV=ripple_mV, efficiency=efficiency)
    if vin_V <= vout_V:
        raise ValueError("a buck converter only steps down: use a boost or a buck-boost")
    f = freq_kHz * 1e3
    exact = vout_V * (vin_V - vout_V) / (ripple * load_A * f * vin_V) * 1e6
    used = inductor_uH or el.round_up(exact, el.INDUCTORS)
    duty = vout_V / vin_V
    swing = (vin_V - vout_V) * duty / (f * used * 1e-6)
    peak = load_A + swing / 2
    r = Result("buck", "TI SLVA477, basic calculation of a buck converter's power stage", discipline="electrical",
               answer=f"{used:g} µH that saturates above {1.3 * peak:.2g} A, and "
                      f"{swing / (8 * f * ripple_mV / 1e3) * 1e6:.2g} µF "
                      f"of real output capacitance")
    r.number("duty_pct", 100 * duty, "duty cycle")
    r.number("inductor_exact_uH", exact, "inductor, calculated")
    r.number("inductor_uH", used, "inductor used")
    r.number("ripple_A", swing, "ripple current")
    r.number("peak_A", peak, "peak inductor current")
    r.number("isat_min_A", 1.3 * peak, "saturation current to look for")
    r.number("output_uF", swing / (8 * f * ripple_mV / 1e3) * 1e6, "output capacitance, effective under voltage")
    r.number("input_rms_A", load_A * math.sqrt(duty * (1 - duty)), "ripple current in the input capacitor")
    r.number("loss_W", el.switching_heat(vout_V, load_A, efficiency), "heat it makes")
    if isat_A:
        r.check("isat_A", "inductor's saturation current", isat_A, 1.3 * peak, "PSU-5", True,
                claim=f"The inductor saturates {isat_A / peak:.2f} times above the converter's peak current",
                fix=f"use one with at least {1.3 * peak:.2g} A")
    r.note("if the datasheet names an inductor and capacitors, use those: its compensation expects them")
    r.note("its chip's temperature: calc junction, with the package's theta_JA")
    return r


@calculator(
    "Run time on a battery", "power",
    "--capacity 2000 --awake-mA 120 --awake-s 10 --asleep-mA 0.075 --period-s 600 --need-h 720",
    {"capacity_mAh": "the label's capacity", "awake_mA": "current while awake", "awake_s": "time awake in each period",
     "asleep_mA": "current asleep: chip, regulator, dividers", "period_s": "time from one wake-up to the next",
     "usable": "the part of the label you get, after cold, age and cut-off", "need_h": "hours it must last"})
def battery(*, capacity_mAh: float, awake_mA: float, awake_s: float | None = None, asleep_mA: float = 0.0,
            period_s: float | None = None, usable: float = 0.8, need_h: float | None = None) -> Result:
    _positive(capacity_mAh=capacity_mAh, awake_mA=awake_mA, usable=usable, need_h=need_h)
    if (awake_s is None) != (period_s is None):
        raise ValueError("a device that sleeps needs both awake_s and period_s")
    share = awake_s / period_s if period_s else 1.0
    if not 0 < share <= 1:
        raise ValueError("awake_s can't be longer than period_s")
    average = awake_mA * share + asleep_mA * (1 - share)
    hours = usable * capacity_mAh / average
    r = Result("battery", "Usable capacity / average current", discipline="electrical",
               answer=f"{hours:,.0f} hours ({hours / 24:.3g} days) at {average:.3g} mA on average")
    r.number("average_mA", average, "average current")
    r.number("hours", hours, "hours")
    r.number("days", hours / 24, "days")
    r.number("awake_share_pct", 100 * awake_mA * share / average, "of the charge used while awake")
    if need_h:
        r.check("run_time_h", "run time", hours, need_h, "PROOF-1", True,
                claim=f"It runs {hours:,.0f} hours on a charge, and {need_h:,.0f} are needed",
                fix=f"bring the average under {usable * capacity_mAh / need_h:.3g} mA, or fit "
                    f"{need_h * average / usable:,.0f} mAh")
    return r


# --------------------------------------------------------------------------
# Signals, copper, switches
# --------------------------------------------------------------------------
@calculator(
    "Whether an I²C bus's pull-ups are in range", "digital-interfaces",
    "--pullups 10000 10000 4700 4700 --devices 5 --wire-cm 100 --vdd 3.3 --speed 400",
    {"pullups_ohm": "every pull-up on one line, the ones on the modules too", "vdd_V": "the bus's voltage",
     "speed_kHz": "100 or 400", "devices": "chips on the bus, the MCU too", "wire_cm": "wire and track on one line",
     "capacitance_pF": "the bus's capacitance, if you know it (else 10 pF a chip and 1 pF a cm)"})
def i2c(*, pullups_ohm: list[float], vdd_V: float = 3.3, speed_kHz: float = 400.0, devices: int = 2,
        wire_cm: float = 20.0, capacitance_pF: float | None = None) -> Result:
    if min(pullups_ohm) <= 0:
        raise ValueError("a pull-up is more than 0 ohm")
    cap = capacitance_pF or el.I2C_PF_PER_CHIP * devices + el.I2C_PF_PER_CM * wire_cm
    total, low, high = el.parallel(pullups_ohm), el.i2c_min_ohm(vdd_V), el.i2c_max_ohm(cap, speed_kHz)
    r = Result("i2c", "TI SLVA689: Rmin = (Vdd - 0.4) / 3 mA, Rmax = rise time / (0.8473 C)", discipline="electrical",
               answer=f"{total:,.0f} Ω together, and the bus wants {low:,.0f} to {high:,.0f} Ω at {speed_kHz:g} kHz")
    r.number("parallel_ohm", total, "pull-ups in parallel")
    r.number("min_ohm", low, "least the chips can pull down")
    r.number("max_ohm", high, "most that rises in time")
    r.number("capacitance_pF", cap, "bus capacitance")
    if low > high:
        r.note(f"no resistor works at {speed_kHz:g} kHz with {cap:.0f} pF: slow the bus down or shorten it")
    r.check("pullup_ohm", "pull-ups, for the chips to pull down", total, low, "BUS-4", True,
            claim=f"The bus's {total:,.0f} Ω pull-ups are weak enough for every chip to pull low",
            fix="take the pull-ups off some of the modules")
    r.check("pullup_ohm", "pull-ups, for the line to rise in time", total, high, "BUS-4", False,
            claim=f"The bus's {total:,.0f} Ω pull-ups are strong enough for {speed_kHz:g} kHz",
            fix=f"add {el.round_up(1 / max(1 / (0.8 * high) - 1 / total, 1e-9)) if total > high else 0:,.0f} Ω "
                f"from each line to {vdd_V:g} V, or run it at 100 kHz")
    r.check("bus_pF", "bus capacitance", cap, el.I2C_MAX_PF, "BUS-4", False,
            claim=f"The bus's {cap:.0f} pF is within I²C's 400 pF", fix="shorten the wires, or add a buffer chip")
    return r


@calculator(
    "Wire gauge for a current and a length, there and back", "wiring",
    "--load 1.5 --length 500 --supply 5 --connector JST-XH",
    {"awg": "a gauge to check, instead of choosing one", "load_A": "current", "length_mm": "one-way length",
     "supply_V": "the supply's voltage", "connector": "connector family: Dupont, JST-SH, JST-PH, JST-XH, XT30, XT60"},
    {"awg": tuple(el.GAUGE_LIMIT_MA)})
def wire(*, awg: int | None = None, load_A: float, length_mm: float, supply_V: float,
         connector: str | None = None) -> Result:
    _positive(load_A=load_A, length_mm=length_mm, supply_V=supply_V)

    def drop(gauge: int) -> float:
        return 2 * length_mm / 1000 * load_A * el.wire_ohm_per_m(gauge)

    plug = el.connector_of(connector) if connector else None
    if connector and not plug:
        raise ValueError(f"no data for connector {connector!r}; known: {', '.join(c.name for c in el.CONNECTORS)}")
    fits = [g for g, mA in el.GAUGE_LIMIT_MA.items()
            if load_A * 1000 <= mA and drop(g) <= el.WIRE_DROP_PCT / 100 * supply_V]
    if awg is None and not fits:
        raise ValueError("no wire down to 12 AWG is enough: raise the voltage, shorten the run, or use a bus bar")
    used = awg or fits[0]
    limit = el.GAUGE_LIMIT_MA[used] / 1000
    r = Result("wire", "Copper at 1.72e-8 ohm m; Blueprint's current limits by gauge (MOD-6)", discipline="electrical",
               answer=f"{used} AWG loses {drop(used):.2g} V there and back, {100 * drop(used) / supply_V:.2g}% of {supply_V:g} V")
    r.number("awg", used, "gauge")
    r.number("drop_V", drop(used), "drop, there and back")
    r.number("drop_pct", 100 * drop(used) / supply_V, "of the supply")
    r.number("thinnest_awg", fits[0] if fits else "none", "thinnest gauge that passes")
    better = f"use {fits[0]} AWG" if fits else "raise the voltage or shorten the run"
    r.check("current_A", "current in the wire", load_A, limit, "MOD-6", False,
            claim=f"The {used} AWG wire carries {load_A:g} A, within its {limit:g} A", fix=better)
    r.check("lost_pct", "voltage lost there and back", 100 * drop(used) / supply_V, el.WIRE_DROP_PCT, "WIRE-2", False,
            kind="pcb_copper", claim=f"The wires lose {100 * drop(used) / supply_V:.2g}% of the supply, and 2% is allowed",
            fix=f"{better}, or move the supply closer")
    if plug:
        r.check("contact_A", f"current in one {plug.name} contact", load_A, plug.amps, "WIRE-3", False,
                claim=f"One {plug.name} contact carries {load_A:g} A, within 70% of its rating",
                fix="share the current over more pins, or use a bigger connector")
        r.check("gauge_awg", f"gauge, for a {plug.name} crimp", used, plug.thickest_awg, "WIRE-3", True,
                claim=f"{used} AWG wire fits a {plug.name} crimp",
                fix=f"{used} AWG is too thick for its crimp: use a bigger connector, or two {plug.thickest_awg} AWG "
                    f"wires on two pins")
    return r


@calculator(
    "Width, warming, resistance and vias of a PCB track", "pcb-routing",
    "--load 2 --length 50 --width 1.0 --supply 5",
    {"load_A": "current", "rise_C": "temperature rise allowed: 10 continuous, 20 at peak", "oz": "copper weight",
     "inner": "an inner layer", "plane": "an unbroken ground plane under the whole track, across a 1.6 mm board or on the "
                                         "next layer",
     "length_mm": "track length", "width_mm": "a width to check, instead of choosing one",
     "supply_V": "the net's voltage, to check the drop"},
    {"plane": tuple(el.PLANE_SHARE)})
def trace(*, load_A: float, rise_C: float = 10.0, oz: float = 1.0, inner: bool = False, plane: str = "none",
          length_mm: float | None = None, width_mm: float | None = None, supply_V: float | None = None) -> Result:
    _positive(load_A=load_A, rise_C=rise_C, oz=oz, length_mm=length_mm, width_mm=width_mm, supply_V=supply_V)
    if inner and plane != "none":
        raise ValueError("how much a plane cools a track is known for outer layers only: leave the plane out")
    need = el.track_width_mm(load_A, rise_C, oz, inner, plane)
    least = math.ceil(need * 20 - 1e-9) / 20
    used = width_mm or max(0.25, least)
    warms = el.track_rise_C(load_A, used, oz, inner, plane)
    vias = max(2, math.ceil(load_A / el.VIA_A - 1e-9))
    over = "" if plane == "none" else f", with {el.PLANE_SHARE[plane]:g} of the rise left over a plane (their Table 5-1)"
    r = Result("trace", f"IPC-2152, by Brooks and Adam's fit to its curves (2015){over}", discipline="electrical",
               answer=f"at least {least:g} mm wide on {'an inner' if inner else 'an outer'} layer, {vias} vias per layer change")
    r.number("needed_mm", need, "width needed")
    r.number("width_mm", used, "width used")
    r.number("vias", vias, "vias at each layer change (ROUTE-5)")
    r.check("warms_C", "how much it warms", warms, rise_C, "ROUTE-2", False, kind="pcb_copper",
            claim=f"The {used:g} mm track warms by {warms:.2g} °C at {load_A:g} A, and {rise_C:g} °C is allowed",
            fix=f"make it {least:g} mm wide, use thicker copper, or pour an area")
    if used > el.TRACK_FIT_MM:
        r.note("the standard's curves stop at 5 mm wide, so this is an estimate: use both sides, thicker copper or a wire, "
               "and measure it")
    if length_mm:
        ohm = el.track_ohm(length_mm, used, oz)
        r.number("resistance_mohm", 1000 * ohm, "resistance, one way")
        r.number("drop_V", ohm * load_A, "drop, one way (the return is the plane)")
        if supply_V:
            lost = 100 * ohm * load_A / supply_V
            r.check("lost_pct", "voltage lost in the track", lost, 2, "PROOF-2", False, kind="pcb_copper",
                    claim=f"The track loses {lost:.2g}% of the supply, and 2% is allowed", fix="widen or shorten it")
    return r


@calculator(
    "Resistors that bring a voltage into an ADC's range", "analog-and-sensors",
    "--vin-max 4.2 --adc-max 1.3 --r2 100000",
    {"vin_max_V": "highest voltage to measure", "adc_max_V": "highest the ADC may see",
     "r2_ohm": "the resistor to ground", "r1_ohm": "the one to the input, to check it instead of choosing",
     "tolerance_pct": "resistor tolerance"})
def divider(*, vin_max_V: float, adc_max_V: float, r2_ohm: float = 100_000.0, r1_ohm: float | None = None,
            tolerance_pct: float = 1.0) -> Result:
    _positive(vin_max_V=vin_max_V, adc_max_V=adc_max_V, r2_ohm=r2_ohm, r1_ohm=r1_ohm)
    if vin_max_V <= adc_max_V and not r1_ohm:
        raise ValueError("the input already fits the ADC: no divider needed")
    t = tolerance_pct / 100

    def worst(r1: float) -> float:
        return vin_max_V * r2_ohm * (1 + t) / (r1 * (1 - t) + r2_ohm * (1 + t))

    r1 = r1_ohm
    if r1 is None:
        r1 = el.round_up(r2_ohm * (vin_max_V / adc_max_V - 1), el.E24)
        while worst(r1) > adc_max_V:
            r1 = el.round_up(r1 * 1.01, el.E24)
    source = r1 * r2_ohm / (r1 + r2_ohm)
    r = Result("divider", "Vout = Vin x R2 / (R1 + R2), resistors at their worst tolerance", discipline="electrical",
               answer=f"{r1:,.0f} Ω over {r2_ohm:,.0f} Ω, {worst(r1):.3g} V at most")
    r.number("r1_ohm", r1, "R1, input to pin")
    r.number("r2_ohm", r2_ohm, "R2, pin to ground")
    r.number("ratio", (r1 + r2_ohm) / r2_ohm, "multiply the reading by")
    r.number("source_ohm", source, "resistance the ADC sees")
    r.number("drain_uA", 1e6 * vin_max_V / (r1 + r2_ohm), "current it draws all day, µA")
    r.check("vout_max_V", "highest voltage at the pin", worst(r1), adc_max_V, "ANA-5", False,
            claim=f"The ADC pin never sees more than {worst(r1):.3g} V, and {adc_max_V:g} V is its limit",
            fix=f"use {el.round_up(r2_ohm * (vin_max_V / adc_max_V - 1) * 1.03, el.E24):,.0f} Ω for R1")
    if source > 10_000:
        r.note(f"put 100 nF from the pin to ground: the ADC needs it over 10 kΩ. Wait {5 * source * 100e-9 * 1000:.0f} ms "
               f"after switching the divider on (ANA-4)")
    return r


@calculator(
    "Heat and voltage margin of a MOSFET switch", "loads-and-drivers",
    "--rds-on 48 --hot-factor 1.43 --load 2 --theta-ja 125 --supply 12 --vds-max 30 --freq 20 --qgd 1.8 --gate-ohm 100",
    {"rds_on_mohm": "on-resistance at YOUR gate voltage, highest column", "hot_factor": "how much it rises hot",
     "load_A": "current, at the load's worst", "theta_ja_C_W": "the package's junction-to-air thermal resistance",
     "ambient_C": "hottest air round it", "tj_max_C": "the datasheet's highest junction temperature",
     "supply_V": "highest supply", "vds_max_V": "the MOSFET's rating, to check it", "freq_kHz": "PWM frequency, 0 for on and off",
     "qgd_nC": "gate-drain charge", "gate_ohm": "gate resistor", "gate_V": "gate drive voltage",
     "plateau_V": "gate voltage while it switches"})
def mosfet(*, rds_on_mohm: float, hot_factor: float = 1.5, load_A: float, theta_ja_C_W: float = 125.0,
           ambient_C: float = 40.0, tj_max_C: float = 150.0, supply_V: float | None = None, vds_max_V: float | None = None,
           freq_kHz: float = 0.0, qgd_nC: float = 0.0, gate_ohm: float = 100.0, gate_V: float = 3.3,
           plateau_V: float = 2.0) -> Result:
    _positive(rds_on_mohm=rds_on_mohm, hot_factor=hot_factor, load_A=load_A, theta_ja_C_W=theta_ja_C_W)
    on = load_A ** 2 * rds_on_mohm / 1000 * hot_factor
    edges = 0.0
    if freq_kHz:
        if not supply_V or not qgd_nC:
            raise ValueError("switching loss needs supply_V and qgd_nC")
        if gate_V <= plateau_V:
            raise ValueError("the gate drive must be over the plateau voltage, or it never switches fully on")
        edge = qgd_nC * 1e-9 * gate_ohm / (gate_V - plateau_V)
        edges = 0.5 * supply_V * load_A * 2 * edge * freq_kHz * 1e3
    rise = (on + edges) * theta_ja_C_W
    limit = tj_max_C - el.JUNCTION_MARGIN_C
    r = Result("mosfet", "Conduction I^2 R(hot) plus switching V I t f / 2 (TI SLUA618)", discipline="electrical",
               answer=f"{on + edges:.2g} W, junction at {ambient_C + rise:.0f} °C")
    r.number("conduction_W", on, "heat while it's on")
    if freq_kHz:
        r.number("switching_W", edges, "heat from switching")
    r.number("rise_C", rise, "junction above the air")
    r.check("junction_C", "junction temperature", ambient_C + rise, limit, "PROOF-2", False, kind="junction_temp",
            ratio=(limit - ambient_C) / rise,
            claim=f"On a {ambient_C:g} °C day the switch runs at {ambient_C + rise:.0f} °C, and {limit:g} °C is allowed",
            fix="use one with a lower on-resistance at your gate voltage, a bigger package, or a smaller gate resistor",
            test=f"Run the load at its worst for 30 minutes and measure the package: under {limit - 10:.0f} °C")
    if vds_max_V and supply_V:
        r.check("vds_max_V", "voltage rating", vds_max_V, supply_V, "CMP-2", True, kind="voltage",
                claim=f"The switch is rated for {vds_max_V / supply_V:.1f} times the supply",
                fix=f"use one rated {1.25 * supply_V:.3g} V or more")
    r.note("a coil needs its own path when it's switched off: a flyback diode (LOAD-2)")
    return r


RPM = math.pi / 30      # radians a second in one rpm
STEPPER_MARGIN = 2.0    # DRV-12


@dataclass(frozen=True)
class _Stepper:
    """A motor on its supply. Its torque is flat up to a speed, then falls as 1 / speed."""
    ohm: float          # one coil and the driver's switches
    henry: float
    Nm_per_A: float     # of the current limit
    steps: int
    volts: float

    def full_torque_rpm(self, amps: float) -> float:
        return el.stepper_full_torque_rad_s(self.volts, amps, self.ohm, self.henry, self.Nm_per_A, self.steps) / RPM

    def torque(self, amps: float, rpm: float) -> float:
        low = el.STEPPER_TORQUE_SHARE * self.Nm_per_A * amps
        return low * min(1.0, self.full_torque_rpm(amps) / rpm) if rpm else low

    def more_torque(self, need: float, rpm: float, amps: float, rated_A: float) -> str:
        """The change that gives `need`: more current, more volts, gearing, or another motor."""
        fixes, low = [], self.torque(amps, 0)
        if low < need:
            keeps_up = rpm <= self.full_torque_rpm(amps)
            raised = math.ceil(amps * need / low * 100 - 1e-9) / 100
            if raised > rated_A:
                times = math.ceil(need / low * 10 - 1e-9) / 10
                label = need / (el.STEPPER_TORQUE_SHARE * el.RMS)
                bigger = f"use a motor with {label:.2g} N·m of holding torque, at its rated current"
                if rpm * times <= self.full_torque_rpm(amps):
                    return f"gear it down {times:g} times (the motor then turns {rpm * times:.0f} rpm), or {bigger}"
                return bigger if keeps_up else f"{bigger} and on a higher supply"
            amps = raised
            fixes.append(f"raise the limit to {amps:g} A")
        holds = self.full_torque_rpm(amps)
        if self.torque(amps, rpm) < need:
            reach = rpm * RPM * need / self.torque(amps, 0)  # it needn't be flat all the way, only enough at `rpm`
            volts = math.ceil(el.stepper_volts(amps, self.ohm, self.henry, self.Nm_per_A, self.steps, reach) - 1e-9)
            fixes.append(f"raise the supply to {volts} V: {self.volts:g} V holds the torque only up to {holds:.0f} rpm")
        return ", and ".join(fixes)


@calculator(
    "A stepper at a current limit: what it draws, its heat, its torque at speed, and the least its driver can hold",
    "loads-and-drivers",
    "--limit 1.0 --supply 12 --coil-ohm 2.1 --coil-mH 5 --rated 1.5 --holding 0.42 --load 0.05 --rpm 120 --driver-A 1.5",
    {"limit_A": "the driver's current limit for one coil, at its peak (an RMS setting, as on a TMC2209, times 1.41)",
     "supply_V": "the motor's supply", "coil_ohm": "resistance of one coil", "coil_mH": "inductance of one coil",
     "rated_A": "the motor's rated current per coil", "holding_Nm": "its holding torque at that current",
     "load_Nm": "worst torque needed at the motor's shaft", "rpm": "the motor's working speed",
     "driver_A": "what the driver carries per coil, cooled the way yours will be",
     "driver_ohm": "the driver's two switches in a row: 0.86 for an A4988, 0.64 for a DRV8825",
     "steps": "full steps in one turn",
     "blank_us": "the driver's blank time: the shortest it can switch a coil on for, and still measure its current",
     "chop_kHz": "how often the driver switches the coil. Give both to see the least current it can hold"})
def stepper(*, limit_A: float, supply_V: float, coil_ohm: float, coil_mH: float | None = None,
            rated_A: float | None = None, holding_Nm: float | None = None, load_Nm: float | None = None,
            rpm: float | None = None, driver_A: float | None = None, driver_ohm: float = el.STEPPER_DRIVER_OHM,
            steps: int = 200, blank_us: float | None = None, chop_kHz: float | None = None) -> Result:
    _positive(limit_A=limit_A, supply_V=supply_V, coil_ohm=coil_ohm, coil_mH=coil_mH, rated_A=rated_A,
              holding_Nm=holding_Nm, load_Nm=load_Nm, rpm=rpm, driver_A=driver_A, driver_ohm=driver_ohm, steps=steps,
              blank_us=blank_us, chop_kHz=chop_kHz)
    ohm = coil_ohm + driver_ohm
    if limit_A * ohm >= supply_V:
        raise ValueError(f"{supply_V:g} V pushes only {supply_V / ohm:.2g} A through {coil_ohm:g} ohm, so a limit of "
                         f"{limit_A:g} A never acts: use a higher supply, or a motor with less resistance")
    if load_Nm and not rpm:
        raise ValueError("a stepper's torque falls with speed: give rpm with load_Nm")
    if holding_Nm and rated_A and rpm and not coil_mH:
        raise ValueError("the torque at a speed needs coil_mH, the inductance of one coil, from the motor's datasheet")
    if (blank_us is None) != (chop_kHz is None):
        raise ValueError("the least current the driver can hold needs blank_us and chop_kHz, both from its datasheet")
    heat = limit_A ** 2 * ohm
    r = Result("stepper", "Supply power = limit^2 x (coil + driver resistance) + torque x speed. ST AN4144, equation 6, "
                          "for the speed the supply can keep up with", discipline="electrical",
               answer=f"{heat / supply_V:.2g} A from {supply_V:g} V standing still")
    r.number("coils_W", limit_A ** 2 * coil_ohm, "heat in the motor")
    r.number("driver_W", limit_A ** 2 * driver_ohm, "heat in the driver")
    r.number("standing_A", heat / supply_V, "drawn from the supply, standing still")
    if load_Nm:
        r.number("turning_A", (heat + load_Nm * rpm * RPM) / supply_V, "drawn from the supply, turning that load")
        r.answer += f", {r.value('turning_A'):.2g} A turning"
    r.number("meter_A", el.RMS * limit_A, "what a meter in one coil reads: full steps, no STEP pulses")
    if rated_A:
        r.check("limit_A", "current limit, against the motor's rating", limit_A, rated_A, "LOAD-13", False,
                claim=f"The driver holds each coil to {limit_A:g} A, and the motor is rated for {rated_A:g} A",
                fix=f"set it to {rated_A:g} A or less")
    if driver_A:
        r.check("driver_A", "what the driver carries, against the limit", driver_A, limit_A, "LOAD-13", True, kind="current",
                claim=f"The driver carries {driver_A / limit_A:.2g} times its current limit",
                fix=f"set the limit to {el.CURRENT_SHARE * driver_A:.3g} A or less, cool the driver, or use a bigger one")
    if blank_us and chop_kHz:
        rms, least = el.RMS * limit_A, el.stepper_least_A(supply_V, coil_ohm, blank_us, chop_kHz)
        room = rms / (el.STEPPER_FLOOR * least)
        r.check("coil_rms_A", "what the limit gives, against the least the driver can hold", rms, least, "LOAD-14", True,
                need=el.STEPPER_FLOOR,
                claim=f"The coils get {rms:.2g} A RMS, {rms / least:.1f} times the least the driver can hold",
                fix=f"raise the limit to {math.ceil(limit_A / room * 100 - 1e-9) / 100:g} A, switch at "
                    f"{math.floor(chop_kHz * room * 10 + 1e-9) / 10:g} kHz or slower, or lower the supply to "
                    f"{math.floor(supply_V * room * 10 + 1e-9) / 10:g} V")
    if holding_Nm and rated_A:
        motor = _Stepper(ohm, (coil_mH or 0) / 1000, el.RMS * holding_Nm / rated_A, steps, supply_V)
        torque = motor.torque(limit_A, rpm or 0)
        if coil_mH:
            r.number("full_torque_rpm", motor.full_torque_rpm(limit_A), "the torque holds up to")
        r.number("torque_Nm", torque, f"torque to count on at {f'{rpm:g} rpm' if rpm else 'low speed'}")
        r.number("jam_Nm", motor.Nm_per_A * limit_A, "most it pulls in a jam: use it for the belt and the shaft")
        r.answer += f", and {torque:.2g} N·m at {f'{rpm:g} rpm' if rpm else 'low speed'}"
        if load_Nm:
            r.check("torque_Nm", "motor torque at speed", torque, load_Nm, "DRV-12", True, need=STEPPER_MARGIN,
                    claim=f"The motor has {torque / load_Nm:.1f} times the torque its load needs at {rpm:g} rpm",
                    fix=motor.more_torque(STEPPER_MARGIN * load_Nm, rpm, limit_A, rated_A))
    r.note("the power budget gets what the supply gives, not what the coils carry (ELEC-2)")
    return r


@calculator(
    "Series resistor for an LED", "loads-and-drivers",
    "--supply 5 --led 2.0 --current 10",
    {"supply_V": "supply or pin voltage", "led_V": "the LED's drop: red 2.0, green 2.1 to 3, blue and white 3.0",
     "current_mA": "current wanted: 1 to 2 is plenty for an indicator"})
def led(*, supply_V: float, led_V: float = 2.0, current_mA: float = 5.0) -> Result:
    _positive(supply_V=supply_V, led_V=led_V, current_mA=current_mA)
    if supply_V <= led_V:
        raise ValueError(f"a {led_V:g} V LED doesn't light from {supply_V:g} V")
    ohm = el.round_up((supply_V - led_V) / current_mA * 1000)
    amps = (supply_V - led_V) / ohm
    watts = amps ** 2 * ohm
    r = Result("led", "R = (V - V_LED) / I, rounded up to E12", discipline="electrical",
               answer=f"{ohm:g} Ω, {1000 * amps:.2g} mA, {el.resistor_package(watts) or 'over 2512'} or larger")
    r.number("resistor_ohm", ohm, "resistor")
    r.number("real_mA", 1000 * amps, "current with it")
    r.number("resistor_W", watts, "heat in the resistor")
    r.check("resistor_drop_V", "voltage left for the resistor", supply_V - led_V, 0.5, "LOAD-12", True,
            claim=f"{supply_V - led_V:.2g} V is left across the resistor, enough to hold the brightness steady",
            fix="feed the LED from a higher supply: with this little left, small changes swing its brightness")
    if current_mA > 10:
        r.note("over 10 mA: drive it through a transistor, not a pin (MCU-11)")
    return r


@calculator(
    "An MCU's special pins, and whether the ones you picked are safe", "microcontrollers",
    "--mcu ESP32-S3-WROOM-1 --use GPIO4 GPIO5",
    {"mcu": "chip, module or board name", "use": "GPIO names to check"})
def pins(*, mcu: str, use: list[str] | None = None) -> Result:
    chip = mcu_pins.find(mcu)
    if chip is None:
        raise ValueError(f"no pin table for {mcu!r}; known: {', '.join(c.name for c in mcu_pins.CHIPS)}. Read its "
                         "datasheet's strapping, flash and input-only pins, and write them in electronics.mcu_pins")

    def spans(numbers: Any) -> str:
        out: list[str] = []
        for n in sorted(numbers):
            if out and int(out[-1].split("-")[-1]) == n - 1:
                out[-1] = f"{out[-1].split('-')[0]}-{n}"
            else:
                out.append(str(n))
        return ", ".join(out) or "none"

    certain, maybe = mcu_pins.memory_pins(chip, mcu)
    r = Result("pins", chip.source, discipline="electrical", answer=f"{chip.name}")
    r.number("strapping", spans(chip.strapping), "boot (strapping): needs a reason in pin_notes")
    r.number("memory", spans(certain), "flash and PSRAM: never")
    if maybe:
        r.number("memory_sometimes", spans(maybe), "memory on some modules")
    r.number("input_only", spans(chip.input_only), "input only")
    r.number("usb", spans(chip.usb), "USB data")
    r.number("console", spans(chip.console), "serial console")
    r.number("adc", spans(chip.adc), "ADC, any time")
    if chip.adc_no_wifi:
        r.number("adc_no_wifi", spans(chip.adc_no_wifi), "ADC2, not while Wi-Fi runs")
    if chip.taken:
        r.number("taken", spans(chip.taken), "used by the board itself")
    special = chip.strapping | certain | maybe | chip.input_only | set(chip.usb) | set(chip.console) | set(chip.taken)
    r.number("free", spans(chip.gpio - special), "nothing special")
    for note in chip.notes:
        r.note(note)
    for pin in use or []:
        remarks = mcu_pins.judge(mcu, pin)
        bad = [x.message for x in remarks if x.level in ("error", "strapping")]
        for x in remarks:
            if x.level == "warning":
                r.note(x.message)
        r.check("problems", f"{mcu_pins.pin_name(pin)}, problems found", len(bad), 0, "ELEC-6", False,
                claim=f"{mcu_pins.pin_name(pin)} has no other job on the {chip.name}", fix="; ".join(bad))
    return r
