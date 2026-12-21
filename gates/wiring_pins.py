"""Stage 4a gate (modules): pins, logic levels and power connections.

Reads spec.wiring.modules (each with its pins) and spec.wiring.connections
(the logical nets: {"signal": "I2C_SDA", "pins": ["mcu:GPIO21", "bme:SDA"]}).

Pass when:
  - every pin_map signal is on a real MCU pin that can carry it, and no pin
    carries two signals (ELEC-1)
  - no strapping pin is used without a reason in interfaces.pin_notes (ELEC-6)
  - every connection's pins exist and no pin is on two nets
  - no driver's voltage exceeds a receiver's maximum (ELEC-3)
  - power nets join one source to loads within their supply range, and
    never touch ground (MOD-4)
  - every module shares ground (MOD-7)

A pin is {"name", "kind", "v", ...}: kind is io, input, output, analog_in,
power_in, power_out or gnd; v is its logic level or supply voltage; max_v is
the most an input tolerates (default v); strapping marks a boot pin;
v_range is a power_in pin's supply range (default: the module's supply_v).
"""
from __future__ import annotations

import argparse
import sys
from itertools import permutations
from pathlib import Path

from gates.common import (LOGIC_KINDS, PIN_KINDS, GateResult, ModulePins, main, mcu_module_id, pin_map,
                          qualify)

NAME = "wiring_pins"
DRIVERS = ("io", "output", "power_out")
RECEIVERS = ("io", "input", "analog_in")
VIH_FRACTION = 0.7  # a typical CMOS input reads high at 0.7 x its supply


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    pins = ModulePins(spec)
    if not pins.modules:
        r.error("MOD-2", "spec.wiring.modules is empty")
        return r
    for d in pins.duplicates:
        r.error("MOD-2", f"{d!r} is defined twice", "wiring.modules")
    for ref, pin in pins.pins.items():
        if pin.get("kind") not in PIN_KINDS:
            r.error("MOD-2", f"pin {ref} has unknown kind {pin.get('kind')!r}; kinds: {', '.join(PIN_KINDS)}", ref)

    mcu = mcu_module_id(spec)
    if not mcu:
        r.error("ELEC-1", "no MCU module: set interfaces.mcu.module or give one module role 'mcu'")
    notes = (spec.get("interfaces") or {}).get("pin_notes") or {}

    # ---- pin map -------------------------------------------------------------
    used: dict[str, str] = {}
    pm = pin_map(spec)
    for signal, entry in pm.items():
        ref = qualify(entry["pin"], mcu)
        where = f"pin_map {signal}"
        r.checked += 1
        pin = pins.get(ref)
        if pin is None:
            r.error("ELEC-1", f"{signal} is on {ref}, which no module defines", where)
            continue
        if ref in used:
            r.error("ELEC-1", f"{ref} carries both {used[ref]} and {signal}", where)
        used[ref] = signal
        kind = pin.get("kind")
        if kind not in LOGIC_KINDS:
            r.error("ELEC-1", f"{signal} is on {ref}, a {kind} pin", where)
        if entry["dir"] in ("out", "io") and kind in ("input", "analog_in"):
            r.error("ELEC-6", f"{signal} drives an output on input-only pin {ref}", where)
        if entry["dir"] in ("in", "io") and kind == "output":
            r.error("ELEC-6", f"{signal} reads an input on output-only pin {ref}", where)
        if pin.get("strapping"):
            if notes.get(signal):
                r.warn("ELEC-6", f"{signal} uses strapping pin {ref}: {notes[signal]}", where)
            else:
                r.error("ELEC-6", f"{signal} uses strapping pin {ref}; move it, or give the reason it is safe at reset "
                                  f"in interfaces.pin_notes.{signal}", where)

    # ---- connections -----------------------------------------------------------
    connections = (spec.get("wiring") or {}).get("connections") or []
    if not connections:
        r.error("MOD-2", "spec.wiring.connections is empty: say which pins each signal joins")
        return r

    net_of: dict[str, str] = {}
    by_signal: dict[str, list[str]] = {}
    grounded: set[str] = set()
    for i, conn in enumerate(connections):
        signal = conn.get("signal") or f"#{i}"
        where = f"connection {signal}"
        refs = [qualify(p, mcu) for p in conn.get("pins") or []]
        by_signal.setdefault(signal, []).extend(refs)
        if len(refs) < 2:
            r.error("MOD-2", f"connection {signal} joins fewer than two pins", where)
        known = []
        for ref in refs:
            if pins.get(ref) is None:
                r.error("MOD-2", f"connection {signal} names {ref}, which no module defines", where)
                continue
            if ref in net_of and net_of[ref] != signal:
                r.error("ELEC-1", f"{ref} is on both {net_of[ref]} and {signal}: that shorts them", where)
            net_of[ref] = signal
            known.append(pins.get(ref) | {"ref": ref})
        r.checked += 1
        _judge_net(r, pins, signal, known, where)
        if any(p.get("kind") == "gnd" for p in known):
            grounded.update(p["module"] for p in known if p.get("kind") == "gnd")

    for signal, entry in pm.items():
        ref = qualify(entry["pin"], mcu)
        if signal not in by_signal:
            r.error("MOD-2", f"pin_map signal {signal} has no connection", f"pin_map {signal}")
        elif ref not in by_signal[signal]:
            r.error("ELEC-1", f"connection {signal} does not include its pin_map pin {ref}", f"connection {signal}")

    for mid, m in pins.modules.items():
        has_gnd = any(p.get("kind") == "gnd" for p in m.get("pins") or [])
        if has_gnd and mid not in grounded:
            r.error("MOD-7", f"module {mid} has a ground pin on no ground net", f"module {mid}")
    return r


