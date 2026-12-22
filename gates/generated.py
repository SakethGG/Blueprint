"""Shared check for files a generator makes from the spec: present and current."""
from __future__ import annotations

from pathlib import Path

from gates.common import GateResult, SpecError
from generators.common import Generator, compare


def check(name: str, project: Path, spec: dict, gen: Generator, rule: str, command: str) -> GateResult:
    r = GateResult(name)
    try:
        outputs = gen(spec)
    except SpecError as e:
        r.error(rule, f"cannot generate: {e}")
        return r
    for rel, state in compare(project, outputs).items():
        r.checked += 1
        if state == "missing":
            r.error(rule, f"{rel} is missing: run `{command}`", rel)
        elif state == "stale":
            r.error(rule, f"{rel} no longer matches the spec (edited by hand, or the spec changed): run `{command}`", rel)
    return r
