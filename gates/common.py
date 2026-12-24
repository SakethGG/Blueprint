"""Shared pieces of every Blueprint gate.

A gate reads design_spec.json (and, for some, files the stage produced), judges
it, and returns findings. Exit codes follow text-to-cad's checks so every gate
in the pipeline reads the same way:

    0  PASSED       nothing failed and everything was judged
    1  FAILED       at least one error
    2  usage error  bad arguments or an unreadable spec
    3  NOT CHECKED  something could not be judged; never a pass (R14)

A gate that judged nothing at all is NOT CHECKED, not PASSED.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable

PASS, FAIL, USAGE, UNDECIDED = 0, 1, 2, 3
VERDICT = {PASS: "PASSED", FAIL: "FAILED", USAGE: "USAGE ERROR", UNDECIDED: "NOT CHECKED"}

MECH_PROCESSES = ("fdm", "cnc")
ELEC_MODES = ("custom_pcb", "modules")
DEFAULT_WORKFLOW = {"mechanical_process": "fdm", "electronics_mode": "modules"}
DOMAINS = ("general", "multirotor")

LOGIC_KINDS = ("io", "input", "output", "analog_in")
POWER_KINDS = ("power_in", "power_out")
PIN_KINDS = LOGIC_KINDS + POWER_KINDS + ("gnd",)

LITHIUM = r"\blithium\b|\bli-?ion\b|\bli-?po\b|\blipo\b|\b18650\b|\b14500\b|\bli-?polymer\b"  # R10


class SpecError(Exception):
    """The spec cannot be read or is missing something the gate needs to start."""


# --------------------------------------------------------------------------
# Results
# --------------------------------------------------------------------------
@dataclass
class Finding:
    severity: str  # "error", "warning", "unverified" or "info"
    rule: str      # the rule the finding comes from, e.g. "ELEC-3"
    message: str
    where: str = ""


@dataclass
class GateResult:
    gate: str
    findings: list[Finding] = field(default_factory=list)
    checked: int = 0  # items judged; zero means nothing was proven

    def error(self, rule: str, message: str, where: str = "") -> None:
        self.findings.append(Finding("error", rule, message, where))

    def warn(self, rule: str, message: str, where: str = "") -> None:
        self.findings.append(Finding("warning", rule, message, where))

    def unverified(self, rule: str, message: str, where: str = "") -> None:
        self.findings.append(Finding("unverified", rule, message, where))

    def info(self, rule: str, message: str, where: str = "") -> None:
        self.findings.append(Finding("info", rule, message, where))

    def count(self, severity: str) -> int:
        return sum(1 for f in self.findings if f.severity == severity)

    @property
    def status(self) -> int:
        if self.count("error"):
            return FAIL
        if self.count("unverified") or self.checked == 0:
            return UNDECIDED
        return PASS

    @property
    def verdict(self) -> str:
        return VERDICT[self.status]

    def to_dict(self) -> dict[str, Any]:
        return {
            "gate": self.gate,
            "status": self.status,
            "verdict": self.verdict,
            "checked": self.checked,
            "errors": self.count("error"),
            "warnings": self.count("warning"),
            "unverified": self.count("unverified"),
            "findings": [asdict(f) for f in self.findings],
        }

    def render(self) -> str:
        order = {"error": 0, "unverified": 1, "warning": 2, "info": 3}
        lines = [f"gate {self.gate}: {self.checked} item(s) judged"]
        for f in sorted(self.findings, key=lambda f: order.get(f.severity, 9)):
            where = f" [{f.where}]" if f.where else ""
            lines.append(f"  {f.severity.upper():<10} {f.rule:<8} {f.message}{where}")
        summary = f"{self.count('error')} error(s), {self.count('warning')} warning(s), {self.count('unverified')} not judged"
        if self.status == UNDECIDED and self.checked == 0 and not self.count("unverified"):
            summary += "; nothing to judge"
        lines.append(f"{self.verdict} ({summary})")
        return "\n".join(lines)


# --------------------------------------------------------------------------
# Spec access
# --------------------------------------------------------------------------
def load_spec(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    try:
        data = json.loads(p.read_text())
    except FileNotFoundError as e:
        raise SpecError(f"spec not found: {p}") from e
    except json.JSONDecodeError as e:
        raise SpecError(f"spec is not valid JSON: {p}: {e}") from e
    if not isinstance(data, dict):
        raise SpecError("spec must be a JSON object")
    return data


def project_dir_for(spec_path: str | Path) -> Path:
    """The project root: the spec lives in <project>/design/design_spec.json."""
    p = Path(spec_path).resolve().parent
    return p.parent if p.name == "design" else p


def number(record: dict, key: str) -> float | None:
    """A record's field as a float; None when it's missing or isn't a number."""
    value = record.get(key)
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def absent(record: dict, *keys: str) -> list[str]:
    """Which of these numbers a record doesn't give."""
    return [k for k in keys if number(record, k) is None]


def peak_mA(load: Any) -> float | None:
    """A load's peak in the power budget: a plain number, or {"peak": mA, "avg": mA}."""
    if isinstance(load, (int, float)):
        return float(load)
    return number(load, "peak") if isinstance(load, dict) else None


def total_peak_mA(rail: dict) -> float | None:
    """Every load on a rail at its peak at once. None when a load has no number."""
    peaks = [peak_mA(v) for v in (rail.get("loads_mA") or {}).values()]
    return None if not peaks or None in peaks else sum(peaks)


