"""Stage 4b gate: every screwed joint closes, holds and can be built from stock screws.

Reads spec.mechanical.joints (MECH-16), one entry per pattern of screws, and does
its sums again with the tables in calc/mechanical.py. Pass when, for every joint:

  - the screw is a size R7 allows and a length shops stock (MECH-8)
  - it fills enough thread (FAST-10) and its tip never bottoms out (FAST-11)
  - it's far enough from an edge (FAST-6), and close enough to its neighbours
    that the plate doesn't gape (FAST-9)
  - the thread suits what it's in (FAST-3), and one screw has something that
    stops the part turning (FAST-5)
  - a joint that shakes is locked (FAST-14), never with threadlocker on plastic
    (FAST-15), and one that carries load names its proof (PROOF-1, PROOF-2)

and, for the product: at most two screw sizes (MECH-8), and as many screws,
inserts and nuts in mechanical.hardware as the joints use (SRC-1).

A design without screws says so with an empty list. A missing list, or a number
a joint doesn't give, is NOT CHECKED. `python -m calc screw` does the same sums
while you design.
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

from calc import mechanical as me
from gates.common import GateResult, domain, main, number, part_process, workflow
from gates.proofs_complete import all_proofs
from gates.proofs_complete import judge as judge_proof

NAME = "joints"
EPS = 1e-6
MAX_SIZES, MAX_LENGTHS = 2, 2  # MECH-8, FAST-2
IN_PLASTIC = ("heat_set_insert", "self_cut")
_SCREW_WORD = re.compile(r"screw|bolt", re.I)
_NOT_A_JOINT = re.compile(r"standoff|stand-off|spacer|pillar|\bstud|grub|set[ -]?screw|threaded rod|dowel|\bpin\b", re.I)
_SIZE = re.compile(r"\bM\d+(?:\.\d+)?", re.I)


def classify(item: str) -> tuple[str, str, float | None]:
    """A hardware item as (screw, insert, nut or '', thread size, length)."""
    size = _SIZE.search(item)
    name = size.group(0).upper() if size else ""
    if _NOT_A_JOINT.search(item):
        return "", name, None
    if not _SCREW_WORD.search(item):
        if re.search(r"\bnuts?\b|nyloc", item, re.I):
            return "nut", name, None
        if re.search(r"heat[ -]?set|\binserts?\b", item, re.I):
            return "insert", name, None
        if re.search(r"washer", item, re.I):
            return "", name, None
    parsed = me.parse_screw(item)
    return ("screw", *parsed) if parsed else ("", name, None)


def known_names(spec: dict) -> set[str]:
    """Everything a joint may say it joins."""
    mech, inter = spec.get("mechanical") or {}, spec.get("interfaces") or {}
    names = {p.get("id") for p in mech.get("parts") or []}
    names |= {h.get("item") for h in mech.get("hardware") or []}
    names |= {m.get("id") for m in (spec.get("wiring") or {}).get("modules") or []}
    names |= {b.get("id") for b in (spec.get("architecture") or {}).get("blocks") or []}
    names |= set(inter.get("placements") or {}) | set(inter.get("boards") or {})
    if workflow(spec)["electronics_mode"] == "custom_pcb":
        names |= {"pcb", "board"}
    return names - {None, ""}


def own_holes(spec: dict, name: str) -> list[dict]:
    """The mounting holes a module or board comes with."""
    inter = spec.get("interfaces") or {}
    boards = inter.get("boards") or {}
    if name in boards:
        return (boards[name] or {}).get("mounting_holes") or []
    if name in ("pcb", "board") and workflow(spec)["electronics_mode"] == "custom_pcb":
        return inter.get("mounting_holes") or []
    module = next((m for m in (spec.get("wiring") or {}).get("modules") or [] if m.get("id") == name), {})
    return module.get("holes") or []


class Joint:
    """One record of mechanical.joints, with the numbers the checks share."""

    def __init__(self, spec: dict, record: dict):
        self.rec = record
        self.id = record.get("id") or "?"
        self.where = f"mechanical.joints#{self.id}"
        self.name = record.get("screw") or ""
        self.size, self.length = me.parse_screw(self.name) or ("", 0.0)
        self.table = me.SCREWS.get(self.size)
        self.into = record.get("into") or ""
        self.count = int(number(record, "count") or 1)
        self.grip = number(record, "grip_mm") or 0.0
        self.reach = self.length - self.grip  # how far the screw goes past the face it's screwed against
        self.duty = record.get("duty") or "structural"
        self.bought = bool(record.get("sized_by"))
        self.multirotor = domain(spec) == "multirotor"
        self.locking = record.get("locking") or "none"
        parts = {p.get("id"): p for p in (spec.get("mechanical") or {}).get("parts") or []}
        self.near = [parts[n] for n in record.get("parts") or [] if n in parts]
        self.material, self.processes = self._far_side(spec)
        self.plastic = me.in_plastic(self.into, self.material) or self.into in IN_PLASTIC
        self.own_thread = self.bought and self.into == "tapped"  # the threaded hole is the bought part's: nobody deepens it
        self.thread = self._thread()

    @property
    def need(self) -> float:
        """The thread it must fill (FAST-10). A multirotor's motor screws get no discount (MR-12)."""
        return me.engagement_needed(self.size, self.into, self.thread, self.material, self.duty,
                                    bought=self.bought and not self.multirotor)

    def _far_side(self, spec: dict) -> tuple[str, set[str]]:
        """What holds the thread is made of, and how it's made, as far as the record and the parts list say."""
        said = self.rec.get("into_material") or ""
        if said:
            same = [p for p in self.near if (p.get("material") or "").lower() == said.lower()] or \
                   [p for p in self.near if me.is_plastic(p.get("material")) == me.is_plastic(said)]
            return said, {part_process(spec, p) for p in same}
        materials = {p.get("material") for p in self.near if p.get("material")}
        ours = self.into in IN_PLASTIC or len(self.near) == len(self.rec.get("parts") or [])
        if len(materials) != 1 or not ours:  # the thread may be in a part the spec doesn't describe, like a motor
            return "", set()
        return materials.pop(), {part_process(spec, p) for p in self.near}

    def _thread(self) -> float | None:
        given = number(self.rec, "thread_length_mm")
        if given is not None or self.table is None:
            return given
        if self.into == "nut" and self.locking == "nylon_insert_nut":
            return me.NYLON_NUT.get(self.size)
        if self.into == "self_cut":
            return number(self.rec, "hole_depth_mm")
        return me.thread_length(self.size, self.into)


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    mech = spec.get("mechanical") or {}
    records, hardware = mech.get("joints"), mech.get("hardware") or []
    if records is None:
        r.unverified("MECH-16", "mechanical.joints is missing: list every screwed joint (skills/fasteners/SKILL.md says "
                                "what goes in each), or write [] when there are none")
        return r
    if not records:
        loose = [h.get("item") for h in hardware if classify(h.get("item") or "")[0] in ("screw", "insert")]
        if loose:
            r.unverified("MECH-16", f"mechanical.joints is empty, but the hardware list has {', '.join(loose)}: "
                                    f"record the joints they're for", "mechanical.joints")
        else:
            r.checked += 1
            r.info("MECH-16", "the design has no screwed joints")
        return r

    joints = [Joint(spec, j) for j in records]
    names, judged = known_names(spec), set()
    for jid, n in Counter(j.id for j in joints).items():
        if n > 1:
            r.error("MECH-16", f"{n} joints are called {jid}: give each its own id", "mechanical.joints")
    for j in joints:
        r.checked += 1
        judge_names(r, spec, j, names)
        judge_size(r, j)
        judge_locking(r, j)
        judge_load(r, spec, project, j, judged)
        if j.table is None or j.into not in me.INTO:
            continue  # no table for this size: judge_size has said so
        judge_thread_choice(r, j)
        judge_length(r, j)
        judge_tip(r, j)
        judge_place(r, j)
        judge_own_holes(r, spec, j)
    judge_product(r, joints)
    judge_hardware(r, joints, hardware)
    return r


