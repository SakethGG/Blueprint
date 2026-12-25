"""Measure how near each turning part comes to everything around it, for the running_gaps gate.

This file runs in cad's own Python, which has build123d, numpy and scipy. The gate runs it, and tests can:

    cad run gates/running_gaps_probe.py <project> '{"turning": [...], "cables": [...], "assembly": "assembly"}'

It opens the project's fit-check model. A part that turns all the way round sweeps out a ring, so the part and each
thing around it are folded into one half-plane: distance from the axis, against distance along it. The shortest
distance there is the shortest at any angle. Without an axis, things are measured where they're drawn.

Surfaces are measured on a mesh within 0.02 mm of them. The answer is one line, RUNNING_GAPS and JSON. It judges
nothing: that's the gate's job.
"""
from __future__ import annotations

import json
import sys
from fnmatch import fnmatchcase
from pathlib import Path

import build123d  # noqa: F401 - cad gives a script the Python that its imports need, and the model needs this one
import numpy as np
from scipy.spatial import cKDTree

MESH = 0.02                    # mm between a curved surface and its mesh
SIZES = (4.0, 1.0, 0.25)       # mm: the mesh's triangles are cut this small, and those too far away are dropped each time
LOOK = 1.0                     # mm past what a part needs: nothing further away is reported
SAME = 0.005                   # mm: folded places this near are one
WALL_STEP = 1.0                # mm between the lines that look for a wall in front of a cable


class Leaf:
    """One solid of the model, its labels from the top down, and its mesh once somebody asks for it."""

    def __init__(self, labels, shape):
        self.labels, self.shape, self._mesh = labels, shape, None
        b = shape.bounding_box()
        self.lo, self.hi = np.array([*b.min]), np.array([*b.max])

    @property
    def mesh(self):
        if self._mesh is None:
            points, triangles = self.shape.tessellate(MESH, 0.1)
            self._mesh = np.array([[*p] for p in points], float)[np.array(triangles, int)] if triangles else np.zeros((0, 3, 3))
        return self._mesh

    def named(self, patterns):
        return any(fnmatchcase(label, p) for label in self.labels for p in patterns)


def leaves(shape, labels=()):
    """The model's solids. An imported board that was moved into place still has its parts where the file had them: what
    doesn't fill the same box as its own parts is taken whole."""
    whole, parts = Leaf(labels, shape), []
    for c in getattr(shape, "children", ()) or ():
        parts += leaves(c, (*labels, c.label or "?"))
    if not parts:
        return [whole]
    lo, hi = np.min([p.lo for p in parts], axis=0), np.max([p.hi for p in parts], axis=0)
    return parts if np.allclose([lo, hi], [whole.lo, whole.hi], atol=0.05) else [whole]


class Fold:
    """Points of space as (distance from the axis, distance along it), or as they are when there's no axis."""

    def __init__(self, axis):
        self.along = "xyz".index(axis["dir"]) if axis else None
        self.across = [i for i in range(3) if i != self.along]
        self.at = np.array(axis["at"], float) if axis else None

    def __call__(self, p):
        if self.along is None:
            return p
        return np.stack([np.linalg.norm(p[..., self.across] - self.at, axis=-1), p[..., self.along]], axis=-1)

    def box(self, lo, hi):
        """The folded box around a box."""
        if self.along is None:
            return lo, hi
        a, b = lo[self.across] - self.at, hi[self.across] - self.at
        inner = np.linalg.norm(np.maximum(0, np.maximum(a, -b)))
        return (np.array([inner, lo[self.along]]), np.array([np.linalg.norm(np.maximum(abs(a), abs(b))), hi[self.along]]))

    def beside(self, folded, points):
        """Each folded place, back in space, on the same side of the axis as its point."""
        if self.along is None:
            return folded
        out, away = points.copy(), points[:, self.across] - self.at
        r = np.linalg.norm(away, axis=1, keepdims=True)
        out[:, self.across] = self.at + np.where(r > 1e-9, away / np.maximum(r, 1e-9), [1.0, 0.0]) * folded[:, :1]
        out[:, self.along] = folded[:, 1]
        return out