def workflow(spec: dict) -> dict[str, str]:
    wf = dict(DEFAULT_WORKFLOW)
    wf.update((spec.get("meta") or {}).get("workflow") or {})
    return wf


def domain(spec: dict) -> str:
    """The kind of device (meta.domain): 'general' unless intake chose one, such as 'multirotor'."""
    return ((spec.get("meta") or {}).get("domain") or "general").lower()


def part_process(spec: dict, part: dict) -> str:
    return (part.get("process") or workflow(spec)["mechanical_process"]).lower()


def mcu_module_id(spec: dict) -> str | None:
    """The module that holds the MCU: interfaces.mcu.module, else a module with role 'mcu'."""
    mcu = (spec.get("interfaces") or {}).get("mcu") or {}
    if mcu.get("module"):
        return mcu["module"]
    for m in (spec.get("wiring") or {}).get("modules") or []:
        if m.get("role") == "mcu":
            return m.get("id")
    return None


def pin_map(spec: dict) -> dict[str, dict[str, Any]]:
    """pin_map entries as {signal: {"pin": str, "dir": str|None}}.

    An entry is either "GPIO5" or {"pin": "GPIO5", "dir": "out"}; dir is
    "in", "out" or "io".
    """
    out: dict[str, dict[str, Any]] = {}
    for signal, value in ((spec.get("interfaces") or {}).get("pin_map") or {}).items():
        if isinstance(value, str):
            out[signal] = {"pin": value, "dir": None}
        elif isinstance(value, dict):
            out[signal] = {"pin": value.get("pin", ""), "dir": value.get("dir")}
        else:
            out[signal] = {"pin": "", "dir": None}
    return out


def qualify(pin: str, default_module: str | None) -> str:
    """'GPIO5' -> 'mcu:GPIO5' using the MCU module; 'led:DIN' stays as it is."""
    if ":" in pin or not default_module:
        return pin
    return f"{default_module}:{pin}"


class ModulePins:
    """Every pin of every module in spec.wiring.modules, addressed as 'module:pin'."""

    def __init__(self, spec: dict):
        self.modules: dict[str, dict] = {}
        self.pins: dict[str, dict] = {}
        self.duplicates: list[str] = []
        for m in (spec.get("wiring") or {}).get("modules") or []:
            mid = m.get("id", "")
            if mid in self.modules:
                self.duplicates.append(mid)
            self.modules[mid] = m
            for pin in m.get("pins") or []:
                key = f"{mid}:{pin.get('name', '')}"
                if key in self.pins:
                    self.duplicates.append(key)
                self.pins[key] = {**pin, "module": mid}

    def get(self, ref: str) -> dict | None:
        return self.pins.get(ref)

    def supply_range(self, ref: str) -> tuple[float, float] | None:
        pin = self.pins.get(ref)
        if not pin:
            return None
        rng = pin.get("v_range") or (self.modules.get(pin["module"]) or {}).get("supply_v")
        if rng and len(rng) == 2 and all(isinstance(v, (int, float)) for v in rng) and rng[1] > 0:
            return float(rng[0]), float(rng[1])
        if isinstance(pin.get("v"), (int, float)):
            return float(pin["v"]), float(pin["v"])
        return None


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------
GateFn = Callable[[dict, Path, argparse.Namespace], GateResult]


def misshapen(spec: dict) -> str:
    """What the schema says is wrong with a spec a gate couldn't read, or "" when its shape is right."""
    from gates.schema import validate          # imported here: spec_schema is a gate, so it imports this module
    from gates.spec_schema import load_schema
    faults = validate(spec, load_schema())
    if not faults:
        return ""
    first = "; ".join(f"{where}: {message}" for where, message in faults[:3])
    more = f"; and {len(faults) - 3} more" if len(faults) > 3 else ""
    return f"a field of the spec has the wrong shape, so it can't be read. {first}{more}"


def reading(spec: dict, work: Callable[[], Any]) -> Any:
    """Do work that reads the spec. A field of the wrong shape becomes a SpecError that names it, not a traceback."""
    try:
        return work()
    except (AttributeError, IndexError, KeyError, TypeError, ValueError) as e:
        fault = misshapen(spec)
        if not fault:
            raise  # the spec is fine, so the code has a bug: show where
        raise SpecError(fault) from e


def main(gate_fn: GateFn, name: str, doc: str, add_args: Callable[[argparse.ArgumentParser], None] | None = None,
         argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog=f"python -m gates.{name}", description=doc)
    parser.add_argument("--spec", required=True, help="path to design_spec.json")
    parser.add_argument("--project", help="project root (default: the folder above design/)")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    if add_args:
        add_args(parser)
    args = parser.parse_args(argv)
    try:
        spec = load_spec(args.spec)
        project = Path(args.project).resolve() if args.project else project_dir_for(args.spec)
        result = reading(spec, lambda: gate_fn(spec, project, args))
    except SpecError as e:
        if args.json:
            print(json.dumps({"gate": name, "status": USAGE, "verdict": VERDICT[USAGE], "error": str(e)}))
        else:
            print(f"gate {name}: {e}\n{VERDICT[USAGE]}", file=sys.stderr)
        return USAGE
    print(json.dumps(result.to_dict(), indent=2) if args.json else result.render())
    return result.status
