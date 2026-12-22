"""Stage 5 gate: electronics/harness.csv, wiring_diagram.svg and modules.md match spec.wiring."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gates.common import GateResult, main
from gates.generated import check
from generators.wiring_docs import generate

NAME = "wiring_docs"


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    return check(NAME, project, spec, generate, "MOD-11",
                 "python -m generators.wiring_docs --spec design/design_spec.json")


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