# --------------------------------------------------------------------------
# One joint
# --------------------------------------------------------------------------
def judge_names(r: GateResult, spec: dict, j: Joint, names: set[str]) -> None:
    for field, given in (("parts", j.rec.get("parts") or []), ("sized_by", [j.rec.get("sized_by")] if j.bought else [])):
        for name in given:
            if name not in names:
                r.error("MECH-16", f"{j.id}: {field} names {name!r}, which the spec doesn't have: use the id of a part, "
                                   f"module, block or board, or a hardware item's name", j.where)


def judge_size(r: GateResult, j: Joint) -> None:
    if j.size in me.LARGER_SIZES and not (j.rec.get("proof") or j.bought):
        r.error("R7", f"{j.id}: {j.size} needs a reason: a proof that M3 isn't enough (proof), or a bought part whose "
                      f"own holes take it (sized_by)", j.where)
    elif j.size not in me.LARGER_SIZES + me.DEFAULT_SIZES:
        r.error("R7", f"{j.id}: {j.name or 'no screw'} is outside M2 to M8: ask the user before using it", j.where)
    if j.size and j.length not in me.STOCK_LENGTHS:
        near = sorted(me.STOCK_LENGTHS, key=lambda n: abs(n - j.length))[:2]
        r.error("MECH-8", f"{j.id}: shops don't stock {j.name}. Use {min(near):g} or {max(near):g} mm, and change the "
                          f"counterbore or add a washer to suit", j.where)


