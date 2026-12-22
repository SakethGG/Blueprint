"""Stage 7 gate: sourcing/BOM.csv and sourcing/shopping_list.md match spec.bom (SRC-7)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gates.common import GateResult, main
from gates.generated import check
from generators.bom_docs import generate

NAME = "bom_docs"


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    return check(NAME, project, spec, generate, "SRC-7", "python -m generators.bom_docs --spec design/design_spec.json")


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
