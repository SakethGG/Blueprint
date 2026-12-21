"""Every-stage gate: design_spec.json matches spec/design_spec.schema.json.

Checks shape, not completeness: field names, types, enums, id and pin formats.
A typo such as "verifyBy" or a pin kind "gpio" fails here before a later gate
silently skips the field. Whether a section is complete for its stage is each
stage's own gates' job.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from gates.common import GateResult, SpecError, main
from gates.schema import SchemaError, validate

NAME = "spec_schema"
SCHEMA = Path(__file__).resolve().parent.parent / "spec" / "design_spec.schema.json"


def load_schema(path: Path = SCHEMA) -> dict:
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as e:
        raise SpecError(f"cannot read the schema {path}: {e}") from e


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    try:
        problems = validate(spec, load_schema())
    except SchemaError as e:
        raise SpecError(f"the schema uses something the validator does not support: {e}") from e
    r.checked = 1
    for where, message in problems:
        r.error("SPEC", message, where)
    return r


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
