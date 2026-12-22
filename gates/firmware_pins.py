"""Stage 4c gate: firmware/include/pins.h matches interfaces.pin_map: the firmware uses PIN_ defines, never typed numbers."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gates.common import GateResult, main
from gates.generated import check
from generators.pins_h import generate

NAME = "firmware_pins"


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    return check(NAME, project, spec, generate, "FW-1",
                 "python -m generators.pins_h --spec design/design_spec.json")


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
