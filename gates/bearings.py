"""Stage 4b gate: everything that turns runs on bearings that carry it and last.

Reads spec.mechanical.bearings (MECH-16), one entry per bearing or bushing, and
does its sums again with the tables in calc/mechanical.py. Pass when:

  - each shaft has two bearings, or says why not (BRG-1), and exactly one holds
    it endways, or both are trapped between shoulders (BRG-3)
  - each ball or thrust bearing reaches its life, with a static margin of 1.5,
    a push along the shaft under a quarter of C0, and its speed under the limit
    (BRG-5). A bearing with no known maker counts at 70% of the table's ratings
  - each bushing stays under its maker's pressure and speed limits, with a
    margin of 2 on pressure x speed (BRG-15)
  - mechanical.hardware lists the same bearings, and as many (SRC-1)

A design where nothing turns says so with an empty list. A missing list, load or
rating is NOT CHECKED. Slides (LM8UU, MGN rails) are the skill's, not this
gate's. `python -m calc bearing` does the same sums while you design.
"""
from __future__ import annotations

import argparse
import math
import re
import sys
from collections import Counter
from pathlib import Path

from calc import mechanical as me
from gates.common import GateResult, absent, main, number

NAME = "bearings"
EPS = 1e-9
PV_MARGIN = 2.0                 # BRG-15
BUSHING_LENGTH = (1.0, 1.5)     # of the bore
_WORD = re.compile(r"bearing|bushing|\bbush\b", re.I)
_SUFFIX = re.compile(r"\b[A-Z]{0,3}\d{3,5}[- ]?(2RS|RS|ZZ|2Z|DDU|LLU)", re.I)
_OTHER = re.compile(r"linear|\bLM[EFK]?\d|\bMGN|\brail|carriage|puller|grease|retain|spacer", re.I)
_NUMBER = re.compile(r"\b[A-Z]{0,3}\d{3,5}(?:[- ]?[A-Z0-9]+)?", re.I)


def is_bearing(item: str) -> bool:
    return bool(_WORD.search(item) or _SUFFIX.search(item)) and not _OTHER.search(item)


def bearing_in(text: str) -> me.Bearing | None:
    """The table's bearing named in a hardware item: '608-2RS ball bearing' -> the 608."""
    return next((b for b in map(me.bearing_of, _NUMBER.findall(text or "")) if b), None)


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    mech = spec.get("mechanical") or {}
    records, listed = mech.get("bearings"), Counter()
    for h in mech.get("hardware") or []:
        listed[h.get("item") or ""] += number(h, "qty") or 0
    if records is None:
        r.unverified("MECH-16", "mechanical.bearings is missing: list every bearing and bushing (skills/bearings/SKILL.md "
                                "says what goes in each), or write [] when nothing turns on one")
        return r
    if not records:
        loose = [name for name in listed if is_bearing(name)]
        if loose:
            r.unverified("MECH-16", f"mechanical.bearings is empty, but the hardware list has {', '.join(loose)}: record "
                                    f"the shafts they carry", "mechanical.bearings")
        else:
            r.checked += 1
            r.info("MECH-16", "nothing in the design turns on a bearing")
        return r

    shafts: dict[str, list[dict]] = {}
    for bid, n in Counter(b.get("id") for b in records).items():
        if n > 1:
            r.error("MECH-16", f"{n} bearings are called {bid}: give each its own id", "mechanical.bearings")
    for b in records:
        r.checked += 1
        shafts.setdefault(b.get("shaft") or "?", []).append(b)
        {"bushing": judge_bushing, "thrust": judge_thrust}.get(b.get("kind"), judge_ball)(r, b, _where(b))
    for name, group in shafts.items():
        judge_shaft(r, name, group)
    judge_hardware(r, shafts, listed)
    return r


def _where(b: dict) -> str:
    return f"mechanical.bearings#{b.get('id') or '?'}"


# --------------------------------------------------------------------------
# One bearing
# --------------------------------------------------------------------------
def loads(r: GateResult, b: dict, where: str, *needed: str) -> bool:
    """Whether the record gives these numbers, and its life unless it stands still."""
    missing = absent(b, *needed) + ([] if number(b, "rpm") == 0 else absent(b, "life_h"))
    if missing:
        r.unverified("BRG-5", f"{b.get('id')}: {', '.join(missing)} missing: without the load, the speed and the hours it "
                              f"must last, its life can't be worked out", where)
    return not missing


