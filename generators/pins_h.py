"""Write firmware/include/pins.h: the spec's pin map as C defines.

The firmware uses PIN_<SIGNAL> from this header, never a typed number, so the
code and the wiring always agree with interfaces.pin_map.
"""
from __future__ import annotations

import re
import sys

from gates.common import SpecError, pin_map
from generators.common import Outputs, main

NAME = "pins_h"


def header_path(spec: dict) -> str:
    return f"{(spec.get('firmware') or {}).get('dir') or 'firmware'}/include/pins.h"


def gpio_number(pin: str) -> int | None:
    """'GPIO21', 'IO21', 'mcu:GPIO21' -> 21. Pins without a number (e.g. 'A0') -> None."""
    m = re.fullmatch(r"(?:[A-Za-z0-9_.-]+:)?(?:GPIO|IO|D)?(\d+)", pin.strip(), re.I)
    return int(m.group(1)) if m else None


def macro(signal: str) -> str:
    return "PIN_" + re.sub(r"[^A-Z0-9]", "_", signal.upper())


def generate(spec: dict) -> Outputs:
    pm = pin_map(spec)
    if not pm:
        raise SpecError("interfaces.pin_map is empty: nothing to generate")
    lines = ["// Pin map from design/design_spec.json -> interfaces.pin_map. Generated: do not edit.",
             "// Change the spec and run `python -m generators.pins_h --spec design/design_spec.json`.",
             "#pragma once", ""]
    for signal in sorted(pm):
        entry = pm[signal]
        num = gpio_number(entry["pin"])
        note = f"  // {entry['pin']}" + (f", {entry['dir']}" if entry.get("dir") else "")
        if num is None:
            lines.append(f"// {macro(signal)}: {entry['pin']} has no GPIO number; define it by hand in the code")
        else:
            lines.append(f"#define {macro(signal)} {num}{note}")
    return {header_path(spec): "\n".join(lines) + "\n"}


if __name__ == "__main__":
    sys.exit(main(generate, NAME, __doc__))
