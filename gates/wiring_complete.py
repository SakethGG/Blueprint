"""Stage 5 gate (modules): the harness wires every connection, and nothing else.

Reads spec.wiring.connections (the nets the design needs) and
spec.wiring.harness (the wires that make them: {"from": "mcu:GPIO21",
"to": "bme:SDA", "awg": 26, "current_mA": 1, "length_mm": 120,
"connector": "JST-XH"}).

Pass when:
  - every connection's pins end up joined by wires, and no two connections
    are joined (a short) and no wire goes to a pin on no connection
  - every pin_map signal's pin is wired
  - every wire has a gauge, and its current is within that gauge's limit
    (MOD-6). Wires on power and ground nets must state current_mA.

Gauge limits default to MOD-6's conservative values; set your own in
spec.wiring.gauge_table_mA ({"22": 2000, ...}).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gates.common import GateResult, ModulePins, main, mcu_module_id, pin_map, qualify

NAME = "wiring_complete"
# Blueprint defaults (MOD-6): 22 AWG to 2 A for power; thinner wires derated.
DEFAULT_GAUGE_TABLE_MA = {22: 2000, 24: 1000, 26: 500, 28: 250}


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

    table = {int(k): float(v) for k, v in (wiring.get("gauge_table_mA") or DEFAULT_GAUGE_TABLE_MA).items()}
    net_of: dict[str, str] = {}
    power_nets: set[str] = set()
    for i, c in enumerate(connections):
        signal = c.get("signal") or f"#{i}"
        for p in c.get("pins") or []:
            ref = qualify(p, mcu)
            net_of[ref] = signal
            if (pins.get(ref) or {}).get("kind") in ("power_in", "power_out", "gnd"):
                power_nets.add(signal)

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
        if not isinstance(w.get("length_mm"), (int, float)) or w.get("length_mm", 0) <= 0:
            r.warn("MOD-8", "wire has no length: measure it along its route in the assembly", where)
        if not w.get("connector"):
            r.warn("MOD-5", "wire has no connector type", where)

    # every connection is one harness net, and no harness net spans two connections
    groups: dict[str, set[str]] = {}
    for i, c in enumerate(connections):
        signal = c.get("signal") or f"#{i}"
        refs = [qualify(p, mcu) for p in c.get("pins") or []]
        wired = [p for p in refs if p in u.parent]
        missing = [p for p in refs if p not in u.parent]
        if missing:
            r.error("MOD-8", f"{signal}: {', '.join(missing)} not wired", f"connection {signal}")
        roots = {u.find(p) for p in wired}
        if len(roots) > 1:
            r.error("MOD-8", f"{signal} is wired as {len(roots)} separate pieces, not one net", f"connection {signal}")
        for root in roots:
            groups.setdefault(root, set()).add(signal)
    for root, signals in groups.items():
        if len(signals) > 1:
            r.error("MOD-8", f"wires join {', '.join(sorted(signals))} into one net: a short", "harness")

    for signal, entry in pin_map(spec).items():
        ref = qualify(entry["pin"], mcu)
        if ref not in u.parent:
            r.error("MOD-8", f"pin_map signal {signal} ({ref}) has no wire", f"pin_map {signal}")
    return r


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