def judge_thread_choice(r: GateResult, j: Joint) -> None:
    metal = bool(j.material) and not me.is_plastic(j.material)
    what = {"heat_set_insert": "a heat-set insert", "self_cut": "a screw that cuts its own thread"}.get(j.into, "")
    if what and metal:
        r.error("FAST-3", f"{j.id}: {what} holds in plastic, not in {j.material}: tap the hole, or use a bolt and nut",
                j.where)
    elif j.into == "heat_set_insert" and j.processes == {"cnc"}:
        r.error("CNC-10", f"{j.id}: a machined part gets a tapped hole or a nut, not a heat-set insert", j.where)
    elif j.into == "tapped" and me.is_plastic(j.material) and j.processes == {"fdm"}:
        r.error("FAST-3", f"{j.id}: a thread tapped in a printed part strips: use a heat-set insert or a nut (FDM-12)",
                j.where)
    elif j.into == "self_cut" and j.table.pilot is None:
        r.error("FAST-3", f"{j.id}: {j.size} is too big to cut its own thread in plastic: use an insert or a nut", j.where)
    elif j.into == "self_cut" and j.duty == "structural":
        r.warn("FAST-3", f"{j.id}: a screw that cuts its own thread is for light loads and one or two openings: "
                         f"an insert or a nut holds better", j.where)