def ratings(r: GateResult, b: dict, where: str, table: me.Bearing | None) -> tuple[float, float, float | None] | None:
    """(C, C0 in N, speed limit): the maker's if the record gives them, else the table's."""
    c, c0, limit = number(b, "C_kN"), number(b, "C0_kN"), number(b, "limit_rpm")
    if (c or c0) and not b.get("source"):
        r.unverified("PROOF-4", f"{b.get('id')}: say which datasheet its ratings come from (source)", where)
        return None
    share = 1.0 if b.get("branded") else me.UNBRANDED
    c = c * 1000 if c else table.C * share if table else None
    c0 = c0 * 1000 if c0 else table.C0 * share if table else None
    if c is None or c0 is None:
        r.unverified("BRG-5", f"{b.get('id')}: no ratings for {b.get('designation') or 'a bearing with no designation'}: "
                              f"give C_kN, C0_kN, limit_rpm and their source from the maker's datasheet", where)
        return None
    if limit is None and table:
        limit = table.limit_rpm * me.speed_factor(b.get("designation") or "")
    return c, c0, limit


def judge_ball(r: GateResult, b: dict, where: str) -> None:
    table = me.bearing_of(b.get("designation") or "")
    rated = ratings(r, b, where, table)
    if not loads(r, b, where, "radial_N", "axial_N", "rpm") or rated is None:
        return
    c, c0, limit = rated
    radial, axial = number(b, "radial_N"), number(b, "axial_N")
    bore = table.bore if table else number(b, "bore_mm") or 8.0
    if axial > me.AXIAL_LIMIT * c0 + EPS:
        r.error("BRG-5", f"{b['id']}: {axial:g} N along the shaft is over a quarter of its static rating "
                         f"({me.AXIAL_LIMIT * c0:.0f} N): add a thrust bearing, or use a bigger one", where)
    judge_life(r, b, where, me.equivalent_load(radial, axial, c0, bore), me.static_load(radial, axial), c, c0, limit)


def judge_thrust(r: GateResult, b: dict, where: str) -> None:
    if number(b, "radial_N"):
        r.error("BRG-5", f"{b.get('id')}: a thrust bearing takes no side load, and this one has {b['radial_N']:g} N: give "
                         f"it to the shaft's two radial bearings", where)
    rated = ratings(r, b, where, None)
    if loads(r, b, where, "axial_N", "rpm") and rated:
        push = number(b, "axial_N")
        judge_life(r, b, where, push, push, *rated)


def judge_life(r: GateResult, b: dict, where: str, load: float, standing: float, c: float, c0: float,
               limit: float | None) -> None:
    rpm, name = number(b, "rpm"), b.get("designation") or b.get("kind")
    if standing > 0 and c0 / standing < me.STATIC_MARGIN - EPS:
        r.error("BRG-5", f"{b['id']}: {standing:.0f} N standing load against {c0:.0f} N is a margin of {c0 / standing:.2f}, "
                         f"under {me.STATIC_MARGIN:g}: use a bigger bearing, or a known maker's (branded)", where)
    if not rpm:
        return
    life, wanted = me.life_hours(c, load, rpm), number(b, "life_h")
    if life < wanted - EPS:
        r.error("BRG-5", f"{b['id']}: a {name} lasts {life:,.0f} h at {load:.0f} N and {rpm:g} rpm, and needs {wanted:,.0f} "
                         f"h: use the next size up, or bring the load closer to it", where)
    elif not math.isinf(life):
        r.info("BRG-5", f"{b['id']}: a {name} lasts {life:,.0f} h at {load:.0f} N and {rpm:g} rpm; {wanted:,.0f} h needed",
               where)
    if limit is None:
        r.unverified("BRG-5", f"{b['id']}: limit_rpm is missing, so its speed can't be judged", where)
    elif rpm > limit + EPS:
        r.error("BRG-5", f"{b['id']}: {rpm:,.0f} rpm is over a {name}'s limit of {limit:,.0f}: use shields (ZZ) instead of "
                         f"rubber seals, or a smaller bore", where)


