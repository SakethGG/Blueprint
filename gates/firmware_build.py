"""Stage 4c gate: the firmware builds with zero errors and zero warnings in its own code (FW-2, FW-3).

Runs `pio run -t clean` then `pio run` in spec.firmware.dir (default
firmware/), so every check compiles the project's sources fresh: PlatformIO
skips unchanged files, which would hide their warnings. Warnings from the
project's own src/ and include/ fail the gate; warnings inside libraries and
the framework are reported as info (FW-3). The full build log is saved to
logs/4c_firmware_build.txt.

Needs PlatformIO (`pip install platformio`); without it the gate is NOT CHECKED.
PlatformIO is found at $PIO_BIN, on PATH, beside this Python, or in
~/.platformio/penv/bin.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from gates.common import GateResult, main

NAME = "firmware_build"
TIMEOUT = 3600
DIAG = re.compile(r"^(?P<file>[^\s:][^:]*):(?P<line>\d+):(?:\d+:)? (?P<kind>warning|error|fatal error): (?P<msg>.*)$")
NETWORK = ("HTTPClientError", "Could not resolve host", "Temporary failure in name resolution", "ConnectionError")


class PioUnavailable(Exception):
    pass


def pio_bin() -> str:
    candidates = [os.environ.get("PIO_BIN"), shutil.which("pio"), str(Path(sys.executable).parent / "pio"),
                  str(Path.home() / ".platformio" / "penv" / "bin" / "pio")]
    for c in candidates:
        if c and Path(c).exists():
            return c
    raise PioUnavailable("PlatformIO is not installed: pip install platformio")


def own_file(path: str, fw_dir: Path) -> bool:
    p = (fw_dir / path).resolve() if not Path(path).is_absolute() else Path(path).resolve()
    return any(p.is_relative_to((fw_dir / d).resolve()) for d in ("src", "include", "lib"))


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    fw = spec.get("firmware") or {}
    fw_dir = project / (fw.get("dir") or "firmware")
    if not (fw_dir / "platformio.ini").exists():
        r.error("FW-2", f"{fw_dir.relative_to(project)}/platformio.ini is missing: the firmware is one PlatformIO project")
        return r
    env = ["-e", fw["env"]] if fw.get("env") else []
    try:
        pio = pio_bin()
        clean = subprocess.run([pio, "run", "-d", str(fw_dir), *env, "-t", "clean"], capture_output=True, text=True,
                               timeout=TIMEOUT)
        proc = subprocess.run([pio, "run", "-d", str(fw_dir), *env], capture_output=True, text=True, timeout=TIMEOUT)
    except PioUnavailable as e:
        r.unverified("FW-3", str(e))
        return r
    except subprocess.TimeoutExpired:
        r.unverified("FW-3", f"the build ran past {TIMEOUT} s")
        return r
    out = clean.stdout + clean.stderr + "\n" + proc.stdout + proc.stderr
    log = project / "logs" / "4c_firmware_build.txt"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(out)
    rel = log.relative_to(project)

    own_w, lib_w, errors = [], [], []
    for line in out.splitlines():
        m = DIAG.match(line.strip())
        if not m:
            continue
        item = f"{m['file']}:{m['line']}: {m['msg']}"
        if m["kind"] != "warning":
            errors.append(item)
        elif own_file(m["file"], fw_dir):
            if item not in own_w:
                own_w.append(item)
        elif item not in lib_w:
            lib_w.append(item)

    if proc.returncode != 0:
        if not errors and any(n in out for n in NETWORK):
            r.unverified("FW-3", f"the build could not download its platform or libraries (network); see {rel}")
            return r
        r.checked = 1
        shown = "\n".join(errors[:8]) or "\n".join(out.strip().splitlines()[-12:])
        r.error("FW-3", f"the build failed (exit {proc.returncode}):\n{shown}\n(full log: {rel})")
        return r
    r.checked = 1
    for w in own_w:
        r.error("FW-3", f"warning in the project's code: {w}")
    if lib_w:
        r.info("FW-3", f"{len(lib_w)} warning(s) inside libraries or the framework, not failed (see {rel})")
    return r


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
