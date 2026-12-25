"""Lifts the campus from the flat levels of site_plan.ground to its real slopes, given by relief.py.

Buildings stay level: each one is lifted as a block. The ground follows the land and eases to a building's level around it.
Large faces are first cut along one common grid, so that neighbouring surfaces bend at the same lines and stay closed.
"""
import numpy as np
import shapely
from shapely.geometry import Polygon

import relief as R
import site_plan as P

CELL = 4.0
EASE = 6.0                                      # metres over which the ground eases to a building's level
FOLLOW = ("ground", "street", "plants", "barriers")         # modules that stand on the ground everywhere
# these stand on a slope, with walls that go down to the lowest side
ON_SLOPE = ("library", "barn", "dzem", "dorm", "condominium", "grey_house", "warehouse", "brown", "water_tower", "walk")
# the shops and their yard lie on one level
_UNLAD = Polygon([(-153.6, 161.2), (-140, 160), (-110.7, 160), (-110.7, 111.5), (-88.7, 111.5), (-88.7, 150), (-104.1, 160), (-108.5, 167), (-112, 176), (-140.7, 176), (-140.7, 181.4), (-153.6, 181.4)])
_ALL = [(Polygon(q), h) for n, q, h in R.HOLD if n != "walk_school"]
_WALK = next(Polygon(q).buffer(0.4) for n, q, _ in R.HOLD if n == "walk_school")
_LEVEL = [(Polygon(q), h) for n, q, h in R.HOLD if not n.startswith(ON_SLOPE + ("unlad", "main", "covered_court"))] + [(_UNLAD, next(h for n, _, h in R.HOLD if n == "unlad"))]


def _eased(x, z, outlines):
    """The land, easing to the level of every outline within EASE metres around it."""
    x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float)); top = np.array(R.relief(x, z), float); total = np.ones_like(top)
    for p, h in outlines:
        a, b, c, d = p.bounds; k = np.nonzero((x > a - EASE) & (x < c + EASE) & (z > b - EASE) & (z < d + EASE))[0]
        if not len(k): continue
        t = np.clip(1 - shapely.distance(p, shapely.points(x[k], z[k])) / EASE, 0, 1); s = t * t * (3 - 2 * t); w = s / (1 - s + 1e-3); top[k] += w * h; total[k] += w
    return top / total


def _walk(z):
    """Floor of the covered walk beside the school: a straight ramp, as its ridge shows in tiktok_tour_b.jpg."""
    return 0.14 + 0.60 * np.clip((z + 5.0) / 16.7, 0, 1)


def _lane(x, z, h):
    """The lane between the school and the covered walk is level across. It lies 1.2 m above the floor of the walk (people behind the trees in
    2022-09_school_road_fence_trees.jpg); the planted strip between them takes the drop, at the link to the Main Building a flight of steps."""
    k = np.nonzero((x > -114) & (x < -92) & (z > -108) & (z < 13))[0]
    if not len(k): return h
    X, Z, was = x[k], z[k], h[k]; top = np.interp(Z, (-6, 0), (1.34, 1.27)); south = np.clip((13 - Z) / 9, 0, 1); south = south * south * (3 - 2 * south); north = np.clip((Z + 108) / 4, 0, 1)
    side = np.clip((X + 114) / 2, 0, 1); steps = (Z > -25.4) & (Z < -19.1); planted = np.clip((Z + 76) / 4, 0, 1)      # north of the trees the paved yard takes the drop
    a = np.where(steps, -104.6, -104.6 + 1.1 * planted); b = -100.8 - 1.5 * planted; t = np.clip((X - a) / (b - a), 0, 1)
    foot = was + (_walk(Z) - was) * planted * np.clip((-92 - X) / 5.6, 0, 1); new = top * (1 - t) + foot * t
    h[k] = was + (new - was) * south * north * side; return h


def ground(x, z):
    """Lift of the ground surface and of everything that stands on it."""
    x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float)); return _lane(x, z, _eased(x, z, _LEVEL))


def building(x, z):
    """Lift of building parts: one height per building, easing out for what reaches beyond its outline."""
    x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float)); h = np.atleast_1d(np.asarray(R.hold(x, z), float)); k = np.isnan(h)
    if k.any(): h[k] = _eased(x[k], z[k], _ALL)
    k = np.nonzero(shapely.contains_xy(_WALK, x, z))[0]
    if len(k): h[k] = _walk(z[k])
    return h


def lift(x, z):
    return float(ground(x, z)[0])


ON_WHEELS = ("hatch", "sedan", "suv", "mpv", "van", "truck", "bus", "jeepney", "tricycle", "motorcycle", "pickup", "car")


