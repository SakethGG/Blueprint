"""The pipeline's shape: stages, what each needs, depends on and may write.

  needs       stages that must have passed before this one starts
  depends_on  the spec fields (and project files) whose change means this stage
              must run again; a digest of them is stored when the stage passes
  writes      the spec fields the stage may change; anything else goes through
              a change request (the interfaces contract)
  packs       which rule-pack families (workflows.yaml) the agent gets

`depends_on` leaves out fields that change often without changing the design:
every "status" key, assumptions, gates and change_requests.
"""
from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Stage:
    id: str
    name: str
    needs: tuple[str, ...] = ()
    depends_on: tuple[str, ...] = ()
    writes: tuple[str, ...] = ()
    packs: tuple[str, ...] = ()
    human: bool = False
    web: bool = False  # the agent may search and fetch the web
    commands: tuple[str, ...] = field(default=())  # shell commands the agent may run besides the defaults


STAGES: tuple[Stage, ...] = (
    Stage("1", "Intake and requirements",
          depends_on=("file:design/idea.md",),
          writes=("meta", "requirements", "assumptions", "intake")),
    Stage("2", "System architect", needs=("1",),
          depends_on=("meta.workflow", "meta.domain", "requirements"),
          writes=("architecture", "interfaces", "assumptions", "proofs.2"),
          packs=("mechanical", "electronics", "architecture", "domain", "proofs"), web=True),
    Stage("3", "Concept approval", needs=("2",),
          depends_on=("meta.workflow", "requirements", "architecture"),
          human=True),
    Stage("4a", "Electronics", needs=("3",),
          depends_on=("meta.workflow", "meta.domain", "requirements.user_capabilities", "architecture", "interfaces"),
          writes=("electronics", "wiring.modules", "wiring.connections", "wiring.gauge_table_mA", "wiring.used_when",
                  "pcb", "bom", "assumptions", "proofs.4a"),
          packs=("electronics", "domain", "proofs"), web=True),
    Stage("4b", "Mechanical CAD", needs=("3",),
          depends_on=("meta.workflow", "meta.domain", "requirements", "interfaces"),
          writes=("mechanical", "assumptions", "proofs.4b"),
          packs=("mechanical", "domain", "proofs"), commands=("cad",)),
    Stage("4c", "Firmware", needs=("3",),
          depends_on=("meta.workflow", "meta.domain", "architecture", "interfaces.pin_map", "interfaces.mcu"),
          writes=("firmware", "assumptions", "proofs.4c"),
          packs=("electronics", "firmware", "domain", "proofs"), web=True, commands=("pio",)),
    Stage("5", "PCB layout or wiring plan", needs=("4a", "4b"),
          depends_on=("meta.workflow", "meta.domain", "interfaces", "electronics", "wiring.modules", "wiring.connections",
                      "mechanical"),
          writes=("pcb", "wiring.harness", "assumptions", "proofs.5"),
          packs=("electronics", "domain", "proofs")),
    Stage("6", "Fit check", needs=("4b", "5"),
          depends_on=("meta.workflow", "meta.domain", "interfaces", "mechanical", "pcb", "wiring"),
          writes=("proofs.6",),
          packs=("mechanical", "electronics", "domain", "proofs"), commands=("cad",)),
    Stage("7", "Sourcing and BOM", needs=("4a", "6"),
          depends_on=("meta", "electronics", "pcb", "wiring", "mechanical"),
          writes=("bom", "proofs.7"),
          packs=("mechanical", "electronics", "sourcing", "proofs"), web=True),
    Stage("8", "Assembly guide", needs=("4c", "7"),
          depends_on=("meta.workflow", "meta.domain", "mechanical", "bom", "wiring.harness", "firmware"),
          writes=("assembly",),
          packs=("mechanical", "electronics", "firmware", "guide", "domain"), commands=("cad",)),
    Stage("9", "Package and review", needs=("8",),
          depends_on=("meta", "requirements", "architecture", "interfaces", "electronics", "pcb", "wiring",
                      "mechanical", "firmware", "bom", "assembly", "proofs"),
          writes=("traceability",),
          packs=("mechanical", "electronics", "domain", "proofs")),
)

