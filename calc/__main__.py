"""Design sums from the command line, with the rule each one checks.

    python -m calc                                          # every calculator
    python -m calc screw --size M3 --grip 2.5 --into heat_set_insert
    python -m calc ldo --help                               # its inputs and an example
    python -m calc bearing ... --proof P-MECH-3 --decision "mechanical.bearings#arm"

Units are in each flag's name, and a flag may be shortened (--grip for
--grip-mm). Exit codes: 0 every check holds, 1 one doesn't, 2 a usage error.
--proof prints records for spec.proofs.<stage>, and only for a design that
passes: when a check fails, change the design (PROOF-2).
"""
from __future__ import annotations

import argparse
import json
import sys

from calc.calculators import REGISTRY, Calculator
from calc.core import Result


def listing() -> str:
    width = max(map(len, REGISTRY))
    by_skill: dict[str, list[Calculator]] = {}
    for c in REGISTRY.values():
        by_skill.setdefault(c.skill, []).append(c)
    out = [__doc__.split("\n\n")[0], "", "    python -m calc <name> --help      its inputs and an example", ""]
    for skill, calcs in by_skill.items():
        out.append(f"skills/{skill}")
        out += [f"  {c.name:<{width}}  {c.summary}" for c in calcs]
    return "\n".join(out)


def parser_for(calc: Calculator) -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog=f"python -m calc {calc.name}", description=calc.summary + ".",
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog=f"example:\n  python -m calc {calc.name} {calc.example}\n\n"
                                        f"read more: skills/{calc.skill}/SKILL.md")
    calc.add_args(ap)
    out = ap.add_argument_group("output")
    out.add_argument("--json", action="store_true", help="print the result as JSON")
    out.add_argument("--proof", metavar="ID",
                     help="print spec.proofs records, numbered from this id, the spec's next free one (P-MECH-3)")
    out.add_argument("--decision", metavar="PATH", default="", help="the spec path the proof backs: mechanical.joints#lid")
    out.add_argument("--test", metavar="TEXT", default="", help="the bench test that will confirm it (PROOF-8)")
    return ap


def show(calc: Calculator, result: Result) -> str:
    rules = ", ".join(result.rules()) or "none checked"
    failed = sum(not c.ok for c in result.checks)
    total = f"{len(result.checks)} check{'' if len(result.checks) == 1 else 's'}"
    verdict = f"FAILED ({failed} of {total})" if failed else f"OK ({total})" if result.checks else \
        "nothing to check: give a value to check it against"
    return f"{result.render()}\nRules: {rules} (skills/{calc.skill}/SKILL.md)\n{verdict}"


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("--list", "-l"):
        print(listing())
        return 0
    if argv[0] in ("--help", "-h"):
        print(__doc__.strip() + "\n\n" + listing().split("\n\n", 2)[2])
        return 0
    calc = REGISTRY.get(argv[0])
    if calc is None:
        print(f"calc: no calculator {argv[0]!r}; there are: {', '.join(REGISTRY)}", file=sys.stderr)
        return 2
    # --grip_mm is how the number is written in a result, so take it as a flag too
    flags = [a if not a.startswith("--") else "=".join([a.split("=", 1)[0].replace("_", "-"), *a.split("=", 1)[1:]])
             for a in argv[1:]]
    values = vars(parser_for(calc).parse_args(flags))
    as_json, first_id, decision, test = (values.pop(k) for k in ("json", "proof", "decision", "test"))
    try:
        result = calc.fn(**values)
        if first_id:
            if not result.ok:
                print(show(calc, result), file=sys.stderr)
                print("calc: no proof for a check that fails: change the design, then run it again", file=sys.stderr)
                return 1
            if not result.checks:
                raise ValueError("nothing was checked, so there's nothing to prove: give the value to check")
            if not decision:
                print("calc: no --decision, so the records say \"mechanical\" or \"electronics\": name the exact choice "
                      "they back", file=sys.stderr)
            default = "mechanical" if first_id.startswith("P-MECH") else "electronics"
            print(json.dumps(result.proofs(first_id, decision or default, test), indent=2, ensure_ascii=False))
            return 0
    except ValueError as e:
        print(f"calc {calc.name}: {e}", file=sys.stderr)
        return 2
    print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False) if as_json else show(calc, result))
    return 0 if result.ok else 1


if __name__ == "__main__":
    sys.exit(main())
