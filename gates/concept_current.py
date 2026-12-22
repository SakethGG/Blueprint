"""Stage 2 gate: the concept the user approves at stage 3 is written and matches the spec (ARCH-3).

design/concept.md, concept.html and block_diagram.svg come from
`python -m generators.concept_docs`; `orchestrator approve` refuses while they
are missing or stale.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gates.common import GateResult, main
from gates.generated import check
from generators.concept_docs import generate

NAME = "concept_current"


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    return check(NAME, project, spec, generate, "ARCH-3", "python -m generators.concept_docs --spec design/design_spec.json")


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