def _judge_net(r: GateResult, pins: ModulePins, signal: str, net: list[dict], where: str) -> None:
    kinds = {p.get("kind") for p in net}
    if "gnd" in kinds:
        others = [p["ref"] for p in net if p.get("kind") != "gnd"]
        if others:
            r.error("MOD-4", f"ground net {signal} also joins {', '.join(others)}", where)
        return

    sources = [p for p in net if p.get("kind") == "power_out"]
    if len(sources) > 1:
        r.error("MOD-4", f"net {signal} joins two power sources: {', '.join(p['ref'] for p in sources)}", where)
    for p in net:
        if p.get("kind") != "power_in":
            continue
        if not sources:
            r.error("MOD-4", f"{p['ref']} takes power from net {signal}, which has no source", where)
            continue
        rng = pins.supply_range(p["ref"])
        sv = sources[0].get("v")
        if rng is None or not isinstance(sv, (int, float)):
            r.unverified("MOD-4", f"{p['ref']}: supply voltage or range unknown, cannot judge {signal}", where)
        elif not rng[0] - 0.05 <= sv <= rng[1] + 0.05:
            r.error("MOD-4", f"{p['ref']} accepts {rng[0]:g}-{rng[1]:g} V but {signal} is {sv:g} V", where)

    for a, b in permutations(net, 2):
        if a.get("kind") not in DRIVERS or b.get("kind") not in RECEIVERS:
            continue
        va, vb = a.get("v"), b.get("v")
        if not isinstance(va, (int, float)) or not isinstance(vb, (int, float)):
            r.unverified("ELEC-3", f"{a['ref']} -> {b['ref']}: logic level unknown", where)
            continue
        vmax = b.get("max_v", vb)
        if va > vmax + 0.05:
            r.error("ELEC-3", f"{a['ref']} drives {va:g} V into {b['ref']}, which takes at most {vmax:g} V: "
                              f"add a level shifter", where)
        elif a.get("kind") != "power_out" and va < VIH_FRACTION * vb - 0.05:
            r.warn("ELEC-3", f"{a['ref']} drives {va:g} V into {b['ref']}, a {vb:g} V input: a high may not read as high "
                             f"(typical threshold {VIH_FRACTION * vb:.2f} V)", where)


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
