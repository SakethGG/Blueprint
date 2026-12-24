"""Stage 5 gate (modules): the harness wires every connection, nothing else, and carries the current.

Reads spec.wiring.connections (the nets the design needs) and
spec.wiring.harness (the wires that make them: {"from": "mcu:GPIO21",
"to": "bme:SDA", "awg": 26, "current_mA": 1, "length_mm": 120,
"connector": "JST-XH"}).

Pass when:
  - every connection's pins end up joined by wires, and no two connections
    are joined (a short) and no wire goes to a pin on no connection. One
    module's ground pins count as joined on its board, unless its name says
    it's isolated
  - every pin_map signal's pin is wired
  - every wire has a gauge, and its current is within that gauge's limit
    (MOD-6). Wires on power and ground nets must state current_mA, and so
    must a wire to a motor, pump, heater or speaker, or one over 5.5 V
  - its connector takes the current and the wire (WIRE-3)
  - no pin gets two plugs (WIRE-13). A wire that's soldered or spliced at one
    end says so in `from_end` or `to_end`, and a pin whose name is on the
    board more than once gives its `count`
  - every load gets at least 98% of its supply's voltage, counting the wires
    there and the ground wires back (WIRE-2). The supply's voltage is the
    `v` of its power_out pin

Gauge limits are MOD-6's; change one in spec.wiring.gauge_table_mA
({"22": 2500}). `python -m calc wire` does the same sums while you design.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from calc import electrical as el
from gates.common import GateResult, ModulePins, main, mcu_module_id, number, pin_map, qualify

NAME = "wiring_complete"
EPS = 1e-9
RATE_ABOVE_MA = 1000  # under this, a connector Blueprint has no rating for isn't worth a warning
LOGIC_V = 5.5         # over this, a wire feeds something: it isn't a logic signal
_NOT_A_PLUG = re.compile(r"solder|screw|terminal|ferrule|\blugs?\b|\bring\b|splice|lever|wago", re.I)
_LOAD = re.compile(r"motor|stepper|servo|pump|\bfans?\b|solenoid|valve|actuator|relay|heat(?:er|ing)|peltier|lamp|laser|"
                   r"speaker|\bled (?:strip|ring|matrix|panel)", re.I)
_ISOLATED = re.compile(r"(?<!non-)(?<!non )(?<!not )isolat", re.I)


class _Union:
    def __init__(self):
        self.parent: dict[str, str] = {}

    def find(self, x: str) -> str:
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def join(self, a: str, b: str) -> None:
        self.parent[self.find(a)] = self.find(b)

    def copy(self) -> "_Union":
        out = _Union()
        out.parent = dict(self.parent)
        return out


def ground_of(pins: ModulePins, ref: str) -> str | None:
    """The one ground a module's ground pins share on its board; None for another pin or an isolated module."""
    pin = pins.get(ref) or {}
    if pin.get("kind") != "gnd" or _ISOLATED.search((pins.modules.get(pin["module"]) or {}).get("name") or ""):
        return None
    return f"gnd:{pin['module']}"