def judge_bushing(r: GateResult, b: dict, where: str) -> None:
    missing = absent(b, "bore_mm", "length_mm", "radial_N", "rpm", "max_p_MPa", "max_v_m_s", "max_pv")
    if missing:
        r.unverified("BRG-15", f"{b.get('id')}: {', '.join(missing)} missing: a bushing is judged by its size, its load "
                               f"and its maker's limits", where)
        return
    if not b.get("source"):
        r.unverified("PROOF-4", f"{b.get('id')}: say which datasheet its limits come from (source)", where)
    bore, length = number(b, "bore_mm"), number(b, "length_mm")
    p, v = me.bushing_pv(number(b, "radial_N"), bore, length, number(b, "rpm"))
    for value, limit, unit, what in ((p, b["max_p_MPa"], "MPa", "pressure"), (v, b["max_v_m_s"], "m/s", "speed")):
        if value > limit + EPS:
            r.error("BRG-15", f"{b['id']}: its {what} is {value:.3g} {unit}, over the maker's {limit:g}: use a "
                              f"{'longer or wider bushing' if what == 'pressure' else 'smaller bore, or a ball bearing'}",
                    where)
    if p * v * PV_MARGIN > b["max_pv"] + EPS:
        r.error("BRG-15", f"{b['id']}: pressure x speed is {p * v:.3g} MPa m/s, and half the maker's {b['max_pv']:g} is the "
                          f"most to use: a longer bushing, or a ball bearing", where)
    low, high = BUSHING_LENGTH
    if not low - EPS <= length / bore <= high + EPS:
        r.warn("BRG-15", f"{b['id']}: {length:g} mm long on a {bore:g} mm bore: {low * bore:g} to {high * bore:g} mm wears "
                         f"evenly and doesn't bind", where)
    if number(b, "axial_N") and not re.search("flang|washer", f"{b.get('hardware')} {b.get('designation')}", re.I):
        r.warn("BRG-15", f"{b['id']}: a plain sleeve takes no push along the shaft: use a flanged bushing or a thrust "
                         f"washer", where)


# --------------------------------------------------------------------------
# One shaft, and the hardware list
# --------------------------------------------------------------------------
def judge_shaft(r: GateResult, name: str, group: list[dict]) -> None:
    where = f"mechanical.bearings, shaft {name}"
    radial = [b for b in group if b.get("kind") != "thrust"]
    why = any(b.get("why_not_two") for b in group)
    if len(radial) != 2 and not why:
        state = {0: "has no bearing that takes a side load", 1: "has one bearing, so it wobbles"}.get(
            len(radial), f"has {len(radial)} bearings, which never line up")
        r.error("BRG-1", f"{name} {state}: use two, as far apart as the space allows, or give the reason (why_not_two)",
                where)
    roles = [b.get("role") for b in radial]
    # two thrust bearings facing each other hold the shaft both ways, as one
    locating = roles.count("locating") + any(b.get("role") == "locating" for b in group if b.get("kind") == "thrust")
    if "trapped" in roles:
        if set(roles) != {"trapped"} or locating:
            r.error("BRG-3", f"{name}: trapped means both of a pair, held between two shoulders. Make both trapped, or one "
                             f"locating and one floating", where)
    elif locating > 1:
        r.error("BRG-3", f"{name}: {locating} bearings hold it endways, and fight when the shaft grows warm: let all but "
                         f"one float", where)
    elif locating == 0 and len(radial) > 1:
        r.error("BRG-3", f"{name}: nothing holds it endways: one bearing locates, the other floats", where)
    if len({number(b, "sets") or 1 for b in group}) > 1:
        r.error("MECH-16", f"{name}: its bearings give different numbers of sets: every bearing on a shaft has the same",
                where)


def judge_hardware(r: GateResult, shafts: dict[str, list[dict]], listed: Counter) -> None:
    need: Counter = Counter()
    for group in shafts.values():
        sets = max(number(b, "sets") or 1 for b in group)
        for b in group:
            table = me.bearing_of(b.get("designation") or "")
            name, found = b.get("hardware"), None
            if name in listed:
                found = name
                other = bearing_in(name)
                if table and other and other is not table:
                    r.error("SRC-1", f"{b.get('id')}: it's a {b['designation']}, and its hardware item is {name!r}", _where(b))
            else:
                found = next((i for i in listed if table and bearing_in(i) is table), None)
                if name:
                    r.error("SRC-1", f"{b.get('id')}: its hardware is {name!r}, which mechanical.hardware doesn't have",
                            _where(b))
                elif not found:
                    r.error("SRC-1", f"{b.get('id')}: mechanical.hardware has no {b.get('designation') or 'item for it'}: "
                                     f"add it, and name it here (hardware)", _where(b))
            if found:
                need[found] += sets
    for name, n in need.items():
        if listed[name] < n:
            r.error("SRC-1", f"the design uses {n:g} of {name!r} and mechanical.hardware lists {listed[name]:g}",
                    "mechanical.hardware")
        elif listed[name] > n:
            r.error("SRC-1", f"mechanical.hardware lists {listed[name]:g} of {name!r} and the design uses {n:g}: record the "
                             f"rest (sets says how many shafts are alike), or correct the quantity", "mechanical.hardware")
    for name in listed:
        if is_bearing(name) and name not in need:
            r.error("MECH-16", f"mechanical.hardware lists {name!r}, and no bearing in mechanical.bearings uses it",
                    "mechanical.hardware")


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
