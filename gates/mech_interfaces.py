"""Stage 4b gate: mechanical/src/interfaces.py matches the spec's interfaces (MECH-3): part scripts read their numbers from it."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gates.common import GateResult, main
from gates.generated import check
from generators.interfaces_py import generate

NAME = "mech_interfaces"


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    return check(NAME, project, spec, generate, "MECH-3",
                 "python -m generators.interfaces_py --spec design/design_spec.json")


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