def feeds_a_load(pins: ModulePins, refs: list[str], mcu: str | None) -> str | None:
    """The pin that makes a net carry a load's current: a motor's, unless it has its own supply and ground, or one over
    logic voltage."""
    if any(ref.split(":")[0] == mcu for ref in refs):
        return None  # an MCU pin drives it: a signal
    for ref in refs:
        pin = pins.get(ref) or {}
        module = pins.modules.get(pin.get("module") or "") or {}
        name = f"{module.get('name') or ''} {module.get('role') or ''} {module.get('id') or ''}"
        own_supply = {"power_in", "gnd"} <= {p.get("kind") for p in module.get("pins") or []}
        if (number(pin, "v") or 0) > LOGIC_V or (pin and _LOAD.search(name) and not own_supply):
            return ref
    return None


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    wiring = spec.get("wiring") or {}
    mcu = mcu_module_id(spec)
    pins = ModulePins(spec)
    harness = wiring.get("harness") or []
    connections = wiring.get("connections") or []
    if not harness:
        r.error("MOD-8", "spec.wiring.harness is empty")
        return r
    if not connections:
        r.error("MOD-2", "spec.wiring.connections is empty: there is nothing to check the harness against")
        return r

    table = {**el.GAUGE_LIMIT_MA, **{int(k): float(v) for k, v in (wiring.get("gauge_table_mA") or {}).items()}}
    net_of: dict[str, str] = {}
    power_nets: set[str] = set()
    load_nets: dict[str, str] = {}  # signal -> the pin that draws its current
    for i, c in enumerate(connections):
        signal = c.get("signal") or f"#{i}"
        refs = [qualify(p, mcu) for p in c.get("pins") or []]
        net_of.update(dict.fromkeys(refs, signal))
        if any((pins.get(ref) or {}).get("kind") in ("power_in", "power_out", "gnd") for ref in refs):
            power_nets.add(signal)
        elif load := feeds_a_load(pins, refs, mcu):
            load_nets[signal] = load

    u = _Union()
    seen_wires: set[frozenset] = set()
    for i, w in enumerate(harness):
        a, b = qualify(w.get("from", ""), mcu), qualify(w.get("to", ""), mcu)
        where = f"harness[{i}] {a} -> {b}"
        r.checked += 1
        for end in (a, b):
            if pins.get(end) is None:
                r.error("MOD-2", f"wire end {end} is no module's pin", where)
            elif end not in net_of:
                r.error("MOD-2", f"wire goes to {end}, which is on no connection", where)
        u.join(a, b)
        key = frozenset((a, b))
        if key in seen_wires:
            r.warn("MOD-8", "the same wire is listed twice", where)
        seen_wires.add(key)

        net = net_of.get(a) or net_of.get(b)
        awg = w.get("awg")
        current = w.get("current_mA")
        if not isinstance(awg, int):
            r.error("MOD-6", "wire has no gauge (awg)", where)
        elif awg not in table:
            r.unverified("MOD-6", f"no current limit for {awg} AWG in the gauge table", where)
        elif isinstance(current, (int, float)):
            if current > table[awg]:
                r.error("MOD-6", f"{current:g} mA is over the {table[awg]:g} mA limit for {awg} AWG", where)
        elif net in power_nets:
            r.unverified("MOD-6", f"power wire on {net} has no current_mA", where)
        elif net in load_nets:
            r.unverified("MOD-6", f"{net} feeds {load_nets[net]} and has no current_mA: the most that flows in it (for a "
                                  f"stepper's coil, the driver's current limit)", where)
        if not isinstance(w.get("length_mm"), (int, float)) or w.get("length_mm", 0) <= 0:
            r.warn("MOD-8", "wire has no length: measure it along its route in the assembly", where)
        if not w.get("connector"):
            r.warn("MOD-5", "wire has no connector type", where)
        else:
            judge_connector(r, w["connector"], awg, current, where)

    # every connection is one net, on the wires and the modules' boards; no two connections share a wire
    boards = u.copy()
    for ref in list(u.parent):
        if ground := ground_of(pins, ref):
            boards.join(ref, ground)
    groups: dict[str, set[str]] = {}
    for i, c in enumerate(connections):
        signal = c.get("signal") or f"#{i}"
        refs = [qualify(p, mcu) for p in c.get("pins") or []]
        wired = [p for p in refs if p in u.parent]
        missing = [p for p in refs if p not in u.parent]
        if missing:
            r.error("MOD-8", f"{signal}: {', '.join(missing)} not wired", f"connection {signal}")
        pieces: dict[str, list[str]] = {}
        for p in wired:
            pieces.setdefault(boards.find(p), []).append(p)
        if len(pieces) > 1:
            r.error("MOD-8", f"{signal} is wired as {len(pieces)} separate pieces, not one net: "
                             f"{', and '.join(' + '.join(piece) for piece in pieces.values())}. Add a wire between them",
                    f"connection {signal}")
        for root in {u.find(p) for p in wired}:
            groups.setdefault(root, set()).add(signal)
    for root, signals in groups.items():
        if len(signals) > 1:
            r.error("MOD-8", f"wires join {', '.join(sorted(signals))} into one net: a short", "harness")

    for signal, entry in pin_map(spec).items():
        ref = qualify(entry["pin"], mcu)
        if ref not in u.parent:
            r.error("MOD-8", f"pin_map signal {signal} ({ref}) has no wire", f"pin_map {signal}")
    judge_plugs(r, pins, harness, mcu)
    judge_drop(r, pins, connections, harness, mcu)
    return r


def judge_plugs(r: GateResult, pins: ModulePins, harness: list[dict], mcu: str | None) -> None:
    """A header pin takes one plug, and a crimp one wire. Solder, a screw and a splice can take more."""
    plugs: dict[str, list[str]] = {}
    for i, w in enumerate(harness, 1):
        for end in ("from", "to"):
            how = w.get(f"{end}_end") or w.get("connector")
            if how and not _NOT_A_PLUG.search(how):
                plugs.setdefault(qualify(w.get(end, ""), mcu), []).append(f"W{i}")
    for ref, wires in plugs.items():
        room = (pins.get(ref) or {}).get("count") or 1
        if len(wires) > room:
            r.error("WIRE-13", f"{' and '.join(wires)} plug onto {ref}, which has {room} pin{'s' if room > 1 else ''}: solder "
                               f"or splice {'one' if len(wires) - room == 1 else len(wires) - room} of them (from_end, to_end), "
                               f"or give the pin's count if the board has more", f"harness {', '.join(wires)}")