def cut(tris, size):
    """The same surface in triangles with no edge over `size`."""
    done = []
    while len(tris):
        edges = np.linalg.norm(tris - np.roll(tris, -1, axis=1), axis=2)            # edge i joins corners i and i + 1
        long = edges.max(axis=1) > size
        done.append(tris[~long])
        tris, i = tris[long], edges[long].argmax(axis=1)
        n = np.arange(len(tris))
        a, b, c = tris[n, i], tris[n, (i + 1) % 3], tris[n, (i + 2) % 3]
        m = (a + b) / 2
        tris = np.concatenate([np.stack([a, m, c], axis=1), np.stack([m, b, c], axis=1)])
    return np.concatenate(done) if done else tris


def middle(tris):
    """Each triangle's middle, and how far its corners are from it."""
    c = tris.mean(axis=1)
    return c, np.linalg.norm(tris - c[:, None], axis=2).max(axis=1)


def once(points, fold, back=False):
    """The points without those that fold onto another's place: a ring's points all do. `back` also says which one stands
    for each."""
    cells = np.round(fold(points) / SAME).astype(np.int64)
    cells -= cells.min(axis=0)
    key = np.zeros(len(points), np.int64)
    for i in range(cells.shape[1]):
        key = key * (cells[:, i].max() + 1) + cells[:, i]
    _, first, stands = np.unique(key, return_index=True, return_inverse=True)
    return (points[first], stands) if back else points[first]


def distance(points, others, fold):
    """From each point to the nearest of the others, folded."""
    few, stands = once(points, fold, back=True)
    return cKDTree(fold(once(others, fold))).query(fold(few))[0][stands]


def nearest(moving, fixed, fold, look):
    """(shortest distance, where on the fixed part, where on the moving one, folded), or None when it's over `look`."""
    best, place, other = np.inf, None, None
    for size in SIZES:
        moving, fixed = cut(moving, size), cut(fixed, size)
        (cm, rm), (cf, rf) = middle(moving), middle(fixed)
        corners, theirs = once(fixed.reshape(-1, 3), fold), fold(once(moving.reshape(-1, 3), fold))
        d, j = cKDTree(theirs).query(fold(corners))                                 # corners lie on the surface itself
        if d.min() < best:
            best, place, other = float(d.min()), corners[d.argmin()], theirs[j[d.argmin()]]
        reach = min(best, look)
        keep_f = distance(cf, cm, fold) - rf - rm.max() <= reach + 2 * SAME
        keep_m = distance(cm, cf, fold) - rm - rf.max() <= reach + 2 * SAME
        moving, fixed = moving[keep_m], fixed[keep_f]
        if not len(moving) or not len(fixed):
            return None
    return (best, place, other) if best <= look else None


def thin(points, step):
    """One point out of each cell of a grid."""
    return points[np.unique(np.round(points / step).astype(int), axis=0, return_index=True)[1]]


def blocked(start, end, walls):
    """Which lines from start to end go through a wall's triangles (Moller and Trumbore)."""
    out = np.zeros(len(start), bool)
    if not len(walls):
        return out
    a, e1, e2 = walls[:, 0], walls[:, 1] - walls[:, 0], walls[:, 2] - walls[:, 0]
    for k in range(0, len(start), 256):
        o, d = start[k:k + 256, None], (end - start)[k:k + 256, None]
        h = np.cross(d, e2[None])
        det = (e1[None] * h).sum(-1)
        with np.errstate(divide="ignore", invalid="ignore"):
            s = o - a[None]
            u = (s * h).sum(-1) / det
            q = np.cross(s, e1[None])
            v = (d * q).sum(-1) / det
            t = (e2[None] * q).sum(-1) / det
            hit = (abs(det) > 1e-12) & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t < 1)
        out[k:k + 256] = hit.any(axis=1)
    return out