BY_ID = {s.id: s for s in STAGES}
ORDER = [s.id for s in STAGES]
ALWAYS_WRITABLE = ("change_requests", "gates")  # any stage may file a change request or record a decision
IGNORED_KEYS = {"status"}  # never part of a digest or the contract check


def stage(sid: str) -> Stage:
    if sid not in BY_ID:
        raise KeyError(f"unknown stage {sid!r}; stages are {', '.join(ORDER)}")
    return BY_ID[sid]


def downstream(sid: str) -> list[str]:
    """Every stage that needs `sid`, directly or not, in pipeline order."""
    out: set[str] = set()
    changed = True
    while changed:
        changed = False
        for s in STAGES:
            if s.id not in out and any(n == sid or n in out for n in s.needs):
                out.add(s.id)
                changed = True
    return [s for s in ORDER if s in out]


# --------------------------------------------------------------------------
# Spec paths and digests
# --------------------------------------------------------------------------
def get_path(spec: dict, dotted: str) -> Any:
    node: Any = spec
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def copy_path(source: dict, target: dict, dotted: str) -> None:
    """Give `target` what `source` holds at a path, or nothing there when `source` has nothing. A section that isn't an
    object holds no fields, so nothing is copied into or out of it."""
    *parents, last = dotted.split(".")
    for part in parents:
        source, target = source.get(part), target.setdefault(part, {})
        if not isinstance(target, dict):
            return
        source = source if isinstance(source, dict) else {}
    if last in source:
        target[last] = copy.deepcopy(source[last])
    else:
        target.pop(last, None)


def _strip(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _strip(v) for k, v in value.items() if k not in IGNORED_KEYS}
    if isinstance(value, list):
        return [_strip(v) for v in value]
    return value


def digest(spec: dict, project: Path, paths: tuple[str, ...]) -> str:
    """A hash of what the stage depends on. Equal digests mean nothing it reads changed."""
    h = hashlib.sha256()
    for p in paths:
        if p.startswith("file:"):
            f = project / p[5:]
            data = f.read_bytes() if f.exists() else b"<missing>"
        else:
            data = json.dumps(_strip(get_path(spec, p)), sort_keys=True).encode()
        h.update(p.encode() + b"\0" + data + b"\0")
    return h.hexdigest()[:16]


def changed_paths(before: Any, after: Any, prefix: str = "") -> list[str]:
    """Dotted paths that differ between two specs. Lists are compared whole."""
    if isinstance(before, dict) and isinstance(after, dict):
        out: list[str] = []
        for key in sorted(set(before) | set(after)):
            if key in IGNORED_KEYS:
                continue
            path = f"{prefix}.{key}" if prefix else key
            b, a = before.get(key), after.get(key)
            if key not in before and isinstance(a, dict):
                b = {}  # a new section: judge its fields one by one
            elif key not in after and isinstance(b, dict):
                a = {}
            elif key not in before or key not in after:
                out.append(path)
                continue
            out += changed_paths(b, a, path)
        return out
    return [] if before == after else [prefix or "(root)"]


def covered_by(path: str, allowed: tuple[str, ...] | list[str]) -> bool:
    """True when `path` is one of `allowed` or inside one of them."""
    return any(path == a or path.startswith(a + ".") for a in allowed)


def owner_of(field_path: str) -> str | None:
    """The stage that writes a field: where a change request for it goes."""
    best: tuple[int, str] | None = None
    for s in STAGES:
        for w in s.writes:
            if w != "assumptions" and (covered_by(field_path, [w]) or covered_by(w, [field_path])):
                if best is None or len(w) > best[0]:
                    best = (len(w), s.id)
    return best[1] if best else None