def judge_connector(r: GateResult, name: str, awg, current, where: str) -> None:
    c = el.connector_of(name)
    amps = current / 1000 if isinstance(current, (int, float)) else 0.0
    if c is None:
        if amps * 1000 >= RATE_ABOVE_MA and not _NOT_A_PLUG.search(name):
            r.warn("WIRE-3", f"Blueprint has no rating for {name!r}: check that one contact takes {amps:g} A at 70% of its "
                             f"rating", where)
        return
    if amps > c.amps + EPS:
        better = next((k.name for k in el.CONNECTORS if k.amps >= amps and k.thickest_awg <= (awg or 99)), None)
        r.error("WIRE-3", f"{amps:g} A through one {c.name} contact, which takes {c.amps:g} A: "
                          f"{f'use {better}, or ' if better else ''}share it between contacts", where)
    if isinstance(awg, int) and awg < c.thickest_awg:
        r.error("WIRE-3", f"{awg} AWG is too thick for {c.name}, which takes {c.thickest_awg} AWG at most", where)


# --------------------------------------------------------------------------
# Voltage drop (WIRE-2)
# --------------------------------------------------------------------------
class _Run:
    """The wires from a supply to one node: volts lost on the way, and what a gauge would make of it."""

    def __init__(self, volts: float = 0.0, amp_metres: float = 0.0, unknown: str = ""):
        self.volts, self.amp_metres, self.unknown = volts, amp_metres, unknown

    def then(self, wire: dict) -> "_Run":
        awg, amps, metres = wire.get("awg"), number(wire, "current_mA"), number(wire, "length_mm")
        if self.unknown or not isinstance(awg, int) or amps is None or not metres:
            what = "gauge" if not isinstance(awg, int) else "current" if amps is None else "length"
            return _Run(unknown=self.unknown or f"the wire {wire.get('from')} to {wire.get('to')} has no {what}")
        amp_metres = amps / 1000 * metres / 1000
        return _Run(self.volts + amp_metres * el.wire_ohm_per_m(awg), self.amp_metres + amp_metres)


def _reach(start: str, wires: list[tuple[str, str, dict]]) -> dict[str, _Run]:
    """Every node the wires reach from `start`, with the run that gets there."""
    out, todo = {start: _Run()}, [start]
    while todo:
        node = todo.pop(0)
        for a, b, wire in wires:
            for here, there in ((a, b), (b, a)):
                if here == node and there not in out:
                    out[there] = out[node].then(wire)
                    todo.append(there)
    return out


def judge_drop(r: GateResult, pins: ModulePins, connections: list[dict], harness: list[dict], mcu: str | None) -> None:
    def node(ref: str) -> str:
        return ground_of(pins, ref) or ref

    wires = [(node(qualify(w.get("from", ""), mcu)), node(qualify(w.get("to", ""), mcu)), w) for w in harness]
    for c in connections:
        refs = [qualify(p, mcu) for p in c.get("pins") or []]
        source = next((p for p in refs if (pins.get(p) or {}).get("kind") == "power_out"), None)
        loads = [p for p in refs if (pins.get(p) or {}).get("kind") == "power_in"]
        if source is None or not loads:
            continue
        where, volts = f"connection {c.get('signal')}", number(pins.get(source) or {}, "v")
        if volts is None:
            r.unverified("WIRE-2", f"{source} doesn't give its voltage (v), so the drop to its loads can't be judged", where)
            continue
        there, back = _reach(source, wires), _reach(f"gnd:{pins.get(source)['module']}", wires)
        unknown: dict[str, list[str]] = {}  # what's missing: the loads behind it
        for load in loads:
            if load not in there:
                continue  # not wired: judged above
            out = there[load]
            home = back.get(f"gnd:{pins.get(load)['module']}", out)  # no ground to follow: assume as much again
            if out.unknown or home.unknown:
                unknown.setdefault(out.unknown or home.unknown, []).append(load)
                continue
            lost, most = out.volts + home.volts, volts * el.WIRE_DROP_PCT / 100
            if lost > most + EPS:
                amp_metres = out.amp_metres + home.amp_metres
                gauge = next((g for g in sorted(el.GAUGE_LIMIT_MA, reverse=True)
                              if amp_metres * el.wire_ohm_per_m(g) <= most), None)
                r.error("WIRE-2", f"{load} loses {lost * 1000:.0f} mV of {volts:g} V in the wires there and back, "
                                  f"{lost / volts:.1%}, and {el.WIRE_DROP_PCT:g}% is the most: "
                                  f"{f'make the whole run {gauge} AWG, or ' if gauge else ''}shorten it", where)
        for what, behind in unknown.items():
            r.unverified("WIRE-2", f"{what}, so the voltage {' and '.join(behind)} gets can't be worked out", where)


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
