"""Stage 4b gate: every machined (CNC) part passes text-to-cad's CNC check (cad model dfm --process cnc).

Needs text-to-cad's `cad` and its server; without them the gate is NOT CHECKED.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gates.common import GateResult, main
from gates.part_dfm import run_process

NAME = "cnc_dfm"


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    return run_process(NAME, "cnc", "R8", spec, project)


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
