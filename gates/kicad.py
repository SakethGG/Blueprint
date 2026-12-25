"""Read KiCad files without KiCad: an S-expression parser plus readers for
netlists (.net, as XML or S-expressions) and boards (.kicad_pcb, KiCad 6 and later).

Only what the gates need is read; everything else is ignored.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree

Node = list  # an S-expression list: [head, child, child, ...]


# --------------------------------------------------------------------------
# S-expressions
# --------------------------------------------------------------------------
def parse_sexpr(text: str) -> Node:
    tokens = _tokenize(text)
    stack: list[list] = [[]]
    for kind, value in tokens:
        if kind == "(":
            stack.append([])
        elif kind == ")":
            if len(stack) == 1:
                raise ValueError("unbalanced ')'")
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(value)
    if len(stack) != 1:
        raise ValueError("unbalanced '('")
    top = stack[0]
    if len(top) != 1 or not isinstance(top[0], list):
        raise ValueError("expected one top-level expression")
    return top[0]


def _tokenize(text: str):
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c in " \t\r\n":
            i += 1
        elif c in "()":
            yield c, c
            i += 1
        elif c == '"':
            i += 1
            buf = []
            while i < n and text[i] != '"':
                if text[i] == "\\" and i + 1 < n:
                    i += 1
                    buf.append({"n": "\n", "t": "\t"}.get(text[i], text[i]))
                else:
                    buf.append(text[i])
                i += 1
            if i >= n:
                raise ValueError("unterminated string")
            i += 1
            yield "atom", "".join(buf)
        else:
            j = i
            while j < n and text[j] not in ' \t\r\n()"':
                j += 1
            yield "atom", text[i:j]
            i = j


def children(node: Node, head: str) -> list[Node]:
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == head]


def child(node: Node, head: str) -> Node | None:
    found = children(node, head)
    return found[0] if found else None


def value(node: Node, head: str, default: str | None = None) -> str | None:
    c = child(node, head)
    return c[1] if c is not None and len(c) > 1 and isinstance(c[1], str) else default


def _floats(node: Node | None, count: int) -> list[float] | None:
    if node is None:
        return None
    try:
        return [float(x) for x in node[1:1 + count]]
    except (ValueError, TypeError):
        return None


# --------------------------------------------------------------------------
# Netlists
# --------------------------------------------------------------------------
@dataclass
class NetNode:
    ref: str
    pin: str
    pinfunction: str = ""


@dataclass
class Net:
    name: str
    nodes: list[NetNode] = field(default_factory=list)

    @property
    def short_name(self) -> str:
        """'/sheet/I2C_SDA' -> 'I2C_SDA'."""
        return self.name.rsplit("/", 1)[-1]


def read_netlist(path: str | Path) -> list[Net]:
    """The nets of a netlist in either of KiCad's own formats: XML, as export_netlist writes it, or S-expressions."""
    text = Path(path).read_text()
    nets = _xml_nets(text, path) if text.lstrip().startswith("<") else _sexpr_nets(text, path)
    named = [node for net in nets for node in net.nodes if node.pinfunction]
    if named and all(node.pinfunction.endswith(f"_{node.pin}") for node in named):
        for node in named:   # KiCad 10 glues the pin's number onto every name: 'IO21_33' is pin 33, IO21
            node.pinfunction = node.pinfunction.removesuffix(f"_{node.pin}")
    return nets


def _sexpr_nets(text: str, path: str | Path) -> list[Net]:
    root = parse_sexpr(text)
    if root[0] != "export":
        raise ValueError(f"{path}: not a KiCad netlist (top level is {root[0]!r})")
    nets_node = child(root, "nets")
    nets: list[Net] = []
    for n in children(nets_node, "net") if nets_node else []:
        net = Net(value(n, "name", "") or "")
        for nd in children(n, "node"):
            net.nodes.append(NetNode(value(nd, "ref", "") or "", value(nd, "pin", "") or "", value(nd, "pinfunction", "") or ""))
        nets.append(net)
    return nets