def slope(x, z):
    """How steep the road is along x and z at a parked vehicle. Kerbs and walls beside it do not count."""
    top = lambda a, b: ground(a, b) + np.array([P.ground(float(p), float(q)) for p, q in zip(a, b)]); r = 1.1
    g = np.stack([top(x + r, z) - top(x - r, z), top(x, z + r) - top(x, z - r)], 1) / (2 * r); return np.where(np.abs(g) < 0.13, g, 0.0)


def _split(p, u, axis, at):
    """Cuts a convex polygon at a grid line. Corners are rows of p, texture coordinates rows of u."""
    d = p[:, axis] - at; low, high = ([], []), ([], [])
    for i in range(len(p)):
        j = (i + 1) % len(p)
        for side, keep in ((low, d[i] <= 1e-6), (high, d[i] >= -1e-6)):
            if keep: side[0].append(p[i]); side[1].append(u[i])
        if d[i] * d[j] < -1e-12 and abs(d[i]) > 1e-6 and abs(d[j]) > 1e-6:
            t = d[i] / (d[i] - d[j]); q = p[i] + (p[j] - p[i]) * t; w = u[i] + (u[j] - u[i]) * t
            for side in (low, high): side[0].append(q); side[1].append(w)
    return [(np.array(a), np.array(b)) for a, b in (low, high) if len(a) > 2]


def _bends(q, start, sizes, big, field):
    """Which of the big faces do not stay flat when lifted: the lift between corners is compared with a plane through them."""
    if not len(big): return []
    at, face = [], []
    for i in big:
        p = q[start[i] : start[i] + sizes[i]]; n = max(3, int(np.ptp(p[:, [0, 2]], 0).max() / 2.5) + 2); t = np.linspace(0, 1, n)[:, None]; c = p.mean(0)
        for v, w in zip(p, np.roll(p, -1, 0)): at += [c + (v - c) * t, v + (w - v) * t]; face += [i] * (2 * n)
    at = np.concatenate(at)[:, [0, 2]]; face = np.array(face); h = field(at[:, 0], at[:, 1]); out = []
    order = np.argsort(face, kind="stable"); at, h, face = at[order], h[order], face[order]; ids, first = np.unique(face, return_index=True)
    for i, a, b in zip(ids, first, np.append(first[1:], len(face))):
        y = h[a:b]
        if np.ptp(y) < 0.004: continue
        m = at[a:b] - at[a:b].mean(0); A = np.c_[m, np.ones(len(m))]; k, *_ = np.linalg.lstsq(A, y, rcond=None)
        if np.abs(A @ k - y).max() > 0.012: out.append(int(i))
    return out


def shape(K, D):
    """Applies the slopes to every face, collision included, and to everything that is placed as a copy."""
    for key, (V, F, U, S) in list(K.parts.items()):
        if not len(F): continue
        field = ground if (key[1] if key[0] == "COL" else key[0]).startswith(FOLLOW) else building
        P = np.array(V, np.float64); UV = np.array(U, np.float64).reshape(-1, 2); sizes = np.array([len(f) for f in F]); start = np.concatenate([[0], np.cumsum(sizes)[:-1]]); q = P[np.fromiter((i for f in F for i in f), np.int64)]
        lo, hi = np.minimum.reduceat(q, start), np.maximum.reduceat(q, start); cut = {}
        rigid = key[0].startswith(("around", "ground_far"))              # these already stand right on the slope
        for i in [] if rigid else _bends(q, start, sizes, np.nonzero((hi - lo)[:, [0, 2]].max(1) > CELL * 0.75)[0], field):
            todo = [(q[start[i] : start[i] + sizes[i]], UV[start[i] : start[i] + sizes[i]])]
            for axis in (0, 2):
                for at in np.arange(np.floor(lo[i][axis] / CELL) + 1, np.ceil(hi[i][axis] / CELL)) * CELL: todo = [r for p, u in todo for r in (_split(p, u, axis, at) if p[:, axis].min() < at < p[:, axis].max() else [(p, u)])]
            cut[i] = todo
        if cut:
            v, f, uv, s = [], [], [], []
            for i in range(len(F)):
                for p, u in cut.get(i) or [(q[start[i] : start[i] + sizes[i]], UV[start[i] : start[i] + sizes[i]])]: f.append(tuple(range(len(v), len(v) + len(p)))); v.extend(p); uv.extend(map(tuple, u)); s.append(S[i])
            F, U, S, P = f, uv, s, np.array(v, np.float64)
        P[:, 1] += field(P[:, 0], P[:, 2]); K.parts[key] = ([tuple(p) for p in P.tolist()], F, U, S)
    for kind, rows in D.instances.items():
        a = np.array(rows, float); y = np.round(a[:, 1] + ground(a[:, 0], a[:, 2]), 3); wheels = kind.startswith(ON_WHEELS)
        for r, h, g in zip(rows, y, slope(a[:, 0], a[:, 2]) if wheels else a): r[1] = float(h); r[5:] = [round(float(v), 3) for v in g] if wheels else []
