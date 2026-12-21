"""Stage 4a gate (modules): every module can be bought, and its pinout is published.

For each module in spec.wiring.modules: its listing (url) and pinout source
(pinout_url) must answer, and its recorded stock must cover its quantity
(qty, default 1). Stock comes from the live lookup the stage agent made and
recorded with checked_at; this gate checks the record and the links.

A link that answers 404 or 410 fails. A shop that blocks automated checks
(401, 403, 429, 5xx, timeouts) leaves the module NOT CHECKED: open it by hand.
Requests go only to the URLs in the spec. --offline checks the records only.
"""
from __future__ import annotations

import argparse
import sys
import urllib.error
import urllib.request
from pathlib import Path

from gates.common import GateResult, main

NAME = "module_listings"
USER_AGENT = "Mozilla/5.0 (compatible; Blueprint-gate/0.1)"
TIMEOUT_S = 10


def check_url(url: str, timeout: float = TIMEOUT_S) -> tuple[str, str]:
    """('ok' | 'dead' | 'blocked', detail) for one URL: HEAD, then GET if HEAD is refused."""
    last = ""
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return "ok", f"{resp.status}"
        except urllib.error.HTTPError as e:
            e.close()
            if e.code in (404, 410):
                return "dead", f"HTTP {e.code}"
            last = f"HTTP {e.code}"
            if e.code in (405, 403, 400, 501) and method == "HEAD":
                continue
            return "blocked", last
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            # No answer at all: a dead domain and a machine with no network look
            # the same from here, so this is never judged a failure.
            return "blocked", f"{getattr(e, 'reason', e)}"
    return "blocked", last


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    offline = bool(getattr(args, "offline", False))
    modules = (spec.get("wiring") or {}).get("modules") or []
    if not modules:
        r.error("MOD-2", "spec.wiring.modules is empty")
        return r

    for m in modules:
        mid = m.get("id") or "?"
        where = f"module {mid}"
        r.checked += 1
        qty = m.get("qty", 1)
        stock = m.get("stock")
        if not isinstance(stock, (int, float)):
            r.unverified("ELEC-4", f"{mid}: no stock recorded from a live lookup", where)
        elif stock < qty:
            r.error("ELEC-4", f"{mid}: stock {stock:g} is under the {qty} needed", where)
        elif not m.get("checked_at"):
            r.warn("ELEC-4", f"{mid}: stock has no checked_at date", where)

        for field, rule in (("url", "ELEC-4"), ("pinout_url", "MOD-1")):
            url = m.get(field)
            if not url:
                r.error(rule, f"{mid}: no {field}", where)
                continue
            if offline:
                r.unverified(rule, f"{mid}: {field} not opened (--offline)", where)
                continue
            state, detail = check_url(url)
            if state == "dead":
                r.error(rule, f"{mid}: {field} is dead ({detail}): {url}", where)
            elif state == "blocked":
                r.unverified(rule, f"{mid}: {field} could not be checked automatically ({detail}); open it by hand: {url}", where)
    return r


def _args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--offline", action="store_true", help="check the records only; open no URL")


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__, _args))