def judge_length(r: GateResult, j: Joint) -> None:
    if j.thread is None:
        r.unverified("FAST-10", f"{j.id}: thread_length_mm is missing: the insert's length, the nut's height, or the "
                                f"depth of full thread", j.where)
        return
    if j.into == "tapped" and not j.material and (not j.own_thread or j.multirotor):
        r.unverified("FAST-10", f"{j.id}: into_material is missing: a thread in steel needs 1 x D, in aluminium 1.5, "
                                f"in plastic 2", j.where)
        return
    need, engaged = j.need, max(0.0, min(j.reach, j.thread))
    if engaged >= need - EPS:
        r.info("FAST-10", f"{j.id}: {j.count} x {j.name}, {engaged:.3g} mm of thread filled, {need:.3g} mm needed", j.where)
        return
    longer = next((n for n in me.STOCK_LENGTHS if min(n - j.grip, j.thread) >= need - EPS), None)
    if j.own_thread and not j.rec.get("through"):
        fix = me.own_hole_fix(j.size, j.grip, j.thread, need)
    elif longer:
        fix = f"use {j.size}x{longer:g}"
    elif j.thread < need - EPS:
        fix = f"the thread is only {j.thread:g} mm long, so make it {need:.3g} mm"
    else:
        fix = "clamp less under the head: a counterbore, or a thinner part"
    r.error("FAST-10", f"{j.id}: {j.name} fills {engaged:.3g} mm of thread past {j.grip:g} mm of grip, and needs "
                       f"{need:.3g} mm: {fix}", j.where)


def judge_tip(r: GateResult, j: Joint) -> None:
    hole = number(j.rec, "hole_depth_mm")
    if j.rec.get("through") or (j.into == "nut" and hole is None):
        return  # it comes out of the far side
    thread = number(j.rec, "thread_length_mm") if j.into == "tapped" else None
    given = [d for d in (hole, thread) if d is not None]
    if not given:
        r.unverified("FAST-11", f"{j.id}: hole_depth_mm is missing, so the tip may bottom out (a hole right through is "
                                f"\"through\": true)", j.where)
        return
    end, room = min(given), me.tip_clearance(j.size)
    insert = j.thread + me.INSERT_ROOM if j.into == "heat_set_insert" and j.thread else 0.0
    if end - j.reach < room - EPS:
        gap, short_thread = end - j.reach, thread is not None and thread == end
        what = "thread" if short_thread else "hole"
        state = f"stops {gap:.2g} mm from the end of its {what}" if gap >= 0 else f"is {-gap:.2g} mm longer than its {what}"
        if j.own_thread and j.thread:
            fix = me.own_hole_fix(j.size, j.grip, end, j.need)
            if me.grips(j.size, end, j.need):
                fix += f" (a {room - gap:.2g} mm washer does here)"
        else:
            fix = (f"{'tap it' if short_thread else 'make the hole'} {max(j.reach + room, insert):.3g} mm deep, or use a "
                   f"shorter screw")
        r.error("FAST-11", f"{j.id}: the screw {state}, and needs {room:g} mm to spare so that it clamps before it "
                           f"bottoms out: {fix}", j.where)
    if hole is not None and hole < insert - EPS:
        r.error("FDM-12", f"{j.id}: the insert's hole is {hole:g} mm deep. A {j.thread:g} mm insert needs {insert:.3g} mm, "
                          f"with room for the plastic it pushes down", j.where)


def judge_place(r: GateResult, j: Joint) -> None:
    edge, least = number(j.rec, "edge_distance_mm"), me.edge_needed(j.size, j.into, j.duty, j.material)
    d = j.table.d
    if edge is None:
        r.unverified("FAST-6", f"{j.id}: edge_distance_mm is missing: from the hole's centre to the nearest free edge",
                     j.where)
    elif edge < least - EPS:
        r.error("FAST-6", f"{j.id}: the hole's centre is {edge:g} mm from an edge and needs {least:.3g} mm: move it in, "
                          f"or widen the boss to {2 * least:.3g} mm", j.where)
    elif j.material and not me.is_plastic(j.material) and edge < 2 * d - EPS:
        r.warn("FAST-6", f"{j.id}: {edge:g} mm to the edge is over the least for metal ({least:.3g} mm) but under the "
                         f"normal 2 x D, {2 * d:g} mm", j.where)

    if j.count == 1:
        if not j.rec.get("located_by"):
            r.error("FAST-5", f"{j.id}: one screw is a pivot: name the lip, wall or slot that stops the part turning "
                              f"(located_by), or use two", j.where)
    elif not j.bought:  # a bought part's own pattern is the maker's business
        span = number(j.rec, "longest_span_mm")
        plate, gasket = number(j.rec, "clamped_thickness_mm") or j.grip, bool(j.rec.get("gasket"))
        allowed = me.span_allowed(plate, gasket)
        if span is None:
            r.unverified("FAST-9", f"{j.id}: longest_span_mm is missing: the longest gap between neighbouring screws",
                         j.where)
        elif span > allowed + EPS:
            r.error("FAST-9", f"{j.id}: {span:g} mm between screws lets a {plate:g} mm plate gape"
                              f"{' off its gasket' if gasket else ''}; at most {allowed:g} mm: put a screw between them, "
                              f"or make the plate {span / me.span_allowed(1, gasket):.2g} mm", j.where)


