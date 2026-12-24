"""What every calculator gives back: its numbers, its checks against a limit, and proof records.

A number's key carries its unit (`length_mm`, `stress_MPa`), the way a proof's
inputs do (rules/proofs/common.md), so a result can go into spec.proofs as it is.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any

from gates.proofs_complete import MIN_MARGIN

UNITS = {
    "mm": "mm", "mm2": "mm²", "mm4": "mm⁴", "cm": "cm", "um": "µm", "N": "N", "N_mm": "N/mm", "Nm": "N·m",
    "Nmm": "N·mm", "MPa": "MPa", "C": "°C", "C_W": "°C/W", "V": "V", "A": "A", "mA": "mA", "mAh": "mAh", "W": "W",
    "h": "h", "s": "s", "Hz": "Hz", "kHz": "kHz", "rpm": "rpm", "pct": "%", "deg": "°", "ohm": "Ω", "mohm": "mΩ",
    "uH": "µH", "mH": "mH", "uF": "µF", "pF": "pF", "nC": "nC", "m3_h": "m³/h", "m_s": "m/s", "oz": "oz",
}
_ID = re.compile(r"^(P-[A-Z]+-)(\d+)$")


def split_unit(key: str) -> tuple[str, str]:
    """'inner_hole_mm' -> ('inner_hole', 'mm'); a key without a unit keeps its whole name."""
    parts = key.split("_")
    for n in (2, 1):
        if len(parts) > n and "_".join(parts[-n:]) in UNITS:
            return "_".join(parts[:-n]), "_".join(parts[-n:])
    return key, ""


def fmt(value: Any, key: str = "") -> str:
    """A number as a person writes it, with the unit its key names."""
    unit = UNITS.get(split_unit(key)[1], "") if key else ""
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, (list, tuple)):
        return f"{' to '.join(fmt(v) for v in value)} {unit}".strip()
    if isinstance(value, (int, float)):
        if math.isinf(value):
            return "no limit"
        if value == 0 or float(value).is_integer() and abs(value) < 1e4:
            text = f"{value:g}"
        elif abs(value) >= 1000:
            text = f"{value:,.0f}"
        else:
            text = f"{value:.{4 if unit == 'mm' else 3}g}"  # a fit is told by its last hundredths
        return f"{text}{'' if unit in ('%', '°') else ' '}{unit}".strip()
    return f"{value} {unit}".strip()


@dataclass(frozen=True)
class Check:
    """One value against its limit. `need` is the least margin PROOF-2 allows for its kind of proof."""
    key: str             # what is judged, with its unit: engaged_mm
    what: str            # the same in words: "thread engaged"
    value: float
    limit: float
    rule: str
    at_least: bool       # True: the value must reach the limit. False: it must stay under it
    kind: str = "requirement"
    need: float | None = None
    claim: str = ""      # a sentence a builder can read (PROOF-10)
    fix: str = ""        # what to change when it fails
    test: str = ""       # the bench test a high-risk proof needs (PROOF-8)
    ratio: float | None = None  # the margin, when it isn't value / limit (a junction temperature's)

    @property
    def required(self) -> float:
        return max(self.need or 0.0, MIN_MARGIN[self.kind])

    @property
    def margin(self) -> float:
        if self.ratio is not None:
            return self.ratio
        good, bad = (self.value, self.limit) if self.at_least else (self.limit, self.value)
        if bad <= 0 or good < 0:
            return math.inf if good >= bad else 0.0
        return good / bad

    @property
    def ok(self) -> bool:
        return self.margin >= self.required - 1e-9

    def line(self) -> str:
        word = "at least" if self.at_least else "at most"
        need = f", needs {self.required:g}" if self.required != 1 else ""
        margin = "" if math.isinf(self.margin) else f" (margin {math.floor(self.margin * 100 + 1e-6) / 100:.2f}{need})"
        text = (f"{'OK' if self.ok else 'FAILED':<7} {self.rule:<8} {self.what}: {fmt(self.value, self.key)}, "
                f"{word} {fmt(self.limit, self.key)}{margin}")
        return text if self.ok or not self.fix else f"{text}\n{'':<18}-> {self.fix}"


@dataclass
class Result:
    name: str
    basis: str                      # the formula and its source, for a proof (PROOF-4)
    discipline: str = "mechanical"
    answer: str = ""                # the one line to read first
    inputs: dict[str, Any] = field(default_factory=dict)
    numbers: dict[str, Any] = field(default_factory=dict)
    labels: dict[str, str] = field(default_factory=dict)
    checks: list[Check] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def number(self, key: str, value: Any, label: str) -> Any:
        self.numbers[key] = value
        self.labels[key] = label
        return value

    def check(self, key: str, what: str, value: float, limit: float, rule: str, at_least: bool, **more: Any) -> Check:
        self.checks.append(Check(key, what, value, limit, rule, at_least, **more))
        return self.checks[-1]

    def note(self, text: str) -> None:
        self.notes.append(text)

    def value(self, key: str) -> Any:
        if key in self.numbers:
            return self.numbers[key]
        for c in self.checks:
            if c.key == key:
                return c.value
        raise KeyError(f"{self.name} has no {key}; it has {', '.join([*self.numbers, *(c.key for c in self.checks)])}")

    @property
    def ok(self) -> bool:
        return all(c.ok for c in self.checks)

    def rules(self) -> list[str]:
        return list(dict.fromkeys(c.rule for c in self.checks))

    def to_dict(self) -> dict[str, Any]:
        def plain(v: Any) -> Any:
            if isinstance(v, float):
                return None if math.isinf(v) else round(v, 6)
            return [plain(x) for x in v] if isinstance(v, (list, tuple)) else v

        return {
            "calculator": self.name, "ok": self.ok, "answer": self.answer,
            "inputs": {k: plain(v) for k, v in self.inputs.items()},
            "numbers": {k: plain(v) for k, v in self.numbers.items()},
            "checks": [{"key": c.key, "what": c.what, "value": plain(c.value), "limit": plain(c.limit), "rule": c.rule,
                        "sense": "at least" if c.at_least else "at most", "kind": c.kind, "margin": plain(c.margin),
                        "required_margin": c.required, "ok": c.ok, "fix": "" if c.ok else c.fix} for c in self.checks],
            "notes": self.notes, "basis": self.basis,
        }

    def render(self) -> str:
        out = [f"{self.name}: {self.answer}" if self.answer else self.name]
        width = max((len(v) for v in self.labels.values()), default=0)
        out += [f"  {self.labels[k]:<{width}}  {fmt(v, k)}" for k, v in self.numbers.items()]
        out += [f"  {line}" for c in self.checks for line in c.line().splitlines()]
        out += [f"  note: {n}" for n in self.notes]
        out.append(f"  basis: {self.basis}")
        return "\n".join(out)

    def proofs(self, first_id: str, decision: str, test: str = "") -> list[dict[str, Any]]:
        """One spec.proofs record per check, numbered on from `first_id` (PROOF-1 to PROOF-10)."""
        m = _ID.match(first_id)
        if not m:
            raise ValueError(f"{first_id!r} isn't a proof id: use P-MECH-3 or P-ELEC-1")
        out = []
        for i, c in enumerate(self.checks):
            stem, unit = split_unit(c.key)
            bound = f"{stem}_{'min' if c.at_least else 'max'}" + (f"_{unit}" if unit else "")
            record = {
                "id": f"{m.group(1)}{int(m.group(2)) + i}",
                "claim": c.claim or f"{c.what[:1].upper()}{c.what[1:]} is {fmt(c.value, c.key)}, "
                                    f"{'at least' if c.at_least else 'at most'} {fmt(c.limit, c.key)} is needed",
                "decision": decision, "discipline": "thermal" if c.kind == "junction_temp" else self.discipline,
                "method": "hand_calc", "kind": c.kind,
                "basis": self.basis if f"({c.rule})" in self.basis else f"{self.basis} ({c.rule})",
                "inputs": {k: v for k, v in self.inputs.items() if v is not None},
                "result": {c.key: _short(c.value)},
                "limit": {bound: _short(c.limit), "source": c.rule},
                "margin": _short(min(c.margin, 1000.0), down=True), "required_margin": c.required,
            }
            if c.test or test:
                record["test"] = test or c.test
            out.append(record)
        return out


def _short(value: float, down: bool = False) -> float:
    """Four figures for a record. A margin is rounded down, so it never passes by rounding."""
    if value == 0 or math.isinf(value):
        return 0.0 if value == 0 else 1000.0
    if down:
        return math.floor(value * 1000 + 1e-6) / 1000
    return float(f"{value:.4g}")
