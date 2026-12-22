"""Run text-to-cad's `cad` for the mechanical gates.

The gates build each part script with `cad run`, read the model ids and
bounds it prints, and judge the parts with `cad model dfm --json`. They need
`cad` installed and its server running (`cad server start`); without them the
gates are NOT CHECKED, never passed.

`cad` is found on PATH, in ~/.local/bin (where `uv tool install cad` puts it),
or at $CAD_BIN.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

BUILD_TIMEOUT = 1800
HEADER = re.compile(r"^(?:built|took) (\S+?)::(\w+)\b")
BOUNDS = re.compile(r"bounds ([\d.]+) × ([\d.]+) × ([\d.]+) mm")
MODEL_ID = re.compile(r"^\s+id: ([0-9a-f-]{36})\s*$")

MATERIALS = [("alumin", "aluminum"), ("stainless", "stainless"), ("steel", "steel"), ("brass", "brass"),
             ("copper", "copper"), ("titan", "titanium"), ("petg", "petg"), ("pla", "pla"), ("abs", "abs"),
             ("asa", "asa"), ("tpu", "tpu"), ("nylon", "nylon"), ("pa", "nylon"), ("pc", "pc"), ("pom", "pom"),
             ("delrin", "pom")]


class CadUnavailable(Exception):
    """cad is not installed or its server is not running."""


@dataclass
class Build:
    exit: int
    output: str
    models: dict[str, str] = field(default_factory=dict)                       # function -> document id
    bounds: dict[str, tuple[float, float, float]] = field(default_factory=dict)  # function -> (x, y, z) mm

    def model_for(self, name: str) -> str | None:
        if name in self.models:
            return self.models[name]
        return next(iter(self.models.values())) if len(self.models) == 1 else None

    def bounds_for(self, name: str) -> tuple[float, float, float] | None:
        if name in self.bounds:
            return self.bounds[name]
        return next(iter(self.bounds.values())) if len(self.bounds) == 1 else None


def cad_bin() -> str:
    for c in (os.environ.get("CAD_BIN"), shutil.which("cad"), str(Path.home() / ".local" / "bin" / "cad")):
        if c and Path(c).exists():
            return c
    raise CadUnavailable("text-to-cad's `cad` is not installed: `uv tool install cad` "
                         "(integrations/text-to-cad/README.md)")


def _run(args: list[str], cwd: Path, timeout: int = BUILD_TIMEOUT) -> subprocess.CompletedProcess:
    proc = subprocess.run([cad_bin(), *args], cwd=cwd, capture_output=True, text=True, timeout=timeout)
    text = proc.stdout + proc.stderr
    if "server is not running" in text:
        raise CadUnavailable("the cad server is not running: `cad server start`")
    return proc


def parse_build(output: str) -> tuple[dict[str, str], dict[str, tuple[float, float, float]]]:
    models, bounds, current = {}, {}, None
    for line in output.splitlines():
        m = HEADER.match(line)
        if m:
            current = m.group(2)
            continue
        if current:
            b = BOUNDS.search(line)
            if b and current not in bounds:
                bounds[current] = tuple(float(v) for v in b.groups())
            i = MODEL_ID.match(line)
            if i and current not in models:
                models[current] = i.group(1)
    return models, bounds


def build(script: str, project: Path) -> Build:
    proc = _run(["run", script], project)
    out = proc.stdout + proc.stderr
    models, bounds = parse_build(out)
    return Build(proc.returncode, out, models, bounds)


def material_name(material: str | None) -> str | None:
    """'PLA' -> 'pla', 'Aluminium 6061-T6' -> 'aluminum'; None when it can't tell."""
    low = (material or "").lower()
    for key, name in MATERIALS:
        if re.search(rf"\b{key}", low):
            return name
    return None


def dfm(model_id: str, project: Path, args: list[str]) -> tuple[int, dict]:
    """(exit code, parsed --json result) of `cad model dfm`."""
    proc = _run(["model", "dfm", model_id, *args, "--json"], project)
    line = next((ln for ln in reversed(proc.stdout.splitlines()) if ln.strip().startswith("{")), "")
    try:
        result = json.loads(line) if line else {}
    except json.JSONDecodeError:
        result = {}
    if not result:
        result = {"status": "usage" if proc.returncode == 2 else "not_checked",
                  "error": (proc.stderr or proc.stdout).strip()[-1500:]}
    return proc.returncode, result


def save_log(project: Path, name: str, text: str) -> str:
    log = project / "logs" / name
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(text)
    return str(log.relative_to(project))
