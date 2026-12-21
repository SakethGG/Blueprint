"""Stage 5 gate (custom PCB): the board matches spec.interfaces.

Reads the .kicad_pcb and compares it with the contract the mechanical design
was built on (PCB-6):
  - the Edge.Cuts outline's width and height (rect outlines)
  - every mounting hole: position and drill
  - every connector: on its edge, at its position along that edge

Spec coordinates are millimetres from the outline's bottom-left corner, +x
right, +y up (the CAD convention). A connector's pos_mm runs along its edge:
from the bottom for the left and right edges, from the left for the top and
bottom edges. Tolerance is 0.1 mm unless --tol says otherwise.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

from gates.common import GateResult, SpecError, main
from gates.kicad import read_board

NAME = "board_interfaces"
DEFAULT_TOL_MM = 0.1


def find_board(project: Path) -> Path | None:
    for pattern in ("pcb/kicad/*.kicad_pcb", "pcb/*.kicad_pcb", "*.kicad_pcb"):
        found = sorted(project.glob(pattern))
        if found:
            return found[0]
    return None


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    tol = getattr(args, "tol", None) or DEFAULT_TOL_MM
    path = Path(args.pcb) if getattr(args, "pcb", None) else find_board(project)
    if path is None or not path.exists():
        r.error("PCB-6", f"no board found{f' at {path}' if path else ' under pcb/kicad/'}")
        return r
    try:
        board = read_board(path)
    except (ValueError, OSError) as e:
        raise SpecError(f"cannot read board {path}: {e}") from e

    iface = spec.get("interfaces") or {}
    bbox = board.outline_bbox()
    if bbox is None:
        r.error("PCB-6", "the board has no Edge.Cuts outline")
        return r
    minx, miny, maxx, maxy = bbox
    w, h = maxx - minx, maxy - miny

    def to_spec(x: float, y: float) -> tuple[float, float]:
        return x - minx, maxy - y

    # ---- outline -------------------------------------------------------------
    outline = iface.get("board_outline_mm") or {}
    if outline.get("shape", "rect") != "rect":
        r.unverified("PCB-6", f"outline shape {outline.get('shape')!r}: only rect outlines are compared", "board_outline_mm")
    elif not isinstance(outline.get("w"), (int, float)) or not isinstance(outline.get("h"), (int, float)):
        r.error("PCB-6", "board_outline_mm has no w and h", "board_outline_mm")
    else:
        r.checked += 1
        for label, got, want in (("width", w, outline["w"]), ("height", h, outline["h"])):
            if abs(got - want) > tol:
                r.error("PCB-6", f"board {label} is {got:.2f} mm, the spec says {want:g} mm", "board_outline_mm")

    # ---- mounting holes --------------------------------------------------------
    holes = []
    for fp in board.footprints:
        mounting = fp.lib_id.split(":")[0].lower().startswith("mountinghole")
        for pad in fp.pads:
            if pad.drill and (mounting or pad.kind == "np_thru_hole"):
                holes.append((*to_spec(pad.x, pad.y), pad.drill, fp.ref or fp.lib_id))
    matched: set[int] = set()
    for i, sh in enumerate(iface.get("mounting_holes") or []):
        where = f"mounting_holes[{i}] ({sh.get('x')}, {sh.get('y')})"
        r.checked += 1
        best = None
        for j, (hx, hy, d, ref) in enumerate(holes):
            dist = math.dist((hx, hy), (sh.get("x", 0), sh.get("y", 0)))
            if best is None or dist < best[0]:
                best = (dist, j, d, ref, hx, hy)
        if best is None:
            r.error("PCB-6", "the board has no mounting holes", where)
            continue
        dist, j, d, ref, hx, hy = best
        if dist > tol:
            r.error("PCB-6", f"no hole within {tol:g} mm; nearest is {ref} at ({hx:.2f}, {hy:.2f}), {dist:.2f} mm away", where)
            continue
        matched.add(j)
        if isinstance(sh.get("d"), (int, float)) and abs(d - sh["d"]) > tol:
            r.error("PCB-6", f"{ref} drill is {d:g} mm, the spec says {sh['d']:g} mm", where)
    for j, (hx, hy, d, ref) in enumerate(holes):
        if j not in matched:
            r.warn("PCB-6", f"board hole {ref} at ({hx:.2f}, {hy:.2f}) is in no spec mounting hole: the case has no boss for it", "mounting_holes")

    # ---- connectors ------------------------------------------------------------
    by_ref = {fp.ref: fp for fp in board.footprints if fp.ref}
    for c in iface.get("connectors") or []:
        ref = c.get("ref") or "?"
        where = f"connectors {ref}"
        r.checked += 1
        fp = by_ref.get(ref)
        if fp is None:
            r.error("PCB-6", f"connector {ref} is not on the board", where)
            continue
        sx, sy = to_spec(fp.x, fp.y)
        distances = {"left": sx, "right": w - sx, "bottom": sy, "top": h - sy}
        nearest = min(distances, key=distances.get)
        edge = c.get("edge")
        if edge not in distances:
            r.error("PCB-6", f"connector {ref} has unknown edge {edge!r}", where)
            continue
        if nearest != edge:
            r.error("PCB-6", f"{ref} sits nearest the {nearest} edge, the spec says {edge}", where)
        along = sy if edge in ("left", "right") else sx
        if isinstance(c.get("pos_mm"), (int, float)) and abs(along - c["pos_mm"]) > tol:
            r.error("PCB-6", f"{ref} is {along:.2f} mm along the {edge} edge, the spec says {c['pos_mm']:g} mm", where)
    return r


def _args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--pcb", help="KiCad board (default: the first pcb/kicad/*.kicad_pcb)")
    p.add_argument("--tol", type=float, help=f"tolerance in mm (default {DEFAULT_TOL_MM:g})")


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__, _args))