def judge_locking(r: GateResult, j: Joint) -> None:
    shakes = j.rec.get("vibration")
    if j.multirotor and shakes is not True:
        r.error("MR-12", f"{j.id}: everything on a multirotor shakes: set vibration to true and say what locks it", j.where)
    elif shakes is None:
        r.unverified("FAST-14", f"{j.id}: say whether it shakes (vibration: true for a motor, a vehicle, anything that "
                                f"flies)", j.where)
    elif shakes and j.locking == "none":
        r.error("FAST-14", f"{j.id}: it shakes and nothing locks it: use a nylon-insert nut or a nylon-patched screw, or "
                           f"threadlocker where the thread is in metal", j.where)
    if j.locking == "nylon_insert_nut" and j.into != "nut":
        r.error("FAST-14", f"{j.id}: a nylon-insert nut is a nut, and this screw goes into {j.into}: use a nylon-patched "
                           f"screw, or a through-bolt", j.where)
    if j.locking == "threadlocker":
        if j.plastic:
            r.error("FAST-15", f"{j.id}: threadlocker can crack plastic, and this thread is in plastic: use a "
                               f"nylon-patched screw, or a through-bolt and a nylon-insert nut", j.where)
        elif any(me.is_plastic(p.get("material")) for p in j.near):
            r.warn("FAST-15", f"{j.id}: keep the threadlocker on the metal thread: it can crack the plastic part it "
                              f"holds", j.where)


def judge_load(r: GateResult, spec: dict, project: Path, j: Joint, judged: set[str]) -> None:
    pid = j.rec.get("proof")
    if not pid:
        if j.duty == "structural":
            r.error("PROOF-1", f"{j.id} carries load and has no proof: write one in proofs.4b (python -m calc bolts "
                               f"prints it) and name it in the joint, or say duty: retention if no outside load "
                               f"reaches it", j.where)
        return
    proof = next((p for p in (spec.get("proofs") or {}).get("4b") or [] if p.get("id") == pid), None)
    if proof is None:
        r.error("PROOF-1", f"{j.id}: proofs.4b has no {pid}", j.where)
        return
    base, _, selector = (proof.get("decision") or "").partition("#")
    if base != "mechanical.joints" or selector not in ("", j.id):
        r.error("PROOF-9", f"{j.id}: {pid} backs {proof.get('decision')!r}, not this joint: its decision should be "
                           f"mechanical.joints#{j.id}", j.where)
    kinds = ("brittle",) if j.plastic else ("fastener", "brittle")
    if proof.get("kind") not in kinds:
        r.error("PROOF-2", f"{j.id}: {pid} is a {proof.get('kind')} proof. A thread in "
                           f"{'plastic needs brittle, margin 3' if j.plastic else 'metal needs fastener, margin 2'}",
                j.where)
    if pid not in judged:
        judged.add(pid)
        judge_proof(r, spec, project, "4b", proof, all_proofs(spec))