def open_gap(hit, moving, cable, walls, fold, need):
    """The shortest line under `need` from the cable to the moving part that no wall stands on, or None. The nearest line
    of all comes first; when a wall stops that one, a grid of others looks for a way past it."""
    gap, start, end = hit[0], hit[1][None], fold.beside(hit[2][None], hit[1][None])
    lo, hi = np.minimum(start, end)[0], np.maximum(start, end)[0]
    if not any(blocked(start, end, w.mesh)[0] for w in walls if (w.lo <= hi).all() and (w.hi >= lo).all()):
        return gap
    m = thin(fold(cut(moving, WALL_STEP).reshape(-1, 3)), WALL_STEP / 2)
    c = thin(cut(cable, WALL_STEP).reshape(-1, 3), WALL_STEP)
    pairs = cKDTree(m).query_ball_point(fold(c), need)
    i = np.repeat(np.arange(len(c)), [len(p) for p in pairs])
    if not len(i):
        return None
    j = np.concatenate([np.array(p, int) for p in pairs if p])
    start, end = c[i], fold.beside(m[j], c[i])
    lo, hi = np.minimum(start.min(0), end.min(0)), np.maximum(start.max(0), end.max(0))
    near = [w.mesh for w in walls if (w.lo <= hi).all() and (w.hi >= lo).all()]
    near = np.concatenate(near) if near else np.zeros((0, 3, 3))
    near = near[((near.min(1) <= hi) & (near.max(1) >= lo)).all(1)]
    free = ~blocked(start, end, near)
    return float(np.linalg.norm(start - end, axis=1)[free].min()) if free.any() else None


def measure(model, asked):
    top = asked.get("assembly") or "assembly"
    solids = leaves(model)
    for s in solids:                                       # the assembly's own label names nothing in it
        s.labels = s.labels[1:] if len(s.labels) > 1 and s.labels[0] == top else s.labels
    solids = [s for s in solids if not any(label.startswith("access.") for label in s.labels)]   # room for a plug is air
    cables = asked.get("cables") or []
    out = {"missing_cables": [p for p in cables if not any(s.named([p]) for s in solids)], "turning": []}
    for t in asked["turning"]:
        moving = [s for s in solids if s.named(t["parts"])]
        missing = [p for p in [*t["parts"], *t["touches"]] if not any(s.named([p]) for s in solids)]
        found = {"id": t["id"], "parts": sorted({s.labels[0] for s in moving}), "missing": missing, "near": []}
        out["turning"].append(found)
        if not moving:
            continue
        fold, look = Fold(t.get("axis")), max(t["need_mm"], t["cable_mm"]) + LOOK
        still = [s for s in solids if s not in moving and (s.named(cables) or not s.named(t["touches"]))]
        walls = [s for s in solids if s not in moving and not s.named(cables)]
        rows = {}
        for s in still:
            lo, hi = fold.box(s.lo, s.hi)
            close = []
            for m in moving:
                mlo, mhi = fold.box(m.lo, m.hi)
                if np.linalg.norm(np.maximum(0, np.maximum(lo - mhi, mlo - hi))) <= look and len(m.mesh):
                    close.append(m.mesh)
            if not close or not len(s.mesh):
                continue
            close = np.concatenate(close)
            hit = nearest(close, s.mesh, fold, look)
            if not hit:
                continue
            row = {"label": s.labels[0], "gap_mm": round(hit[0], 3), "cable": s.named(cables), "open_mm": None,
                   "at": [round(float(v), 1) for v in hit[1]]}
            if row["cable"] and hit[0] < t["cable_mm"]:
                gap = open_gap(hit, close, s.mesh, walls, fold, t["cable_mm"])
                row["open_mm"] = None if gap is None else round(max(gap, hit[0]), 3)
            elif row["cable"]:
                row["open_mm"] = row["gap_mm"]
            old = rows.get(row["label"])
            if old:                                        # another solid of the same thing: keep the worse of each
                opens = [r["open_mm"] for r in (old, row) if r["open_mm"] is not None]
                row = min(old, row, key=lambda r: r["gap_mm"]) | {"open_mm": min(opens) if opens else None}
            rows[row["label"]] = row
        found["near"] = sorted(rows.values(), key=lambda r: r["gap_mm"])
    return out


if __name__ == "__main__":
    project, request = Path(sys.argv[1]).resolve(), json.loads(sys.argv[2])
    here = Path(__file__).resolve().parent                 # gates/ has its own cad.py and fit_check.py: the model wants the others
    sys.path[:] = [str(project / "mechanical" / "src"), *(p for p in sys.path if Path(p or ".").resolve() != here)]
    from fit_check import fit_check
    built = fit_check()
    print("RUNNING_GAPS " + json.dumps(measure(getattr(built, "shape", built), request)))
