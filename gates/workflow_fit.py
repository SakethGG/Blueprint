"""Stage 1 and 2 gate: the workflow is one the builder can actually build (R5).

  fdm parts need a printer, or a print service (user_capabilities.print_service)
  cnc parts need a machining service (cnc_service)
  a custom PCB without SMD soldering needs factory assembly (factory_assembly, or pcb.assembly)
  modules without soldering need pre-soldered headers (MOD-10): a note for 4a
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gates.common import GateResult, main, part_process, workflow

NAME = "workflow_fit"


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    caps = (spec.get("requirements") or {}).get("user_capabilities") or {}
    wf = workflow(spec)
    processes = {wf["mechanical_process"]} | {part_process(spec, p) for p in (spec.get("mechanical") or {}).get("parts") or []}
    r.checked += 1
    if "fdm" in processes and not (caps.get("fdm_printer") or caps.get("print_service")):
        r.error("R5", "the design is 3D printed, but the builder has no printer and no print service: record a "
                      "print service, or choose CNC", "requirements.user_capabilities")
    if "cnc" in processes and not caps.get("cnc_service"):
        r.error("R5", "the design has CNC parts, but the builder has no machining service: choose FDM, or record "
                      "a service (cnc_service)", "requirements.user_capabilities")
    if wf["electronics_mode"] == "custom_pcb" and not (caps.get("smd_soldering") or caps.get("factory_assembly")):
        assembly = ((spec.get("pcb") or {}).get("assembly") or "none").lower()
        if assembly in ("", "none"):
            r.error("R5", "a custom PCB for a builder who can't solder SMD needs factory assembly: record it "
                          "(user_capabilities.factory_assembly, or pcb.assembly e.g. JLCPCB economic), or choose modules", "pcb.assembly")
    if wf["electronics_mode"] == "modules" and not caps.get("soldering"):
        r.info("MOD-10", "the builder can't solder: stage 4a must choose modules with pre-soldered headers")
    return r


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