def judge_own_holes(r: GateResult, spec: dict, j: Joint) -> None:
    for name in j.rec.get("parts") or []:
        holes = own_holes(spec, name)
        if not holes:
            continue
        if j.count > len(holes):
            r.error("MOD-9", f"{j.id}: {j.count} screws, and {name} has {len(holes)} mounting hole"
                             f"{'' if len(holes) == 1 else 's'}", j.where)
        threaded = j.into == "tapped" and j.rec.get("sized_by") == name  # the thread is in this part
        smallest = min((number(h, "d") for h in holes if number(h, "d")), default=None)
        if smallest is not None and smallest < j.table.d - EPS and not threaded:
            r.error("FAST-4", f"{j.id}: an {j.size} doesn't go through {name}'s {smallest:g} mm hole", j.where)


# --------------------------------------------------------------------------
# The product
# --------------------------------------------------------------------------
def judge_product(r: GateResult, joints: list[Joint]) -> None:
    ours = [j for j in joints if j.size and not j.bought]
    sizes = sorted({j.size for j in ours}, key=lambda s: float(s[1:]))
    if len(sizes) > MAX_SIZES:
        r.error("MECH-8", f"the design uses {len(sizes)} screw sizes ({', '.join(sizes)}): at most {MAX_SIZES}, not "
                          f"counting a size a bought part's own holes set (sized_by)", "mechanical.joints")
    for size in sizes:
        lengths = sorted({j.length for j in ours if j.size == size})
        if len(lengths) > MAX_LENGTHS:
            r.warn("FAST-2", f"{size} comes in {len(lengths)} lengths ({', '.join(f'{n:g}' for n in lengths)} mm): "
                             f"at most {MAX_LENGTHS} makes it hard to mix them up", "mechanical.joints")


def judge_hardware(r: GateResult, joints: list[Joint], hardware: list[dict]) -> None:
    """The joints and mechanical.hardware tell the same story, or stage 7 buys the wrong screws (SRC-1)."""
    where = "mechanical.hardware"
    listed = Counter()
    for h in hardware:
        listed[h.get("item") or ""] += number(h, "qty") or 0
    have, need, named = Counter(), Counter(), Counter()
    for name, qty in listed.items():
        have[classify(name)] += qty
    for j in joints:
        if j.size:
            need[("screw", j.size, j.length)] += j.count
            if j.into in ("heat_set_insert", "nut"):
                need[("insert" if j.into == "heat_set_insert" else "nut", j.size, None)] += j.count
        for name in dict.fromkeys(j.rec.get("hardware") or []):
            if name not in listed:
                r.error("SRC-1", f"{j.id}: its hardware names {name!r}, which mechanical.hardware doesn't have", j.where)
                continue
            kind, size, length = classify(name)
            if (kind == "screw" and (size, length) != (j.size, j.length)) or (kind in ("insert", "nut") and size
                                                                               and size != j.size):
                r.error("SRC-1", f"{j.id}: its hardware names {name!r}, but its screw is {j.name}", j.where)
            if not kind:
                named[name] += j.count * j.rec["hardware"].count(name)

    for key in sorted(set(need) | {k for k in have if k[0] == "screw"}, key=str):
        kind, size, length = key
        what = (f"{size}x{length:g} screws" if kind == "screw" else
                f"{size} {'heat-set inserts' if kind == 'insert' else 'nuts'}")
        if have[key] < need[key]:
            r.error("SRC-1", f"the joints use {need[key]:g} {what} and mechanical.hardware lists {have[key]:g}", where)
        elif have[key] > need[key] and kind == "screw":
            r.error("SRC-1", f"mechanical.hardware lists {have[key]:g} {what} and the joints use {need[key]:g}: record "
                             f"the joint that takes the rest, or correct the quantity", where)
        elif have[key] > need[key]:
            r.warn("SRC-1", f"mechanical.hardware lists {have[key]:g} {what} and the joints use {need[key]:g}", where)
    for name, n in named.items():
        if n > listed[name]:
            r.error("SRC-1", f"the joints use {n:g} of {name!r} and mechanical.hardware lists {listed[name]:g}", where)


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
