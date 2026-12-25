"""Stage 4a gate (custom PCB): the schematic's nets match the pin map.

Reads the KiCad netlist (KiCAD-MCP-Server's export_netlist, KiCad format).
For each pin_map signal there must be a net named after the signal that
includes the MCU's pin. The MCU's reference is interfaces.mcu.ref (default
U1). A pin is matched by pin function (GPIO5) or pin number (5), ignoring
case; GPIOn and IOn are the same pin. A pin with two names (TXD0/IO1) is known
by each, and USB_D- or TXD0 alone is the GPIO that calc/mcu_pins.py gives it on
electronics.mcu_part.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from calc.mcu_pins import pin_name, symbol_pin_names
from gates.common import GateResult, SpecError, main, pin_map
from gates.kicad import Net, read_netlist

NAME = "pin_map_match"


def find_netlist(project: Path) -> Path | None:
    for pattern in ("pcb/kicad/*.net", "pcb/*.net", "*.net"):
        found = sorted(project.glob(pattern))
        if found:
            return found[0]
    return None


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    path = Path(args.netlist) if getattr(args, "netlist", None) else find_netlist(project)
    if path is None or not path.exists():
        r.error("PCB-1", f"no netlist found{f' at {path}' if path else ' under pcb/kicad/'}: export it with export_netlist")
        return r
    try:
        nets = read_netlist(path)
    except (ValueError, OSError) as e:
        raise SpecError(f"cannot read netlist {path}: {e}") from e

    mcu_ref = ((spec.get("interfaces") or {}).get("mcu") or {}).get("ref") or "U1"
    by_name: dict[str, list[Net]] = {}
    for net in nets:
        by_name.setdefault(net.short_name, []).append(net)

    part = (spec.get("electronics") or {}).get("mcu_part") or ""

    def mcu_nodes(net: Net):
        return [n for n in net.nodes if n.ref == mcu_ref]

    def reaches(net: Net, want: str) -> bool:
        return any(want in symbol_pin_names(part, n.pinfunction) | {pin_name(n.pin)} for n in mcu_nodes(net))

    pm = pin_map(spec)
    if not pm:
        r.error("ELEC-1", "interfaces.pin_map is empty")
    for signal, entry in pm.items():
        want = pin_name(entry["pin"])
        where = f"pin_map {signal}"
        r.checked += 1
        candidates = by_name.get(signal, [])
        if not candidates:
            r.error("ELEC-1", f"no net named {signal} in {path.name}", where)
            continue
        if not any(reaches(net, want) for net in candidates):
            actual = None
            for net in nets:
                if reaches(net, want):
                    actual = net.name
            on = [f"{n.pinfunction or n.pin}" for net in candidates for n in mcu_nodes(net)]
            msg = f"net {signal} is on {mcu_ref} pin {', '.join(on)}" if on else f"net {signal} does not reach {mcu_ref}"
            msg += f", but the pin map says {entry['pin']}"
            if actual:
                msg += f" ({entry['pin']} is on net {actual})"
            r.error("ELEC-1", msg, where)
    return r


def _args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--netlist", help="KiCad netlist (default: the first pcb/kicad/*.net)")


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__, _args))