def _xml_nets(text: str, path: str | Path) -> list[Net]:
    try:
        root = ElementTree.fromstring(text)
    except ElementTree.ParseError as e:
        raise ValueError(f"{path}: broken XML ({e})") from e
    if root.tag != "export":
        raise ValueError(f"{path}: not a KiCad netlist (top level is {root.tag!r})")
    return [Net(n.get("name", ""), [NetNode(nd.get("ref", ""), nd.get("pin", ""), nd.get("pinfunction", ""))
                                    for nd in n.iter("node")])
            for n in root.iterfind("nets/net")]


# --------------------------------------------------------------------------
# Boards
# --------------------------------------------------------------------------
@dataclass
class Pad:
    number: str
    kind: str          # thru_hole, np_thru_hole, smd, connect
    x: float           # board coordinates, KiCad axes (mm, y down)
    y: float
    drill: float | None


@dataclass
class Footprint:
    lib_id: str
    ref: str
    x: float
    y: float
    rot: float
    pads: list[Pad] = field(default_factory=list)


@dataclass
class Board:
    edge_points: list[tuple[float, float]]
    footprints: list[Footprint]

    def outline_bbox(self) -> tuple[float, float, float, float] | None:
        if not self.edge_points:
            return None
        xs = [p[0] for p in self.edge_points]
        ys = [p[1] for p in self.edge_points]
        return min(xs), min(ys), max(xs), max(ys)


def _place(fx: float, fy: float, rot_deg: float, px: float, py: float) -> tuple[float, float]:
    """A footprint-local point in board coordinates. KiCad's y axis points down
    and a positive rotation turns the footprint counter-clockwise on screen."""
    a = math.radians(rot_deg)
    return fx + px * math.cos(a) + py * math.sin(a), fy - px * math.sin(a) + py * math.cos(a)


def read_board(path: str | Path) -> Board:
    root = parse_sexpr(Path(path).read_text())
    if root[0] != "kicad_pcb":
        raise ValueError(f"{path}: not a KiCad board (top level is {root[0]!r})")

    edge: list[tuple[float, float]] = []
    for item in root[1:]:
        if not (isinstance(item, list) and item and str(item[0]).startswith("gr_")):
            continue
        if value(item, "layer") != "Edge.Cuts":
            continue
        head = item[0]
        for key in ("start", "end", "mid", "center"):
            pt = _floats(child(item, key), 2)
            if pt and not (head == "gr_circle" and key == "end"):
                edge.append((pt[0], pt[1]))
        if head == "gr_circle":
            c, e = _floats(child(item, "center"), 2), _floats(child(item, "end"), 2)
            if c and e:
                r = math.dist(c, e)
                edge += [(c[0] - r, c[1] - r), (c[0] + r, c[1] + r)]
        pts = child(item, "pts")
        for xy in children(pts, "xy") if pts else []:
            p = _floats(xy, 2)
            if p:
                edge.append((p[0], p[1]))

    footprints: list[Footprint] = []
    for fp in children(root, "footprint"):
        lib_id = fp[1] if len(fp) > 1 and isinstance(fp[1], str) else ""
        at = child(fp, "at")
        fx, fy = (_floats(at, 2) or [0.0, 0.0])
        rot = float(at[3]) if at is not None and len(at) > 3 and _is_number(at[3]) else 0.0
        ref = ""
        for prop in children(fp, "property"):
            if len(prop) > 2 and prop[1] == "Reference":
                ref = prop[2]
        if not ref:  # KiCad 5 style
            for t in children(fp, "fp_text"):
                if len(t) > 2 and t[1] == "reference":
                    ref = t[2]
        f = Footprint(lib_id, ref, fx, fy, rot)
        for pad in children(fp, "pad"):
            pat = _floats(child(pad, "at"), 2) or [0.0, 0.0]
            x, y = _place(fx, fy, rot, pat[0], pat[1])
            drill_node = child(pad, "drill")
            drill = None
            if drill_node is not None:
                nums = [float(v) for v in drill_node[1:] if _is_number(v)]
                drill = nums[0] if nums else None
            f.pads.append(Pad(str(pad[1]) if len(pad) > 1 else "", str(pad[2]) if len(pad) > 2 else "", x, y, drill))
        footprints.append(f)
    return Board(edge, footprints)


def _is_number(v) -> bool:
    try:
        float(v)
        return True
    except (TypeError, ValueError):
        return False
