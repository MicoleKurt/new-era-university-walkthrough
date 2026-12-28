"""Vehicles for the car parks and roads, without badges, plus the small modelling kit the street furniture uses as well.

A body is one smooth implicit shell: a plan outline with wall sections around it, a hood and deck surface and a glass house, blended by
fillets. The shell is meshed once and then cut along real panel lines, so doors, lamps and windows have true gaps while highlights run on
across them. Vehicle frame in metres: x to the left of the driver, y from the front bumper backwards, z up. Finished objects stand on
their origin at mid length and face -y in Blender, which is south (+z) in the campus frame at yaw 0.
"""
import heapq
import math
import os
import random

import bpy
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d, map_coordinates, spline_filter
from scipy.spatial import cKDTree

TAU = 2 * math.pi
LIGHT = [False]      # True while the light models for the web page are built


# ------------------------------------------------------------------ curves and fields
def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def smax(a, b, k):
    """Larger of two fields with a fillet: k is how far the blend reaches on each side of the edge."""
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.maximum(a, b) + h * h * h * k / 6


def smin(a, b, k):
    return -smax(-a, -b, k)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bspline(pts, n=300, closed=False):
    """Uniform cubic B-spline of a control polygon. An open one starts and ends on its outer points."""
    P = np.asarray(pts, float)
    c = np.vstack([P[-1:], P, P[:2]]) if closed else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    m = len(c) - 3; t = np.linspace(0, m, n, endpoint=not closed); i = np.minimum(t.astype(int), m - 1); f = (t - i)[:, None]
    return ((1 - f) ** 3 * c[i] + (3 * f**3 - 6 * f**2 + 4) * c[i + 1] + (-3 * f**3 + 3 * f**2 + 3 * f + 1) * c[i + 2] + f**3 * c[i + 3]) / 6


def fn(*pts):
    """Smooth function drawn by control points (argument, value); it runs on straight beyond the ends."""
    if len(pts) == 1: return lambda v, c=pts[0][1]: np.full(np.shape(v), float(c))
    q = bspline(pts, 4000); X, Y = q[:, 0], q[:, 1]
    a, b = (pts[1][1] - pts[0][1]) / (pts[1][0] - pts[0][0]), (pts[-1][1] - pts[-2][1]) / (pts[-1][0] - pts[-2][0])
    X, Y = np.r_[X[0] - 9, X, X[-1] + 9], np.r_[Y[0] - 9 * a, Y, Y[-1] + 9 * b]
    return lambda v: np.interp(v, X, Y)


def soft(pts, r=0.03):
    """Outline with rounded corners. A third number on a point is its own corner size; large values give a flowing curve."""
    P = [np.array(p[:2], float) for p in pts]; R = [p[2] if len(p) > 2 else r for p in pts]; out = []
    for i, p in enumerate(P):
        a, b = P[i - 1] - p, P[(i + 1) % len(P)] - p; la, lb = np.linalg.norm(a), np.linalg.norm(b)
        if R[i] <= 0: out.append(p); continue
        s, e = p + a / la * min(R[i], la * 0.495), p + b / lb * min(R[i], lb * 0.495)
        for t in np.linspace(0, 1, 8 if R[i] > 0.02 else 4): out.append((1 - t) ** 2 * s + 2 * t * (1 - t) * p + t * t * e)
    return np.array(out)


def sd_poly(p, q, far=0.06):
    """Signed distance of points (n, 2) to a closed outline, negative inside. Points well outside only get a rough value."""
    lo, hi = q.min(0) - far, q.max(0) + far; near = ((p > lo) & (p < hi)).all(1); d = np.maximum(np.maximum(q.min(0) - p, p - q.max(0)).max(1), far * 0.5)
    v = p[near]; D = np.full(len(v), 1e9); inside = np.zeros(len(v), bool)
    for a, b in zip(q, np.roll(q, -1, 0)):
        e = b - a; w = v - a; L = e @ e
        if L < 1e-14: continue
        t = np.clip(w @ e / L, 0, 1); f = w - t[:, None] * e; D = np.minimum(D, (f * f).sum(1))
        c = (a[1] > v[:, 1]) != (b[1] > v[:, 1])
        if c.any(): inside ^= c & (v[:, 0] < a[0] + (v[:, 1] - a[1]) * e[0] / (e[1] if e[1] else 1e-12))
    D = np.sqrt(D); d[near] = np.where(inside, -D, D)
    return d


class Table:
    """Values on a regular grid read back with cubic interpolation, so slopes stay smooth."""

    def __init__(self, a, origin, h):
        self.c, self.o, self.h = spline_filter(a, 3, mode="mirror"), origin, h

    def __call__(self, a, b):
        return map_coordinates(self.c, [(a - self.o[0]) / self.h[0], (b - self.o[1]) / self.h[1]], order=3, mode="mirror", prefilter=False)


class Wall:
    """The upright faces of a body. `plan` is its widest outline from above, (x, y) from front centre to rear centre; every station gives how
    far the wall stands inside that outline at each height."""

    def __init__(self, plan, stations, top=2.6):
        ring = list(plan) + [(-x, y) for x, y in reversed(plan[1:-1])]
        q = bspline(ring, 24000, True)
        # segment i of a closed spline starts at control point i, so the first half runs from the front centre to the rear centre
        q = q[: 24000 * (len(plan) - 1) // len(ring) + 1]
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; self.length = s[-1]
        self.u = np.arange(0, self.length, 0.001); self.q = np.stack([np.interp(self.u, s, q[:, 0]), np.interp(self.u, s, q[:, 1])], 1)
        t = unit(np.gradient(self.q, axis=0)); self.n = np.stack([t[:, 1], -t[:, 0]], 1)
        o, h = (-0.5, 0.0), (0.01, 0.01); L = self.q[:, 1].max(); X, Y = np.meshgrid(np.arange(0, self.q[:, 0].max() + 0.5, 0.01), np.arange(-0.5, L + 0.5, 0.01), indexing="ij")
        P = np.stack([X.ravel(), Y.ravel()], 1); i = cKDTree(self.q).query(P)[1]; d = P - self.q[i]
        self.D = Table((d * self.n[i]).sum(1).reshape(X.shape), (0.0, -0.5), h); self.U = Table(np.abs(self.u[i] + (d * t[i]).sum(1)).reshape(X.shape), (0.0, -0.5), h)
        z = np.arange(-0.2, top, 0.005); st = sorted((self.at(p), fn(*c)(z)) for p, c in stations)
        us = [-u for u, _ in reversed(st) if u > 1e-3] + [u for u, _ in st] + [2 * self.length - u for u, _ in reversed(st) if u < self.length - 1e-3]
        vs = [v for u, v in reversed(st) if u > 1e-3] + [v for _, v in st] + [v for u, v in reversed(st) if u < self.length - 1e-3]
        g = np.arange(-0.6, self.length + 0.6, 0.01); a = PchipInterpolator(np.array(us), np.array(vs), axis=0)(g)
        self.T = Table(gaussian_filter1d(a, 3.5, axis=0, mode="nearest"), (-0.6, -0.2), (0.01, 0.005))

    def at(self, p):
        """Distance along the outline of a place: ("f", x) on the front, ("s", y) on the side, ("r", x) on the rear, or a plain number."""
        if not isinstance(p, tuple): return float(p)
        k, v = p[0], p[1]; q = self.q; m = len(q) // 2
        if v < 0: return -1.0 if k == "f" else self.length + 1      # beyond the middle, so that nothing is cut there
        if k == "f": return float(self.u[np.argmax(q[:m, 0] >= min(v, q[:m, 0].max() - 1e-4))])
        if k == "r": return float(self.u[len(q) - 1 - np.argmax(q[::-1][:m, 0] >= min(v, q[m:, 0].max() - 1e-4))])
        i = np.argmax(q[:, 1] >= v) if v < q[m, 1] else len(q) - 1 - np.argmax(q[::-1][:, 1] <= v)
        return float(self.u[i])

    def outline(self, pts, r=0.03):
        """Panel outline on the unrolled wall from points (place letter, position, height[, corner])."""
        return soft([(self.at((p[0], p[1])), *p[2:]) for p in pts], r)

    def uz(self, V):
        return np.stack([self.U(np.abs(V[:, 0]), V[:, 1]), V[:, 2]], 1)

    def __call__(self, x, y, z):
        return self.D(x, y) + self.T(self.U(x, y), z)


# ------------------------------------------------------------------ meshes
def net(F, lo, hi, h):
    """Triangles of the surface F = 0 (naive surface nets), F < 0 is inside."""
    lo, hi = np.array(lo, float), np.array(hi, float); n = np.ceil((hi - lo) / h).astype(int) + 1
    ax = [lo[i] + h * np.arange(n[i]) for i in range(3)]; G = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
    D = np.concatenate([F(G[i : i + 400000]) for i in range(0, len(G), 400000)]).reshape(n); S = D < 0
    m = n - 1; acc, cnt, quads = np.zeros((m.prod(), 3)), np.zeros(m.prod()), []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3; lo_, hi_ = [slice(None)] * 3, [slice(None)] * 3; lo_[a], hi_[a] = slice(0, -1), slice(1, None)
        s0, s1 = S[tuple(lo_)], S[tuple(hi_)]; I = np.argwhere(s0 != s1); I = I[(I[:, b] > 0) & (I[:, c] > 0) & (I[:, b] < m[b]) & (I[:, c] < m[c])]
        J = I.copy(); J[:, a] += 1; d0, d1 = D[tuple(I.T)], D[tuple(J.T)]; p = I.astype(float); p[:, a] += d0 / (d0 - d1); q = []
        for db, dc in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
            C = I.copy(); C[:, b] += db; C[:, c] += dc; k = C[:, 0] * m[1] * m[2] + C[:, 1] * m[2] + C[:, 2]; np.add.at(acc, k, p); np.add.at(cnt, k, 1); q.append(k)
        q = np.stack(q, 1); flip = ~S[tuple(I.T)]; q[flip] = q[flip][:, ::-1]; quads.append(q)
    Q = np.vstack(quads); used, Q = np.unique(Q, return_inverse=True); Q = Q.reshape(-1, 4); V = lo + h * acc[used] / cnt[used][:, None]
    # cut each quad along its shorter diagonal
    k = np.linalg.norm(V[Q[:, 0]] - V[Q[:, 2]], axis=1) > np.linalg.norm(V[Q[:, 1]] - V[Q[:, 3]], axis=1); Q[k] = np.roll(Q[k], 1, 1)
    return V, np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])


def grad(F, V, e=0.0015):
    return np.stack([F(V + d) - F(V - d) for d in np.eye(3) * e], 1) / (2 * e)


def settle(F, V, n=3):
    """Moves points onto F = 0 along the slope of F."""
    for _ in range(n):
        g = grad(F, V); V = V - np.clip(F(V), -0.03, 0.03)[:, None] * g / np.maximum((g * g).sum(1), 0.2)[:, None]
    return V


def relax(F, V, T, n=4, k=0.5):
    """Evens out the triangles by sliding points along the surface."""
    E = np.unique(np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0); c = np.bincount(E.ravel(), minlength=len(V))[:, None]
    for _ in range(n):
        s = np.zeros_like(V); np.add.at(s, E[:, 0], V[E[:, 1]]); np.add.at(s, E[:, 1], V[E[:, 0]]); d = s / c - V; N = unit(grad(F, V))
        V = settle(F, V + k * (d - (d * N).sum(1)[:, None] * N), 1)
    return V


def clip(V, T, r):
    """The part of a mesh where r < 0, cut exactly along r = 0."""
    r = np.where(np.abs(r) < 1e-6, -1e-6, r); s = r < 0; k = s[T].sum(1); out = [T[k == 3]]; new = []
    M = T[(k == 1) | (k == 2)]; m = k[(k == 1) | (k == 2)]
    if len(M):
        odd = np.where((m == 1)[:, None], s[M], ~s[M]).argmax(1); M = np.stack([np.take_along_axis(M, ((odd + j) % 3)[:, None], 1)[:, 0] for j in range(3)], 1)
        n = len(V); key = lambda a, b: np.minimum(a, b) * n + np.maximum(a, b)
        kab, kac = key(M[:, 0], M[:, 1]), key(M[:, 0], M[:, 2]); u, inv = np.unique(np.r_[kab, kac], return_inverse=True); inv = inv.ravel()
        i, j = u // n, u % n; w = (r[i] / (r[i] - r[j]))[:, None]; new = V[i] + (V[j] - V[i]) * w; ab, ac = n + inv[: len(M)], n + inv[len(M) :]; one = m == 1
        out += [np.stack([M[one, 0], ab[one], ac[one]], 1), np.stack([ab[~one], M[~one, 1], M[~one, 2]], 1), np.stack([ab[~one], M[~one, 2], ac[~one]], 1)]
    T = np.vstack(out); V = np.vstack([V, new]) if len(new) else V; used, inv = np.unique(T, return_inverse=True)
    return V[used], inv.reshape(-1, 3)


def band(V, T, f, a, b):
    """The strip a < f < b, cut as two straight lines so that it may be thinner than the triangles."""
    V, T = clip(V, T, f(V) - b)
    return clip(V, T, a - f(V)) if len(T) else (V, T)


def weld(V, T):
    k, inv = np.unique(np.round(V, 6), axis=0, return_inverse=True); T = inv.ravel()[T]
    return k, T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]


def refine(V, T, r, size):
    """Splits the triangles near r = 0 until their edges are shorter than `size`; neighbours are split to match, so no cracks appear."""
    for _ in range(3):
        E = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); K, inv = np.unique(E[:, 0] * len(V) + E[:, 1], return_inverse=True); inv = inv.reshape(3, -1).T; i, j = K // len(V), K % len(V)
        L = np.linalg.norm(V[i] - V[j], axis=1); q = r(V); cut = (L > size) & (np.minimum(np.abs(q[i]), np.abs(q[j])) < L * 0.8)
        if not cut.any(): break
        # a long uncut edge beside two cut ones would leave slivers, so close those triangles completely
        cut[inv[cut[inv].sum(1) == 2].ravel()] = True
        mid = np.full(len(K), -1); mid[cut] = len(V) + np.arange(cut.sum()); V = np.vstack([V, (V[i[cut]] + V[j[cut]]) / 2]); m = mid[inv]; c = (m >= 0).sum(1); out = [T[c == 0]]
        a, b, d = T[c == 3].T; x, y, z = m[c == 3].T; out += [np.stack(t, 1) for t in ((a, x, z), (x, b, y), (z, y, d), (x, y, z))]
        for n in (1, 2):
            for k in range(3):      # rotate so that the first cut edge (one cut) or the uncut edge (two cuts) comes first
                sel = (c == n) & ((m[:, k] >= 0) if n == 1 else (m[:, k] < 0)); t, u = np.roll(T[sel], -k, 1), np.roll(m[sel], -k, 1); a, b, d = t.T; x, y, z = u.T
                out += [np.stack(q, 1) for q in (((a, x, d), (x, b, d)) if n == 1 else ((a, b, y), (a, y, z), (z, y, d)))]
        T = np.vstack(out)
    return V, T


def rims(T):
    """Open edges of a mesh, each with the direction of its triangle."""
    E = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); _, i, c = np.unique(np.sort(E, 1), axis=0, return_index=True, return_counts=True)
    return E[i[c == 1]]


def smooth_normals(V, T):
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; f = np.cross(b - a, c - a); N = np.zeros_like(V)
    for i in range(3): np.add.at(N, T[:, i], f)
    return unit(N)


def turn(axis, deg):
    """Rotation matrix about x, y or z, or any axis."""
    a = unit(np.array({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}.get(axis, axis) if isinstance(axis, str) else axis, float)); t = math.radians(deg); c, s = math.cos(t), math.sin(t); x, y, z = a
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s], [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def grid_faces(n, m, wrap_n=False, wrap_m=False):
    """Triangles of a grid of n rows and m columns of points."""
    i, j = np.meshgrid(np.arange(n if wrap_n else n - 1), np.arange(m if wrap_m else m - 1), indexing="ij"); i, j = i.ravel(), j.ravel(); a, b = i * m + j, i * m + (j + 1) % m; c, d = (i + 1) % n * m + (j + 1) % m, (i + 1) % n * m + j
    return np.vstack([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])


def keep_shape(P, tol):
    """Points of a line that matter for its shape (Douglas-Peucker), always with both ends."""
    P = np.asarray(P, float); keep = np.zeros(len(P), bool); keep[[0, -1]] = True; todo = [(0, len(P) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        d = P[b] - P[a]; w = P[a + 1 : b] - P[a]; L = d @ d; q = w - np.outer(np.clip(w @ d / L, 0, 1) if L > 1e-12 else np.zeros(len(w)), d); e = (q * q).sum(1); i = int(e.argmax())
        if e[i] > tol * tol: keep[a + 1 + i] = True; todo += [(a, a + 1 + i), (a + 1 + i, b)]
    return keep


def thin(V, T, tag, target, w=1.0, hold=3):
    """Collapses edges until `target` triangles are left. Open edges and lines where `tag` changes keep their course, and points only ever
    move onto other points, so what remains still lies on the original surface. `hold`: how hard the lines resist. Returns the kept points, the triangles and their tags."""
    P = np.asarray(V, float); f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); area = np.linalg.norm(f, axis=1); n = f / np.maximum(area, 1e-15)[:, None]; pl = np.column_stack([n, -(n * P[T[:, 0]]).sum(1)]); K = pl[:, :, None] * pl[:, None, :] * (area**w)[:, None, None]
    Q = np.zeros((len(P), 4, 4)); [np.add.at(Q, T[:, i], K) for i in range(3)]; tri = {i: list(map(int, t)) for i, t in enumerate(T)}; at = [set() for _ in P]
    for i, t in tri.items(): [at[v].add(i) for v in t]
    E = {}
    for i, t in tri.items():
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): E.setdefault((min(a, b), max(a, b)), []).append(i)
    line = [set() for _ in P]
    for (a, b), ts in E.items():
        if len(ts) == 2 and tag[ts[0]] == tag[ts[1]]: continue
        line[a].add(b); line[b].add(a); e = P[b] - P[a]
        for i in ts: m = np.cross(e, n[i]); l = np.linalg.norm(m); m = m / max(l, 1e-12); q = np.r_[m, -(m @ P[a])]; Q[a] += np.outer(q, q) * l * l * hold; Q[b] += np.outer(q, q) * l * l * hold
    H = np.column_stack([P, np.ones(len(P))]); ver = [0] * len(P); fixed = [len(l) not in (0, 2) for l in line]; heap = []
    def push(u, v):
        for a, b in ((u, v), (v, u)):
            if fixed[a] or (line[a] and b not in line[a]): continue
            d = P[a] - P[b]; heapq.heappush(heap, (float(H[b] @ (Q[a] + Q[b]) @ H[b]) + 1e-7 * float(d @ d), a, b, ver[a], ver[b]))
    [push(*e) for e in E]; left = len(tri)
    while left > target and heap:
        c, u, v, x, y = heapq.heappop(heap)
        if ver[u] != x or ver[v] != y or not at[u]: continue
        shared = at[u] & at[v]; nu, nv = {w for i in at[u] for w in tri[i]}, {w for i in at[v] for w in tri[i]}
        if not shared or len((nu & nv) - {u, v}) != len(shared): continue
        ok = True
        for i in at[u] - shared:
            t = tri[i]; a, b, d = (P[w] for w in t); a2, b2, d2 = (P[v if w == u else w] for w in t); o, k = np.cross(b - a, d - a), np.cross(b2 - a2, d2 - a2); lo, lk = math.sqrt(o @ o), math.sqrt(k @ k)
            if lk < 1e-9 or (o @ k) < 0.35 * lo * lk or lk < 0.03 * max((b2 - a2) @ (b2 - a2), (d2 - a2) @ (d2 - a2), (d2 - b2) @ (d2 - b2)): ok = False; break
        if not ok: continue
        for i in shared: [at[w].discard(i) for w in tri[i]]; del tri[i]; left -= 1
        for i in at[u]: tri[i] = [v if w == u else w for w in tri[i]]; at[v].add(i)
        at[u] = set(); Q[v] += Q[u]
        if line[u]:
            line[v].discard(u)
            for w in line[u] - {v}: line[w].discard(u); line[w].add(v); line[v].add(w)
            line[u] = set()
        ver[u] += 1; ver[v] += 1
        for w in {w for i in at[v] for w in tri[i]} - {v}: push(v, w)
    ids = sorted(tri); T2 = np.array([tri[i] for i in ids]); used, inv = np.unique(T2, return_inverse=True); return used, inv.reshape(-1, 3), np.asarray(tag)[ids]


class Model:
    """Collects triangles by material. Points that need two normals are stored twice."""

    def __init__(self):
        self.parts = []

    def add(self, mat, V, T, N=None, uv=None):
        V, T = np.asarray(V, float), np.asarray(T, int)
        if len(T): self.parts.append([mat, V, T, smooth_normals(V, T) if N is None else np.asarray(N, float), np.zeros((len(V), 2)) if uv is None else np.asarray(uv, float)])

    def mark(self):
        return len(self.parts)

    def move(self, start, M=None, shift=(0, 0, 0), about=(0, 0, 0)):
        """Turns and shifts everything added since `start = mark()`."""
        M = np.eye(3) if M is None else M; o = np.array(about, float)
        for p in self.parts[start:]: p[1] = (p[1] - o) @ M.T + o + np.array(shift, float); p[3] = p[3] @ M.T
        return self

    def mirror(self, start):
        """Adds the other side of everything since `start`."""
        for mat, V, T, N, uv in list(self.parts[start:]): self.parts.append([mat, V * (-1, 1, 1), T[:, ::-1], N * (-1, 1, 1), uv])

    def merge(self, other, M=None, shift=(0, 0, 0)):
        i = self.mark(); self.parts += [[p[0], p[1].copy(), p[2], p[3].copy(), p[4]] for p in other.parts]; return self.move(i, M, shift)

    def tris(self):
        return sum(len(p[2]) for p in self.parts)

    # ---- simple solids
    def flat(self, mat, polys, uv=None):
        """Flat polygons, each with its own points."""
        V, T, N, U = [], [], [], []
        for k, p in enumerate(polys):
            p = np.asarray(p, float); n = np.cross(p[1] - p[0], p[2] - p[0]); n = n if np.linalg.norm(n) > 1e-12 else np.cross(p[2] - p[0], p[3] - p[0]); i = len(V); V += list(p); N += [unit(n)] * len(p); T += [(i, i + j, i + j + 1) for j in range(1, len(p) - 1)]
            U += list(uv if uv is not None else [(0, 0)] * len(p))
        self.add(mat, V, T, N, U)

    def box(self, mat, lo, hi, r=0.0, M=None):
        """Box between two corners with rounded edges."""
        lo, hi = np.array(lo, float), np.array(hi, float); c, h = (lo + hi) / 2, np.abs(hi - lo) / 2; r = 0 if LIGHT[0] else min(r, h.min() * 0.999)
        if LIGHT[0] and h.max() < 0.03: return
        V, T, N = [], [], []; M = np.eye(3) if M is None else M
        for a in range(3):
            b, d = (a + 1) % 3, (a + 2) % 3; gb, gd = ([-h[b], -h[b] + r, h[b] - r, h[b]], [-h[d], -h[d] + r, h[d] - r, h[d]]) if r else ([-h[b], h[b]], [-h[d], h[d]])
            for s in (-1, 1):
                P = np.zeros((len(gb), len(gd), 3)); P[..., a] = s * h[a]; P[..., b] = np.array(gb)[:, None]; P[..., d] = np.array(gd)[None]; P = P.reshape(-1, 3)
                if r: q = np.clip(P, -(h - r), h - r); n = unit(P - q); P = q + r * n
                else: n = np.zeros_like(P); n[:, a] = s
                f = grid_faces(len(gb), len(gd)); T.append((f if s < 0 else f[:, ::-1]) + sum(map(len, V))); V.append(P); N.append(n)
        T = np.vstack(T); V, N = np.vstack(V), np.vstack(N); f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); bad = (f * N[T].sum(1)).sum(1) < 0; T[bad] = T[bad][:, ::-1]
        self.add(mat, V @ M.T + c, T, N @ M.T)

    def tube(self, mat, path, r, seg=8, caps=True, squash=None, up=(0, 0, 1)):
        """Round bar along points; r may change along it. squash = (a, b) makes it oval."""
        P = np.asarray(path, float); r = np.broadcast_to(np.asarray(r, float), len(P))
        if LIGHT[0]:
            if r.max() < 0.0045 or np.ptp(P, axis=0).max() < 0.03: return
            k = keep_shape(np.column_stack([P, r]), max(0.007, r.max() * 0.35)); P, r = P[k], r[k]; seg = min(seg, 3 if r.max() < 0.012 else 4 if r.max() < 0.032 else 6 if r.max() < 0.09 else 8); caps = caps and r.max() > 0.028
        n = len(P); d = unit(np.gradient(P, axis=0)); u = np.array(up, float); u = u if abs(d[0] @ u) < 0.95 else np.array([0, 1.0, 0]) if abs(d[0][1]) < 0.9 else np.array([1.0, 0, 0])
        A = []; s = unit(np.cross(d[0], u))
        for i in range(n): s = unit(s - (s @ d[i]) * d[i]); A.append(s)
        A = np.array(A); B = np.cross(d, A); t = np.arange(seg) * TAU / seg; ca, sa = np.cos(t), np.sin(t); k = squash or (1, 1)
        O = A[:, None] * ca[None, :, None] * k[0] + B[:, None] * sa[None, :, None] * k[1]; N = unit(A[:, None] * ca[None, :, None] / k[0] + B[:, None] * sa[None, :, None] / k[1])
        V = (P[:, None] + O * r[:, None, None]).reshape(-1, 3); T = grid_faces(n, seg, wrap_m=True); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        self.add(mat, V, T, N.reshape(-1, 3), np.stack([np.tile(t / TAU, n), np.repeat(L, seg)], 1))
        if caps:
            for i, s in ((0, -1), (n - 1, 1)):
                if r[i] > 1e-4: f = [(0, j, j + 1) for j in range(1, seg - 1)]; self.add(mat, V[i * seg : (i + 1) * seg], np.array(f)[:, ::s], np.tile(d[i] * s, (seg, 1)))

    def lathe(self, mat, prof, at=(0, 0, 0), axis=(0, 0, 1), seg=24, sharp=32, arc=None):
        """Profile of (radius, height) spun about an axis; corners sharper than `sharp` degrees stay crisp."""
        a = unit(np.array(axis, float)); e = unit(np.cross(a, (0, 0, 1) if abs(a[2]) < 0.9 else (0, 1, 0))); f = np.cross(a, e); P = np.asarray(prof, float)
        if LIGHT[0]:
            m = P[:, 0].max()
            if m < 0.018: return
            P = P[keep_shape(P, 0.02 if m < 0.062 else 0.004 + m * 0.03)]; seg = min(seg, 4 if m < 0.062 else 7 if m < 0.09 else 10 if m < 0.2 else 14)
        d = unit(np.diff(P, axis=0)); full = arc is None
        rows = [(P[0], d[0])]
        for i in range(1, len(P) - 1):
            if d[i - 1] @ d[i] > math.cos(math.radians(sharp)): rows.append((P[i], unit(d[i - 1] + d[i])))
            else: rows += [(P[i], d[i - 1]), None, (P[i], d[i])]
        rows.append((P[-1], d[-1])); runs, cur = [], []
        for w in rows + [None]:
            if w is None: runs.append(cur); cur = []
            else: cur.append(w)
        t = np.arange(seg) * TAU / seg if full else np.linspace(arc[0], arc[1], seg); R = e * np.cos(t)[:, None] + f * np.sin(t)[:, None]
        for run in runs:
            if len(run) < 2: continue
            q = np.array([w[0] for w in run]); g = np.array([w[1] for w in run]); V = np.array(at, float) + R[None] * q[:, 0][:, None, None] + a * q[:, 1][:, None, None]; N = R[None] * g[:, 1][:, None, None] - a * g[:, 0][:, None, None]
            T = grid_faces(len(q), seg, wrap_m=full); V, N = V.reshape(-1, 3), N.reshape(-1, 3); c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); T = T[np.linalg.norm(c, axis=1) > 1e-10]
            c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); bad = (c * N[T].sum(1)).sum(1) < 0; T[bad] = T[bad][:, ::-1]
            self.add(mat, V, T, N, np.stack([np.tile(t / TAU, len(q)), np.repeat(np.linspace(0, 1, len(q)), seg)], 1))

    def loft(self, mat, rings, caps=True, closed=True):
        """Skin over rings of points with equal counts."""
        R = np.asarray(rings, float)
        if LIGHT[0]: R = R[keep_shape(R.reshape(len(R), -1), 0.03)]; R = R[:, :: 2 if R.shape[1] > 7 else 1] if closed else R[:, keep_shape(R.transpose(1, 0, 2).reshape(R.shape[1], -1), 0.02)]
        n, m = R.shape[:2]; V = R.reshape(-1, 3); T = grid_faces(n, m, wrap_m=closed); N = smooth_normals(V, T); c = V.mean(0)
        self.add(mat, V, T, N)
        if caps:
            for i, s in ((0, 1), (n - 1, -1)): f = np.array([(0, j, j + 1) for j in range(1, m - 1)]); self.add(mat, R[i], f[:, ::s])

    def plate(self, mat, pts, d, uv=None, edge=None):
        """Flat outline (k, 3) with thickness vector d; the face without d carries the texture."""
        P = np.asarray(pts, float); d = np.array(d, float); n = np.cross(P[1] - P[0], P[2] - P[0]); P2 = P + d
        if LIGHT[0]: return self.flat(mat, [P], uv)
        if n @ d > 0: P = P[::-1]; P2 = P + d; uv = uv[::-1] if uv is not None else None
        self.flat(mat, [P], uv); self.flat(edge or mat, [P2[::-1]]); self.flat(edge or mat, [(P[(i + 1) % len(P)], P[i], P2[i], P2[(i + 1) % len(P)]) for i in range(len(P))])

    def blob(self, mat, F, lo, hi, h, cut=None):
        """Closed smooth solid from a field."""
        V, T = net(F, lo, hi, h * (1.5 if LIGHT[0] else 1)); V = relax(F, settle(F, V), T, 3)
        if LIGHT[0]: k, T, _ = thin(V, T, np.zeros(len(T), int), max(24, len(T) // 6)); V = V[k]
        if cut is not None: V, T = clip(V, T, cut(V))
        self.add(mat, V, T, unit(grad(F, V)))

    def mesh(self, name, mats, origin=(0, 0, 0)):
        """One Blender mesh with a slot for every material in use. `mats` maps the names used here to Blender materials."""
        names = sorted({p[0] for p in self.parts}); me = bpy.data.meshes.new(name); nv = nt = 0; V, T, N, U, I = [], [], [], [], []
        for mat, v, t, n, u in self.parts: V.append(v); T.append(t + nv); N.append(n); U.append(u); I.append(np.full(len(t), names.index(mat), np.int32)); nv += len(v); nt += len(t)
        V, T, N, U, I = (np.vstack(V) - np.array(origin)).astype(np.float32), np.vstack(T).astype(np.int32), np.vstack(N), np.vstack(U), np.concatenate(I)
        ok = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) > 1e-11; T, I = T[ok], I[ok]; nt = len(T)
        me.vertices.add(nv); me.vertices.foreach_set("co", V.ravel()); me.loops.add(nt * 3); me.loops.foreach_set("vertex_index", T.ravel()); me.polygons.add(nt); me.polygons.foreach_set("loop_start", np.arange(0, nt * 3, 3, dtype=np.int32))
        me.polygons.foreach_set("material_index", I); me.polygons.foreach_set("use_smooth", np.ones(nt, bool)); me.update(calc_edges=True)
        uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", U[T.ravel()].astype(np.float32).ravel())
        for n in names: me.materials.append(mats(n) if callable(mats) else mats[n])
        me.normals_split_custom_set_from_vertices(unit(N))
        return me


class Shell(Model):
    """A smooth body that is cut up into panels."""

    def __init__(self, F, lo, hi, h):
        super().__init__(); self.F = F; V, T = net(F, lo, hi, h * (1.3 if LIGHT[0] else 1)); self.V = relax(F, settle(F, V), T); self.T = T

    def cut(self, R, gap=0.004, fine=0.0):
        """Takes out the region R < 0 and leaves half the gap on both sides. `fine` refines the mesh along the cut first, for small shapes."""
        if LIGHT[0]: gap = fine = 0
        if fine: self.V, self.T = refine(self.V, self.T, R, fine); self.V = settle(self.F, self.V, 1)
        r = R(self.V); a = clip(self.V, self.T, r + gap / 2); self.V, self.T = clip(self.V, self.T, gap / 2 - r)
        return a

    def score(self, f):
        """Lines the mesh up with a crease along f = 0."""
        r = f(self.V); a, b = clip(self.V, self.T, r), clip(self.V, self.T, -r); self.V, self.T = weld(np.vstack([a[0], b[0]]), np.vstack([a[1], b[1] + len(a[0])]))

    def panel(self, mat, part, inset=0.0, lip=0.012, lipmat=None, lipdir=None, keep=None):
        """Adds a piece of the body: sunk by `inset`, with its edges folded inwards by `lip`."""
        self.last = mat
        V, T = part
        if not len(T) or (LIGHT[0] and mat == "lens_clear"): return
        if LIGHT[0]: k, T, _ = thin(V, T, np.zeros(len(T), int), max(6, len(T) // 7)); V = V[k]; lip = 0
        N = unit(grad(self.F, V)); V = V - N * inset; self.add(mat, V, T, N)
        if lip:
            E = rims(T); E = E if keep is None else E[keep(V[E].mean(1))]
            if not len(E): return
            d = -N if lipdir is None else lipdir(V); a, b = E[:, 0], E[:, 1]; used, inv = np.unique(E, return_inverse=True); inv = inv.reshape(-1, 2); n = len(used)
            W = np.vstack([V[used], V[used] + d[used] * lip]); self.add(lipmat or mat, W, np.vstack([np.stack([inv[:, 1], inv[:, 0], inv[:, 0] + n], 1), np.stack([inv[:, 1], inv[:, 0] + n, inv[:, 1] + n], 1)]))

    def on(self, p, d):
        """Where a ray from p along d first meets the body, with the outward normal."""
        p, d = np.array(p, float), unit(np.array(d, float)); t = np.linspace(0, 3, 3001); f = self.F(p + d * t[:, None]); i = np.argmax(f < 0)
        lo, hi = t[max(i - 1, 0)], t[i]
        for _ in range(30):
            m = (lo + hi) / 2
            if self.F((p + d * m)[None])[0] < 0: hi = m
            else: lo = m
        q = p + d * hi
        return q, unit(grad(self.F, q[None]))[0]

    def bucket(self, part, depth, wall="gloss", back="reflector", d=None):
        """Housing behind a lamp or grille opening."""
        V, T = part
        if LIGHT[0]: return self.panel(back, part) if self.last == "lens_clear" else None
        N = unit(grad(self.F, V)); d = -N if d is None else np.tile(unit(np.array(d, float)), (len(V), 1)); B = V + d * depth; self.add(back, B, T, N)
        E = rims(T); A = np.vstack([V[E[:, 0]], V[E[:, 1]], B[E[:, 1]], B[E[:, 0]]]); n = len(E); i = np.arange(n); self.add(wall, A, np.vstack([np.stack([i + n, i, i + 3 * n], 1), np.stack([i + n, i + 3 * n, i + 2 * n], 1)]))

    def slats(self, part, zs, h, inset, depth, mat):
        """Horizontal bars across an opening, following the body."""
        if LIGHT[0]: return
        for z in zs:
            V, T = band(*part, lambda V: V[:, 2], z - h / 2, z + h / 2)
            if len(T): self.panel(mat, (V, T), inset, depth)

    def both(self, f):
        """Runs f for the left side and adds its mirror image."""
        i = self.mark(); f(); self.mirror(i)

    def side(self, y, z):
        return self.on((1.6, y, z), (-1, 0, 0))

    def above(self, x, y):
        return self.on((x, y, 3.0), (0, 0, -1))


# ------------------------------------------------------------------ surfaces for photographic renders
PAINT = dict(white=("#e4e4e0", 0.0), silver=("#a9adb0", 0.75), grey=("#53585c", 0.7), black=("#0b0c0e", 0.1), red=("#7e1016", 0.25), blue=("#10203c", 0.35), brown=("#3f342c", 0.5), orange=("#c8641a", 0.4), yellow=("#d9a514", 0.0), lightblue=("#a9cfd8", 0.0), green=("#1f5b3a", 0.1), steel=("#b4b8ba", 0.95),
             darkred=("#4d0d12", 0.35), darkblue=("#16243a", 0.55), bronze=("#6b5a48", 0.7), beige=("#a89c88", 0.6), any=("#ffffff", 0.0))
PLAIN = {      # colour, roughness, metal
    "gloss": ("#08090a", 0.06, 0), "trim": ("#1c1d1f", 0.55, 0), "rubber": ("#121213", 0.75, 0), "under": ("#0d0d0d", 0.9, 0), "chrome": ("#d5d8da", 0.09, 1), "alloy": ("#a6a9ac", 0.28, 0.85), "alloy_dark": ("#3a3c3f", 0.32, 0.7),
    "disc": ("#77787a", 0.35, 1), "cast": ("#6e6f70", 0.6, 0.6), "reflector": ("#dfe2e4", 0.12, 1), "facet": ("#e3e5e6", 0.30, 0.55), "cabin": ("#1d1c1c", 0.8, 0), "seat": ("#57514a", 0.9, 0), "saddle": ("#1a1a1b", 0.7, 0), "bowl": ("#8d9092", 0.42, 0.55), "saddle2": ("#33291f", 0.7, 0), "saddle3": ("#454648", 0.75, 0), "foil": ("#c9ccd0", 0.28, 0.9), "toy": ("#b98a5a", 0.9, 0), "sticker_a": ("#d9b43a", 0.5, 0), "sticker_b": ("#e6e6e2", 0.5, 0), "bag": ("#7d2f3a", 0.6, 0), "skin2": ("#8a5a40", 0.6, 0), "helmet": ("#1b1c1f", 0.30, 0), "hair": ("#14110f", 0.6, 0), "cloth_a": ("#d9dadb", 0.9, 0), "cloth_b": ("#3b4a63", 0.9, 0), "cloth_c": ("#7a3a35", 0.9, 0), "cloth_d": ("#5c6b52", 0.9, 0), "jeans": ("#262c38", 0.9, 0), "dash": ("#161616", 0.7, 0), "liner": ("#6d6860", 0.95, 0), "white_metal": ("#d8d9d6", 0.4, 0), "hubcap": ("#8f9396", 0.35, 0.35),
    "exhaust": ("#8b8c8d", 0.3, 0.95), "black_steel": ("#17181a", 0.45, 0.2), "gold": ("#a9812c", 0.35, 0.8), "red_plastic": ("#8d1016", 0.35, 0), "orange_rim": ("#b9601b", 0.35, 0.3), "blue_plastic": ("#1a3c80", 0.35, 0), "white_plastic": ("#dcdcd8", 0.35, 0), "grey_plastic": ("#4b4d50", 0.45, 0),
    "tarp": ("#2b2c2e", 0.7, 0), "alu_box": ("#c9cccd", 0.38, 0.7), "steelplate": ("#a7abad", 0.24, 0.95), "paint2": ("#5b8fb0", 0.35, 0), "wood": ("#5b4530", 0.7, 0), "cable": ("#101011", 0.6, 0), "amber_plastic": ("#d9730f", 0.25, 0), "liner_black": ("#191a1b", 0.8, 0),
}
LAMPS = {"lens_red": ("#c00d12", 0.05), "lens_amber": ("#e07a10", 0.05), "lens_clear": ("#ffffff", 0.0), "glass_front": ("#aebfb8", 0.0), "glass_side": ("#4f5a57", 0.0), "glass_dark": ("#161a1a", 0.0), "globe": ("#f4f5f2", 0.0)}
_M = {}


def surface(name):
    """Cycles material for a name used by the vehicle builders."""
    if name in _M:
        try:
            _M[name].name; return _M[name]
        except ReferenceError: _M.clear()      # the scene was reset since
    from look import N, lin
    m = bpy.data.materials.new("veh_" + name); m.use_nodes = True; nt = m.node_tree; n = N(nt); b = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
    obj = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]; geo = nt.nodes.new("ShaderNodeNewGeometry"); inst = nt.nodes.new("ShaderNodeObjectInfo"); rnd = inst.outputs["Random"]
    P = nt.nodes.new("ShaderNodeSeparateXYZ"); n.put(P.inputs[0], obj); Nz = nt.nodes.new("ShaderNodeSeparateXYZ"); n.put(Nz.inputs[0], geo.outputs["Normal"])
    dust = (0.20, 0.165, 0.125, 1)

    def grime(low, top, reach=0.62):
        """Road film on the lower body and dust on what faces up, a little different on every copy."""
        cloud = n.ramp(n.noise(obj, 2.6, 6.0, 0.62), 0.32, 0.75); fine = n.ramp(n.noise(obj, 34.0, 3.0), 0.3, 0.75, 0.55, 1.0); amount = n.ramp(n.math("POWER", rnd, 5.0), 0.0, 1.0, 0.32, 1.9, False)      # most are fairly clean, one in five has not been washed for weeks
        a = n.math("MULTIPLY", n.ramp(P.outputs[2], reach, 0.22), n.math("MULTIPLY", n.math("MULTIPLY_ADD", cloud, 0.7, 0.3), low))
        t = n.math("MULTIPLY", n.ramp(Nz.outputs[2], 0.35, 0.95), n.math("MULTIPLY", n.math("MULTIPLY_ADD", cloud, 0.6, 0.4), top))
        # water ran down the sides and took the dust along in stripes
        run = n.ramp(n.noise(n.scale(obj, (26.0, 26.0, 1.6)), 1.0, 3.0), 0.48, 0.70); s = n.math("MULTIPLY", n.math("MULTIPLY", run, n.ramp(P.outputs[2], 1.25, 0.45)), low * 0.30)
        return n.math("MULTIPLY", n.math("MULTIPLY", n.math("ADD", n.math("ADD", a, t), s), fine), amount, clamp=True)

    def peel(sock, strength=1.0):
        """Sprayed paint is never quite flat: fine grain of 3 to 4 mm on the slow waves of the pressed sheet, which make reflections swim."""
        h = n.math("ADD", n.math("MULTIPLY", n.noise(obj, 210.0, 2.0), 0.00005), n.math("MULTIPLY", n.noise(obj, 5.0, 1.0), 0.0011)); n.put(sock, n("Bump", i_Strength=strength, i_Distance=1.0, i_Height=h))

    if name.startswith("paint_"):
        hexa, metal = PAINT[name[6:]]; base = lin(hexa); g = grime(0.85, 0.14); peel(b.inputs["Coat Normal"]); drops = nt.nodes.new("ShaderNodeTexVoronoi"); drops.inputs["Scale"].default_value = 70; n.put(drops.inputs["Vector"], obj); spots = n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(drops.outputs["Distance"], 0.30, 0.36), n.ramp(drops.outputs["Distance"], 0.44, 0.38)), n.math("MULTIPLY", n.ramp(Nz.outputs[2], 0.5, 0.9), n.ramp(n.noise(obj, 3.0), 0.5, 0.7, 0.0, 0.10)))      # rims of dried rain drops on what faces up
        if metal > 0.3:      # flakes: tiny facets that make a metallic coat sparkle and darken towards the edge
            v = nt.nodes.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 900; n.put(v.inputs["Vector"], obj); fl = nt.nodes.new("ShaderNodeSeparateColor"); n.put(fl.inputs[0], v.outputs["Color"])
            base = n.mix(n.math("MULTIPLY", fl.outputs[0], 0.22), base, tuple(min(1, c * 1.7 + 0.02) for c in base[:3]) + (1,))
        n.put(b.inputs["Base Color"], n.mix(g, base, dust)); n.put(b.inputs["Metallic"], n.math("MULTIPLY", n.math("SUBTRACT", 1.0, g), metal)); n.put(b.inputs["Roughness"], n.ramp(g, 0.0, 0.5, 0.42 if metal > 0.3 else 0.5, 0.9, False))
        n.put(b.inputs["Coat Weight"], n.ramp(g, 0.0, 0.42, 1.0, 0.12, False)); n.put(b.inputs["Coat Roughness"], n.math("ADD", n.ramp(g, 0.0, 0.3, 0.025, 0.30, False), spots)); b.inputs["Coat IOR"].default_value = 1.5
    elif name in LAMPS:
        # one thin sheet: tinted see-through plus a mirror image that grows towards grazing angles
        tint, _ = LAMPS[name]; tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = lin(tint)
        if name == "glass_side": n.put(tr.inputs[0], n.mix(n.ramp(n.math("FRACT", n.math("MULTIPLY", rnd, 17.3)), 0.25, 0.75), lin("#8b9691"), lin("#39413f")))      # clear glass on some cars, dark film on others
        gl = nt.nodes.new("ShaderNodeBsdfAnisotropic"); fr = nt.nodes.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.62
        g = grime(0.10, 0.12) if name.startswith("glass") else 0.0; n.put(gl.inputs["Roughness"], 0.015)
        if name.startswith("glass"): way = nt.nodes.new("ShaderNodeSeparateXYZ"); n.put(way.inputs[0], nt.nodes.new("ShaderNodeTexCoord").outputs["Normal"]); back = n.math("MULTIPLY", n.ramp(way.outputs[1], 0.35, 0.8), n.ramp(n.noise(obj, 7.0, 5.0), 0.25, 0.8, 0.05, 0.26)); g = n.math("ADD", g, n.math("MULTIPLY", back, n.ramp(rnd, 0.1, 0.9)), clamp=True); n.put(gl.inputs["Roughness"], n.ramp(g, 0.0, 0.3, 0.012, 0.18, False)); peel(gl.inputs["Normal"], 0.35)
        mx = nt.nodes.new("ShaderNodeMixShader"); n.put(mx.inputs[0], fr.outputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); last = mx
        if name in ("lens_red", "lens_amber", "globe"):
            df = nt.nodes.new("ShaderNodeBsdfDiffuse"); df.inputs[0].default_value = tuple(c * 0.55 for c in lin(tint)[:3]) + (1,); m2 = nt.nodes.new("ShaderNodeMixShader"); m2.inputs[0].default_value = 0.62 if name == "globe" else 0.30; nt.links.new(tr.outputs[0], m2.inputs[1]); nt.links.new(df.outputs[0], m2.inputs[2]); nt.links.new(m2.outputs[0], mx.inputs[1])
        if name.startswith("glass"):
            df = nt.nodes.new("ShaderNodeBsdfDiffuse"); df.inputs[0].default_value = dust; m2 = nt.nodes.new("ShaderNodeMixShader"); n.put(m2.inputs[0], g); nt.links.new(mx.outputs[0], m2.inputs[1]); nt.links.new(df.outputs[0], m2.inputs[2]); last = m2
        nt.links.new(last.outputs[0], out.inputs[0]); m.use_backface_culling = False
    elif name == "tyre":
        uv = nt.nodes.new("ShaderNodeUVMap").outputs[0]; U = nt.nodes.new("ShaderNodeSeparateXYZ"); n.put(U.inputs[0], uv)
        lug = n.math("PINGPONG", n.math("MULTIPLY_ADD", U.outputs[0], 66.0, n.math("MULTIPLY", n.math("PINGPONG", U.outputs[1], 0.5), 5.0)), 0.5); tread = n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", U.outputs[1], 0.5)), 0.2)
        bump = n("Bump", i_Strength=0.9, i_Distance=0.004, i_Height=n.math("MULTIPLY", n.ramp(lug, 0.05, 0.12), tread)); n.put(b.inputs["Normal"], bump)
        dirt = n.ramp(n.noise(obj, 9.0, 5.0), 0.3, 0.75, 0.10, 0.5); n.put(b.inputs["Base Color"], n.mix(dirt, (0.012, 0.012, 0.012, 1), (0.085, 0.074, 0.06, 1))); b.inputs["Roughness"].default_value = 0.85
    elif name in ("plate_car", "plate_bike"):
        uv = nt.nodes.new("ShaderNodeSeparateXYZ"); n.put(uv.inputs[0], nt.nodes.new("ShaderNodeUVMap").outputs[0]); frac = lambda k: n.math("FRACT", n.math("MULTIPLY", rnd, k)); old = n.math("GREATER_THAN", frac(57.31), 0.8)
        cell = lambda q: n.math("FLOOR", n.math("MULTIPLY_ADD", q, n.math("MULTIPLY_ADD", old, -128.0, 191.99), n.math("MULTIPLY", old, 192.0))); left = n.math("LESS_THAN", uv.outputs[0], 0.4775); k = n.math("MULTIPLY_ADD", left, n.math("SUBTRACT", cell(frac(311.7)), cell(frac(7919.3))), cell(frac(7919.3)))
        q = nt.nodes.new("ShaderNodeCombineXYZ"); n.put(q.inputs[0], n.math("DIVIDE", n.math("ADD", n.math("MODULO", k, 8.0), uv.outputs[0]), 8.0)); n.put(q.inputs[1], n.math("DIVIDE", n.math("ADD", n.math("FLOOR", n.math("DIVIDE", k, 8.0)), uv.outputs[1]), 32.0))
        n.put(b.inputs["Base Color"], n.mix(grime(0.25, 0.1), n.image(plate_sheet(name == "plate_bike"), q.outputs[0], box=False), dust)); b.inputs["Roughness"].default_value = 0.4
    elif name.startswith("img_"):
        t = n.image(IMAGES[name[4:]], nt.nodes.new("ShaderNodeUVMap").outputs[0], box=False); n.put(b.inputs["Base Color"], n.mix(grime(0.3, 0.1), t, dust)); b.inputs["Roughness"].default_value = 0.4
    else:
        c, r, metal = PLAIN[name]; g = grime(0.5 if name in ("trim", "alloy", "hubcap", "alloy_dark", "under", "cast", "alu_box", "black_steel", "exhaust") else 0.12, 0.2, 0.75)
        n.put(b.inputs["Base Color"], n.mix(g, lin(c), dust)); n.put(b.inputs["Metallic"], n.math("MULTIPLY", n.math("SUBTRACT", 1.0, g), metal)); n.put(b.inputs["Roughness"], n.ramp(g, 0.0, 0.6, r, 0.9, False))
        if name == "gloss": b.inputs["Coat Weight"].default_value = 1.0
        if name == "facet":      # moulded prisms of a lamp reflector
            q = n.scale(obj, (70.0, 70.0, 70.0)); A = nt.nodes.new("ShaderNodeSeparateXYZ"); n.put(A.inputs[0], q); w = n.math("ADD", n.math("PINGPONG", n.math("ADD", A.outputs[0], A.outputs[1]), 0.5), n.math("PINGPONG", A.outputs[2], 0.5)); n.put(b.inputs["Normal"], n("Bump", i_Strength=0.6, i_Distance=0.01, i_Height=w))
        if name.startswith("cloth_") or name in ("jeans", "tarp", "bag"):      # folds of a shirt, and its weave
            f = n.noise(n.scale(obj, (9.0, 9.0, 5.0)), 1.0, 3.0, 0.5, 1.6); n.put(b.inputs["Normal"], n("Bump", i_Strength=0.9, i_Distance=1.0, i_Height=n.math("ADD", n.math("MULTIPLY", f, 0.035), n.math("MULTIPLY", n.noise(obj, 900.0, 1.0), 0.0002)))); n.put(b.inputs["Base Color"], n.mix(n.ramp(f, 0.35, 0.65, 0.0, 0.35), lin(c), tuple(q * 0.45 for q in lin(c)[:3]) + (1,)))
        if name in ("skin", "skin2"): b.inputs["Subsurface Weight"].default_value = 0.25; b.inputs["Subsurface Scale"].default_value = 0.01
        if name == "trim": n.put(b.inputs["Normal"], n("Bump", i_Strength=0.35, i_Distance=0.0006, i_Height=n.noise(obj, 600.0, 2.0)))
    _M[name] = m
    return m


IMAGES = {}


# ------------------------------------------------------------------ wheels
def rim_face(M, mat, R, style, depth, lip=0.03):
    """Wheel face in the plane x = 0 looking towards +x: a dished disc with real openings between the spokes."""
    n, m = (9, 96) if style != "steel" else (9, 70); r = np.r_[0.0, np.linspace(0.028, R, n - 1)]; t = np.arange(m) * TAU / m
    if style == "steel": prof = fn((0, depth - 0.045), (0.05, depth - 0.045), (0.075, depth - 0.028), (R * 0.62, depth - 0.022), (R * 0.8, depth - 0.05), (R * 0.93, depth - 0.045), (R, depth - 0.004))
    elif style == "cap": prof = fn((0, depth + 0.004), (0.05, depth + 0.004), (R * 0.5, depth + 0.006), (R * 0.8, depth + 0.0), (R * 0.97, depth - 0.012), (R, depth - 0.018))
    else: prof = fn((0, depth - 0.022), (0.045, depth - 0.022), (R * 0.45, depth - 0.012), (R * 0.8, depth - 0.003), (R * 0.94, depth - 0.006), (R, depth + 0.002))
    A, B = np.meshgrid(r, t, indexing="ij"); V = np.stack([prof(A), A * np.sin(B), A * np.cos(B)], -1).reshape(-1, 3); T = grid_faces(n, m, wrap_m=True); a = np.arctan2(V[:, 1], V[:, 2]); q = np.hypot(V[:, 1], V[:, 2])
    k = {"ten": 10, "five": 5, "twin": 5, "seven": 7, "six": 6, "steel": 10, "cap": 8}[style]; ph = np.abs((a / TAU * k + 0.5) % 1 - 0.5) * TAU / k      # angle from the nearest spoke
    side = ph * q; R0, R1 = 0.066, R * 0.92
    if style == "twin": r1 = np.maximum.reduce([0.036 - side, R0 + 0.012 - q, q - R1]); r2 = np.maximum.reduce([side - 0.011, R * 0.42 - q, q - R1]); hole = np.minimum(r1, r2)
    elif style == "steel": hole = np.hypot(q - R * 0.80, (TAU / k / 2 - ph) * q) - 0.017
    elif style == "cap": hole = np.maximum.reduce([0.020 + 0.07 * (R1 - q) - side, R * 0.42 - q, q - R * 0.90])
    else: w = {"ten": 0.0105, "five": 0.030, "seven": 0.0185, "six": 0.027}[style]; hole = np.maximum.reduce([w + 0.10 * np.maximum(q - R * 0.72, 0) + 0.035 * np.maximum(R * 0.45 - q, 0) - side, R0 - q, q - R1])
    if style not in ("steel",): V[:, 0] += 0.006 * step(0.022, 0.0, side) * step(R0, R0 + 0.03, q) * step(R1, R1 - 0.03, q) * (1 if style != "cap" else 0.4)
    V, T = clip(V, T, -hole); N = smooth_normals(V, T); flip = N[:, 0].mean() < 0; T = T[:, ::-1] if flip else T; N = -N if flip else N; M.add(mat, V, T, N)
    E = rims(T); E = E[np.hypot(V[E[:, 0], 1], V[E[:, 0], 2]) < R - 1e-3]; W = np.vstack([V[E[:, 0]], V[E[:, 1]], V[E[:, 1]] - (lip, 0, 0), V[E[:, 0]] - (lip, 0, 0)]); k = len(E); i = np.arange(k); M.add(mat, W, np.vstack([np.stack([i + k, i, i + 3 * k], 1), np.stack([i + k, i + 3 * k, i + 2 * k], 1)]))


def wheel(D, w, rim, style="ten", mat="alloy", nuts=5, seg=36):
    """Tyre of diameter D and width w on a rim, standing at the origin with its face towards +x."""
    if LIGHT[0]: return light_wheel(D, w, rim)
    M = Model(); R, h, s = D / 2, w / 2, rim * 0.0254 / 2; ax = (1, 0, 0)
    side = [(s - 0.004, h - 0.022), (s + 0.010, h - 0.006), (s + 0.016, h - 0.009), (s + 0.30 * (R - s), h + 0.004), (s + 0.34 * (R - s), h + 0.0065), (s + 0.55 * (R - s), h + 0.006), (s + 0.60 * (R - s), h + 0.004), (R - 0.028, h - 0.004), (R - 0.020, h - 0.012), (R - 0.006, h - 0.030)]
    g = [h * 0.62, h * 0.21]; tread = []
    for y in g: tread += [(R - 0.001, y + 0.0045), (R - 0.0085, y + 0.004), (R - 0.0085, y - 0.004), (R, y - 0.0045)]
    prof = side + tread; prof = prof + [(r, -y) for r, y in reversed(prof)]; M.lathe("tyre", prof, axis=ax, seg=seg, sharp=50)
    M.lathe(mat, [(s + 0.012, h - 0.008), (s + 0.011, h - 0.001), (s + 0.002, h - 0.001), (s - 0.006, h - 0.012), (s - 0.016, h - 0.03), (s - 0.02, h - 0.12), (s - 0.02, -h + 0.02), (s + 0.01, -h + 0.005)], axis=ax, seg=seg, sharp=40)
    rim_face(M, mat, s - 0.004, style, h - 0.012, 0.030 if style not in ("steel", "cap") else 0.006)
    if style == "cap": M.lathe("black_steel", [(0, h - 0.045), (s - 0.02, h - 0.045)], axis=ax, seg=28)
    x = h - (0.034 if style != "steel" else 0.057)
    M.lathe("disc", [(0.055, x - 0.045), (s * 0.80, x - 0.045), (s * 0.80, x - 0.067), (0.055, x - 0.067)], axis=ax, seg=40); M.lathe("black_steel", [(0, x - 0.02), (0.07, x - 0.02), (0.075, x - 0.05)], axis=ax, seg=20)
    M.lathe("under", [(0, -h + 0.05), (s - 0.02, -h + 0.05)], axis=ax, seg=24)
    M.lathe(mat if style != "steel" else "black_steel", [(0, x + 0.018), (0.024, x + 0.017), (0.029, x + 0.008), (0.03, x - 0.01)], axis=ax, seg=20)
    if style != "cap":
        for i in range(nuts): a = TAU * (i + 0.5) / nuts; M.lathe("chrome", [(0, x + 0.016), (0.007, x + 0.015), (0.0095, x + 0.004), (0.0095, x - 0.01)], at=(0, 0.046 * math.sin(a), 0.046 * math.cos(a)), axis=ax, seg=6)
    return M


def light_wheel(D, w, rim, mat="hubcap", uv=None):
    """Tyre and a flat rim that carries a picture of the real one."""
    M = Model(); R, h, s, n = D / 2, w / 2, rim * 0.0254 / 2 + 0.006, 28; t = np.arange(n) * TAU / n; c = np.stack([0 * t, np.sin(t), np.cos(t)], 1); ring = lambda x, r: c * r + (x, 0, 0)
    M.loft("tyre", [ring(h * 0.90, s), ring(h, R * 0.90)], caps=False); M.loft("tyre", [ring(h, R * 0.90), ring(h * 0.72, R)], caps=False); M.loft("tyre", [ring(h * 0.72, R), ring(-h * 0.8, R)], caps=False); V = ring(h * 0.86, s)
    M.add(mat, V, np.array([(0, i, i + 1) for i in range(1, n - 1)]), np.tile((1.0, 0, 0), (n, 1)), None if uv is None else np.stack([uv[0] + uv[2] * c[:, 1], uv[1] + uv[2] * c[:, 2]], 1))
    for p in M.parts[:3]: p[3] = p[3] if (p[3] * (p[1] - (0, 0, 0))).sum() > 0 else -p[3]; f = np.cross(p[1][p[2][:, 1]] - p[1][p[2][:, 0]], p[1][p[2][:, 2]] - p[1][p[2][:, 0]]); p[2] = p[2] if (f * p[3][p[2][:, 0]]).sum() > 0 else p[2][:, ::-1]
    p = M.parts[-1]; f = np.cross(p[1][p[2][0, 1]] - p[1][p[2][0, 0]], p[1][p[2][0, 2]] - p[1][p[2][0, 0]]); p[2] = p[2] if f[0] > 0 else p[2][:, ::-1]; return M


def caliper(M, D, w, rim):
    s = rim * 0.0254 / 2; h = w / 2; M.box("cast", (h - 0.13, s * 0.42, -0.06), (h - 0.062, s * 0.86, 0.06), 0.012)


# ------------------------------------------------------------------ cars
class Car(Shell):
    """Builds a car from a table of curves and outlines (see SEDAN for the meaning of every entry)."""

    def __init__(self, c, h=0.056):
        h = c.get("mesh", h); self.c = c; self.wall = w = Wall(c["plan"], c["walls"], c["H"] + 0.6); f = {k: fn(*c[k]) for k in ("top", "crown", "belt_k", "ws", "glass", "pinch", "roof", "floor", "arch_k") if k in c}
        f.setdefault("belt_k", fn((0, 0.09), (1, 0.09))); f.setdefault("arch_k", fn((0, 1), (1, 1))); self.f = f
        self.axles = (c["front"], c["front"] + c["base"]); self.zc = c["tyre"][0] / 2 - 0.004; self.ra = c["arch"]
        bk = fn(*c["back"]) if "back" in c else None; kw, kb, rc = c.get("ws_k", 0.26), c.get("back_k", 0.22), c.get("roof_c", 0.17); g_ws, g_gl, g_rf, g_bk = c.get("fillets", (0.07, 0.10, 0.16, 0.10))
        slope = lambda q, a, b: 1 / math.hypot(1, (q(b) - q(a)) / (b - a)); H = c["H"]; cw = slope(f["ws"], H * 0.72, H * 0.93); cb = slope(bk, H * 0.75, H * 0.92) if bk else 1; cg = slope(f["glass"], H * 0.72, H * 0.9)
        self.lines = [(fn(*k["at"]), k) for k in c.get("creases", ())]

        def extra(x, y, z):
            """Pressed lines along the flanks: a sharp ridge that fades upwards, downwards and at both ends."""
            out = 0.0
            for g, k in self.lines:
                d = z - g(y); y0, y1 = k["span"]; e = k.get("ease", 0.35); out = out + k["h"] * np.exp(-np.abs(d) / np.where(d > 0, k["up"], k["down"])) * step(y0, y0 + e, y) * step(y1, y1 - e, y)
            for (y0, z0, ry, rz, h) in c.get("dents", ()): out = out - h * np.exp(-(((y - y0) / ry) ** 2 + ((z - z0) / rz) ** 2))
            return out

        def F(P):
            x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
            wl = w(x, y, z) - self.flare(y, z) - extra(x, y, z)
            low = smax(wl, z - f["top"](y) + f["crown"](y) * (x / 0.75) ** 2, f["belt_k"](y)); low = smax(low, f["floor"](y) - z if "floor" in f else c["sill"] - z, 0.03)
            gl = (x - f["glass"](z) + f["pinch"](y)) * cg; s = (f["ws"](z) + kw * x * x - y) * cw; g = smax(s, gl, g_ws)
            g = smax(g, (y - bk(z) + kb * x * x) * cb, g_bk) if bk else smax(g, wl - step(-0.32, -0.48, w.D(x, y)), g_bk)      # half a metre inside, where front and side wall are equally near, the wall field jumps
            g = np.maximum(smax(g, z - f["roof"](y) + rc * x * x, g_rf), c["belt"] - 0.09 - z)
            return smin(low, g, c.get("join", 0.012))
        W = max(x for x, _ in c["plan"]) + 0.06
        super().__init__(F, (-W, -0.12, 0.05), (W, c["L"] + 0.12, H + 0.08), h)
        for g, k in self.lines: self.score(lambda V: V[:, 2] - g(V[:, 1]))

    def flare(self, y, z):
        """Lip that swells out around the wheel openings."""
        e, w = self.c.get("lip", (0.010, 0.045)); out = 0
        for a in self.axles: d = np.hypot(y - a, z - self.zc) - self.ra; out = out + e * np.exp(-((np.maximum(d, 0) / w) ** 2)) * step(0.10, 0.22, z)
        return out

    # ---- regions, all negative inside
    def rside(self, pts, r=0.03, x0=0.25, grow=0.0):
        q = soft(pts, r); return lambda V: np.maximum(sd_poly(V[:, 1:3], q) - grow, x0 - np.abs(V[:, 0]))

    def rwall(self, pts, r=0.02, grow=0.0):
        q = self.wall.outline(pts, r); return lambda V: np.maximum(sd_poly(self.wall.uz(V), q) - grow, -0.16 - self.wall.D(np.abs(V[:, 0]), V[:, 1]))

    def rtop(self, pts, r=0.03, z0=0.5):
        q = soft([(p[1], p[0], *p[2:]) for p in pts], r); return lambda V: np.maximum(sd_poly(np.stack([np.abs(V[:, 0]), V[:, 1]], 1), q), z0 - V[:, 2])

    def rend(self, pts, y0, front=True, r=0.03, grow=0.0):
        """Outline (x, z) seen from the front or the rear."""
        q = soft(pts, r); s = 1 if front else -1; return lambda V: np.maximum(sd_poly(np.stack([np.abs(V[:, 0]), V[:, 2]], 1), q) - grow, s * (V[:, 1] - y0))

    # ---- assembly
    def assemble(self, paint="paint"):
        c, L = self.c, self.c["L"]; sill = c["sill"]; za = self.zc
        side_dir = lambda V: np.stack([-np.sign(V[:, 0]), 0 * V[:, 0], 0 * V[:, 0]], 1)
        # wheel openings, liners and underside first
        for a in self.axles:
            self.cut(lambda V: np.maximum(np.hypot(V[:, 1] - a, V[:, 2] - za) - self.ra, 0.45 - np.abs(V[:, 0])), 0)
            t = np.linspace(-0.35, math.pi + 0.35, 30); xo = c["track"] + c["tyre"][1] / 2 - 0.02
            for s in (1, -1):
                R = self.ra + 0.004; ring = np.stack([0 * t, a + R * np.cos(t), za + R * np.sin(t)], 1); self.loft("under", [ring + (s * xi, 0, 0) for xi in (xo, xo - 0.12, 0.42)], caps=False, closed=False); self.flat("under", [ring + (s * 0.42, 0, 0)])
        self.cut(lambda V: V[:, 2] - sill - 0.012, 0); q = self.wall; o = q.q[::120] - q.n[::120] * (q.T(q.u[::120], np.full(len(q.u[::120]), sill + 0.02)) + 0.004)[:, None]
        self.flat("under", [np.column_stack([np.r_[o[:, 0], -o[::-1, 0]], np.r_[o[:, 1], o[::-1, 1]], np.full(2 * len(o), sill + 0.014)])])
        self.glasshouse(); self.front(); self.rear(); self.panels(paint)
        self.panel(paint, (self.V, self.T), 0, 0.022, lipdir=lambda V: np.where((np.hypot(V[:, 1] - self.axles[0], V[:, 2] - za) < self.ra + 0.01)[:, None] | (np.hypot(V[:, 1] - self.axles[1], V[:, 2] - za) < self.ra + 0.01)[:, None], side_dir(V), -unit(grad(self.F, V))))
        self.cabin(); self.fittings(paint)
        d, w, rim = c["tyre"]; W = wheel(d, w, rim, c.get("rim", "ten"), c.get("rim_mat", "alloy")); caliper(W, d, w, rim); self.wheels = [(W, s, a, c["track"], d / 2 - 0.004) for a in self.axles for s in (1, -1)]; self.length = c["L"]
        return self

    def glasshouse(self):
        c = self.c; ym = c["front"] + c["base"] * 0.5
        for key, front, mat in (("windshield", True, "glass_front"), ("rear_glass", False, "glass_side")):
            if key not in c: continue
            R = self.rend(c[key], ym if front else ym + 0.4, front); part = self.cut(R, 0.006); r = R(part[0]); band = 0.045 if front else 0.035
            self.panel("gloss", clip(*part, -r - band), 0.003, 0); self.panel(mat, clip(*part, r + band), 0.003, 0)
        ring = self.rside(c["side_glass"], 0.03, 0.4); black = self.cut(ring, 0.003)
        for q in c["panes"]: r = self.rside(q, 0.02, 0.4); pane = clip(*black, r(black[0]) + 0.001); black = clip(*black, 0.001 - r(black[0])); self.panel("glass_side", pane, 0.007, 0)
        self.panel("gloss" if c.get("gloss_pillars", True) else "trim", black, 0.002, 0.008)
        if c.get("belt_trim"): pass

    def panels(self, paint):
        c = self.c
        if "clad" in c:      # unpainted plastic round the wheel openings and along the sills
            w, z0 = c["clad"]
            def R(V):
                r = np.minimum.reduce([np.hypot(V[:, 1] - a, V[:, 2] - self.zc) - self.ra - w for a in self.axles]); return np.maximum(smin(r, V[:, 2] - z0, 0.03), 0.45 - np.abs(V[:, 0]))
            self.panel("trim", self.cut(R, 0.002), -0.006, 0.012)
        if "bed" in c:       # open load bed
            x, y0, y1, d = c["bed"]; part = self.cut(self.rtop([(y0, -1), (y0, x), (y1, x), (y1, -1)], 0.05, 0.9), 0); V, T = part; self.bucket((V, T), d, "liner_black", "liner_black", d=(0, 0, -1))
        for name in ("bumper_f", "bumper_r"):
            if name in c: self.panel(paint, self.cut(self.rside(c[name], 0.03, 0.0), 0.0055), 0, 0.02, "under")
        if "hood" in c: self.panel(paint, self.cut(self.rtop(c["hood"], z0=c.get("hood_z", 0.55)), 0.006), 0, 0.02, "under")
        if "cowl" in c: self.panel("trim", self.cut(self.rtop(c["cowl"], 0.01, 0.6), 0), 0.012, 0)
        if "lid" in c:      # boot lid: deck and rear face in one piece
            e, y0, z0 = fn(*c["lid"]["edge"]), c["lid"]["y"], c["lid"]["z"]; R = lambda V: smax(smax(np.abs(V[:, 0]) - e(V[:, 2]), y0 + c["lid"].get("k", 0.1) * V[:, 0] ** 2 * -1 - V[:, 1], 0.03), z0 - V[:, 2], 0.03); self.panel(paint, self.cut(R, 0.006), 0, 0.02, "under")
        for q in c["doors"]: self.panel(paint, self.cut(self.rside(q, 0.03, 0.4), 0.0055), 0, 0.02, "under")
        for q in c.get("seams", ()): self.panel(paint, self.cut(self.rside(q, 0.02, 0.4), 0.004), 0, 0.012, "under")

    def front(self):
        c = self.c
        for o in c.get("openings", ()):
            part = self.cut(self.rwall(o["at"], o.get("r", 0.02)), 0.003, 0.036); self.bucket(part, o.get("depth", 0.05), o.get("wall", "trim"), o.get("back", "under"), d=(0, -1, 0) if o.get("rear") else (0, 1, 0))
            if "slats" in o: a, b, n, h = o["slats"]; self.slats(part, np.linspace(a, b, n), h, o.get("inset", 0.012), 0.018, o.get("mat", "trim"))
            if "mesh" in o: self.grid(part, o["mesh"], o.get("inset", 0.02), o.get("mat", "trim"))
            if "bar" in o: z, h, m = o["bar"]; self.slats(part, [z], h, -0.003, 0.012, m)
            if "fog" in o:
                x, z, rad = o["fog"]; p, n = self.on((x, -0.4, z), (0, 1, 0))
                self.both(lambda: (self.lathe("reflector", [(0.004, -0.02), (rad * 0.6, -0.012), (rad, 0.004)], at=p + (0, 0.03, 0), axis=(0, -1, 0), seg=24), self.lathe("lens_clear", [(0, 0.012), (rad * 0.7, 0.009), (rad, 0.004), (rad * 1.02, -0.01)], at=p + (0, 0.03, 0), axis=(0, -1, 0), seg=24), self.lathe("chrome", [(rad * 1.02, 0.0), (rad * 1.08, 0.007), (rad * 1.18, 0.004), (rad * 1.2, -0.02)], at=p + (0, 0.03, 0), axis=(0, -1, 0), seg=24)))
            if "frame" in o: w, m = o["frame"]; r = self.rwall(o["at"], o.get("r", 0.02))(part[0]); self.panel(m, clip(*part, -r - w), -0.002, 0.016)
        for lamp in c.get("headlamps", ()): self.lamp(lamp)

    def grid(self, part, p, inset, mat):
        """Mesh of a lower grille: crossing bars."""
        self.slats(part, np.arange(part[0][:, 2].min(), part[0][:, 2].max(), p), p * 0.35, inset, 0.008, mat)
        for x in np.arange(-0.6, 0.601, p * 1.6):
            V, T = band(*part, lambda V: V[:, 0], x - p * 0.16, x + p * 0.16)
            if len(T): self.panel(mat, (V, T), inset + 0.001, 0.008)

    def lamp(self, o):
        """A lamp unit: outer lens, housing, and inside it whatever `in` lists."""
        part = lens = self.cut(self.rwall(o["at"], o.get("r", 0.02)), 0.0055, 0.036)
        for q in o.get("fields", ()): z = self.rwall(q["at"], q.get("r", 0.01)); f = clip(*lens, z(lens[0]) + 0.001); lens = clip(*lens, 0.001 - z(lens[0])); self.panel(q["mat"], f, 0.001, 0.004)
        self.panel(o.get("lens", "lens_clear"), lens, 0.001, 0.004); d = o.get("depth", 0.06); front = not o.get("rear"); dy = np.array((0, 1.0 if front else -1.0, 0)); self.bucket(part, d, o.get("wall", "gloss"), o.get("back", "alloy_dark"), d=dy)
        r = self.rwall(o["at"], o.get("r", 0.02))
        for q in o.get("zones", ()):      # differently coloured fields and light guides inside the lens
            z = self.rwall(q["at"], q.get("r", 0.012)); sub = clip(*part, np.maximum(z(part[0]), r(part[0]) + 0.004)); self.panel(q["mat"], sub, q.get("inset", 0.012), q.get("lip", 0.01))
        for x, z, rad, kind in o.get("in", ()):
            p, n = self.on((x, -0.3 if front else self.c["L"] + 0.3, z), dy); deep = o.get("sink", 0.03); f = -dy
            def one():
                if kind == "bowl": self.lathe("reflector", [(rad * 0.18, -0.052), (rad * 0.55, -0.038), (rad * 0.85, -0.014), (rad, 0.004), (rad * 1.05, 0.004)], at=p + dy * deep, axis=f, seg=36); self.lathe("chrome", [(0, -0.016), (0.011, -0.018), (0.013, -0.03), (0.013, -0.052)], at=p + dy * deep, axis=f, seg=16)
                elif kind == "lens": self.lathe("lens_clear", [(0, 0.020), (rad * 0.5, 0.016), (rad * 0.85, 0.005), (rad, -0.008)], at=p + dy * deep, axis=f, seg=28); self.lathe("gloss", [(0, -0.03), (rad * 0.98, -0.03), (rad, -0.004), (rad * 1.18, 0.004), (rad * 1.28, -0.004), (rad * 1.3, -0.04)], at=p + dy * deep, axis=f, seg=28); self.lathe("reflector", [(0, -0.026), (rad * 0.7, -0.022), (rad * 0.95, -0.008)], at=p + dy * deep, axis=f, seg=20)
                elif kind == "amber": self.lathe("lens_amber", [(0, 0.004), (rad * 0.7, 0.0), (rad, -0.012)], at=p + dy * deep, axis=f, seg=20)
            self.both(one)

    def rear(self):
        c = self.c
        for lamp in c.get("taillamps", ()): self.lamp({**lamp, "rear": True})
        for o in c.get("openings_r", ()):
            part = self.cut(self.rwall(o["at"], o.get("r", 0.02)), o.get("gap", 0.003), 0.026)
            if o.get("flush"): self.panel(o["mat"], part, o.get("inset", 0.002), 0.012)
            else: self.bucket(part, o.get("depth", 0.03), o.get("wall", "trim"), o.get("back", "trim"), d=(0, -1, 0))

    def cabin(self):
        """What shows through the glass: lining, floor, dashboard, wheel, seats and headrests."""
        c = self.c; H = c["H"]; y0 = c["front"] + 0.35; F = lambda P: self.F(P) + 0.035; V, T = net(F, (-1.05, y0 - 0.2, 0.3), (1.05, c["L"] - 0.05, H), 0.07); V = settle(F, V, 2)
        ym = c["front"] + c["base"] * 0.5; cuts = [self.rend(c["windshield"], ym, True, grow=0.02), self.rside(c["side_glass"], 0.03, 0.4, grow=0.012)] + ([self.rend(c["rear_glass"], ym + 0.4, False, grow=0.02)] if "rear_glass" in c else [])
        zb = c.get("belt", H * 0.66); self.lining = None
        for R in cuts: V, T = clip(V, T, -R(V))
        V, T = clip(V, T, y0 - V[:, 1]); up = V[T].mean(1)[:, 2] > zb + 0.12; N = -unit(grad(F, V)); self.add("liner", V, T[up][:, ::-1], N); self.add("cabin", V, T[~up][:, ::-1], N)
        W = float(self.f["glass"](zb)) - 0.10; dash = c["dash"]; hip = c.get("hip", 0.52); X = W * 0.5
        self.blob("dash", lambda P: smax(smax(np.abs(P[:, 0]) - W, np.abs(P[:, 1] - dash - 0.10 * (P[:, 0] / W) ** 2) - 0.24, 0.05), smax(P[:, 2] - zb + 0.03 - 0.045 * np.exp(-((P[:, 0] - X) / 0.17) ** 2) + 0.25 * np.maximum(P[:, 1] - dash - 0.05, 0), zb - 0.35 - P[:, 2], 0.05), 0.05), (-W - 0.05, dash - 0.35, zb - 0.42), (W + 0.05, dash + 0.45, zb + 0.1), 0.05)
        t = np.linspace(0, TAU, 33); C = np.array((X, dash + 0.34, zb - 0.045)); A = turn("x", c.get("wheel_tilt", 28)); ring = np.stack([0.185 * np.cos(t), 0 * t, 0.185 * np.sin(t)], 1) @ A.T + C; self.tube("dash", ring, 0.0145, 8, caps=False); self.lathe("dash", [(0, 0.02), (0.05, 0.015), (0.065, -0.02)], at=C, axis=A @ (0, 1, 0), seg=14)
        for a in (0, 180, 270): q = np.array([math.cos(math.radians(a)), 0, math.sin(math.radians(a))]); self.tube("dash", [C + A @ (q * 0.05), C + A @ (q * 0.18)], 0.013, 6)
        self.tube("dash", [C, C + A @ (0, -0.25, 0)], 0.035, 8)
        for y, xs in c["seats"]:
            for x, w in xs: self.seat(x, y, hip, w)
        if "mirror_in" not in c: p, n = self.on((0, -0.5, H * 0.90), (0, 1, 0)); self.box("gloss", p + (-0.11, 0.05, -0.05), p + (0.11, 0.075, 0.02), 0.012)

    def seat(self, x, y, hip, w=0.25):
        lean = 0.42
        def F(P):
            X, Y, Z = P[:, 0] - x, P[:, 1] - y, P[:, 2] - hip; side = np.abs(X)
            cushion = smax(smax(side - w, np.abs(Y + 0.02) - 0.26, 0.08), np.abs(Z + 0.02 + 0.12 * Y - 0.05 * step(w * 0.6, w, side)) - 0.09, 0.07); b = Y - 0.20 - lean * np.maximum(Z, -0.1); back = smax(smax(side - w * (1 - 0.18 * step(0.25, 0.6, Z)), np.abs(b + 0.02 * step(w * 0.6, w, side)) - 0.075, 0.07), np.abs(Z - 0.27) - 0.32, 0.09)
            head = smax(smax(side - 0.125, np.abs(b) - 0.05, 0.05), np.abs(Z - 0.70) - 0.085, 0.07) if w < 0.4 else smax(smax(np.abs(side - w * 0.55) - 0.12, np.abs(b) - 0.045, 0.05), np.abs(Z - 0.67) - 0.07, 0.06)
            return np.minimum(smin(cushion, back, 0.03), head)
        self.blob("seat", F, (x - w - 0.04, y - 0.34, hip - 0.16), (x + w + 0.04, y + 0.68, hip + 0.82), 0.078)

    def fittings(self, paint):
        c = self.c
        for y, z in c["handles"]: self.both(lambda: self.handle(paint if c.get("handle_mat", "paint") == "paint" else c["handle_mat"], y, z))
        self.both(lambda: self.mirror_unit(paint, *c["mirror"]))
        for s, x0, x1, y0, y1 in c.get("wipers", ()): self.wiper(x0, y0, x1, y1)
        for f in c.get("plates", ()): self.number_plate(*f)
        if "rails" in c:
            y0, y1, x = c["rails"]; q = np.array([self.above(x + 0.0 * t, y)[0] + (0, 0, 0.045 * step(y0, y0 + 0.12, y) * step(y1, y1 - 0.12, y) + 0.004) for t, y in enumerate(np.linspace(y0, y1, 24))]); self.both(lambda: self.tube("alloy", q, 0.014, 8, squash=(1.2, 0.8)))
        if "steps" in c: y0, y1, z = c["steps"]; self.both(lambda: (self.box("trim", (c["track"] + 0.03, y0, z - 0.03), (c["track"] + 0.17, y1, z + 0.025), 0.02), self.box("alloy", (c["track"] + 0.05, y0 + 0.05, z + 0.0255), (c["track"] + 0.15, y1 - 0.05, z + 0.029))))
        if "antenna" in c: x, y = c["antenna"]; p, n = self.above(x, y); self.tube("trim", [p, p + (0, 0.05, 0.05), p + (0, 0.30, 0.27)], [0.012, 0.004, 0.002], 6)
        for f in c.get("extras", ()): f(self, paint)

    def handle(self, mat, y, z, w=0.105):
        """Bow handle over a shallow dish."""
        p, n = self.side(y, z); t = np.linspace(-1, 1, 11); base = np.array([self.side(y + s * w, z + 0.004 * s)[0] for s in t]); lift = 0.030 * (1 - np.abs(t) ** 4) + 0.002; self.tube(mat, base + n * lift[:, None], 0.0125 * (1 - 0.35 * np.abs(t) ** 3), 8, squash=(1.1, 0.75), up=n)

    def mirror_unit(self, paint, y, z, w=0.20, h=0.135, mat=None):
        """Door mirror on a short foot, glass to the rear."""
        p, n = self.side(y, z); c = p + np.array((w * 0.62, -0.02, h * 0.55)); a, b, d = w / 2, h / 2, 0.075
        F = lambda P: smax((np.abs((P[:, 0] - c[0]) / a) ** 3.4 + np.abs((P[:, 2] - c[2] + 0.16 * (P[:, 0] - c[0])) / (b * (1 - 0.9 * (P[:, 0] - c[0])))) ** 3.4 + np.maximum(-(P[:, 1] - c[1] - 0.03 - 0.12 * (P[:, 0] - c[0])) / d, 0) ** 2.4) ** (1 / 2.8) * 0.06 - 0.06, P[:, 1] - c[1] - 0.035 + 0.10 * (P[:, 0] - c[0]), 0.012)
        if LIGHT[0]: V, T = net(F, c - (a + 0.05, d + 0.05, b + 0.05), c + (a + 0.05, 0.09, b + 0.05), 0.026); V = settle(F, V); k, T, _ = thin(V, T, np.zeros(len(T), int), 26); self.add(mat or paint, V[k], T, unit(grad(F, V[k]))); return self.tube("trim", [p - n * 0.01, c + (-w * 0.30, 0.0, -h * 0.30)], 0.03, 3)
        V, T = net(F, c - (a + 0.03, d + 0.03, b + 0.03), c + (a + 0.03, 0.07, b + 0.03), 0.013); V = settle(F, V); N = unit(grad(F, V)); g = N[T].mean(1)[:, 1] > 0.9; self.add(mat or paint, V, T[~g], N); G, S = V.copy(), T[g]; self.add("trim", G, S, N)
        inner = np.unique(S); q = c + (G - c) * (0.88, 1, 0.85) + (0, 0.003, 0); self.add("chrome", q, S, N); self.tube("trim", [p - n * 0.01, p + (0.03, 0, 0.012), c + (-w * 0.30, 0.0, -h * 0.30)], [0.030, 0.026, 0.024], 10, squash=(1.0, 0.6))

    def wiper(self, x0, y0, x1, y1):
        """Arm and blade lying on the windscreen between two places seen from above."""
        P = [self.above(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t) for t in np.linspace(0, 1, 9)]; q = np.array([p + n * 0.012 for p, n in P]); self.tube("trim", q, 0.0055, 6); k = np.array([p + n * (0.028 if i < 5 else 0.02) for i, (p, n) in enumerate(P[:6])]) + (0, -0.02, 0); self.tube("trim", k, [0.010, 0.009, 0.008, 0.007, 0.006, 0.005], 6)

    def number_plate(self, x, z, front, tilt=0.0, w=0.39, h=0.14):
        p, n = self.on((x, -0.5 if front else self.c["L"] + 0.5, z), (0, 1 if front else -1, 0)); s = -1 if front else 1; o = np.array((x, p[1] + s * 0.012, z)); a = np.array((-s * w / 2, 0, 0)); b = turn("x", tilt * s) @ (0, 0, h / 2)
        self.plate("plate_car", [o - a - b, o + a - b, o + a + b, o - a + b], (0, -s * 0.006, 0), [(0, 0), (1, 0), (1, 1), (0, 1)], "white_plastic")


# ------------------------------------------------------------------ two wheels
def pod(P, y0, y1, top, bot, wide, n=2.6, k=0.04):
    """Rounded fairing drawn by its side view (top and bottom line) and its half width along y."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; t, b, w = top(y), bot(y), np.maximum(wide(y), 0.004); h = np.maximum((t - b) / 2, 0.004); m = (t + b) / 2
    return smax((((x / w) ** n + (np.abs(z - m) / h) ** n) ** (1 / n) - 1) * np.minimum(w, h), np.maximum(y0 - y, y - y1), k)


def capsule(P, a, b, r):
    a, b = np.array(a, float), np.array(b, float); d = b - a; t = np.clip((P - a) @ d / (d @ d), 0, 1); return np.linalg.norm(P - a - t[:, None] * d, axis=1) - r


def bike_wheel(M, y, z, R, w, rim, mat="alloy", style="five", disc=None, hub=0.030, drum=False):
    """Motorcycle or bicycle wheel standing in the plane x = 0."""
    at, ax = (0, y, z), (1, 0, 0); g = R - rim; half = [(rim - 0.004, w * 0.33), (rim + 0.007, w * 0.42), (rim + 0.30 * g, w * 0.5), (rim + 0.62 * g, w * 0.49), (R - 0.16 * g, w * 0.36), (R - 0.03 * g, w * 0.17), (R, w * 0.05)]
    M.lathe("tyre", half + [(r, -x) for r, x in reversed(half)], at, ax, 44, 60); M.lathe(mat, [(rim + 0.004, w * 0.36), (rim + 0.004, w * 0.40), (rim - 0.010, w * 0.36), (rim - 0.016, w * 0.12), (rim - 0.016, -w * 0.12), (rim - 0.010, -w * 0.36), (rim + 0.004, -w * 0.40), (rim + 0.004, -w * 0.36)], at, ax, 44, 40)
    M.lathe(mat if not drum else "cast", [(0, 0.052), (0.012, 0.052), (0.014, 0.045), (hub, 0.040), (hub, -0.040), (0.014, -0.045), (0.012, -0.052), (0, -0.052)], at, ax, 20)
    if drum: M.lathe("cast", [(0.018, 0.050), (0.058, 0.044), (0.064, 0.036), (0.064, -0.030), (0.03, -0.036)], at, ax, 28)
    c = np.array(at, float)
    if style == "wire":
        n = 0 if LIGHT[0] else 36
        for i in range(n):
            a = TAU * i / n; b = a + (0.42 if i % 4 < 2 else -0.42); x = 0.030 if i % 2 else -0.030; M.tube("chrome", [c + (x, hub * math.sin(b), hub * math.cos(b)), c + (0, (rim - 0.012) * math.sin(a), (rim - 0.012) * math.cos(a))], 0.0014, 4, caps=False)
    else:
        n = {"five": 5, "six": 6, "ten": 5}[style]
        for i in range(n):
            a = TAU * i / n; q = lambda r, da=0.0: c + (0, r * math.sin(a + da), r * math.cos(a + da))
            for e in ((0,) if style != "ten" else (-0.16, 0.16)): M.tube(mat, [q(hub * 0.8, e * 0.2), q((hub + rim) / 2, e * 0.7 + 0.05), q(rim - 0.008, e)], [0.016, 0.011, 0.014], 8, caps=False, squash=(0.75, 1.0), up=(1, 0, 0))
    if disc: x, r = disc; M.lathe("disc", [(r * 0.62, x + 0.0018), (r, x + 0.0018), (r, x - 0.0018), (r * 0.62, x - 0.0018)], at, ax, 32); M.lathe("black_steel", [(hub * 0.8, x), (r * 0.66, x)], at, ax, 6)


def mudguard(M, mat, y, z, R, w, a0, a1, drop=0.03, taper=(0.55, 0.8)):
    """Curved guard around a wheel between two angles, 0 is straight up and positive runs backwards."""
    t = np.linspace(math.radians(a0), math.radians(a1), 6 if LIGHT[0] else 22); e = np.linspace(-1, 1, 5 if LIGHT[0] else 11); k = 1 - (1 - np.array(taper)[(t > t.mean()).astype(int)]) * np.clip(np.abs(t - t.mean()) / (t[-1] - t[0]) * 2.0 - 0.45, 0, 1) ** 1.5; rows = []
    for a, q in zip(t, k): r = R + 0.004 - drop * np.abs(e) ** 2.6; rows.append(np.stack([e * w * q, y + r * np.sin(a), z + r * np.cos(a)], 1))
    V = np.array(rows).reshape(-1, 3); T = grid_faces(len(t), len(e)); N = smooth_normals(V, T); N = N if (N * (V - (0, y, z))).sum() > 0 else -N; T = T if (np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]) * N[T[:, 0]]).sum() > 0 else T[:, ::-1]
    M.add(mat, V, T, N); LIGHT[0] or M.add("trim", V - N * 0.003, T[:, ::-1], -N)


def shock(M, a, b, coil="gold", r=0.024):
    """Spring and damper between two eyes."""
    a, b = np.array(a, float), np.array(b, float); d = unit(b - a); L = np.linalg.norm(b - a)
    if LIGHT[0]: return M.tube(coil, [a + d * L * 0.12, b], r * 0.95, 5)
    s = unit(np.cross(d, (1, 0, 0))); u = np.cross(d, s); M.tube("chrome", [a, b], 0.008, 8); M.tube("black_steel", [a + d * L * 0.0, a + d * L * 0.30], 0.015, 10)
    t = np.linspace(0, 1, 90); q = t * TAU * 8; M.tube(coil, a + d * (L * (0.14 + 0.72 * t))[:, None] + (s * np.cos(q)[:, None] + u * np.sin(q)[:, None]) * r, 0.0045, 5); [M.lathe("black_steel", [(0, -0.008), (r * 1.15, -0.008), (r * 1.15, 0.008), (0, 0.008)], a + d * L * f, d, 14) for f in (0.12, 0.88)]


def handlebar(M, y, z, w=0.33, sweep=0.09, rise=0.02, cover=True, lever="alloy"):
    """Bar with grips, levers, switches and mirrors, symmetrical; M is moved later when the bars are turned."""
    e = np.linspace(-1, 1, 15); M.tube("black_steel", np.stack([e * w, y + sweep * np.abs(e) ** 1.6, z + rise * np.abs(e)], 1), 0.011, 8)
    def one():
        p = np.array((w * 0.62, y + sweep * 0.62**1.6, z + rise * 0.62)); q = np.array((w * 1.06, y + sweep * 1.06**1.6, z + rise * 1.06)); M.tube("rubber", [p, q], 0.0165, 10); M.lathe("black_steel", [(0, 0.012), (0.012, 0.010), (0.014, 0)], q, q - p, 10); M.box("trim", p + (-0.052, -0.022, -0.020), p + (-0.004, 0.022, 0.024), 0.008)
        M.tube(lever, [p + (-0.03, -0.030, 0.0), p + (0.02, -0.055, -0.004), q + (-0.02, -0.052, -0.010)], [0.0065, 0.0055, 0.0045], 6, squash=(1.3, 0.7)); m = p + (0.045, -0.02, 0.19); M.tube("black_steel", [p + (-0.03, 0, 0.02), p + (-0.02, -0.004, 0.07), m + (-0.045, 0.0, -0.03)], 0.0045, 6)
        G = lambda P: np.maximum(((np.abs(P[:, 0] - m[0]) / 0.062) ** 3 + (np.abs(P[:, 2] - m[2] + 0.2 * (P[:, 0] - m[0])) / 0.040) ** 3 + np.maximum(-(P[:, 1] - m[1] - 0.004) / 0.026, 0) ** 2.5) ** (1 / 2.8) * 0.03 - 0.03, P[:, 1] - m[1] - 0.008); M.blob("trim", G, m - 0.075, m + 0.075, 0.013)
        t = np.arange(20) * TAU / 20; k = (np.abs(np.cos(t)) ** 3 + np.abs(np.sin(t)) ** 3) ** (-1 / 3); x = 0.054 * k * np.cos(t); M.flat("chrome", [np.stack([m[0] - x, 0 * t + m[1] + 0.0092, m[2] + 0.033 * k * np.sin(t) + 0.2 * x], 1)])
    i = M.mark(); one(); M.mirror(i)


def mc_plate(M, p, tilt, w=0.225, h=0.115, front=False):
    """Number plate standing at p, facing the rear or the front."""
    f = -1 if front else 1; b = turn("x", tilt * f) @ (0, 0, h / 2); a, o = np.array((-f * w / 2, 0, 0)), np.array(p, float); M.plate("plate_car" if w > 0.3 else "plate_bike", [o - a - b, o + a - b, o + a + b, o - a + b], (0, -f * 0.003, 0), [(0, 0), (1, 0), (1, 1), (0, 1)], "white_plastic")


def top_box(M, y, z, mat="trim"):
    """Parcel box on a rear rack."""
    if LIGHT[0]:
        def ring(h, e=0.0): a, b, c = 0.205 + 0.12 * h + e, 0.185 + 0.10 * h + e, 0.045; return np.array([(a, b - c), (a - c, b), (c - a, b), (-a, b - c), (-a, c - b), (c - a, -b), (a - c, -b), (a, c - b)]) @ np.eye(2, 3) + (0, y, z + h)
        M.loft(mat, [ring(0.004), ring(0.182)], caps=False); M.loft(mat, [ring(0.182, 0.010), ring(0.262, 0.010), ring(0.296, -0.032)]); M.box("red_plastic", (-0.15, y + 0.212, z + 0.150), (0.15, y + 0.216, z + 0.172)); M.box("black_steel", (-0.09, y - 0.16, z - 0.014), (0.09, y + 0.15, z)); return
    F = lambda P: smax(smax(np.abs(P[:, 0]) - 0.205 - 0.12 * (P[:, 2] - z), np.abs(P[:, 1] - y) - 0.185 - 0.10 * (P[:, 2] - z), 0.05), np.abs(P[:, 2] - z - 0.15) - 0.145, 0.05); S = Shell(F, (-0.28, y - 0.27, z - 0.03), (0.28, y + 0.27, z + 0.33), 0.03); S.panel(mat, S.cut(lambda V: V[:, 2] - z - 0.185, 0.006), 0, 0.01); S.panel(mat, (S.V, S.T), 0, 0.01)
    M.merge(S); M.box("red_plastic", (-0.15, y + 0.192, z + 0.150), (0.15, y + 0.203, z + 0.172), 0.004); M.box("black_steel", (-0.09, y - 0.16, z - 0.014), (0.09, y + 0.15, z), 0.004)
    for x in (-0.07, 0.07): M.tube("black_steel", [(x, y - 0.16, z - 0.01), (x, y - 0.05, z - 0.045), (x, y + 0.02, z - 0.10)], 0.007, 6)


def helmet(M, p, mat="white_plastic", yaw=0.0):
    p = np.array(p, float); mat = "helmet" if mat == "gloss" else mat; F = lambda P: smax(((((P[:, 0] - p[0]) / 0.122) ** 2 + ((P[:, 1] - p[1]) / 0.150) ** 2 + ((P[:, 2] - p[2]) / 0.135) ** 2) ** 0.5 - 1) * 0.13, p[2] - 0.115 - P[:, 2], 0.03); S = Shell(F, p - 0.18, p + 0.18, 0.024); q = soft([(-0.17, -0.055), (0.0, -0.075), (0.02, 0.055), (-0.17, 0.045)], 0.03)
    S.panel("glass_dark", S.cut(lambda V: np.maximum(sd_poly(V[:, 1:] - p[1:], q), 0 * V[:, 0] - 1), 0.002), -0.002, 0.004); S.panel(mat, (S.V, S.T), 0, 0.01); M.merge(S, turn("z", yaw) if yaw else None, p - (turn("z", yaw) @ p) if yaw else (0, 0, 0))


def lean(M, deg=8.0, steer=0.0, head=None, i0=0, i1=0):
    """Parks a bike on its side stand: bars turned about the steering head, then the whole bike tipped to its left."""
    if steer:
        a, d = np.array(head[0], float), unit(np.array(head[1], float)); R = turn(d, steer)
        for p in M.parts[i0:i1]: p[1] = (p[1] - a) @ R.T + a; p[3] = p[3] @ R.T
    return M.move(0, turn("y", deg))


def scooter(v):
    """Automatic scooter of the kind most students ride: flat floor, small alloy wheels, V-shaped lamp in the apron."""
    M = Model(); paint, rim = "paint", v.get("rim", "black_steel"); fy, ry, fz, rz = 0.300, 1.575, 0.252, 0.260
    # what turns with the bars comes first
    bike_wheel(M, fy, fz, 0.252, 0.085, 0.182, rim, v.get("spokes", "five"), (0.050, 0.095)); mudguard(M, paint, fy, fz, 0.270, 0.062, -62, 78, 0.05, (0.35, 0.75))
    head = ((0, 0.52, 0.72), (0, 0.44, 0.90))
    for x in (-0.066, 0.066): M.tube("black_steel", [(x, fy, fz), (x, fy + 0.100, fz + 0.205)], 0.019, 10); M.tube("chrome", [(x, fy + 0.100, fz + 0.205), (x, fy + 0.155, fz + 0.317)], 0.0135, 8); M.box("cast", (x - 0.017, fy - 0.022, fz - 0.03), (x + 0.017, fy + 0.026, fz + 0.03), 0.008)
    M.box("cast", (0.048, fy + 0.055, fz + 0.035), (0.082, fy + 0.105, fz + 0.095), 0.01); M.tube("trim", [(0.07, fy + 0.09, fz + 0.09), (0.085, fy + 0.13, fz + 0.24), (0.05, fy + 0.20, fz + 0.42)], 0.0045, 5)
    top, bot, wid = fn((0.49, 0.945), (0.56, 0.985), (0.66, 1.020), (0.80, 1.012)), fn((0.49, 0.915), (0.60, 0.915), (0.72, 0.940), (0.80, 0.965)), fn((0.49, 0.050), (0.55, 0.125), (0.66, 0.205), (0.74, 0.200), (0.80, 0.10))
    S = Shell(lambda P: pod(P, 0.495, 0.775, top, bot, wid, 2.0, 0.035), (-0.24, 0.46, 0.86), (0.24, 0.82, 1.08), 0.02); dial = S.cut(lambda V: np.maximum(np.hypot(V[:, 0] / 0.085, (V[:, 1] - 0.695) / 0.052) * 0.06 - 0.06, 0.96 - V[:, 2]), 0.002); S.panel("glass_dark", dial, 0.001, 0.004); S.bucket(dial, 0.02, "trim", "dash", d=(0, 0, -1)); S.panel("trim" if v.get("dark_top") else paint, (S.V, S.T), 0, 0.01); M.merge(S)
    handlebar(M, 0.655, 0.985); n1 = M.mark()
    # apron and leg shield
    yf, yb, w = fn((0.30, 0.62), (0.42, 0.520), (0.55, 0.455), (0.68, 0.440), (0.80, 0.468), (0.90, 0.515), (0.99, 0.57)), fn((0.30, 0.70), (0.55, 0.672), (0.80, 0.690), (0.99, 0.72)), fn((0.29, 0.06), (0.42, 0.125), (0.56, 0.180), (0.70, 0.215), (0.82, 0.200), (0.92, 0.165), (0.99, 0.13))
    def apron(P): x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; W = w(z); f = (yf(z) + 0.165 * (np.minimum(x / W, 1.3)) ** 1.8 - y) * 0.72; return smax(smax(smax(f, y - yb(z) - 0.05 * (x / W) ** 2, 0.03), (x - W) * 0.9, 0.03), np.abs(z - 0.630) - 0.330, 0.03)
    S = Shell(apron, (-0.26, 0.40, 0.27), (0.26, 0.80, 1.02), 0.022); ym = lambda V: V[:, 1] - 0.62; front = lambda q, r=0.012: (lambda V, q=soft(q, r): np.maximum(sd_poly(np.stack([np.abs(V[:, 0]), V[:, 2]], 1), q), ym(V)))
    lamp = S.cut(front([(-1, 0.705), (0.085, 0.722), (0.158, 0.792), (0.150, 0.838), (0.095, 0.806), (-1, 0.778)]), 0.003, 0.014); S.panel("lens_clear", lamp, 0.001, 0.003); S.bucket(lamp, 0.045, "gloss", "facet", d=(0, 1, 0)); S.slats(lamp, [0.752], 0.006, 0.012, 0.02, "gloss")
    sig = S.cut(front([(0.166, 0.640), (0.198, 0.690), (0.196, 0.780), (0.176, 0.760)], 0.006), 0.002, 0.012); S.panel("lens_amber", sig, 0.0, 0.004); S.bucket(sig, 0.02, "reflector", "reflector", d=(0, 1, 0))
    nose = S.cut(front([(-1, 0.30), (0.10, 0.30), (0.145, 0.48), (0.105, 0.600), (-1, 0.565)], 0.02), 0.003, 0.02); S.panel(v.get("accent", "trim"), nose, 0.004, 0.01)
    if "stripe" in v: S.panel(v["stripe"], S.cut(front([(0.10, 0.62), (0.185, 0.565), (0.200, 0.605), (0.09, 0.665)], 0.004), 0.0, 0.014), 0.0, 0.0)
    S.panel("trim", S.cut(lambda V: 0.012 + yb(V[:, 2]) - 0.03 - V[:, 1] + 0.05 * (np.abs(V[:, 0]) / w(V[:, 2])) ** 2, 0.003), 0, 0.01); S.panel(paint, (S.V, S.T), 0, 0.01); M.merge(S)
    # floor, tail and seat
    F = lambda P: smax(smax(np.abs(P[:, 0]) - 0.168 + 0.05 * np.maximum(0.72 - P[:, 1], 0), np.abs(P[:, 1] - 0.80) - 0.235, 0.05), np.abs(P[:, 2] - 0.305) - 0.045, 0.03); M.blob("trim", F, (-0.2, 0.54, 0.24), (0.2, 1.06, 0.37), 0.024)
    top, bot, wid = fn((0.92, 0.672), (1.15, 0.700), (1.45, 0.742), (1.70, 0.778), (1.84, 0.790)), fn((0.92, 0.300), (1.08, 0.360), (1.25, 0.470), (1.50, 0.585), (1.70, 0.665), (1.84, 0.715)), fn((0.92, 0.120), (1.05, 0.168), (1.30, 0.172), (1.55, 0.128), (1.75, 0.074), (1.84, 0.048))
    S = Shell(lambda P: pod(P, 0.935, 1.815, top, bot, wid, 3.2, 0.04), (-0.22, 0.88, 0.26), (0.22, 1.88, 0.84), 0.024); yz = lambda q, r=0.02: (lambda V, q=soft(q, r): sd_poly(V[:, 1:], q))
    tail = S.cut(yz([(1.735, 0.60), (1.700, 0.90), (1.9, 0.90), (1.9, 0.60)]), 0.003, 0.014); S.panel("lens_red", tail, 0.0, 0.004); S.bucket(tail, 0.02, "reflector", "facet", d=(0, -1, 0)); S.panel("trim", S.cut(yz([(0.8, 0.2), (0.8, 0.520), (1.08, 0.500), (1.36, 0.575), (1.60, 0.655), (1.60, 0.2)], 0.05), 0.003), 0.003, 0.01)
    if "stripe" in v: S.panel(v["stripe"], S.cut(yz([(1.10, 0.560), (1.42, 0.660), (1.64, 0.735), (1.40, 0.690), (1.12, 0.610)], 0.008), 0.0, 0.014), 0.0, 0.0)
    S.panel(paint, (S.V, S.T), 0, 0.01); M.merge(S)
    st, sb, sw = fn((0.88, 0.730), (0.98, 0.778), (1.18, 0.782), (1.28, 0.800), (1.45, 0.826), (1.68, 0.812)), fn((0.88, 0.690), (1.2, 0.700), (1.68, 0.765)), fn((0.88, 0.075), (1.02, 0.125), (1.25, 0.148), (1.50, 0.125), (1.68, 0.085)); S = Shell(lambda P: pod(P, 0.895, 1.665, st, sb, sw, 2.8, 0.05), (-0.2, 0.84, 0.64), (0.2, 1.72, 0.87), 0.024); S.panel(v.get("saddle", "saddle"), (S.V, S.T), 0, 0); M.merge(S)
    t = np.linspace(-1, 1, 15); M.tube(v.get("rail", "black_steel"), np.stack([0.105 * np.sign(t) * np.abs(t) ** 0.6, 1.80 - 0.36 * np.abs(t) ** 2.4, 0.835 - 0.018 * np.abs(t)], 1), 0.011, 8)
    # drive unit, exhaust and what hangs below
    bike_wheel(M, ry, rz, 0.260, 0.100, 0.184, rim, v.get("spokes", "five"), drum=True); cv = lambda P: smax(capsule(P * (0, 1, 1), (0, 1.10, 0.285), (0, 1.56, 0.262), 0.098), np.abs(P[:, 0] - 0.105) - 0.042, 0.03); M.blob("cast", cv, (0.04, 0.97, 0.15), (0.17, 1.70, 0.41), 0.022); M.lathe("trim", [(0, 0.012), (0.045, 0.010), (0.055, 0)], (0.146, 1.12, 0.285), (1, 0, 0), 20); M.lathe("cast", [(0, 0.010), (0.035, 0.008), (0.042, 0)], (0.146, 1.53, 0.262), (1, 0, 0), 18)
    M.box("cast", (-0.09, 0.985, 0.215), (0.07, 1.22, 0.42), 0.03); M.box("trim", (-0.02, 1.06, 0.39), (0.135, 1.34, 0.52), 0.03); shock(M, (0.115, 1.560, 0.330), (0.105, 1.430, 0.660), v.get("coil", "black_steel")); M.tube("exhaust", [(-0.05, 1.05, 0.25), (-0.10, 1.08, 0.175), (-0.145, 1.18, 0.185), (-0.155, 1.28, 0.235)], 0.014, 8)
    M.tube("black_steel", [(-0.160, 1.24, 0.225), (-0.165, 1.32, 0.250), (-0.172, 1.70, 0.350), (-0.172, 1.745, 0.362)], [0.030, 0.052, 0.056, 0.044], 18); M.tube(v.get("shield", "exhaust"), [(-0.196, 1.36, 0.275), (-0.206, 1.62, 0.345)], [0.030, 0.034], 10, squash=(1.4, 0.6), up=(1, 0, 0)); M.tube("exhaust", [(-0.172, 1.74, 0.361), (-0.172, 1.765, 0.368)], 0.013, 8)
    mudguard(M, "trim", ry, rz, 0.300, 0.075, 20, 62, 0.03, (1, 0.8)); M.box("trim", (-0.055, 1.765, 0.590), (0.055, 1.800, 0.730), 0.012); M.box("trim", (-0.085, 1.80, 0.470), (0.085, 1.815, 0.640), 0.006, turn("x", -12)); mc_plate(M, (0, 1.840, 0.555), -14)
    for x in (-0.135, 0.135): M.tube("trim", [(x * 0.3, 1.78, 0.655), (x * 0.75, 1.79, 0.655)], 0.007, 6); M.lathe("amber_plastic", [(0, 0.032), (0.014, 0.024), (0.019, 0.006), (0.017, -0.012), (0, -0.018)], (x, 1.79, 0.655), (0, 1, 0), 12)
    M.tube("black_steel", [(0.095, 1.03, 0.235), (0.215, 1.09, 0.036)], 0.0085, 7); M.box("black_steel", (0.200, 1.065, 0.026), (0.245, 1.115, 0.036), 0.003); M.tube("black_steel", [(-0.11, 1.10, 0.19), (-0.14, 1.27, 0.13), (0.14, 1.27, 0.13), (0.11, 1.10, 0.19)], 0.009, 6)
    if v.get("box"): top_box(M, 1.80, 0.850, v.get("boxmat", "trim"))
    if v.get("helmet"): helmet(M, (0.30, 0.70, 0.87) if v["helmet"] == "bar" else (0, 1.25, 0.93), v.get("helmet_mat", "white_plastic"), 40)
    return lean(M, v.get("lean", 8), v.get("steer", 22), head, 0, n1)


def underbone(v):
    """Step-through motorcycle with 17 inch wheels and a horizontal engine, the other common machine in the rows."""
    M = Model(); paint, rim = "paint", v.get("rim", "chrome"); fy, ry, fz, rz = 0.310, 1.555, 0.282, 0.284; spokes = v.get("spokes", "wire")
    bike_wheel(M, fy, fz, 0.282, 0.072, 0.222, rim, spokes, (0.052, 0.110) if v.get("disc", True) else None, drum=not v.get("disc", True)); mudguard(M, v.get("guard", paint), fy, fz, 0.300, 0.052, -28, 92, 0.035, (0.5, 0.7)); head = ((0, 0.55, 0.78), (0, 0.42, 0.90)); up = np.array((0, 0.235, 0.480))
    for x in (-0.070, 0.070): a = np.array((x, fy, fz)); M.tube("cast" if not v.get("dark") else "black_steel", [a, a + up * 0.52], 0.0195, 10); M.tube("chrome", [a + up * 0.52, a + up * 1.02], 0.0130, 8); M.tube("rubber", [a + up * 0.50, a + up * 0.56], 0.0215, 8); M.tube("trim", [a + (0, 0.03, 0.03), a + (0, 0.07, 0.20)], 0.006, 5)
    M.box("black_steel", (-0.088, fy + 0.205, fz + 0.455), (0.088, fy + 0.262, fz + 0.492), 0.01); M.tube("black_steel", [(0, fy + 0.235, fz + 0.45), (0, fy + 0.300, fz + 0.68)], 0.020, 10)
    if v.get("disc", True): M.box("cast", (0.046, fy + 0.050, fz + 0.045), (0.080, fy + 0.105, fz + 0.105), 0.01); M.tube("trim", [(0.066, fy + 0.10, fz + 0.10), (0.08, fy + 0.17, fz + 0.30), (0.05, fy + 0.27, fz + 0.62)], 0.0045, 5)
    top, bot, wid = fn((0.44, 0.985), (0.52, 1.030), (0.62, 1.052), (0.72, 1.035)), fn((0.44, 0.905), (0.54, 0.885), (0.64, 0.905), (0.72, 0.945)), fn((0.44, 0.085), (0.50, 0.128), (0.62, 0.135), (0.72, 0.09)); S = Shell(lambda P: pod(P, 0.452, 0.700, top, bot, wid, 2.5, 0.045), (-0.18, 0.40, 0.85), (0.18, 0.75, 1.10), 0.02)
    ey = lambda q, r=0.012: (lambda V, q=soft(q, r): np.maximum(sd_poly(np.stack([np.abs(V[:, 0]), V[:, 2]], 1), q), V[:, 1] - 0.56)); lamp = S.cut(ey([(-1, 0.915), (0.058, 0.920), (0.088, 0.955), (0.078, 1.002), (0.04, 1.014), (-1, 1.016)], 0.02), 0.003, 0.013); S.panel("lens_clear", lamp, 0.001, 0.003); S.bucket(lamp, 0.04, "reflector", "facet", d=(0, 1, 0)); S.lathe("chrome", [(0, 0.012), (0.012, 0.010), (0.016, -0.02)], (0, 0.488, 0.965), (0, -1, 0), 12)
    sig = S.cut(ey([(0.096, 0.930), (0.134, 0.945), (0.130, 0.990), (0.090, 0.996)], 0.01), 0.002, 0.012); S.panel("lens_amber", sig, 0, 0.004); S.bucket(sig, 0.018, "reflector", "reflector", d=(0, 1, 0)); dial = S.cut(lambda V: np.maximum(np.hypot(V[:, 0] / 0.080, (V[:, 1] - 0.635) / 0.042) * 0.05 - 0.05, 0.98 - V[:, 2]), 0.002); S.panel("glass_dark", dial, 0.001, 0.004); S.bucket(dial, 0.015, "trim", "dash", d=(0, 0, -1)); S.panel(paint, (S.V, S.T), 0, 0.01); M.merge(S); handlebar(M, 0.605, 1.005, 0.33, 0.10, 0.03); n1 = M.mark()
    # leg shields and the low spine
    yf, w = fn((0.34, 0.790), (0.46, 0.700), (0.60, 0.635), (0.74, 0.590), (0.86, 0.560)), fn((0.33, 0.05), (0.44, 0.150), (0.56, 0.205), (0.68, 0.195), (0.78, 0.125), (0.87, 0.07)); yb = fn((0.34, 0.86), (0.55, 0.755), (0.74, 0.70), (0.87, 0.665))
    def shield(P): x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; W = w(z); f = (yf(z) + 0.115 * (np.minimum(x / W, 1.3)) ** 1.6 - y) * 0.8; return smax(smax(smax(f, y - yb(z) - 0.07 * (x / W) ** 2, 0.02), (x - W) * 0.9, 0.025), np.abs(z - 0.605) - 0.262, 0.035)
    S = Shell(shield, (-0.25, 0.50, 0.30), (0.25, 0.95, 0.91), 0.022); S.cut(lambda V: np.maximum(np.maximum(np.abs(V[:, 0]) - 0.052 - 0.10 * np.maximum(0.56 - V[:, 2], 0), V[:, 2] - 0.70), V[:, 1] - yb(V[:, 2]) + 0.03), 0, 0.02)
    yz = lambda q, r=0.02: (lambda V, q=soft(q, r): sd_poly(V[:, 1:], q))
    if "stripe" in v: S.panel(v["stripe"], S.cut(yz([(0.60, 0.600), (0.78, 0.500), (0.92, 0.470), (0.92, 0.500), (0.78, 0.540), (0.60, 0.665)], 0.008), 0, 0.014), 0, 0)
    S.panel(paint, (S.V, S.T), 0, 0.012); M.merge(S)
    top, bot, wid = fn((0.62, 0.800), (0.74, 0.700), (0.88, 0.625), (1.00, 0.660), (1.12, 0.730), (1.30, 0.745), (1.60, 0.775), (1.84, 0.800)), fn((0.62, 0.660), (0.80, 0.520), (0.95, 0.470), (1.12, 0.470), (1.30, 0.560), (1.60, 0.665), (1.84, 0.735)), fn((0.62, 0.060), (0.80, 0.075), (1.00, 0.098), (1.20, 0.128), (1.45, 0.118), (1.70, 0.074), (1.84, 0.045))
    S = Shell(lambda P: pod(P, 0.64, 1.815, top, bot, wid, 3.0, 0.035), (-0.18, 0.58, 0.43), (0.18, 1.87, 0.85), 0.022); tail = S.cut(yz([(1.725, 0.60), (1.690, 0.90), (1.9, 0.90), (1.9, 0.60)]), 0.003, 0.014); S.panel("lens_red", tail, 0, 0.004); S.bucket(tail, 0.018, "reflector", "facet", d=(0, -1, 0)); S.panel("trim", S.cut(yz([(0.86, 0.3), (0.86, 0.585), (1.02, 0.600), (1.20, 0.560), (1.20, 0.3)], 0.03), 0.003), 0.003, 0.01)
    if "stripe" in v: S.panel(v["stripe"], S.cut(yz([(1.20, 0.640), (1.50, 0.705), (1.72, 0.765), (1.48, 0.735), (1.20, 0.680)], 0.008), 0, 0.014), 0, 0)
    S.panel(paint, (S.V, S.T), 0, 0.01); M.merge(S)
    st, sb, sw = fn((0.98, 0.700), (1.06, 0.772), (1.25, 0.780), (1.45, 0.800), (1.72, 0.822)), fn((0.98, 0.680), (1.3, 0.715), (1.72, 0.775)), fn((0.98, 0.060), (1.12, 0.110), (1.32, 0.128), (1.55, 0.105), (1.72, 0.070)); S = Shell(lambda P: pod(P, 0.995, 1.705, st, sb, sw, 2.8, 0.045), (-0.18, 0.94, 0.63), (0.18, 1.76, 0.87), 0.024); S.panel(v.get("saddle", "saddle"), (S.V, S.T), 0, 0); M.merge(S)
    t = np.linspace(-1, 1, 15); M.tube("chrome" if not v.get("dark") else "black_steel", np.stack([0.095 * np.sign(t) * np.abs(t) ** 0.6, 1.83 - 0.34 * np.abs(t) ** 2.4, 0.850 - 0.03 * np.abs(t)], 1), 0.010, 8)
    # engine: crankcase, round covers, finned cylinder lying forward
    M.blob("cast", lambda P: smax(capsule(P * (0, 1, 1), (0, 0.985, 0.345), (0, 1.135, 0.375), 0.105), np.abs(P[:, 0]) - 0.098, 0.03), (-0.13, 0.85, 0.21), (0.13, 1.28, 0.52), 0.022); [M.lathe("cast" if s > 0 else "black_steel", [(0, 0.020), (0.062, 0.018), (0.078, 0.008), (0.082, 0)], (s * 0.094, 0.995, 0.345), (s, 0, 0), 26) for s in (1, -1)]
    for i in range(7): M.box("cast", (-0.066, 0.795 + i * 0.013, 0.325), (0.066, 0.801 + i * 0.013, 0.445), 0.0)
    M.box("cast", (-0.050, 0.735, 0.340), (0.050, 0.93, 0.430), 0.012); M.tube("cast", [(0, 0.80, 0.44), (0, 0.84, 0.52), (0, 0.94, 0.555)], 0.020, 8); M.tube("exhaust", [(0, 0.78, 0.335), (-0.03, 0.80, 0.245), (-0.105, 0.90, 0.205), (-0.140, 1.05, 0.215), (-0.150, 1.20, 0.245)], 0.0135, 8)
    M.tube(v.get("pipe", "exhaust"), [(-0.150, 1.17, 0.238), (-0.155, 1.26, 0.262), (-0.165, 1.72, 0.392), (-0.165, 1.755, 0.402)], [0.022, 0.043, 0.047, 0.036], 16); M.tube("black_steel", [(-0.165, 1.752, 0.401), (-0.165, 1.775, 0.408)], 0.014, 8); M.tube("black_steel", [(-0.190, 1.32, 0.300), (-0.197, 1.56, 0.366)], 0.022, 8, squash=(1.3, 0.5), up=(1, 0, 0))
    bike_wheel(M, ry, rz, 0.284, 0.084, 0.222, rim, spokes, drum=True)
    for x in (-0.082, 0.082): M.tube("black_steel", [(x, 1.10, 0.36), (x, ry, rz)], 0.017, 8, squash=(0.7, 1.2)); shock(M, (x * 1.32, 1.520, 0.330), (x * 1.22, 1.360, 0.665), v.get("coil", "gold"), 0.022)
    M.box("trim", (0.060, 1.09, 0.270), (0.082, 1.60, 0.345), 0.012, turn("x", 6)); M.box("trim", (0.060, 1.10, 0.330), (0.080, 1.58, 0.372), 0.01, turn("x", 6)); mudguard(M, "trim", ry, rz, 0.318, 0.060, -20, 66, 0.03, (1, 0.85)); M.box("trim", (-0.075, 1.838, 0.500), (0.075, 1.850, 0.680), 0.005, turn("x", -10)); mc_plate(M, (0, 1.870, 0.585), -12)
    for x in (-0.125, 0.125): M.tube("trim", [(x * 0.3, 1.80, 0.690), (x * 0.75, 1.81, 0.690)], 0.006, 6); M.lathe("amber_plastic", [(0, 0.030), (0.016, 0.022), (0.022, 0.004), (0.018, -0.014), (0, -0.018)], (x, 1.81, 0.690), (0, 1, 0), 12)
    for s in (1, -1): M.tube("rubber", [(s * 0.10, 0.985, 0.225), (s * 0.245, 0.985, 0.232)], 0.013, 8); M.tube("rubber", [(s * 0.11, 1.33, 0.345), (s * 0.215, 1.35, 0.352)], 0.011, 8)
    M.tube("chrome", [(-0.115, 1.09, 0.37), (-0.165, 1.13, 0.40), (-0.185, 1.13, 0.52)], 0.008, 6); M.tube("black_steel", [(0.090, 1.00, 0.220), (0.205, 1.06, 0.036)], 0.0085, 7); M.box("black_steel", (0.190, 1.035, 0.026), (0.235, 1.085, 0.036), 0.003)
    if v.get("box"): top_box(M, 1.80, 0.865, v.get("boxmat", "trim"))
    if v.get("helmet"): helmet(M, (0.29, 0.66, 0.90) if v["helmet"] == "bar" else (0, 1.30, 0.93), v.get("helmet_mat", "gloss"), -30)
    return lean(M, v.get("lean", 9), v.get("steer", 24), head, 0, n1)


def bicycle(v):
    """Plain mountain bike."""
    M = Model(); fy, ry, z = 0.330, 1.390, 0.330; bike_wheel(M, fy, z, 0.330, 0.050, 0.290, "black_steel", "wire", hub=0.018); f = "paint"; bb, seat, head = np.array((0, 0.965, 0.295)), np.array((0, 1.145, 0.760)), np.array((0, 0.545, 0.800))
    for x in (-0.052, 0.052): M.tube("black_steel", [(x, fy, z), (x, 0.435, 0.600), (x * 0.4, 0.470, 0.640)], [0.010, 0.014, 0.014], 8)
    M.tube("black_steel", [(0, 0.470, 0.635), (0, 0.565, 0.880)], 0.015, 8); e = np.linspace(-1, 1, 9); M.tube("black_steel", np.stack([e * 0.31, 0.545 + 0.03 * np.abs(e), 0.905 + 0 * e], 1), 0.0125, 8); [M.tube("rubber", [(s * 0.19, 0.555, 0.905), (s * 0.315, 0.575, 0.905)], 0.016, 8) for s in (1, -1)]; n1 = M.mark()
    for a, b, r in ((head + (0, 0.02, 0.03), head - (0, 0.035, 0.09), 0.020), (head, seat - (0, 0.02, 0.06), 0.015), (head - (0, 0.02, 0.06), bb, 0.018), (seat, bb, 0.016)): M.tube(f, [a, b], r, 10)
    for x in (-0.055, 0.055): M.tube(f, [(x * 0.3, 1.13, 0.70), (x, ry, z)], 0.008, 6); M.tube(f, [(x * 0.5, 1.00, 0.297), (x, ry, z)], 0.0095, 6)
    M.tube("chrome", [seat, seat + (0, 0.045, 0.12)], 0.0135, 8); st, sb, sw = fn((1.04, 0.905), (1.2, 0.915), (1.32, 0.920)), fn((1.04, 0.885), (1.2, 0.870), (1.32, 0.878)), fn((1.04, 0.018), (1.18, 0.045), (1.32, 0.075)); S = Shell(lambda P: pod(P, 1.055, 1.315, st, sb, sw, 2.5, 0.02), (-0.1, 1.0, 0.84), (0.1, 1.36, 0.95), 0.016); S.panel(v.get("saddle", "saddle"), (S.V, S.T), 0, 0); M.merge(S)
    bike_wheel(M, ry, z, 0.330, 0.050, 0.290, "black_steel", "wire", hub=0.020); M.lathe("black_steel", [(0.045, 0.002), (0.088, 0.002), (0.088, -0.002), (0.045, -0.002)], bb - (0.045, 0, 0), (1, 0, 0), 28); M.lathe("cast", [(0, 0.05), (0.02, 0.05), (0.02, -0.05), (0, -0.05)], bb, (1, 0, 0), 12)
    for s, a in ((1, 0.6), (-1, 0.6 + math.pi)): q = bb + (s * 0.06, 0.17 * math.sin(a), 0.17 * math.cos(a)); M.tube("cast", [bb + (s * 0.055, 0, 0), q], 0.009, 6, squash=(0.7, 1.2)); M.box("trim", q + (min(0, s * 0.09), -0.04, -0.012), q + (max(0, s * 0.09), 0.04, 0.012), 0.005)
    for dz in (0.086, -0.086): M.tube("black_steel", [bb + (-0.045, 0, dz), (-0.045, ry, z + dz * 0.35)], 0.0035, 4)
    return lean(M, 9, 18, ((0, 0.47, 0.635), (0, 0.095, 0.245)), 0, n1)


# ------------------------------------------------------------------ the fleet
# Outlines: side views are (y, z), plans (x, y), end views (x, z); on the wall ("f", x, z) counts across the front, ("s", y, z) along the
# side and ("r", x, z) across the rear. A further number is the corner size. x = -1 means "carry on over the middle".
SEDAN = dict(
    L=4.42, H=1.475, front=0.885, base=2.55, track=0.742, tyre=(0.602, 0.185, 15), arch=0.346, sill=0.185, rim="ten", belt=0.99, dash=1.62, hip=0.50,
    plan=[(0, 0), (0.30, 0.0), (0.54, 0.030), (0.735, 0.115), (0.825, 0.32), (0.852, 0.66), (0.858, 1.3), (0.862, 2.2), (0.86, 3.1), (0.848, 3.75), (0.815, 4.12), (0.72, 4.33), (0.50, 4.405), (0.26, 4.42), (0, 4.42)],
    walls=[
        (("f", 0.0), [(0.10, 0.16), (0.17, 0.10), (0.215, 0.045), (0.27, 0.018), (0.36, 0.004), (0.46, 0.0), (0.56, 0.003), (0.64, 0.018), (0.72, 0.040), (0.80, 0.085), (0.90, 0.20)]),
        (("f", 0.52), [(0.10, 0.16), (0.17, 0.10), (0.215, 0.045), (0.27, 0.018), (0.36, 0.002), (0.46, 0.0), (0.56, 0.006), (0.64, 0.024), (0.72, 0.045), (0.80, 0.09), (0.90, 0.20)]),
        (("s", 0.28), [(0.10, 0.14), (0.17, 0.085), (0.22, 0.040), (0.30, 0.012), (0.42, 0.0), (0.56, 0.0), (0.68, 0.014), (0.77, 0.036), (0.85, 0.080), (0.93, 0.16)]),
        (("s", 0.885), [(0.10, 0.10), (0.18, 0.055), (0.24, 0.030), (0.36, 0.012), (0.50, 0.004), (0.64, 0.0), (0.77, 0.006), (0.86, 0.026), (0.93, 0.060), (1.00, 0.12)]),
        (("s", 2.1), [(0.10, 0.12), (0.17, 0.070), (0.21, 0.050), (0.28, 0.036), (0.42, 0.018), (0.56, 0.004), (0.66, 0.0), (0.78, 0.006), (0.88, 0.022), (0.96, 0.045), (1.02, 0.075)]),
        (("s", 3.435), [(0.10, 0.10), (0.18, 0.055), (0.24, 0.030), (0.36, 0.012), (0.50, 0.0), (0.66, 0.0), (0.80, 0.006), (0.92, 0.022), (1.00, 0.045), (1.06, 0.080)]),
        (("s", 4.10), [(0.10, 0.16), (0.20, 0.090), (0.26, 0.040), (0.34, 0.012), (0.46, 0.0), (0.58, 0.0), (0.66, 0.014), (0.76, 0.024), (0.90, 0.030), (1.00, 0.050), (1.07, 0.09)]),
        (("r", 0.45), [(0.10, 0.22), (0.20, 0.13), (0.26, 0.060), (0.34, 0.020), (0.46, 0.0), (0.56, 0.0), (0.62, 0.010), (0.665, 0.036), (0.72, 0.046), (0.85, 0.038), (0.96, 0.030), (1.04, 0.042), (1.11, 0.08)]),
        (("r", 0.0), [(0.10, 0.22), (0.20, 0.13), (0.26, 0.060), (0.34, 0.020), (0.46, 0.0), (0.56, 0.0), (0.62, 0.010), (0.665, 0.040), (0.72, 0.054), (0.85, 0.046), (0.96, 0.030), (1.04, 0.036), (1.11, 0.08)])],
    top=[(-0.1, 0.66), (0.05, 0.745), (0.18, 0.805), (0.42, 0.870), (0.75, 0.930), (1.0, 0.965), (1.2, 0.982), (1.5, 0.988), (2.4, 1.005), (3.2, 1.035), (3.7, 1.060), (4.0, 1.074), (4.2, 1.080), (4.36, 1.082), (4.6, 1.05)],
    crown=[(0, 0.02), (0.5, 0.040), (1.1, 0.040), (1.6, 0.02), (3.3, 0.02), (4.4, 0.045)],
    ws=[(0.80, 0.74), (0.95, 1.04), (1.10, 1.33), (1.25, 1.62), (1.385, 1.90), (1.50, 2.17)],
    back=[(0.90, 4.10), (1.06, 3.84), (1.20, 3.62), (1.33, 3.36), (1.42, 3.12), (1.50, 2.85)],
    glass=[(0.80, 0.845), (0.95, 0.812), (1.06, 0.782), (1.20, 0.725), (1.32, 0.655), (1.42, 0.58), (1.50, 0.50)],
    pinch=[(0.9, 0.06), (1.3, 0.03), (1.8, 0.008), (2.4, 0.0), (3.0, 0.012), (3.5, 0.05), (3.9, 0.10)],
    roof=[(1.6, 1.36), (1.9, 1.412), (2.2, 1.455), (2.5, 1.476), (2.8, 1.468), (3.1, 1.435), (3.4, 1.375)],
    creases=[dict(at=[(0.6, 0.800), (1.6, 0.842), (3.0, 0.888), (4.3, 0.925)], h=0.011, up=0.055, down=0.080, span=(0.62, 4.30), ease=0.6),
             dict(at=[(1.2, 0.335), (2.2, 0.365), (3.2, 0.430)], h=0.007, up=0.10, down=0.040, span=(1.10, 3.30), ease=0.7)],
    windshield=[(-1, 0.992), (0.55, 0.992), (0.705, 1.006), (0.575, 1.352, 0.07), (0.30, 1.387), (-1, 1.396)],
    rear_glass=[(-1, 1.092), (0.50, 1.092), (0.665, 1.107, 0.05), (0.565, 1.325, 0.09), (0.30, 1.370), (-1, 1.382)],
    side_glass=[(1.385, 0.975, 0.03), (1.72, 1.172, 0.12), (2.05, 1.336, 0.16), (2.40, 1.366, 0.1), (2.80, 1.366, 0.18), (3.15, 1.312, 0.14), (3.38, 1.236, 0.1), (3.665, 1.070, 0.03), (3.1, 1.018, 0.2), (2.4, 0.990, 0.2)],
    panes=[[(1.50, 0.992, 0.02), (1.76, 1.160, 0.12), (2.07, 1.318, 0.16), (2.33, 1.350, 0.05), (2.395, 1.351, 0.02), (2.415, 1.003, 0.02)],
           [(2.505, 1.006, 0.02), (2.495, 1.351, 0.02), (2.80, 1.350, 0.14), (3.13, 1.298, 0.02), (3.165, 1.036, 0.02)],
           [(3.195, 1.038, 0.02), (3.158, 1.290, 0.02), (3.36, 1.226, 0.08), (3.605, 1.078, 0.03)]],
    hood=[(0.085, -1), (0.09, 0.25, 0.1), (0.14, 0.46, 0.1), (0.30, 0.615, 0.12), (0.70, 0.676, 0.3), (1.14, 0.722, 0.03), (1.13, 0.45, 0.2), (1.085, 0.20, 0.2), (1.07, -1)],
    cowl=[(1.00, -1), (1.00, 0.74), (1.36, 0.74), (1.36, -1)],
    bumper_f=[(-1, -1), (0.612, -1), (0.612, 0.55, 0.05), (0.655, 0.735, 0.04), (0.28, 0.735, 0.02), (0.20, 0.95), (-1, 0.95)],
    bumper_r=[(3.80, -1), (3.80, 0.52, 0.05), (3.93, 0.665, 0.05), (6, 0.665), (6, -1)],
    lid=dict(edge=[(0.60, 0.50), (0.85, 0.55), (1.02, 0.60), (1.10, 0.62)], y=3.93, z=0.668, k=0.10),
    doors=[[(1.300, 0.232, 0.03), (1.262, 0.60, 0.2), (1.285, 0.925, 0.05), (1.36, 0.990, 0.05), (1.70, 1.192, 0.12), (2.03, 1.358, 0.16), (2.40, 1.392, 0.03), (2.450, 1.392, 0.03), (2.462, 0.232, 0.03)],
           [(2.462, 0.232, 0.03), (2.450, 1.392, 0.03), (2.80, 1.392, 0.16), (3.16, 1.336, 0.14), (3.40, 1.258, 0.1), (3.715, 1.066, 0.05), (3.60, 0.94, 0.10), (3.34, 0.72, 0.16), (3.10, 0.50, 0.12), (3.052, 0.232, 0.03)]],
    seams=[[(3.70, 0.79, 0.02), (3.70, 0.93, 0.02), (3.86, 0.93, 0.02), (3.86, 0.79, 0.02)]],
    openings=[dict(at=[("f", -1, 0.655), ("f", 0.30, 0.660, 0.05), ("f", 0.385, 0.697, 0.03), ("f", 0.30, 0.738, 0.05), ("f", -1, 0.746)], depth=0.05, slats=(0.67, 0.73, 4, 0.008), bar=(0.702, 0.018, "chrome")),
              dict(at=[("f", -1, 0.248), ("f", 0.47, 0.248, 0.04), ("f", 0.545, 0.29, 0.04), ("f", 0.41, 0.548, 0.05), ("f", -1, 0.556)], depth=0.07, slats=(0.29, 0.51, 6, 0.016), wall="trim"),
              dict(at=[("f", 0.61, 0.30, 0.03), ("f", 0.745, 0.32, 0.03), ("s", 0.25, 0.40, 0.03), ("s", 0.19, 0.475, 0.03), ("f", 0.60, 0.43, 0.04)], depth=0.035, back="trim", fog=(0.675, 0.385, 0.042))],
    headlamps=[dict(at=[("f", 0.395, 0.690, 0.02), ("f", 0.585, 0.640, 0.08), ("s", 0.250, 0.655, 0.1), ("s", 0.501, 0.780, 0.04), ("s", 0.575, 0.866, 0.02), ("s", 0.420, 0.832, 0.12), ("f", 0.62, 0.785, 0.1), ("f", 0.41, 0.738, 0.02)], depth=0.075, back="bowl",
                    **{"in": [(0.555, 0.715, 0.042, "lens"), (0.690, 0.735, 0.050, "bowl")]}, zones=[dict(at=[("s", 0.40, 0.60), ("s", 0.40, 0.95), ("s", 0.9, 0.95), ("s", 0.9, 0.60)], mat="lens_amber", inset=0.030), dict(at=[("f", 0.42, 0.700), ("f", 0.60, 0.652), ("s", 0.26, 0.667), ("s", 0.26, 0.677), ("f", 0.60, 0.664), ("f", 0.42, 0.712)], mat="white_plastic", inset=0.022)])],
    taillamps=[dict(at=[("r", 0.565, 0.765, 0.03), ("r", 0.545, 0.955, 0.03), ("s", 4.12, 0.995, 0.08), ("s", 3.93, 0.985, 0.02), ("s", 4.02, 0.87, 0.08), ("s", 4.16, 0.768, 0.05)], lens="lens_red", back="facet", wall="reflector", depth=0.045,
                    fields=[dict(at=[("r", 0.3, 0.70), ("r", 0.3, 0.825), ("s", 4.0, 0.850), ("s", 4.0, 0.70)], mat="lens_clear")], **{"in": [(0.665, 0.905, 0.040, "bowl"), (0.665, 0.795, 0.024, "amber")]})],
    openings_r=[dict(at=[("r", -1, 0.700), ("r", 0.275, 0.700, 0.03), ("r", 0.255, 0.872, 0.03), ("r", -1, 0.872)], depth=0.022, wall="paint", back="paint"),
                dict(at=[("r", -1, 0.888), ("r", 0.33, 0.888, 0.01), ("r", 0.33, 0.922, 0.01), ("r", -1, 0.926)], flush=True, mat="chrome", inset=-0.004),
                dict(at=[("r", -1, 0.10), ("r", 0.56, 0.10), ("r", 0.50, 0.345, 0.05), ("r", -1, 0.365)], flush=True, mat="trim"),
                dict(at=[("r", 0.60, 0.415, 0.01), ("r", 0.72, 0.420, 0.01), ("r", 0.72, 0.450, 0.01), ("r", 0.60, 0.445, 0.01)], flush=True, mat="red_plastic", inset=0.0)],
    handles=[(2.27, 0.805), (3.13, 0.838)], mirror=(1.52, 0.988), plates=[(0, 0.585, True, -4), (0, 0.787, False, 6)], wipers=[(1, 0.60, -0.02, 1.17, 1.34), (1, -0.02, -0.60, 1.125, 1.35)],
    seats=[(2.05, [(0.36, 0.25), (-0.36, 0.25)]), (2.95, [(0.0, 0.62)])],
)
MPV = dict(
    L=4.735, H=1.775, front=0.88, base=2.75, track=0.775, tyre=(0.672, 0.205, 16), arch=0.385, sill=0.225, rim="five", belt=1.10, dash=1.66, hip=0.66, lip=(0.014, 0.05), fillets=(0.07, 0.09, 0.15, 0.10), roof_c=0.13,
    plan=[(0, 0), (0.32, 0.0), (0.58, 0.030), (0.785, 0.12), (0.880, 0.33), (0.905, 0.68), (0.912, 1.3), (0.915, 2.3), (0.912, 3.3), (0.905, 4.0), (0.885, 4.40), (0.80, 4.63), (0.56, 4.72), (0.28, 4.735), (0, 4.735)],
    walls=[
        (("f", 0.0), [(0.14, 0.16), (0.20, 0.10), (0.25, 0.05), (0.31, 0.02), (0.42, 0.004), (0.54, 0.0), (0.66, 0.004), (0.76, 0.016), (0.86, 0.038), (0.94, 0.085), (1.04, 0.20)]),
        (("f", 0.55), [(0.14, 0.16), (0.20, 0.10), (0.25, 0.05), (0.31, 0.02), (0.42, 0.002), (0.54, 0.0), (0.66, 0.008), (0.76, 0.022), (0.86, 0.045), (0.94, 0.09), (1.04, 0.20)]),
        (("s", 0.28), [(0.14, 0.14), (0.20, 0.085), (0.26, 0.040), (0.34, 0.012), (0.48, 0.0), (0.64, 0.0), (0.78, 0.012), (0.89, 0.034), (0.98, 0.080), (1.08, 0.16)]),
        (("s", 0.88), [(0.14, 0.10), (0.22, 0.055), (0.28, 0.030), (0.42, 0.012), (0.58, 0.004), (0.74, 0.0), (0.88, 0.006), (0.98, 0.026), (1.05, 0.060), (1.14, 0.12)]),
        (("s", 2.2), [(0.14, 0.12), (0.20, 0.075), (0.25, 0.050), (0.33, 0.035), (0.48, 0.016), (0.64, 0.003), (0.76, 0.0), (0.88, 0.006), (0.98, 0.022), (1.06, 0.042), (1.14, 0.055), (1.4, 0.055), (2.2, 0.055)]),
        (("s", 3.62), [(0.14, 0.10), (0.22, 0.055), (0.28, 0.030), (0.42, 0.010), (0.58, 0.0), (0.78, 0.0), (0.92, 0.006), (1.04, 0.022), (1.12, 0.040), (1.22, 0.055), (1.4, 0.07), (2.2, 0.12)]),
        (("s", 4.42), [(0.14, 0.16), (0.24, 0.085), (0.30, 0.035), (0.40, 0.010), (0.54, 0.0), (0.70, 0.0), (0.86, 0.006), (1.00, 0.022), (1.12, 0.046), (1.28, 0.088), (1.44, 0.140), (1.60, 0.205), (1.76, 0.29), (2.2, 0.55)]),
        (("r", 0.5), [(0.14, 0.20), (0.24, 0.10), (0.30, 0.045), (0.40, 0.012), (0.54, 0.0), (0.66, 0.0), (0.73, 0.012), (0.78, 0.040), (0.90, 0.050), (1.04, 0.056), (1.14, 0.074), (1.30, 0.120), (1.46, 0.180), (1.62, 0.250), (1.76, 0.33), (2.2, 0.62)]),
        (("r", 0.0), [(0.14, 0.20), (0.24, 0.10), (0.30, 0.045), (0.40, 0.012), (0.54, 0.0), (0.66, 0.0), (0.73, 0.012), (0.78, 0.040), (0.90, 0.050), (1.04, 0.054), (1.14, 0.070), (1.30, 0.114), (1.46, 0.172), (1.62, 0.240), (1.76, 0.32), (2.2, 0.62)])],
    top=[(-0.1, 0.79), (0.05, 0.880), (0.20, 0.940), (0.45, 0.990), (0.75, 1.035), (1.0, 1.068), (1.25, 1.090), (1.6, 1.100), (2.6, 1.110), (3.6, 1.135), (4.8, 1.16)],
    crown=[(0, 0.025), (0.5, 0.045), (1.1, 0.045), (1.6, 0.02), (4.8, 0.02)],
    ws=[(0.95, 0.76), (1.08, 1.03), (1.25, 1.31), (1.42, 1.59), (1.58, 1.88), (1.70, 2.12), (1.85, 2.45)], ws_k=0.24,
    glass=[(0.90, 0.880), (1.10, 0.852), (1.25, 0.822), (1.40, 0.778), (1.55, 0.718), (1.68, 0.64), (1.80, 0.54)],
    pinch=[(0.9, 0.06), (1.3, 0.03), (1.9, 0.008), (2.6, 0.0), (3.6, 0.006), (4.2, 0.03), (4.7, 0.07)],
    roof=[(1.6, 1.61), (1.95, 1.670), (2.3, 1.728), (2.7, 1.762), (3.2, 1.768), (3.8, 1.752), (4.3, 1.718), (4.8, 1.67)],
    creases=[dict(at=[(0.6, 0.905), (1.6, 0.930), (3.2, 0.965), (4.6, 0.995)], h=0.012, up=0.06, down=0.10, span=(0.64, 4.62), ease=0.6),
             dict(at=[(1.25, 0.40), (2.2, 0.42), (3.3, 0.47)], h=0.007, up=0.11, down=0.045, span=(1.10, 3.45), ease=0.7)],
    windshield=[(-1, 1.105), (0.58, 1.105), (0.755, 1.122), (0.645, 1.590, 0.07), (0.34, 1.645), (-1, 1.658)],
    rear_glass=[(-1, 1.150), (0.60, 1.150, 0.05), (0.705, 1.175, 0.05), (0.605, 1.555, 0.07), (0.3, 1.600), (-1, 1.608)],
    side_glass=[(1.395, 1.082, 0.03), (1.74, 1.345, 0.12), (2.03, 1.545, 0.18), (2.40, 1.618, 0.12), (2.95, 1.628, 0.2), (3.60, 1.618, 0.2), (4.13, 1.575, 0.10), (4.255, 1.330, 0.12), (4.235, 1.155, 0.05), (3.4, 1.115, 0.2), (2.4, 1.092, 0.2)],
    panes=[[(1.515, 1.100, 0.015), (1.685, 1.232, 0.015), (1.690, 1.103, 0.015)],
           [(1.735, 1.104, 0.02), (1.730, 1.270, 0.02), (2.04, 1.502, 0.18), (2.36, 1.596, 0.06), (2.420, 1.600, 0.02), (2.440, 1.110, 0.02)],
           [(2.545, 1.112, 0.02), (2.530, 1.604, 0.02), (2.95, 1.609, 0.1), (3.290, 1.606, 0.02), (3.335, 1.128, 0.02)],
           [(3.470, 1.133, 0.02), (3.425, 1.602, 0.02), (3.85, 1.582, 0.1), (4.085, 1.552, 0.06), (4.195, 1.325, 0.1), (4.175, 1.172, 0.04)]],
    hood=[(0.095, -1), (0.10, 0.28, 0.1), (0.155, 0.50, 0.1), (0.32, 0.655, 0.12), (0.70, 0.722, 0.3), (1.15, 0.770, 0.03), (1.14, 0.48, 0.2), (1.09, 0.20, 0.2), (1.07, -1)],
    cowl=[(1.00, -1), (1.00, 0.79), (1.38, 0.79), (1.38, -1)],
    bumper_f=[(-1, -1), (0.575, -1), (0.575, 0.60, 0.05), (0.64, 0.830, 0.04), (0.28, 0.830, 0.02), (0.20, 1.05), (-1, 1.05)],
    bumper_r=[(4.02, -1), (4.02, 0.58, 0.05), (4.14, 0.765, 0.05), (6, 0.765), (6, -1)],
    lid=dict(edge=[(0.60, 0.700), (0.90, 0.715), (1.14, 0.740), (1.40, 0.690), (1.60, 0.640), (1.80, 0.60)], y=4.30, z=0.768, k=0.06),
    doors=[[(1.345, 0.275, 0.03), (1.300, 0.62, 0.2), (1.325, 1.030, 0.05), (1.375, 1.095, 0.05), (1.72, 1.365, 0.12), (2.01, 1.568, 0.18), (2.39, 1.644, 0.05), (2.470, 1.647, 0.03), (2.492, 0.275, 0.03)],
           [(2.492, 0.275, 0.03), (2.470, 1.647, 0.03), (2.95, 1.655, 0.1), (3.335, 1.648, 0.03), (3.395, 1.05, 0.06), (3.36, 0.76, 0.16), (3.235, 0.55, 0.12), (3.180, 0.275, 0.03)]],
    seams=[[(3.86, 0.86, 0.02), (3.86, 1.01, 0.02), (4.03, 1.01, 0.02), (4.03, 0.86, 0.02)]],
    openings=[dict(at=[("f", -1, 0.605), ("f", 0.40, 0.612, 0.05), ("f", 0.445, 0.70, 0.05), ("f", 0.40, 0.845, 0.04), ("f", -1, 0.862)], depth=0.05, slats=(0.645, 0.825, 5, 0.020), mat="chrome", inset=0.010, frame=(0.016, "chrome")),
              dict(at=[("f", -1, 0.290), ("f", 0.50, 0.290, 0.04), ("f", 0.56, 0.335, 0.04), ("f", 0.47, 0.485, 0.05), ("f", -1, 0.495)], depth=0.07, slats=(0.325, 0.46, 4, 0.014)),
              dict(at=[("f", 0.625, 0.33, 0.03), ("f", 0.775, 0.35, 0.03), ("s", 0.24, 0.44, 0.03), ("s", 0.18, 0.54, 0.03), ("f", 0.62, 0.50, 0.04)], depth=0.035, back="trim", fog=(0.70, 0.425, 0.045))],
    headlamps=[dict(at=[("f", 0.468, 0.715, 0.02), ("f", 0.64, 0.690, 0.08), ("s", 0.270, 0.715, 0.1), ("s", 0.492, 0.860, 0.04), ("s", 0.573, 0.975, 0.02), ("s", 0.420, 0.945, 0.12), ("f", 0.68, 0.900, 0.1), ("f", 0.475, 0.848, 0.02)], depth=0.08, back="bowl",
                    **{"in": [(0.600, 0.800, 0.048, "lens"), (0.740, 0.825, 0.055, "bowl")]}, zones=[dict(at=[("s", 0.42, 0.65), ("s", 0.42, 1.05), ("s", 0.9, 1.05), ("s", 0.9, 0.65)], mat="lens_amber", inset=0.030)])],
    taillamps=[dict(at=[("r", 0.70, 0.835, 0.03), ("r", 0.715, 1.12, 0.03), ("r", 0.700, 1.40, 0.03), ("s", 4.47, 1.40, 0.04), ("s", 4.38, 1.19, 0.08), ("s", 4.27, 1.02, 0.05), ("s", 4.33, 0.840, 0.04)], lens="lens_red", back="facet", wall="reflector", depth=0.045,
                    fields=[dict(at=[("r", 0.3, 0.80), ("r", 0.3, 0.935), ("s", 4.0, 0.935), ("s", 4.0, 0.80)], mat="lens_clear")], **{"in": [(0.785, 1.02, 0.036, "bowl"), (0.785, 0.885, 0.028, "amber")]})],
    openings_r=[dict(at=[("r", -1, 0.835), ("r", 0.30, 0.835, 0.03), ("r", 0.28, 1.005, 0.03), ("r", -1, 1.005)], depth=0.022, wall="paint", back="paint"),
                dict(at=[("r", -1, 1.030), ("r", 0.56, 1.030, 0.01), ("r", 0.56, 1.075, 0.01), ("r", -1, 1.080)], flush=True, mat="chrome", inset=-0.005),
                dict(at=[("r", -1, 0.10), ("r", 0.62, 0.10), ("r", 0.56, 0.375, 0.05), ("r", -1, 0.395)], flush=True, mat="trim"),
                dict(at=[("r", 0.63, 0.470, 0.01), ("r", 0.76, 0.475, 0.01), ("r", 0.76, 0.515, 0.01), ("r", 0.63, 0.510, 0.01)], flush=True, mat="red_plastic", inset=0.0)],
    handles=[(2.29, 0.955), (3.15, 0.975)], mirror=(1.55, 1.10), plates=[(0, 0.555, True, -4), (0, 0.920, False, 4)], wipers=[(1, 0.64, -0.02, 1.175, 1.36), (1, -0.02, -0.62, 1.13, 1.37)],
    seats=[(2.10, [(0.39, 0.26), (-0.39, 0.26)]), (2.98, [(0.0, 0.66)]), (3.72, [(0.0, 0.60)])],
)


def warp(c, fx=lambda x: x, fy=lambda y: y, fz=lambda z: z, **new):
    """A new body from an old one: every outline is stretched by the three functions, then `new` replaces whole entries."""
    X = lambda x: x if x <= -0.99 else fx(x)
    yz, xz, yx = (lambda q: [(fy(p[0]), fz(p[1]), *p[2:]) for p in q]), (lambda q: [(X(p[0]), fz(p[1]), *p[2:]) for p in q]), (lambda q: [(fy(p[0]), X(p[1]), *p[2:]) for p in q])
    at = lambda q: [(p[0], X(p[1]) if p[0] != "s" else fy(p[1]), fz(p[2]), *p[3:]) for p in q]; o = {**c}; o["plan"] = [(fx(x), fy(y)) for x, y in c["plan"]]
    o["walls"] = [((p[0], fx(p[1]) if p[0] != "s" else fy(p[1])), [(fz(z), t) for z, t in q]) for p, q in c["walls"]]
    for k in ("top", "roof", "handles", "side_glass", "bumper_f", "bumper_r"):
        if k in c: o[k] = yz(c[k])
    for k in ("crown", "pinch"): o[k] = [(fy(y), v) for y, v in c[k]]
    for k in ("ws", "back"):
        if k in c: o[k] = [(fz(z), fy(y)) for z, y in c[k]]
    o["glass"] = [(fz(z), fx(x)) for z, x in c["glass"]]; o["creases"] = [{**k, "at": yz(k["at"]), "span": tuple(map(fy, k["span"]))} for k in c.get("creases", ())]
    for k in ("windshield", "rear_glass", "plates"):
        if k in c: o[k] = xz(c[k])
    for k in ("panes", "doors", "seams"): o[k] = [yz(q) for q in c.get(k, ())]
    for k in ("hood", "cowl"):
        if k in c: o[k] = yx(c[k])
    if "lid" in c: o["lid"] = {**c["lid"], "edge": [(fz(z), fx(x)) for z, x in c["lid"]["edge"]], "y": fy(c["lid"]["y"]), "z": fz(c["lid"]["z"])}
    for k in ("openings", "openings_r", "headlamps", "taillamps"):
        o[k] = []
        for d in c.get(k, ()):
            d = {**d, "at": at(d["at"])}
            for j in ("zones", "fields"):
                if j in d: d[j] = [{**q, "at": at(q["at"])} for q in d[j]]
            if "slats" in d: d["slats"] = (fz(d["slats"][0]), fz(d["slats"][1]), *d["slats"][2:])
            if "bar" in d: d["bar"] = (fz(d["bar"][0]), *d["bar"][1:])
            if "fog" in d: d["fog"] = (fx(d["fog"][0]), fz(d["fog"][1]), d["fog"][2])
            if "in" in d: d["in"] = [(fx(x), fz(z), *r) for x, z, *r in d["in"]]
            o[k].append(d)
    o["mirror"] = (fy(c["mirror"][0]), fz(c["mirror"][1]), *c["mirror"][2:]); o["wipers"] = [(s, fx(abs(a)) * math.copysign(1, a), fx(abs(b)) * math.copysign(1, b), fy(p), fy(q)) for s, a, b, p, q in c.get("wipers", ())]
    o["seats"] = [(fy(y), q) for y, q in c["seats"]]; o["dash"] = fy(c["dash"]); o["belt"] = fz(c["belt"]); o["front"] = fy(c["front"]); o["base"] = fy(c["front"] + c["base"]) - o["front"]; o["sill"] = fz(c["sill"]); o["hip"] = fz(c.get("hip", 0.52))
    return {**o, **new}


def through(*pts):
    """Piecewise straight map for warp()."""
    a, b = zip(*pts); return lambda v: float(np.interp(v, a, b)) if a[0] <= v <= a[-1] else float(v - a[0] + b[0] if v < a[0] else v - a[-1] + b[-1])


HATCH = warp(MPV, fx=through((0, 0), (0.55, 0.50), (0.915, 0.832)), fy=through((0, 0), (0.88, 0.78), (1.30, 1.13), (2.03, 1.75), (2.49, 2.16), (3.18, 2.82), (3.63, 3.23), (4.30, 3.40), (4.735, 3.70)), fz=through((0.14, 0.10), (0.225, 0.17), (0.72, 0.60), (1.10, 0.950), (1.65, 1.405), (1.775, 1.51)),
    L=3.70, H=1.51, track=0.712, tyre=(0.575, 0.170, 14), arch=0.326, rim="cap", rim_mat="hubcap", lip=(0.010, 0.04), antenna=(0, 1.75),
    side_glass=[(1.215, 0.938, 0.03), (1.49, 1.150, 0.12), (1.75, 1.322, 0.16), (2.05, 1.384, 0.1), (2.50, 1.392, 0.2), (2.88, 1.364, 0.1), (3.14, 1.250, 0.06), (3.02, 1.040, 0.06), (2.60, 0.984, 0.2), (2.00, 0.952, 0.2)],
    panes=[[(1.330, 0.957, 0.02), (1.53, 1.136, 0.12), (1.77, 1.304, 0.16), (2.02, 1.367, 0.05), (2.085, 1.370, 0.02), (2.105, 0.968, 0.02)], [(2.195, 0.972, 0.02), (2.185, 1.374, 0.02), (2.52, 1.375, 0.1), (2.70, 1.362, 0.02), (2.765, 1.018, 0.02)], [(2.805, 1.022, 0.02), (2.742, 1.357, 0.02), (2.89, 1.338, 0.06), (3.08, 1.236, 0.05), (2.985, 1.060, 0.04)]],
    doors=[[(1.165, 0.215, 0.03), (1.130, 0.53, 0.2), (1.150, 0.890, 0.05), (1.195, 0.948, 0.05), (1.475, 1.168, 0.12), (1.74, 1.346, 0.18), (2.04, 1.408, 0.05), (2.135, 1.412, 0.03), (2.152, 0.215, 0.03)],
           [(2.152, 0.215, 0.03), (2.135, 1.412, 0.03), (2.50, 1.414, 0.1), (2.760, 1.398, 0.05), (3.060, 1.270, 0.12), (3.025, 1.00, 0.06), (2.98, 0.76, 0.14), (2.860, 0.50, 0.12), (2.835, 0.215, 0.03)]],
    openings=[dict(at=[("f", -1, 0.690), ("f", 0.33, 0.694, 0.03), ("f", 0.37, 0.725, 0.02), ("f", 0.33, 0.750, 0.03), ("f", -1, 0.756)], depth=0.04, slats=(0.705, 0.742, 2, 0.010), bar=(0.724, 0.014, "chrome")),
              dict(at=[("f", -1, 0.235), ("f", 0.44, 0.235, 0.04), ("f", 0.54, 0.285, 0.04), ("f", 0.36, 0.560, 0.08), ("f", -1, 0.572)], depth=0.07, mesh=0.030),
              dict(at=[("f", 0.60, 0.29, 0.03), ("f", 0.705, 0.31, 0.03), ("s", 0.20, 0.39, 0.03), ("f", 0.60, 0.41, 0.04)], depth=0.03, back="trim", fog=(0.635, 0.350, 0.038))],
    headlamps=[dict(at=[("f", 0.405, 0.640, 0.02), ("f", 0.575, 0.585, 0.08), ("s", 0.220, 0.610, 0.08), ("s", 0.465, 0.770, 0.05), ("s", 0.537, 0.868, 0.02), ("s", 0.360, 0.835, 0.12), ("f", 0.60, 0.780, 0.1), ("f", 0.415, 0.722, 0.02)], depth=0.07, back="bowl", **{"in": [(0.585, 0.690, 0.056, "bowl")]}, zones=[dict(at=[("s", 0.33, 0.5), ("s", 0.33, 0.95), ("s", 0.8, 0.95), ("s", 0.8, 0.5)], mat="lens_amber", inset=0.028)])],
    taillamps=[dict(at=[("r", 0.565, 0.745, 0.03), ("r", 0.560, 0.965, 0.03), ("s", 3.44, 1.045, 0.05), ("s", 3.28, 1.035, 0.03), ("s", 3.33, 0.880, 0.08), ("s", 3.43, 0.740, 0.04)], lens="lens_red", back="facet", wall="reflector", depth=0.045, fields=[dict(at=[("r", 0.3, 0.80), ("r", 0.3, 0.875), ("s", 3.2, 0.875), ("s", 3.2, 0.80)], mat="lens_clear")], **{"in": [(0.655, 0.935, 0.034, "bowl"), (0.655, 0.838, 0.026, "amber")]})],
    lid=dict(edge=[(0.50, 0.620), (0.75, 0.630), (0.95, 0.635), (1.20, 0.600), (1.40, 0.560), (1.55, 0.52)], y=3.32, z=0.650, k=0.06), seats=[(1.83, [(0.34, 0.24), (-0.34, 0.24)]), (2.62, [(0.0, 0.58)])])
SUV = warp(MPV, mesh=0.060, fx=through((0, 0), (0.55, 0.57), (0.915, 0.930)), fy=through((0, 0), (0.88, 0.94), (1.30, 1.40), (2.03, 2.08), (2.49, 2.50), (3.18, 3.12), (3.63, 3.685), (4.30, 4.38), (4.735, 4.80)), fz=through((0.14, 0.24), (0.225, 0.335), (0.72, 0.830), (1.10, 1.195), (1.65, 1.705), (1.775, 1.835)),
    L=4.80, H=1.835, track=0.785, tyre=(0.772, 0.255, 18), arch=0.432, rim="six", lip=(0.020, 0.07), clad=(0.052, 0.47), rails=(2.05, 4.20, 0.60), steps=(1.45, 3.16, 0.385), hip=0.76, antenna=(0, 4.15),
    top=[(-0.1, 0.92), (0.05, 1.000), (0.20, 1.050), (0.45, 1.095), (0.80, 1.135), (1.10, 1.165), (1.35, 1.185), (1.7, 1.195), (2.6, 1.205), (3.6, 1.230), (4.9, 1.255)],
    side_glass=[(1.485, 1.180, 0.03), (1.80, 1.415, 0.12), (2.08, 1.605, 0.18), (2.42, 1.676, 0.12), (2.95, 1.688, 0.2), (3.62, 1.680, 0.2), (4.12, 1.635, 0.08), (4.33, 1.390, 0.06), (3.70, 1.330, 0.12), (3.42, 1.235, 0.12), (2.4, 1.192, 0.2)],
    panes=[[(1.605, 1.200, 0.02), (1.83, 1.397, 0.12), (2.09, 1.583, 0.16), (2.36, 1.655, 0.06), (2.420, 1.660, 0.02), (2.440, 1.210, 0.02)], [(2.545, 1.212, 0.02), (2.530, 1.666, 0.02), (2.95, 1.670, 0.1), (3.240, 1.668, 0.02), (3.290, 1.245, 0.02)], [(3.420, 1.262, 0.03), (3.370, 1.664, 0.02), (3.70, 1.655, 0.1), (4.090, 1.614, 0.06), (4.255, 1.405, 0.05), (3.68, 1.350, 0.12)]],
    doors=[[(1.425, 0.480, 0.03), (1.395, 0.75, 0.2), (1.415, 1.140, 0.05), (1.465, 1.195, 0.05), (1.78, 1.435, 0.12), (2.06, 1.628, 0.18), (2.40, 1.703, 0.05), (2.475, 1.707, 0.03), (2.495, 0.480, 0.03)],
           [(2.495, 0.480, 0.03), (2.475, 1.707, 0.03), (2.95, 1.717, 0.1), (3.285, 1.711, 0.03), (3.350, 1.18, 0.06), (3.33, 0.90, 0.16), (3.19, 0.66, 0.12), (3.165, 0.480, 0.03)]],
    openings=[dict(at=[("f", -1, 0.725), ("f", 0.44, 0.730, 0.04), ("f", 0.50, 0.800, 0.04), ("f", 0.46, 0.975, 0.03), ("f", -1, 0.990)], depth=0.06, slats=(0.775, 0.945, 4, 0.026), mat="alloy_dark", inset=0.008, frame=(0.024, "chrome")),
              dict(at=[("f", -1, 0.480), ("f", 0.52, 0.480, 0.04), ("f", 0.60, 0.520, 0.04), ("f", 0.54, 0.650, 0.05), ("f", -1, 0.655)], depth=0.07, slats=(0.515, 0.62, 3, 0.018)),
              dict(at=[("f", 0.665, 0.500, 0.03), ("f", 0.80, 0.520, 0.03), ("s", 0.24, 0.590, 0.03), ("s", 0.20, 0.700, 0.03), ("f", 0.655, 0.665, 0.04)], depth=0.04, back="trim", fog=(0.735, 0.585, 0.045)),
              dict(at=[("f", -1, 0.375), ("f", 0.46, 0.375, 0.03), ("f", 0.52, 0.440, 0.03), ("f", -1, 0.450)], depth=0.002, back="alloy", wall="alloy")],
    headlamps=[dict(at=[("f", 0.520, 0.850, 0.02), ("f", 0.69, 0.838, 0.08), ("s", 0.270, 0.858, 0.08), ("s", 0.510, 0.985, 0.04), ("s", 0.555, 1.045, 0.02), ("s", 0.420, 1.030, 0.12), ("f", 0.70, 0.995, 0.1), ("f", 0.505, 0.972, 0.02)], depth=0.08, back="bowl", **{"in": [(0.605, 0.915, 0.042, "lens"), (0.715, 0.920, 0.040, "lens")]}, zones=[dict(at=[("f", 0.50, 0.848), ("s", 0.70, 0.865), ("s", 0.70, 0.880), ("f", 0.50, 0.862)], mat="white_plastic", inset=0.02), dict(at=[("s", 0.40, 0.75), ("s", 0.40, 1.1), ("s", 0.9, 1.1), ("s", 0.9, 0.75)], mat="lens_amber", inset=0.030)])],
    taillamps=[dict(at=[("r", 0.545, 1.030, 0.03), ("r", 0.535, 1.160, 0.03), ("s", 4.62, 1.205, 0.05), ("s", 4.30, 1.185, 0.03), ("s", 4.36, 1.060, 0.05), ("s", 4.60, 1.020, 0.04)], lens="lens_red", back="facet", wall="reflector", depth=0.045, fields=[dict(at=[("r", 0.3, 0.98), ("r", 0.3, 1.075), ("r", 0.72, 1.075), ("r", 0.72, 0.98)], mat="lens_clear")], **{"in": [(0.665, 1.130, 0.030, "bowl")]})],
    lid=dict(edge=[(0.75, 0.735), (0.95, 0.745), (1.20, 0.760), (1.45, 0.720), (1.66, 0.665), (1.85, 0.62)], y=4.38, z=0.835, k=0.06))
PICKUP = warp(SUV, mesh=0.056, fy=through((0, 0), (0.94, 0.98), (1.40, 1.44), (2.50, 2.50), (3.12, 3.04), (3.20, 3.12), (3.685, 4.065), (4.38, 4.90), (4.80, 5.33)),
    L=5.33, H=1.815, rails=None, rim="six", rim_mat="alloy", steps=(1.50, 3.10, 0.385), antenna=(-0.45, 1.30), bed=(0.695, 3.395, 5.215, 0.44), rear_glass=[(-1, 1.300), (0.56, 1.300, 0.05), (0.500, 1.640, 0.06), (-1, 1.670)],
    plan=[(0, 0), (0.33, 0.0), (0.60, 0.030), (0.80, 0.13), (0.895, 0.36), (0.920, 0.75), (0.927, 1.4), (0.930, 2.4), (0.930, 3.5), (0.930, 4.6), (0.925, 5.05), (0.900, 5.24), (0.80, 5.32), (0.40, 5.33), (0, 5.33)],
    top=[(-0.1, 0.92), (0.05, 1.000), (0.20, 1.050), (0.45, 1.095), (0.80, 1.135), (1.10, 1.165), (1.35, 1.185), (1.7, 1.195), (2.6, 1.205), (3.2, 1.225), (3.8, 1.245), (5.5, 1.255)], crown=[(0, 0.025), (0.5, 0.045), (1.1, 0.045), (1.6, 0.02), (3.0, 0.01), (5.4, 0.0)], belt_k=[(0, 0.09), (2.5, 0.09), (3.3, 0.045), (5.4, 0.045)],
    back=[(1.00, 3.38), (1.20, 3.345), (1.45, 3.275), (1.65, 3.18), (1.85, 3.03)], back_k=0.08, roof=[(1.6, 1.665), (1.95, 1.728), (2.3, 1.785), (2.6, 1.812), (2.9, 1.802), (3.2, 1.765), (3.5, 1.71)], pinch=[(0.9, 0.06), (1.3, 0.03), (1.9, 0.008), (2.6, 0.0), (3.1, 0.015), (3.5, 0.03)],
    side_glass=[(1.525, 1.180, 0.03), (1.83, 1.410, 0.12), (2.10, 1.595, 0.18), (2.42, 1.662, 0.12), (2.80, 1.668, 0.12), (3.055, 1.640, 0.06), (3.145, 1.290, 0.06), (2.9, 1.225, 0.12), (2.4, 1.200, 0.2)],
    panes=[[(1.645, 1.200, 0.02), (1.86, 1.392, 0.12), (2.11, 1.573, 0.16), (2.34, 1.640, 0.06), (2.405, 1.646, 0.02), (2.425, 1.214, 0.02)], [(2.530, 1.218, 0.02), (2.515, 1.650, 0.02), (2.80, 1.650, 0.1), (3.025, 1.622, 0.05), (3.105, 1.302, 0.05), (2.95, 1.248, 0.1)]],
    doors=[[(1.465, 0.480, 0.03), (1.435, 0.75, 0.2), (1.455, 1.140, 0.05), (1.505, 1.195, 0.05), (1.81, 1.430, 0.12), (2.08, 1.618, 0.18), (2.40, 1.688, 0.05), (2.465, 1.692, 0.03), (2.485, 0.480, 0.03)], [(2.485, 0.480, 0.03), (2.465, 1.692, 0.03), (2.80, 1.695, 0.1), (3.075, 1.662, 0.06), (3.185, 1.24, 0.05), (3.190, 0.480, 0.03)]],
    seams=[[(3.62, 1.00, 0.02), (3.62, 1.14, 0.02), (3.78, 1.14, 0.02), (3.78, 1.00, 0.02)]], handles=[(2.29, 1.035), (2.98, 1.060)], seats=[(2.12, [(0.39, 0.26), (-0.39, 0.26)]), (2.82, [(0.0, 0.64)])],
    walls=[SUV["walls"][0], SUV["walls"][1], SUV["walls"][2], (("s", 0.98), SUV["walls"][3][1]), (("s", 2.3), SUV["walls"][4][1]),
           (("s", 4.065), [(0.24, 0.10), (0.33, 0.055), (0.40, 0.030), (0.52, 0.010), (0.68, 0.0), (0.88, 0.0), (1.02, 0.006), (1.14, 0.020), (1.22, 0.030), (1.32, 0.045), (2.3, 0.08)]), (("s", 5.0), [(0.24, 0.10), (0.33, 0.055), (0.40, 0.030), (0.52, 0.010), (0.68, 0.0), (0.88, 0.0), (1.02, 0.006), (1.14, 0.018), (1.22, 0.026), (1.32, 0.04), (2.3, 0.08)]),
           (("r", 0.7), [(0.24, 0.20), (0.40, 0.06), (0.52, 0.045), (0.68, 0.045), (0.78, 0.040), (0.92, 0.030), (1.08, 0.022), (1.20, 0.022), (1.30, 0.04), (2.3, 0.1)]), (("r", 0.0), [(0.24, 0.20), (0.40, 0.06), (0.52, 0.045), (0.68, 0.045), (0.78, 0.040), (0.92, 0.030), (1.08, 0.022), (1.20, 0.022), (1.30, 0.04), (2.3, 0.1)])],
    creases=[dict(at=[(0.7, 1.010), (1.8, 1.035), (3.4, 1.075), (5.2, 1.110)], h=0.011, up=0.06, down=0.10, span=(0.72, 5.20), ease=0.6)],
    lid=dict(edge=[(0.70, 0.740), (1.00, 0.740), (1.30, 0.740)], y=5.235, z=0.715, k=0.0), bumper_r=[(4.92, -1), (4.92, 0.62, 0.03), (5.18, 0.700, 0.03), (6, 0.700), (6, -1)],
    taillamps=[dict(at=[("r", 0.765, 0.790, 0.02), ("r", 0.765, 1.190, 0.02), ("s", 5.12, 1.195, 0.03), ("s", 5.10, 0.800, 0.03)], lens="lens_red", back="facet", wall="reflector", depth=0.045, fields=[dict(at=[("r", 0.3, 0.86), ("r", 0.3, 0.965), ("s", 4.9, 0.965), ("s", 4.9, 0.86)], mat="lens_clear")])],
    openings_r=[dict(at=[("r", -1, 0.990), ("r", 0.13, 0.990, 0.02), ("r", 0.13, 1.075, 0.02), ("r", -1, 1.075)], depth=0.025)], plates=[(0, 0.620, True, -4), (0, 0.560, False, 0)])
PICKUP.pop("rails"); SUV.pop("rear_k", None)
VANLOW = warp(MPV, mesh=0.060, fx=through((0, 0), (0.55, 0.56), (0.915, 0.960)), fy=through((0, 0), (0.88, 0.90), (1.30, 1.24), (2.03, 1.80), (2.49, 2.22), (3.18, 3.30), (3.63, 4.10), (4.30, 4.74), (4.735, 5.125)), fz=through((0.14, 0.12), (0.225, 0.205), (0.72, 0.72), (1.10, 1.13), (1.65, 1.785), (1.775, 1.925)),
    L=5.125, H=1.925, track=0.815, tyre=(0.690, 0.215, 16), arch=0.385, rim="seven", hip=0.72, lip=(0.012, 0.05), ws=[(0.95, 0.56), (1.13, 0.90), (1.30, 1.16), (1.50, 1.45), (1.68, 1.74), (1.83, 2.02), (2.00, 2.40)],
    side_glass=[(1.215, 1.105, 0.03), (1.50, 1.350, 0.12), (1.78, 1.585, 0.2), (2.18, 1.730, 0.14), (2.60, 1.752, 0.2), (3.90, 1.748, 0.3), (4.52, 1.700, 0.10), (4.66, 1.420, 0.12), (4.63, 1.185, 0.05), (3.4, 1.140, 0.3), (2.2, 1.115, 0.2)],
    panes=[[(1.335, 1.125, 0.03), (1.54, 1.332, 0.12), (1.80, 1.557, 0.2), (2.100, 1.690, 0.05), (2.145, 1.135, 0.03)], [(2.255, 1.137, 0.04), (2.220, 1.712, 0.04), (3.310, 1.732, 0.04), (3.330, 1.150, 0.04)], [(3.430, 1.153, 0.04), (3.410, 1.732, 0.04), (4.48, 1.684, 0.09), (4.610, 1.420, 0.12), (4.580, 1.200, 0.05)]],
    doors=[[(1.225, 0.255, 0.03), (1.185, 0.62, 0.2), (1.170, 1.060, 0.05), (1.200, 1.120, 0.05), (1.48, 1.370, 0.12), (1.75, 1.610, 0.2), (2.150, 1.760, 0.05), (2.200, 0.255, 0.03)], [(2.200, 0.255, 0.03), (2.165, 1.775, 0.04), (3.36, 1.785, 0.03), (3.385, 0.255, 0.03)]],
    handles=[(2.06, 0.975), (2.36, 0.975)], handle_mat="trim", seats=[(1.92, [(0.42, 0.26), (-0.42, 0.26)]), (2.85, [(0.0, 0.70)]), (3.75, [(0.0, 0.70)])],
    taillamps=[dict(at=[("r", 0.80, 0.95, 0.03), ("r", 0.81, 1.25, 0.03), ("r", 0.76, 1.62, 0.03), ("s", 4.88, 1.62, 0.04), ("s", 4.83, 1.25, 0.08), ("s", 4.86, 0.95, 0.04)], lens="lens_red", back="facet", wall="reflector", depth=0.045, fields=[dict(at=[("r", 0.3, 0.9), ("r", 0.3, 1.08), ("s", 4.5, 1.08), ("s", 4.5, 0.9)], mat="lens_clear")])])
VAN = dict(
    L=5.38, H=2.285, front=1.06, base=3.11, track=0.80, tyre=(0.690, 0.195, 15), arch=0.385, sill=0.215, rim="steel", rim_mat="hubcap", belt=1.16, dash=0.98, hip=0.86, lip=(0.010, 0.05), fillets=(0.07, 0.10, 0.16, 0.10), roof_c=0.10, mirror=(0.70, 1.155, 0.17, 0.24, "trim"), wheel_tilt=50, handle_mat="trim", gloss_pillars=False,
    plan=[(0, 0), (0.42, 0.0), (0.70, 0.045), (0.875, 0.20), (0.930, 0.50), (0.940, 1.1), (0.940, 2.5), (0.940, 4.7), (0.930, 5.12), (0.865, 5.31), (0.62, 5.38), (0.30, 5.38), (0, 5.38)],
    walls=[
        (("f", 0.0), [(0.12, 0.14), (0.20, 0.065), (0.27, 0.025), (0.36, 0.006), (0.50, 0.0), (0.62, 0.004), (0.74, 0.022), (0.88, 0.052), (1.00, 0.105), (1.12, 0.20), (2.4, 1.5)]),
        (("f", 0.60), [(0.12, 0.14), (0.20, 0.065), (0.27, 0.025), (0.36, 0.004), (0.50, 0.0), (0.62, 0.006), (0.74, 0.026), (0.88, 0.056), (1.00, 0.11), (1.12, 0.20), (2.4, 1.5)]),
        (("s", 0.35), [(0.12, 0.12), (0.20, 0.060), (0.28, 0.020), (0.40, 0.002), (0.60, 0.0), (0.80, 0.010), (0.96, 0.024), (1.10, 0.040), (1.30, 0.075), (1.60, 0.14), (2.0, 0.24), (2.4, 0.36)]),
        (("s", 1.06), [(0.12, 0.10), (0.21, 0.050), (0.30, 0.018), (0.44, 0.003), (0.70, 0.0), (0.95, 0.004), (1.12, 0.014), (1.30, 0.036), (1.55, 0.075), (1.80, 0.125), (2.05, 0.185), (2.4, 0.29)]),
        (("s", 2.6), [(0.12, 0.10), (0.21, 0.050), (0.30, 0.020), (0.44, 0.005), (0.70, 0.0), (0.95, 0.002), (1.12, 0.010), (1.30, 0.028), (1.55, 0.060), (1.80, 0.100), (2.05, 0.150), (2.4, 0.24)]),
        (("s", 4.9), [(0.12, 0.10), (0.21, 0.050), (0.30, 0.020), (0.44, 0.005), (0.70, 0.0), (0.95, 0.002), (1.12, 0.010), (1.30, 0.028), (1.55, 0.060), (1.80, 0.100), (2.05, 0.150), (2.4, 0.24)]),
        (("r", 0.65), [(0.12, 0.16), (0.24, 0.060), (0.34, 0.012), (0.46, 0.0), (0.60, 0.0), (0.665, 0.014), (0.72, 0.042), (0.95, 0.046), (1.20, 0.054), (1.45, 0.080), (1.70, 0.120), (1.95, 0.175), (2.4, 0.31)]),
        (("r", 0.0), [(0.12, 0.16), (0.24, 0.060), (0.34, 0.012), (0.46, 0.0), (0.60, 0.0), (0.665, 0.014), (0.72, 0.042), (0.95, 0.046), (1.20, 0.052), (1.45, 0.076), (1.70, 0.116), (1.95, 0.170), (2.4, 0.31)])],
    top=[(-0.1, 0.94), (0.05, 1.010), (0.18, 1.075), (0.35, 1.125), (0.60, 1.150), (1.2, 1.165), (2.5, 1.170), (5.5, 1.170)], crown=[(0, 0.03), (0.5, 0.04), (1.0, 0.02), (5.4, 0.02)],
    ws=[(0.95, 0.06), (1.10, 0.22), (1.35, 0.44), (1.60, 0.67), (1.85, 0.94), (2.02, 1.18), (2.20, 1.50)], ws_k=0.20, glass=[(0.9, 1.3), (1.6, 1.3), (2.4, 1.3)], pinch=[(0, 0), (3, 0), (5.4, 0)],
    roof=[(0.6, 1.96), (1.0, 2.080), (1.4, 2.185), (1.9, 2.262), (2.6, 2.285), (4.2, 2.282), (4.9, 2.255), (5.5, 2.19)],
    creases=[dict(at=[(0.5, 0.985), (2.0, 0.990), (5.2, 0.995)], h=0.008, up=0.10, down=0.05, span=(0.40, 5.30), ease=0.6)],
    windshield=[(-1, 1.175), (0.62, 1.175), (0.800, 1.195), (0.690, 1.800, 0.08), (0.36, 1.875), (-1, 1.892)], rear_glass=[(-1, 1.290), (0.60, 1.290, 0.06), (0.730, 1.310, 0.06), (0.655, 1.810, 0.08), (0.3, 1.850), (-1, 1.856)],
    side_glass=[(0.560, 1.170, 0.03), (0.77, 1.420, 0.12), (1.02, 1.660, 0.14), (1.24, 1.780, 0.10), (1.60, 1.822, 0.1), (5.02, 1.822, 0.08), (5.08, 1.230, 0.08), (1.50, 1.205, 0.2), (1.2, 1.150, 0.2)],
    panes=[[(0.690, 1.190, 0.03), (0.86, 1.420, 0.12), (1.08, 1.640, 0.14), (1.27, 1.745, 0.08), (1.450, 1.775, 0.03), (1.470, 1.222, 0.03)], [(1.620, 1.250, 0.05), (1.610, 1.790, 0.05), (2.690, 1.790, 0.05), (2.700, 1.250, 0.05)], [(2.840, 1.250, 0.05), (2.830, 1.790, 0.05), (3.830, 1.790, 0.05), (3.840, 1.250, 0.05)], [(3.960, 1.250, 0.05), (3.950, 1.790, 0.05), (4.960, 1.790, 0.06), (5.010, 1.250, 0.06)]],
    hood=[(0.110, -1), (0.115, 0.42, 0.1), (0.170, 0.62, 0.08), (0.310, 0.700, 0.06), (0.320, 0.50, 0.1), (0.275, 0.20, 0.1), (0.265, -1)], cowl=[(0.20, -1), (0.20, 0.80), (0.50, 0.80), (0.50, -1)], hood_z=0.90,
    bumper_f=[(-1, -1), (0.655, -1), (0.655, 0.40, 0.03), (0.60, 0.655, 0.05), (-1, 0.655)], bumper_r=[(4.62, -1), (4.62, 0.42, 0.03), (4.85, 0.655, 0.05), (6, 0.655), (6, -1)],
    lid=dict(edge=[(0.60, 0.800), (1.00, 0.800), (1.30, 0.790), (1.70, 0.735), (2.10, 0.66)], y=5.02, z=0.660, k=0.04),
    doors=[[(0.690, 0.40, 0.05), (0.560, 0.70, 0.1), (0.530, 1.130, 0.04), (0.75, 1.435, 0.12), (1.00, 1.685, 0.14), (1.22, 1.805, 0.10), (1.520, 1.850, 0.04), (1.535, 0.265, 0.03), (1.470, 0.265, 0.03), (1.44, 0.45, 0.08), (1.30, 0.66, 0.12), (1.06, 0.765, 0.15), (0.80, 0.64, 0.1)], [(1.575, 0.265, 0.03), (1.560, 1.870, 0.04), (2.760, 1.870, 0.04), (2.770, 0.265, 0.03)]],
    seams=[[(2.79, 1.045, 0.005), (2.79, 1.075, 0.005), (4.90, 1.075, 0.005), (4.90, 1.045, 0.005)]],
    openings=[dict(at=[("f", -1, 0.805), ("f", 0.40, 0.808, 0.03), ("f", 0.45, 0.850, 0.03), ("f", 0.40, 0.925, 0.03), ("f", -1, 0.935)], depth=0.05, slats=(0.838, 0.905, 3, 0.012), frame=(0.014, "chrome")), dict(at=[("f", -1, 0.335), ("f", 0.52, 0.335, 0.03), ("f", 0.56, 0.365, 0.03), ("f", 0.50, 0.480, 0.04), ("f", -1, 0.485)], depth=0.06, slats=(0.365, 0.455, 3, 0.014))],
    headlamps=[dict(at=[("f", 0.505, 0.745, 0.03), ("f", 0.70, 0.730, 0.05), ("s", 0.300, 0.760, 0.06), ("s", 0.433, 0.960, 0.06), ("s", 0.420, 1.030, 0.04), ("f", 0.70, 0.985, 0.1), ("f", 0.505, 0.930, 0.04)], depth=0.08, back="bowl", **{"in": [(0.630, 0.850, 0.068, "bowl")]}, zones=[dict(at=[("s", 0.20, 0.6), ("s", 0.20, 1.1), ("s", 0.8, 1.1), ("s", 0.8, 0.6)], mat="lens_amber", inset=0.025)])],
    taillamps=[dict(at=[("r", 0.835, 0.780, 0.02), ("r", 0.835, 1.340, 0.02), ("s", 5.195, 1.340, 0.03), ("s", 5.175, 0.780, 0.03)], lens="lens_red", back="facet", wall="reflector", depth=0.04, fields=[dict(at=[("r", 0.3, 0.70), ("r", 0.3, 0.895), ("s", 5, 0.895), ("s", 5, 0.70)], mat="lens_clear"), dict(at=[("r", 0.3, 0.895), ("r", 0.3, 1.030), ("s", 5, 1.030), ("s", 5, 0.895)], mat="lens_amber")])],
    openings_r=[dict(at=[("r", -1, 0.895), ("r", 0.29, 0.895, 0.03), ("r", 0.27, 1.065, 0.03), ("r", -1, 1.065)], depth=0.02, wall="paint", back="paint")],
    handles=[(1.40, 1.045), (1.72, 1.045)], plates=[(0, 0.570, True, 0), (0, 0.980, False, 2)], wipers=[(1, 0.62, -0.02, 0.36, 0.55), (1, -0.05, -0.66, 0.315, 0.58)],
    seats=[(1.35, [(0.46, 0.25), (-0.46, 0.25)]), (2.35, [(0.0, 0.72)]), (3.20, [(0.0, 0.72)]), (4.10, [(0.0, 0.72)])],
)
CARS = dict(sedan=SEDAN, mpv=MPV, hatch=HATCH, suv=SUV, pickup=PICKUP, van=VAN, vanlow=VANLOW)


# ------------------------------------------------------------------ finished models
def plate_text(i, bike=False):
    """Invented number i: letters, digits and whether it is the older green lettering. The first letter is always I or O, which published
    descriptions say the older series left out, so the numbers look unlike issued ones. None is taken from a photograph."""
    r = random.Random(f"plate {i} {bike}"); a = r.choice("IO") + "".join(r.choice("ABCDEFGHJKLMNPRSTUVWXYZ") for _ in range(2)); old = i >= 192
    return a, f"{r.randrange(1000 if bike or old else 10000):0{3 if bike or old else 4}d}", old


def plate_sheet(bike):
    """8 x 32 plates in one picture. The renderer takes the letters of one and the digits of another, so practically every copy has its own number."""
    from PIL import Image, ImageDraw, ImageFont
    from kit import TEX
    p = os.path.join(TEX, f"plates_{'bike' if bike else 'car'}.png")
    if not os.path.exists(p):
        w, h = 256, 131 if bike else 92; im = Image.new("RGB", (8 * w, 32 * h), (228, 229, 224)); d = ImageDraw.Draw(im); face = lambda text: (lambda z, f: f(int(z * min(1, w * 0.405 / f(z).getlength(text)))))(66 if bike else 60, lambda z: ImageFont.truetype("/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf", z)); g = ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeSansBold.ttf", 11)
        for i in range(256):
            x, y = i % 8 * w, (31 - i // 8) * h; let, dig, old = plate_text(i, bike); ink = (20, 88, 50) if old else (24, 26, 28); d.rounded_rectangle((x + 3, y + 3, x + w - 4, y + h - 4), 9, outline=ink, width=3); l, r = (dig, let) if bike else (let, dig); ty = y + (22 if bike else 6)
            base = ty + (62 if bike else 56); d.text((x + w * 0.45, base), l, font=face(l), fill=ink, anchor="rs"); d.text((x + w * 0.505, base), r, font=face(r), fill=ink, anchor="ls"); t = "PILIPINAS"; d.text((x + (w - d.textlength(t, font=g)) / 2, y + h - 21), t, font=g, fill=ink)
        im.save(p)
    return p


CAB = dict(
    L=1.78, H=2.235, front=1.10, base=3.36, track=0.82, tyre=(0.775, 0.205, 16), arch=0.475, sill=0.42, rim="steel", rim_mat="black_steel", belt=1.24, dash=0.62, hip=1.12, lip=(0.006, 0.04), fillets=(0.06, 0.08, 0.10, 0.08), roof_c=0.05, handle_mat="trim", gloss_pillars=False, wheel_tilt=55, mirror_in=False,
    plan=[(0, 0), (0.55, 0.0), (0.80, 0.035), (0.945, 0.13), (0.985, 0.34), (0.990, 0.80), (0.990, 1.30), (0.985, 1.66), (0.955, 1.765), (0.70, 1.78), (0, 1.78)],
    walls=[(("f", 0.0), [(0.3, 0.10), (0.42, 0.045), (0.50, 0.010), (0.64, 0.0), (0.80, 0.012), (1.00, 0.020), (1.20, 0.040), (1.32, 0.08), (2.5, 0.52)]), (("f", 0.75), [(0.3, 0.10), (0.42, 0.045), (0.50, 0.010), (0.64, 0.0), (0.80, 0.014), (1.00, 0.024), (1.20, 0.045), (1.32, 0.085), (2.5, 0.52)]),
           (("s", 0.32), [(0.3, 0.05), (0.45, 0.015), (0.60, 0.0), (0.90, 0.0), (1.10, 0.010), (1.30, 0.022), (1.60, 0.055), (1.90, 0.10), (2.4, 0.19)]), (("s", 1.0), [(0.3, 0.03), (0.45, 0.010), (0.60, 0.0), (0.90, 0.0), (1.10, 0.008), (1.30, 0.020), (1.60, 0.050), (1.90, 0.09), (2.4, 0.17)]),
           (("s", 1.6), [(0.3, 0.03), (0.45, 0.010), (0.60, 0.0), (0.90, 0.0), (1.10, 0.008), (1.30, 0.020), (1.60, 0.050), (1.90, 0.09), (2.4, 0.17)]), (("r", 0.5), [(0.3, 0.0), (1.2, 0.0), (1.9, 0.02), (2.4, 0.10)]), (("r", 0.0), [(0.3, 0.0), (1.2, 0.0), (1.9, 0.02), (2.4, 0.10)])],
    top=[(-0.1, 1.22), (0.1, 1.25), (0.5, 1.27), (2.0, 1.28)], crown=[(0, 0.01), (2, 0.01)], ws=[(1.10, 0.02), (1.30, 0.075), (1.60, 0.185), (1.90, 0.315), (2.10, 0.425), (2.30, 0.56)], ws_k=0.10, glass=[(0.9, 1.4), (2.4, 1.4)], pinch=[(0, 0), (2, 0)],
    roof=[(0.2, 2.10), (0.5, 2.180), (0.8, 2.225), (1.2, 2.235), (1.6, 2.215), (1.9, 2.17)],
    windshield=[(-1, 1.265), (0.70, 1.265), (0.865, 1.275), (0.800, 2.010, 0.06), (0.4, 2.045), (-1, 2.050)], rear_glass=[(-1, 1.45), (0.50, 1.45, 0.05), (0.50, 1.90, 0.05), (-1, 1.90)],
    side_glass=[(0.265, 1.215, 0.04), (0.420, 1.700, 0.10), (0.535, 1.985, 0.06), (0.800, 2.040, 0.10), (1.225, 2.045, 0.05), (1.235, 1.425, 0.05), (0.90, 1.380, 0.14), (0.62, 1.255, 0.14)], panes=[[(0.330, 1.250, 0.04), (0.455, 1.690, 0.10), (0.570, 1.950, 0.06), (0.810, 1.998, 0.08), (1.185, 2.003, 0.05), (1.193, 1.458, 0.05), (0.90, 1.416, 0.14), (0.62, 1.292, 0.14)]],
    doors=[[(0.190, 0.98, 0.05), (0.215, 1.215, 0.05), (0.375, 1.710, 0.10), (0.505, 2.025, 0.06), (0.790, 2.082, 0.10), (1.275, 2.088, 0.04), (1.300, 0.980, 0.04), (1.16, 0.96, 0.04), (0.86, 0.905, 0.1), (0.70, 0.78, 0.06), (0.62, 0.56, 0.03), (0.20, 0.56, 0.05)]],
    clad=(0.060, 0.30), bumper_f=[(-1, -1), (0.60, -1), (0.60, 0.640, 0.02), (-1, 0.640)],
    openings=[dict(at=[("f", -1, 0.835), ("f", 0.52, 0.835, 0.03), ("f", 0.56, 0.905, 0.03), ("f", 0.52, 0.985, 0.03), ("f", -1, 0.985)], depth=0.05, slats=(0.865, 0.955, 4, 0.014)), dict(at=[("f", -1, 0.480), ("f", 0.44, 0.480, 0.02), ("f", 0.44, 0.560, 0.02), ("f", -1, 0.560)], depth=0.05, slats=(0.50, 0.54, 2, 0.012)), dict(at=[("f", 0.62, 0.500, 0.02), ("f", 0.76, 0.505, 0.02), ("f", 0.76, 0.575, 0.02), ("f", 0.62, 0.575, 0.02)], depth=0.04, fog=(0.69, 0.538, 0.032))],
    headlamps=[dict(at=[("f", 0.600, 0.690, 0.03), ("s", 0.200, 0.690, 0.04), ("s", 0.240, 0.930, 0.05), ("f", 0.80, 0.985, 0.06), ("f", 0.600, 0.930, 0.05)], depth=0.08, back="bowl", **{"in": [(0.705, 0.820, 0.066, "bowl")]}, zones=[dict(at=[("f", 0.830, 0.6), ("f", 0.830, 1.05), ("s", 0.6, 1.05), ("s", 0.6, 0.6)], mat="lens_amber", inset=0.02)])],
    handles=[(1.19, 1.165)], mirror=(0.36, 1.33, 0.18, 0.34, "trim"), plates=[(0, 0.600, True, 0)], wipers=[(1, 0.55, -0.05, 0.085, 0.16), (1, -0.05, -0.65, 0.055, 0.17)], seats=[(0.98, [(0.48, 0.25), (-0.42, 0.40)])],
)


def reflectors(M, x, z, y0, y1, n):
    """Red and white strips along the side of a truck, as in the photo."""
    for i, y in enumerate(np.linspace(y0, y1, n)):
        for j, c in enumerate(("red_plastic", "white_plastic", "red_plastic")): M.box(c, (x, y + j * 0.13, z), (x + 0.004, y + j * 0.13 + 0.125, z + 0.055))


def truck():
    """White six-wheeler with an aluminium box: smooth panel above, ribbed panel below."""
    M = light_car("cab", 1500) if LIGHT[0] else Car(CAB, 0.06).assemble(); y0, y1, zb, zt, X = 1.88, 6.20, 1.02, 3.06, 1.05; ra = 4.46
    for s in (1, -1): M.box("black_steel", (s * 0.36 - 0.035, 0.6, 0.62), (s * 0.36 + 0.035, y1 - 0.05, 0.82), 0.005)
    for y in np.arange(2.0, y1, 0.55): M.box("black_steel", (-X + 0.02, y, 0.90), (X - 0.02, y + 0.06, 1.01))
    M.box("black_steel", (-0.36, 2.05, 0.60), (0.36, 2.12, 0.86)); M.box("alu_box", (-X, y0, zb - 0.02), (X, y1, zb + 0.10), 0.006); M.box("alu_box", (-X, y0, zt - 0.06), (X, y1, zt), 0.012)
    for x in (-X, X - 0.05):
        for y in (y0, y1 - 0.05): M.box("alu_box", (x, y, zb), (x + 0.05, y + 0.05, zt - 0.03), 0.006)
    zm = zb + 0.98; n = 21; zs = np.linspace(zb + 0.10, zm, n * 4 + 1); dx = np.tile([0.0, 0.0, 0.010, 0.010], n + 1)[: len(zs)]
    for s in (1, -1):      # ribs run along the box
        x = X - 0.016 + dx
        if LIGHT[0]: M.flat("alu_box", [[(s * (X - 0.006), y0 + 0.05, zb + 0.10), (s * (X - 0.006), y0 + 0.05, zm), (s * (X - 0.006), y1 - 0.05, zm), (s * (X - 0.006), y1 - 0.05, zb + 0.10)][::-s]])
        else: M.flat("alu_box", [[(s * x[i], y0 + 0.05, zs[i]), (s * x[i + 1], y0 + 0.05, zs[i + 1]), (s * x[i + 1], y1 - 0.05, zs[i + 1]), (s * x[i], y1 - 0.05, zs[i])][::-s] for i in range(len(zs) - 1)])
        M.box("white_metal", (min(s * (X - 0.02), s * (X - 0.008)), y0 + 0.05, zm), (max(s * (X - 0.02), s * (X - 0.008)), y1 - 0.05, zt - 0.05)); M.box("alu_box", (min(s * (X - 0.02), s * X), y0 + 0.05, zm - 0.012), (max(s * (X - 0.02), s * X), y1 - 0.05, zm + 0.028), 0.004)
        for y in np.linspace(y0 + 0.05, y1 - 0.05, 5)[1:-1]: M.box("alu_box", (min(s * (X - 0.02), s * (X - 0.004)), y - 0.018, zm + 0.02), (max(s * (X - 0.02), s * (X - 0.004)), y + 0.018, zt - 0.05), 0.003)
        for y in (y0 + 0.16, y1 - 0.16): M.box("amber_plastic", (min(s * X, s * (X + 0.018)), y - 0.045, zt - 0.115), (max(s * X, s * (X + 0.018)), y + 0.045, zt - 0.075), 0.006)
        for y in (2.75, 3.78): M.box("black_steel", (s * 0.92 - 0.02, y - 0.02, 0.50), (s * 0.92 + 0.02, y + 0.02, 0.92))
        for z in (0.52, 0.72): M.box("black_steel", (s * 0.95 - 0.012, 2.55, z), (s * 0.95 + 0.012, 3.92, z + 0.09), 0.004)
        t = np.linspace(-1.35, 1.35, 15); ring = np.stack([0 * t, ra + 0.47 * np.sin(t), 0.385 + 0.47 * np.cos(t)], 1); M.loft("under", [ring + (s * 0.55, 0, 0), ring + (s * 1.02, 0, 0)], caps=False, closed=False); M.box("rubber", (s * 0.78 - 0.24, ra + 0.60, 0.22), (s * 0.78 + 0.24, ra + 0.612, 0.88)); M.box("trim", (s * 0.70 - 0.20, y1 - 0.06, 0.62), (s * 0.70 + 0.20, y1 - 0.02, 0.76), 0.01)
        for j, c in enumerate(("amber_plastic", "red_plastic", "white_plastic")): M.box(c, (s * (0.84 - j * 0.115) - 0.05, y1 - 0.022, 0.645), (s * (0.84 - j * 0.115) + 0.05, y1 - 0.008, 0.735), 0.008)
        M.tube("black_steel", [(s * 0.62, 1.84, 0.95), (s * 0.62, 1.84, 2.55), (s * 0.45, 1.84, 2.62), (0, 1.84, 2.62)], 0.02, 8)
    i = M.mark(); reflectors(M, X + 0.001, zb - 0.105, 2.05, 5.55, 5); M.mirror(i)
    M.flat("white_metal", [[(-X + 0.05, y0 + 0.002, zb + 0.1), (-X + 0.05, y0 + 0.002, zt - 0.05), (X - 0.05, y0 + 0.002, zt - 0.05), (X - 0.05, y0 + 0.002, zb + 0.1)][::-1]]); y = y1 - 0.012
    for s in (1, -1):
        M.box("white_metal", (min(s * 0.006, s * (X - 0.05)), y - 0.02, zb + 0.10), (max(s * 0.006, s * (X - 0.05)), y, zt - 0.06), 0.004)
        for x in (0.30, 0.72): M.tube("chrome", [(s * x, y + 0.02, zb + 0.06), (s * x, y + 0.02, zt - 0.07)], 0.013, 8); M.box("chrome", (s * x - 0.02, y, zb + 0.62), (s * x + 0.10, y + 0.035, zb + 0.66), 0.005)
        for z in (zb + 0.25, zb + 0.95, zb + 1.65): M.box("chrome", (s * (X - 0.06) - 0.05, y, z), (s * (X - 0.06) + 0.05, y + 0.012, z + 0.05), 0.003)
    M.tube("alu_box", [(-0.80, 2.32, 0.55), (-0.80, 2.32 + 0.62, 0.55)][::1], 0.24, 24); M.box("black_steel", (0.55, 2.20, 0.42), (0.90, 2.50, 0.80), 0.02); M.box("black_steel", (-X + 0.05, y1 - 0.10, 0.50), (X - 0.05, y1 - 0.02, 0.60), 0.01); mc_plate(M, (0.0, y1 + 0.006, 0.70), 0, w=0.39, h=0.14)
    M.lathe("black_steel", [(0, 0.10), (0.18, 0.10), (0.28, 0.02), (0.28, -0.08), (0, -0.12)], (0, ra, 0.40), (0, 1, 0), 24); M.tube("black_steel", [(-0.78, ra, 0.385), (0.78, ra, 0.385)], 0.065, 12)
    W = M.wheels[0][0]; d = 0.775; M.wheels = [(W, s, CAB["front"], 0.82, d / 2 - 0.004) for s in (1, -1)] + [(W, s * k, ra, 0.80 + 0.12 * k, d / 2 - 0.004) for s in (1, -1) for k in (1,)] + [(W, -s, ra, -0.68, d / 2 - 0.004) for s in (1, -1)]; M.length = y1
    return M


def bus():
    """Light blue air-conditioned city bus with a flat front and one long band of dark glass."""
    L, X, H, fa, ra, R = 10.6, 1.245, 3.16, 2.35, 7.65, 0.50; w = Wall([(0, 0), (0.75, 0.0), (1.05, 0.05), (1.215, 0.20), (X, 0.55), (X, 2.2), (X, 8.4), (X, 10.2), (1.19, 10.48), (0.95, 10.59), (0.5, L), (0, L)],
        [(("f", 0.0), [(0.2, 0.10), (0.34, 0.03), (0.50, 0.0), (0.95, 0.0), (1.20, 0.02), (1.7, 0.08), (2.4, 0.20), (2.9, 0.33), (3.3, 0.5)]), (("f", 0.9), [(0.2, 0.10), (0.34, 0.03), (0.50, 0.0), (0.95, 0.0), (1.20, 0.02), (1.7, 0.08), (2.4, 0.20), (2.9, 0.33), (3.3, 0.5)]), (("s", 0.7), [(0.2, 0.05), (0.36, 0.01), (0.55, 0.0), (1.15, 0.0), (1.5, 0.012), (2.2, 0.06), (2.8, 0.13), (3.3, 0.22)]), (("s", 9.8), [(0.2, 0.05), (0.36, 0.01), (0.55, 0.0), (1.15, 0.0), (1.5, 0.012), (2.2, 0.06), (2.8, 0.13), (3.3, 0.22)]), (("r", 0.0), [(0.2, 0.08), (0.36, 0.02), (0.55, 0.0), (1.6, 0.0), (2.2, 0.03), (2.8, 0.10), (3.3, 0.2)])], 3.6)
    S = Shell(lambda P: smax(smax(w(np.abs(P[:, 0]), P[:, 1], P[:, 2]), P[:, 2] - H + 0.09 * (P[:, 0] / X) ** 2, 0.16), 0.33 - P[:, 2], 0.03), (-1.33, -0.1, 0.2), (1.33, L + 0.1, H + 0.1), 0.11); side = lambda q, r=0.05: (lambda V, q=soft(q, r): np.maximum(sd_poly(V[:, 1:], q), 0.7 - np.abs(V[:, 0]))); end = lambda q, y, f, r=0.05: (lambda V, q=soft(q, r): np.maximum(sd_poly(np.stack([np.abs(V[:, 0]), V[:, 2]], 1), q), (1 if f else -1) * (V[:, 1] - y)))
    for a in (fa, ra):
        S.cut(lambda V: np.maximum(np.hypot(V[:, 1] - a, V[:, 2] - 0.48) - R - 0.07, 0.7 - np.abs(V[:, 0])), 0, 0.06); t = np.linspace(-0.4, math.pi + 0.4, 24); ring = np.stack([0 * t, a + (R + 0.075) * np.cos(t), 0.48 + (R + 0.075) * np.sin(t)], 1)
        for s in (1, -1): S.loft("under", [ring + (s * 1.22, 0, 0), ring + (s * 0.72, 0, 0)], caps=False, closed=False); S.flat("under", [ring + (s * 0.72, 0, 0)])
    S.cut(lambda V: V[:, 2] - 0.345, 0); S.box("under", (-1.15, 0.2, 0.30), (1.15, L - 0.2, 0.34))
    ws = S.cut(end([(-1, 1.30), (0.95, 1.30), (1.13, 1.33), (1.10, 2.62, 0.12), (-1, 2.70)], 0.6, True), 0.004, 0.06); r = end([(-1, 1.30), (0.95, 1.30), (1.13, 1.33), (1.10, 2.62, 0.12), (-1, 2.70)], 0.6, True)(ws[0]); S.panel("gloss", clip(*ws, -r - 0.05), 0.003, 0); S.panel("glass_front", clip(*ws, r + 0.05), 0.003, 0)
    sg = S.cut(end([(-1, 2.74), (0.80, 2.73, 0.03), (0.78, 2.93, 0.03), (-1, 2.95)], 0.8, True), 0.004, 0.05); S.panel("glass_dark", sg, 0.002, 0.004); S.bucket(sg, 0.05, "trim", "dash", d=(0, 1, 0)); S.panel("glass_dark", S.cut(end([(-1, 1.55), (0.85, 1.55), (1.02, 1.58), (0.98, 2.55, 0.1), (-1, 2.58)], L - 0.6, False), 0.004, 0.06), 0.003, 0)
    band_ = S.cut(side([(0.42, 1.42, 0.1), (0.62, 2.62, 0.1), (10.05, 2.62, 0.12), (10.12, 1.30, 0.1), (2.0, 1.30, 0.1)]), 0.004, 0.07)
    for y in [0.72] + [1.95 + i * 1.345 for i in range(6)]:
        q = side([(y + 0.03, 1.36), (y + 0.03, 2.56), (y + 1.29, 2.56), (y + 1.29, 1.36)])(band_[0]); pane = clip(*band_, q); band_ = clip(*band_, -q); S.panel("glass_side", pane, 0.006, 0)
    S.panel("gloss", band_, 0.0, 0.01)
    for s, q in ((-1, [(0.62, 0.42), (0.80, 2.60), (1.62, 2.60), (1.62, 0.42)]), (1, [(0.95, 0.95), (1.02, 2.58), (1.62, 2.58), (1.62, 0.95)])): S.panel("paint", S.cut(lambda V: np.maximum(sd_poly(V[:, 1:], soft(q, 0.05)), 0.7 - s * V[:, 0]), 0.008, 0.07), 0, 0.02)
    for z0, z1, m in ((0.78, 0.92, "paint2"),): V = S.V; part = band(S.V, S.T, lambda V: V[:, 2], z0, z1); a, b = clip(S.V, S.T, S.V[:, 2] - z0), clip(S.V, S.T, z1 - S.V[:, 2]); S.V, S.T = weld(np.vstack([a[0], b[0]]), np.vstack([a[1], b[1] + len(a[0])])); S.panel(m, part, 0, 0)
    for lampq, m in (([(0.72, 0.66), (1.08, 0.66, 0.06), (1.16, 0.90, 0.06), (0.74, 0.86)], "lens_clear"),): p = S.cut(end(lampq, 0.5, True, 0.03), 0.004, 0.03); S.panel(m, p, 0.001, 0.004); S.bucket(p, 0.07, "gloss", "chrome", d=(0, 1, 0))
    for x in (0.82, 0.98): S.both(lambda: S.lathe("reflector", [(0.01, -0.03), (0.05, -0.012), (0.064, 0.006)], (x, 0.085 + 0.25 * max(0, x - 0.86), 0.765), (0, -1, 0), 24))
    p = S.cut(end([(0.98, 0.70), (1.14, 0.70), (1.14, 1.12), (0.98, 1.12)], L - 0.4, False, 0.03), 0.004, 0.04); S.panel("lens_red", p, 0, 0.004); S.bucket(p, 0.04, "reflector", "facet", d=(0, -1, 0)); g = S.cut(end([(-1, 0.55), (0.60, 0.55), (0.60, 0.72), (-1, 0.72)], 0.5, True, 0.03), 0.004, 0.05); S.panel("trim", g, 0.004, 0.01); g = S.cut(end([(-1, 0.62), (0.80, 0.62), (0.80, 1.20), (-1, 1.20)], L - 0.5, False, 0.03), 0.004, 0.06); S.panel("trim", g, 0.004, 0.01)
    S.panel("paint", (S.V, S.T), 0, 0.03, lipdir=lambda V: np.where((np.minimum(np.hypot(V[:, 1] - fa, V[:, 2] - 0.48), np.hypot(V[:, 1] - ra, V[:, 2] - 0.48)) < R + 0.09)[:, None], np.stack([-np.sign(V[:, 0]), 0 * V[:, 0], 0 * V[:, 0]], 1), -unit(grad(S.F, V))))
    S.blob("white_metal", lambda P: smax(smax(np.abs(P[:, 0]) - 0.92, np.abs(P[:, 1] - 4.4) - 1.55, 0.12), np.abs(P[:, 2] - H - 0.10) - 0.14, 0.09), (-1.05, 2.7, H - 0.1), (1.05, 6.1, H + 0.3), 0.08); S.blob("white_metal", lambda P: smax(smax(np.abs(P[:, 0]) - 0.85, np.abs(P[:, 1] - 8.3) - 0.8, 0.12), np.abs(P[:, 2] - H - 0.06) - 0.12, 0.09), (-1.0, 7.3, H - 0.1), (1.0, 9.3, H + 0.25), 0.08)
    for y in np.arange(3.2, 5.8, 0.55): S.both(lambda: S.lathe("trim", [(0, 0.004), (0.17, 0.004)], (0.42, y, H + 0.238), (0, 0, 1), 20))
    S.both(lambda: (S.tube("trim", [(1.18, 0.35, 2.35), (1.34, 0.10, 2.40), (1.36, 0.02, 2.20)], 0.018, 8), S.box("trim", (1.27, -0.03, 1.78), (1.47, 0.05, 2.20), 0.03), S.box("chrome", (1.285, 0.0505, 1.80), (1.455, 0.0515, 2.18))))
    for x0, x1 in ((0.95, 0.08), (-0.10, -0.98)): p = [S.on((x0 + (x1 - x0) * t, -0.5, 1.42 + 0.04 * t), (0, 1, 0)) for t in np.linspace(0, 1, 7)]; S.tube("trim", [q + n * 0.02 for q, n in p], 0.009, 6)
    for i, y in enumerate(np.arange(2.3, 9.6, 0.86)):
        for x in (-0.80, 0.80): S.seat(x, y, 1.12, 0.40) if hasattr(S, "seat") else S.box("seat", (x - 0.42, y - 0.2, 0.95), (x + 0.42, y + 0.25, 1.12), 0.05); S.box("seat", (x - 0.42, y + 0.18, 1.05), (x + 0.42, y + 0.28, 1.78), 0.04)
    S.box("cabin", (-1.16, 0.4, 0.90), (1.16, L - 0.3, 0.94)); S.box("dash", (-1.05, 0.12, 0.95), (1.05, 0.55, 1.28), 0.06); t = np.linspace(0, TAU, 25); S.tube("dash", np.stack([0.66 + 0.24 * np.cos(t), 0.72 + 0.10 * np.sin(t), 1.45 - 0.21 * np.sin(t)], 1), 0.016, 6, caps=False); mc_plate(S, (0, -0.012, 0.64), 0, w=0.39, h=0.14, front=True); W = wheel(0.98, 0.28, 22.5, "steel", "alloy", 8); S.wheels = [(W, s, a, 1.075, 0.486) for a in (fa, ra) for s in (1, -1)]; S.length = L
    return S


def jeepney():
    """Long passenger jeep: steel body, open sides with rolled-up curtains, bench seats, rear step, painted bands."""
    M = Model(); X, L, fa, ra = 0.93, 6.35, 0.78, 4.55; steel, col = "steelplate", "paint"
    # bonnet, wings and grille
    M.blob(steel, lambda P: smax(smax(np.abs(P[:, 0]) - 0.42 - 0.10 * step(0.3, 1.5, P[:, 1]), np.abs(P[:, 1] - 0.93) - 0.78, 0.06), smax(P[:, 2] - 1.22 - 0.10 * step(0.1, 1.6, P[:, 1]) + 0.25 * P[:, 0] ** 2, 0.62 - P[:, 2], 0.04), 0.07), (-0.62, 0.08, 0.55), (0.62, 1.78, 1.42), 0.06)
    for s in (1, -1):
        F = lambda P: np.maximum(np.abs(np.hypot(P[:, 1] - fa, P[:, 2] - 0.44) - 0.49) - 0.02, np.maximum(np.abs(P[:, 0] - s * 0.70) - 0.23, 0.50 - P[:, 2] - 0.2 * np.maximum(P[:, 1] - fa, 0))); t = np.linspace(-1.35, 1.2, 18); r = np.stack([0 * t, fa + 0.50 * np.sin(t), 0.44 + 0.50 * np.cos(t)], 1); r = np.vstack([r, [(0, 1.62, 0.52)]]); M.loft(col, [r + (s * x, 0, dz) for x, dz in ((0.45, 0.02), (0.70, 0.03), (0.90, 0.0), (0.935, -0.05), (0.935, -0.09))], caps=False, closed=False); M.box(steel, (s * 0.70 - 0.22, 1.60, 0.46), (s * 0.70 + 0.22, 2.05, 0.51), 0.01)
        M.lathe("chrome", [(0, -0.10), (0.085, -0.06), (0.108, 0.0), (0.118, 0.012), (0.112, 0.022), (0.10, 0.010)], (s * 0.40, 0.10, 0.97), (0, -1, 0), 28); M.lathe("lens_clear", [(0, 0.03), (0.06, 0.022), (0.10, 0.006)], (s * 0.40, 0.10, 0.97), (0, -1, 0), 24); M.lathe("amber_plastic", [(0, 0.03), (0.04, 0.02), (0.05, 0)], (s * 0.62, 0.20, 0.98), (0, -1, 0), 16); M.lathe("chrome", [(0, 0.22), (0.012, 0.20), (0.02, 0.10), (0.05, 0.02), (0.055, 0)], (s * 0.22, 0.45, 1.27), (0, -1, 0), 14)
        M.box("trim", (s * 1.10 - 0.09, 1.62, 1.55), (s * 1.10 + 0.09, 1.66, 1.82), 0.02); M.box("chrome", (s * 1.10 - 0.075, 1.6605, 1.57), (s * 1.10 + 0.075, 1.6615, 1.80)); M.tube("chrome", [(s * 0.90, 1.80, 1.50), (s * 1.08, 1.68, 1.58)], 0.010, 6)
    for i in range(9): M.box("chrome", (-0.27 + i * 0.066, 0.115, 0.70), (-0.245 + i * 0.066, 0.140, 1.13), 0.006)
    M.box("trim", (-0.31, 0.14, 0.68), (0.31, 0.16, 1.15)); M.box("chrome", (-0.95, -0.02, 0.44), (0.95, 0.09, 0.60), 0.03); mc_plate(M, (0, -0.026, 0.52), 0, w=0.39, h=0.14, front=True); [M.lathe("lens_clear", [(0, 0.03), (0.05, 0.02), (0.065, 0)], (x, -0.02, 0.68), (0, -1, 0), 18) for x in (-0.62, 0.62)]
    # windscreen, sides, roof
    y = 1.78; M.box(steel, (-X, y, 0.95), (X, y + 0.05, 1.36), 0.01); M.box("trim", (-0.02, y - 0.01, 1.36), (0.02, y + 0.04, 1.98)); [M.box(steel, (a, y, 1.36), (a + 0.06, y + 0.05, 2.02), 0.01) for a in (-X, X - 0.06)]; M.box(steel, (-X, y, 1.96), (X, y + 0.05, 2.06), 0.01); M.flat("glass_front", [[(-X + 0.06, y + 0.02, 1.37), (X - 0.06, y + 0.02, 1.37), (X - 0.06, y + 0.02, 1.97), (-X + 0.06, y + 0.02, 1.97)]])
    M.blob(col, lambda P: smax(smax(np.abs(P[:, 0]) - X - 0.05, np.abs(P[:, 1] - 3.93) - 2.42, 0.10), np.maximum(P[:, 2] - 2.24 + 0.10 * P[:, 0] ** 2, 2.05 - P[:, 2]), 0.05), (-1.06, 1.42, 1.98), (1.06, 6.42, 2.32), 0.085); M.box("trim", (-X, 1.45, 2.02), (X, 1.75, 2.045)); M.box("trim", (-0.82, 1.74, 1.86), (0.82, 1.775, 1.97), 0.01); M.box(col, (-0.78, 1.50, 2.23), (0.78, 1.56, 2.40), 0.02); M.box("sticker_a", (-0.66, 1.494, 2.265), (0.66, 1.50, 2.365)); [M.box("trim", (-0.60 + 0.21 * i, 1.490, 2.285), (-0.60 + 0.21 * i + (0.15 if i % 3 else 0.10), 1.494, 2.345)) for i in range(6)]
    for s in (1, -1):
        x0, x1 = sorted((s * (X - 0.035), s * X)); M.box(steel, (x0, 2.62, 0.62), (x1, 6.05, 1.32), 0.012); M.box(steel, (x0, 1.80, 0.62), (x1, 1.98, 1.36), 0.01); M.box(col, (x0, 1.95, 0.62), (x1, 2.65, 0.98), 0.01); q = sorted((s * X, s * (X + 0.006)))
        M.box(col, (q[0], 2.66, 0.68), (q[1], 6.02, 1.27)); w0, w1 = sorted((s * (X + 0.006), s * (X + 0.012)))      # painted side between steel strips, with fields in other colours
        for z, h, m in ((0.70, 0.022, "chrome"), (0.80, 0.030, "gold"), (0.845, 0.018, "red_plastic"), (1.235, 0.022, "chrome")): M.box(m, (w0, 2.70, z), (w1, 5.98, z + h))
        for k, m in enumerate(("red_plastic", "white_plastic", "gold", "blue_plastic")): M.flat(m, [[(s * (X + 0.010), 2.86 + k * 0.80, 0.92), (s * (X + 0.010), 3.36 + k * 0.80, 0.92), (s * (X + 0.010), 3.52 + k * 0.80, 1.18), (s * (X + 0.010), 3.02 + k * 0.80, 1.18)][::s]])
        for yy in np.linspace(2.64, 6.03, 6): M.box(steel, (x0, yy - 0.025, 1.30), (x1, yy + 0.025, 2.10), 0.008)
        for a, b in zip(np.linspace(2.64, 6.03, 6)[:-1], np.linspace(2.64, 6.03, 6)[1:]): M.tube("tarp", [(s * (X - 0.02), a + 0.05, 1.985), (s * (X - 0.02), b - 0.05, 1.985)], 0.045, 10); M.tube("chrome", [(s * (X - 0.01), a, 1.46), (s * (X - 0.01), b, 1.46)], 0.009, 6)
        M.box("seat", (s * 0.66 - 0.21, 2.70, 0.92), (s * 0.66 + 0.21, 6.00, 1.02), 0.03); M.box("seat", (s * 0.86 - 0.035, 2.70, 1.04), (s * 0.86 + 0.035, 6.00, 1.38), 0.02); M.tube("chrome", [(s * 0.35, 2.7, 1.98), (s * 0.35, 6.0, 1.98)], 0.014, 6); M.box("red_plastic", (s * 0.80 - 0.06, 6.06, 0.98), (s * 0.80 + 0.06, 6.085, 1.12), 0.01); M.box("amber_plastic", (s * 0.80 - 0.06, 6.06, 1.14), (s * 0.80 + 0.06, 6.085, 1.22), 0.01); M.box(steel, (s * 0.72 - 0.21, 6.02, 0.60), (s * 0.72 + 0.21, 6.06, 1.34), 0.01); M.tube("chrome", [(s * 0.46, 6.08, 0.75), (s * 0.46, 6.10, 1.95)], 0.013, 8); M.seat(s * 0.42, 2.25, 0.98, 0.26) if hasattr(M, "seat") else M.box("seat", (s * 0.42 - 0.25, 2.05, 0.86), (s * 0.42 + 0.25, 2.48, 0.98), 0.04); M.box("seat", (s * 0.42 - 0.25, 2.46, 0.95), (s * 0.42 + 0.25, 2.56, 1.50), 0.04)
    M.box("under", (-X + 0.04, 1.75, 0.56), (X - 0.04, 6.05, 0.64)); M.box(steel, (-0.55, 6.05, 0.36), (0.55, 6.35, 0.41), 0.01); [M.box("black_steel", (x - 0.02, 6.0, 0.36), (x + 0.02, 6.08, 0.60)) for x in (-0.5, 0.5)]; mc_plate(M, (0.62, 6.095, 0.80), 0, w=0.39, h=0.14); t = np.linspace(0, TAU, 25); M.tube("trim", np.stack([0.42 + 0.20 * np.cos(t), 2.02 + 0.09 * np.sin(t), 1.33 - 0.17 * np.sin(t)], 1), 0.013, 6, caps=False); M.box("dash", (-0.86, 1.82, 1.12), (0.86, 2.0, 1.36), 0.03)
    for s in (1, -1): M.box("black_steel", (s * 0.36 - 0.03, 0.2, 0.46), (s * 0.36 + 0.03, 6.0, 0.58)); M.box("rubber", (s * 0.76 - 0.13, ra + 0.46, 0.16), (s * 0.76 + 0.13, ra + 0.47, 0.60)); [M.tube("black_steel", [(0, a, 0.37), (s * 0.68, a, 0.37)], 0.045, 10) for a in (fa, ra)]
    for y in np.linspace(2.0, 5.9, 8): M.tube("chrome", [(-0.80, y, 2.275), (0.80, y, 2.275)], 0.009, 6)
    sitter(M, (0.42, 2.27, 0.99), 0.0, "cloth_b", True)
    for y, sx, c in ((3.0, 1, "cloth_a"), (3.55, 1, "cloth_c"), (4.75, 1, "cloth_d"), (3.25, -1, "cloth_a"), (4.35, -1, "cloth_b"), (5.45, -1, "cloth_a")): sitter(M, (sx * 0.64, y, 1.03), sx * math.pi / 2 * -1, c)
    [M.tube("chrome", [(x, 1.95, 2.29), (x, 5.95, 2.29)], 0.011, 6) for x in (-0.80, -0.27, 0.27, 0.80)]; W = wheel(0.74, 0.20, 15, "steel", "white_metal", 6); M.wheels = [(W, s, a, 0.74, 0.366) for a in (fa, ra) for s in (1, -1)]; M.length = L
    return M


def sitter(M, hip, yaw=0.0, shirt="cloth_a", wheel=False, lean=0.0):
    """Somebody who sits in a vehicle, seen through glass or from the pavement. `hip`: the seat under them, `yaw` 0 looks ahead, `wheel`: hands at a steering wheel."""
    i = M.mark(); sm = lambda *f: __import__("functools").reduce(lambda a, b: smin(a, b, 0.05), f); q = lambda y, z: (0, y + lean * z, z); h = 0.05
    M.blob(shirt, lambda P: sm(capsule(P * (0.74, 1, 1), q(0.02, 0.12), q(0.08, 0.42), 0.125), capsule(P, (-0.13, 0.08, 0.50), (0.13, 0.08, 0.50), 0.075), *(capsule(P, (s * 0.19, 0.08, 0.49), (s * 0.25, 0.00, 0.24), 0.05) for s in (1, -1))), (-0.36, -0.16, -0.05), (0.36, 0.28, 0.62), h)
    hand = (0.13, -0.36, 0.34) if wheel else (0.09, -0.24, 0.10)
    for s in (1, -1): M.blob("skin2", lambda P: capsule(P, (s * 0.25, 0.0, 0.24), (s * hand[0], *hand[1:]), 0.036), (s * 0.19 - 0.13, -0.44, 0.03), (s * 0.19 + 0.13, 0.08, 0.42), 0.035)
    M.blob("jeans", lambda P: sm(*(capsule(P, (s * 0.09, 0.02, 0.05), (s * 0.13, -0.42, 0.08), 0.08) for s in (1, -1)), *(capsule(P, (s * 0.13, -0.42, 0.08), (s * 0.12, -0.50, -0.34), 0.055) for s in (1, -1))), (-0.26, -0.62, -0.42), (0.26, 0.16, 0.2), h)
    M.blob("skin2", lambda P: smin(capsule(P, (0, 0.08, 0.52), (0, 0.05, 0.66), 0.05), capsule(P, (0, 0.035, 0.69), (0, 0.045, 0.75), 0.083), 0.03), (-0.13, -0.08, 0.46), (0.13, 0.18, 0.88), 0.03); M.blob("hair", lambda P: np.maximum(capsule(P, (0, 0.06, 0.73), (0, 0.065, 0.76), 0.096), -(P[:, 2] - 0.72 + 0.9 * (P[:, 1] - 0.0)) if True else 0), (-0.14, -0.08, 0.6), (0.14, 0.2, 0.9), 0.03)
    return M.move(i, turn("z", math.degrees(yaw)), hip)


def tricycle():
    """Motorcycle with a covered sidecar, the neighbourhood taxi."""
    M = Model(); b = underbone(dict(paint="blue", stripe="white_plastic", rim="chrome", lean=0, steer=0, dark=True)); M.merge(b, None, (0.52, 0.25, 0)); c = "paint"; x0, x1 = -0.92, 0.16
    F = lambda P: smax(smax(np.abs(P[:, 0] + 0.40) - 0.50, np.abs(P[:, 1] - 1.32 - 0.10 * (P[:, 2] - 0.7)) - 0.66, 0.10), np.abs(P[:, 2] - 0.62) - 0.33, 0.06); S = Shell(F, (-1.0, 0.5, 0.2), (0.2, 2.1, 1.05), 0.05); S.cut(lambda V: 0.90 - V[:, 2], 0); S.cut(lambda V: np.maximum(np.abs(V[:, 1] - 1.05) - 0.27, np.maximum(0.42 - V[:, 2], V[:, 0] + 0.5)), 0, 0.03); S.panel("steelplate", S.cut(lambda V: np.abs(V[:, 2] - 0.66) - 0.05, 0, 0.03), 0.0, 0); S.panel(c, (S.V, S.T), 0, 0.02); M.merge(S); M.box("under", (-0.86, 0.72, 0.32), (0.06, 1.92, 0.36)); M.box("seat", (-0.84, 1.52, 0.56), (0.06, 1.92, 0.70), 0.04); M.box("seat", (-0.84, 1.86, 0.70), (0.06, 1.96, 1.20), 0.04); M.box("seat", (-0.62, 0.72, 0.46), (0.04, 0.92, 0.56), 0.03)
    M.blob(c, lambda P: smax(smax(np.abs(P[:, 0] + 0.08) - 0.90, np.abs(P[:, 1] - 1.28) - 1.02, 0.10), np.maximum(P[:, 2] - 1.72 + 0.10 * (P[:, 0] + 0.08) ** 2 + 0.06 * (P[:, 1] - 1.3) ** 2, 1.60 - P[:, 2]), 0.04), (-1.06, 0.18, 1.52), (0.92, 2.40, 1.80), 0.06)
    for x, y, z in ((-0.88, 0.66, 0.85), (-0.88, 1.96, 0.85), (0.08, 0.66, 0.85), (0.08, 1.98, 0.85), (0.76, 0.70, 1.02), (0.58, 2.02, 0.84)): M.tube("steelplate", [(x, y, z), (x, y, 1.64)], 0.014, 8)
    M.flat("glass_front", [[(-0.86, 0.66, 0.96), (0.06, 0.66, 0.96), (0.06, 0.62, 1.58), (-0.86, 0.62, 1.58)]]); M.tube("steelplate", [(-0.88, 0.655, 0.95), (0.08, 0.655, 0.95)], 0.013, 6); M.tube("black_steel", [(-0.90, 0.60, 0.30), (0.10, 0.60, 0.30), (0.46, 0.80, 0.34)], 0.018, 8); M.tube("black_steel", [(0.05, 1.90, 0.32), (0.46, 1.70, 0.36)], 0.018, 8); [M.lathe("chrome", [(0, -0.06), (0.05, -0.03), (0.062, 0), (0.05, 0.02), (0, 0.03)], (x, 0.60, 0.74), (0, -1, 0), 18) for x in (-0.76, -0.04)]
    i = M.mark(); bike_wheel(M, 1.62, 0.235, 0.235, 0.090, 0.150, "white_metal", "six"); mudguard(M, "paint", 1.62, 0.235, 0.262, 0.075, -80, 80); M.move(i, None, (-0.985, 0, 0)); sitter(M, (0.52, 1.42, 0.80), 0.0, "cloth_c", True, 0.05); sitter(M, (-0.40, 1.66, 0.70), 0.0, "cloth_a")
    return M


# ------------------------------------------------------------------ light models for the web page
def divide(V, T, tag, R, new):
    """Marks the untagged triangles inside R < 0, split exactly along the outline."""
    r = R(V); free = tag == 0; a, b, rest = clip(V, T[free], r), clip(V, T[free], -r), T[~free]; n = len(a[0]); m = n + len(b[0])
    W, U = np.vstack([a[0], b[0], V]), np.vstack([a[1], b[1] + n, rest + m]); g = np.r_[np.full(len(a[1]), new), np.zeros(len(b[1]), int), tag[~free]]; k, inv = np.unique(np.round(W, 6), axis=0, return_inverse=True); U = inv.ravel()[U]; ok = (U[:, 0] != U[:, 1]) & (U[:, 1] != U[:, 2]) & (U[:, 0] != U[:, 2]); return k, U[ok], g[ok]


def paint_sheet(kind, c):
    """Picture of the paintwork: panel gaps, handles and road film. Side view, half a plan and half of each end. Returns path, scale and the places of the views."""
    from PIL import Image, ImageDraw, ImageFilter
    from kit import TEX
    L, H, W = c["L"], c["H"] + 0.06, max(x for x, _ in c["plan"]) + 0.03; k = min(1000 / (L + 0.04), 1000 / (2 * H + W)); at = dict(side=(12, 12), top=(12, 18 + H * k), front=(12, 24 + (H + W) * k), rear=(30 + W * k, 24 + (H + W) * k)); p = os.path.join(TEX, f"paint3_{kind}.jpg")
    if not os.path.exists(p):
        q = 2; im = Image.new("RGB", (1024 * q, 1024 * q), "white"); d = ImageDraw.Draw(im); ink = (66, 66, 68); line = max(2, round(k * q * 0.0075)); place = lambda view, pts: [((at[view][0] + a * k) * q, (at[view][1] + b * k) * q) for a, b in pts]; sv = lambda pts: place("side", [(y, H - z) for y, z in pts]); clamp = lambda pts: [(min(max(a, -0.02), L + 0.02), min(max(b, 0.0), H)) for a, b in pts]
        for o in list(c["doors"]) + list(c.get("seams", ())): e = sv(soft(o)); d.line(e + e[:1], fill=ink, width=line)
        for name in ("bumper_f", "bumper_r"):
            if name in c: d.line(sv(clamp(soft(c[name]))), fill=ink, width=line)
        for y, z in c["handles"]: (x0, y0), (x1, y1) = sv([(y - 0.10, z + 0.017), (y + 0.10, z - 0.017)]); d.rounded_rectangle((x0, y0, x1, y1), 6, fill=(196, 196, 196)); d.line((x0 + 4, y1, x1 - 4, y1), fill=(96, 96, 98), width=4)
        if "hood" in c: e = place("top", [(y, max(x, 0)) for y, x in soft(c["hood"])]); d.line([v for v, (y, x) in zip(e, soft(c["hood"])) if x > 0.0], fill=ink, width=line)
        if "lid" in c:
            z0, e = c["lid"]["z"], fn(*c["lid"]["edge"]); zs = np.linspace(z0, H, 20); d.line(place("rear", [(0, H - z0)] + [(float(e(z)), H - z) for z in zs]), fill=ink, width=line); d.line(place("top", [(L, float(e(z0))), (c["lid"]["y"], float(e(H * 0.7))), (c["lid"]["y"], 0)]), fill=ink, width=line)
        im = im.resize((1024, 1024), Image.LANCZOS); a = np.asarray(im, np.float32) / 255; yy = np.mgrid[0:1024, 0:1024][0]
        rng = np.random.default_rng(sum(map(ord, kind))); cloud = lambda sy, sx, k: (lambda n: (n - n.min()) / np.ptp(n))(gaussian_filter1d(gaussian_filter1d(rng.random((1024, 1024)), sy, axis=0, mode="wrap"), sx, axis=1, mode="wrap")) * k; soft_, run_ = np.clip(cloud(14, 14, 2.4) - 0.7, 0, 1), np.clip(cloud(38, 1.6, 2.6) - 0.95, 0, 1)
        a = a * (1 - 0.03 * soft_[..., None])
        for view in ("side", "front", "rear"):      # road film grows towards the sills, in clouds and with the stripes that water left
            x0, y0 = at[view]; w = L if view == "side" else W; z = H - (yy - y0) / k; m = np.zeros((1024, 1024), bool); m[int(y0) : int(y0 + H * k) + 2, int(x0) - 3 : int(x0 + w * k) + 4] = True; g = (np.clip((0.66 - z) / 0.46, 0, 1) ** 1.3 * (0.35 + 0.65 * soft_) * 0.5 + np.clip((1.2 - z) / 0.8, 0, 1) * run_ * 0.06)[..., None] * m[..., None]; a = a * (1 - g) + a * np.array([0.66, 0.60, 0.52]) * g
        Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(p, quality=88)
    return p, k, at, H


def snapshot(M, axis, lo, hi, size, seed=1, skip=("lens_clear", "glass", "dash", "cabin", "seat", "liner", "globe")):
    """Straight view of a render model along `axis`, made by scattering points over its triangles; returns an RGB array. axis: 0 left, 1 front, -1 rear."""
    rng = np.random.default_rng(seed); w, h = size; u, v = (1, 2) if axis == 0 else (0, 2); s = -1 if axis >= 0 else 1; P, D, C = [], [], []; k = np.array([(w - 1) / (hi[0] - lo[0]), (h - 1) / (hi[1] - lo[1])]); depth = 0 if axis == 0 else 1; toward = 1 if axis in (0, -1) else -1
    from kit import rgb
    tint = {**{n: c[0] for n, c in PLAIN.items()}, "paint": "#cfcfcd", "lens_red": "#a3141a", "lens_amber": "#d0741a", "tyre": "#1a1a1a", "plate_car": "#dcdcd6"}
    for mat, V, T, N, _ in M.parts:
        if mat.startswith(skip) or mat not in tint: continue
        A, B, E = (V[T[:, i]] for i in range(3)); e, f = (B - A)[:, [u, v]] * k, (E - A)[:, [u, v]] * k; a = np.abs(e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]) / 2; n = np.ceil(a * 9 + 1).astype(int)
        i = np.repeat(np.arange(len(T)), n); r = rng.random((len(i), 2)); r[r.sum(1) > 1] = 1 - r[r.sum(1) > 1]; p = A[i] + (B - A)[i] * r[:, :1] + (E - A)[i] * r[:, 1:]; m = unit(N[T[i, 0]] * (1 - r.sum(1))[:, None] + N[T[i, 1]] * r[:, :1] + N[T[i, 2]] * r[:, 1:]); m = np.where((m[:, depth] * toward < 0)[:, None], -m, m)
        base = rgb(tint[mat]); metal = PLAIN.get(mat, (0, 0, 0))[2]; eye = np.zeros(3); eye[depth] = toward; refl = 2 * (m @ eye)[:, None] * m - eye; sky = np.interp(refl[:, 2], (-1, -0.12, 0.02, 0.2, 1), (0.30, 0.34, 0.20, 0.80, 1.0)); dull = 0.62 + 0.30 * np.clip(m[:, 2], -0.6, 1) + 0.12 * (m @ eye); P.append(p[:, [u, v]]); D.append(p[:, depth] * toward); C.append(base * (sky * metal + dull * (1 - metal))[:, None])
    P, D, C = np.vstack(P), np.concatenate(D), np.vstack(C); q = np.round((P - lo) * k).astype(int); ok = ((q >= 0) & (q < (w, h))).all(1); q, D, C = q[ok], D[ok], C[ok]; o = np.argsort(D, kind="stable"); img = np.zeros((h, w, 3)); z = np.full((h, w), -9.0); img[q[o, 1], q[o, 0]] = C[o]; z[q[o, 1], q[o, 0]] = D[o]
    from scipy.ndimage import grey_dilation, maximum_filter
    for ch in range(3): img[..., ch] = np.where(z < -8.9, grey_dilation(img[..., ch], (3, 3)), img[..., ch])      # pixels no point fell on
    img *= (1 - 0.75 * np.clip((maximum_filter(z, max(3, w // 40)) - z - 0.004) / 0.06, 0, 1))[..., None]; return img[::-1] if axis != -1 else img[::-1, ::-1]


def detail_sheet(kind, body, wheel_model, c):
    """Front, rear and wheel of the render model in one picture. Returns path and how to find a point in it."""
    from PIL import Image
    from kit import TEX
    W = max(x for x, _ in c["plan"]) + 0.02; z0, z1 = c["sill"] - 0.05, min(c["H"], c["belt"] + 0.62); w = 508; h = min(300, int(w * (z1 - z0) / (2 * W))); p = os.path.join(TEX, f"detail_{kind}.jpg"); R = c["tyre"][2] * 0.0127 + 0.008
    if not os.path.exists(p):
        a = np.zeros((512, 1024, 3)); a[2 : 2 + h, 2 : 2 + w] = snapshot(body, 1, (-W, z0), (W, z1), (w, h)); a[2 : 2 + h, 514 : 514 + w] = snapshot(body, -1, (-W, z0), (W, z1), (w, h)); a[310:510, 2:202] = snapshot(wheel_model, 0, (-R, -R), (R, R), (200, 200)); Image.fromarray((np.clip(a, 0, 1) ** 0.92 * 255).astype(np.uint8)).save(p, quality=90)
    front = lambda V: np.stack([(2 + (V[:, 0] + W) / (2 * W) * w) / 1024, 1 - (2 + (z1 - V[:, 2]) / (z1 - z0) * h) / 512], 1); rear = lambda V: np.stack([(514 + (W - V[:, 0]) / (2 * W) * w) / 1024, 1 - (2 + (z1 - V[:, 2]) / (z1 - z0) * h) / 512], 1); return p, front, rear, (102 / 1024, 1 - 410 / 512, 98 / 1024, 98 / 512)


def light_car(kind, target=2550):
    """The same body with few triangles: one closed skin whose windows, lamps and grilles are separate materials with clean outlines."""
    c = CAB if kind == "cab" else CARS[kind]; was, LIGHT[0] = LIGHT[0], False; S = Car(c, 0.075); full = Car(CAB, 0.06).assemble() if kind == "cab" else build(kind)[0][1]; spin = full.wheels[0][0]; path, front, rear, disc = detail_sheet(kind, full, spin, c); LIGHT[0] = True; V, T = S.V, S.T; zc, ym = S.zc, c["front"] + c["base"] * 0.5
    if kind == "cab": ym = c["L"] * 0.5
    for a in S.axles: V, T = clip(V, T, -np.maximum(np.hypot(V[:, 1] - a, V[:, 2] - zc) - S.ra, 0.45 - np.abs(V[:, 0])))
    V, T = clip(V, T, c["sill"] + 0.012 - V[:, 2]); tag = np.zeros(len(T), int); near = lambda fs: (lambda V: np.minimum.reduce([f(V) for f in fs]))
    if "bed" in c: x, y0, y1, d = c["bed"]; V, T = clip(V, T, -S.rtop([(y0, -1), (y0, x), (y1, x), (y1, -1)], 0.05, 0.9)(V)); tag = np.zeros(len(T), int)
    glass = [S.rside(c["side_glass"], 0.03, 0.4)] + ([S.rend(c["windshield"], ym, True)] if "windshield" in c else []) + ([S.rend(c["rear_glass"], ym + 0.4, False)] if "rear_glass" in c else []); V, T, tag = divide(V, T, tag, near(glass), 1)
    for g, items in ((2, [*c.get("openings", ()), *c.get("headlamps", ())]), (3, [*c.get("taillamps", ()), *(o for o in c.get("openings_r", ()) if o.get("back") != "paint" and o.get("mat") != "chrome")])):
        if items: V, T, tag = divide(V, T, tag, near([S.rwall(o["at"], o.get("r", 0.02)) for o in items]), g)
    if "cowl" in c: V, T, tag = divide(V, T, tag, S.rtop(c["cowl"], 0.01, 0.6), 4)
    if "clad" in c: w, z0 = c["clad"]; V, T, tag = divide(V, T, tag, lambda V: np.maximum(np.minimum(np.minimum.reduce([np.hypot(V[:, 1] - a, V[:, 2] - zc) - S.ra - w for a in S.axles]), V[:, 2] - z0), 0.45 - np.abs(V[:, 0])), 4)
    k, T, tag = thin(V, T, tag, target); W = settle(S.F, V[k], 1); V = np.where((np.linalg.norm(W - V[k], axis=1) < 0.012)[:, None] & (V[k][:, 2:] > c["sill"] + 0.03), W, V[k]); N = unit(grad(S.F, V)); S.parts = []; picture, px, at, H = paint_sheet(kind, c)
    for g, mat in ((1, "GLASS"), (4, "trim")): S.add(mat, V, T[tag == g], N)
    S.add("DETAIL", V, T[tag == 2], N, front(V)); S.add("DETAIL", V, T[tag == 3], N, rear(V)); P = T[tag == 0]; n = np.abs(N[P].mean(1)); n[:, 2] *= 1.05; best = n.argmax(1); back = V[P][:, :, 1].mean(1) > ym; X = np.abs(V[:, 0])
    for m, view, a, b in ((best == 0, "side", V[:, 1], H - V[:, 2]), (best == 2, "top", V[:, 1], X), ((best == 1) & ~back, "front", X, H - V[:, 2]), ((best == 1) & back, "rear", X, H - V[:, 2])): S.add("paint", V, P[m], N, np.stack([(at[view][0] + a * px) / 1024, 1 - (at[view][1] + b * px) / 1024], 1))
    # what stands outside or shows through the wheel openings
    t = np.linspace(-0.3, math.pi + 0.3, 8); xo = c["track"] + c["tyre"][1] / 2 - 0.03
    for a in S.axles:
        if a > c["L"]: continue
        ring = np.stack([0 * t, a + (S.ra + 0.004) * np.cos(t), zc + (S.ra + 0.004) * np.sin(t)], 1)
        for s in (1, -1): S.add("under", np.vstack([ring + (s * xo, 0, 0), ring + (s * 0.42, 0, 0)]), grid_faces(2, 8)[:, ::-s]); S.flat("under", [(ring + (s * 0.42, 0, 0))[::s]])
    w = S.wall; i = np.linspace(0, len(w.q) - 1, 11).astype(int); o = w.q[i] - w.n[i] * (w.T(w.u[i], np.full(11, c["sill"] + 0.02)) + 0.01)[:, None]; S.flat("under", [np.column_stack([np.r_[o[:, 0], -o[::-1, 0]], np.r_[o[:, 1], o[::-1, 1]], np.full(22, c["sill"] + 0.014)])[::-1]])
    if "bed" in c: x, y0, y1, d = c["bed"]; z = 1.235; q = [(-x, y0), (x, y0), (x, y1), (-x, y1)]; S.flat("liner_black", [[(u, v, z - d) for u, v in q]] + [[(*q[j], z), (*q[(j + 1) % 4], z), (*q[(j + 1) % 4], z - d), (*q[j], z - d)] for j in range(4)])
    S.both(lambda: S.mirror_unit("trim" if len(c["mirror"]) > 4 else "carpaint", *c["mirror"])); [S.number_plate(*f) for f in c.get("plates", ())]
    if c.get("rails"): S.both(lambda: S.tube("alloy", [S.above(c["rails"][2], y)[0] + (0, 0, h) for y, h in ((c["rails"][0], 0.0), (c["rails"][0] + 0.15, 0.05), (c["rails"][1] - 0.15, 0.05), (c["rails"][1], 0.0))], 0.016, 4))
    if "steps" in c: y0, y1, z = c["steps"]; S.both(lambda: S.box("trim", (c["track"] + 0.03, y0, z - 0.03), (c["track"] + 0.17, y1, z + 0.028)))
    d, tw, rim = c["tyre"]; W = light_wheel(d, tw, rim, "DETAIL", disc); S.wheels = [(W, s, a, c["track"], d / 2 - 0.004) for a in S.axles for s in (1, -1)]; S.length = c["L"]; S.pictures = {"paint": picture, "detail": path}; LIGHT[0] = was; return S


WEB_EXTRA = {"lens_clear": ("#d3d8d9", 0.12, 0.2), "lens_red": ("#8a0f14", 0.15, 0), "lens_amber": ("#c8690f", 0.15, 0), "facet": ("#c9ccce", 0.2, 0.4), "reflector": ("#c9ccce", 0.15, 0.5), "chrome": ("#c4c8ca", 0.16, 0.7), "tyre": ("#171717", 0.9, 0), "page_glass": ("#59636a", 0.05, 1.2), "tread": ("#1d1c1a", 0.95, 0), "clear": ("#ffffff", 0.04, 0), "tint": ("#1b2226", 0.03, 0.6),
             "seat": ("#2b2824", 0.9, 0), "cabin": ("#121111", 0.8, 0), "liner": ("#25241f", 0.9, 0), "dash": ("#0f0f10", 0.7, 0)}      # colours of the page that differ from the render list
BODIES = ("sedan", "hatch", "mpv", "suv", "pickup", "van", "vanlow", "truck")      # their places in the shared pictures
CELLS, PLATES = (1640, 1216, 24, 8), {False: (12, 48, 170, 61, 1424), True: (16, 32, 128, 66, 1672)}      # plain colours: corner and size of a cell; plates (car, bike): per row, number, size, top
_page = []


def web_cell(name, _names=[]):
    """Place of a plain colour in the shared picture. The list is fixed by the first call."""
    if not _names: _names += sorted({**PLAIN, **WEB_EXTRA}); assert len(_names) <= 256
    i = _names.index(name); x, y, w, h = CELLS; return (x + (i % 16 + 0.5) * w) / 2048, 1 - (y + (i // 16 + 0.5) * h) / 2048


def unread(plate, seed):
    """A number plate that looks printed and cannot be read: thin slices of its characters change places, so that no plate shows a number somebody may own."""
    a = np.asarray(plate).copy(); h, w = a.shape[:2]; rng = np.random.default_rng(seed); y0, y1, n, k = round(h * 0.16), round(h * 0.80), max(3, round(w * 0.022)), round(w * 0.075)
    for x in range(round(w * 0.08), round(w * 0.92) - k * n // n + 1, k):
        band = a[y0:y1, x : x + k].copy(); cut = [band[:, i : i + n] for i in range(0, band.shape[1], n)]; a[y0:y1, x : x + k] = np.concatenate([(c[::-1] if rng.random() < 0.6 else c)[:, :: rng.choice((-1, 1))] for c in (cut[i] for i in rng.permutation(len(cut)))], 1)
    from PIL import Image
    return Image.fromarray(a)


def web_sheets():
    """The pictures all vehicles share on the page: paintwork of the eight bodies; fronts, rears, rims, plates and plain colours; and the gloss of the latter."""
    if _page: return _page
    from PIL import Image
    from kit import TEX, rgb
    A, P, O = Image.new("RGB", (2048, 2048), "white"), Image.new("RGB", (2048, 2048), (70, 70, 72)), np.tile((1.0, 0.35, 0.0), (1024, 1024, 1)); web_cell("trim")
    for i, k in enumerate(BODIES):
        q = light(k).pictures; A.paste(Image.open(q["paint"]).resize((682, 682), Image.LANCZOS), (i % 3 * 682, i // 3 * 682)); d = Image.open(q["detail"]); P.paste(d.crop((0, 0, 1024, 304)), (i % 2 * 1024, i // 2 * 304)); P.paste(d.crop((0, 308, 204, 512)), (i * 204, 1216))
    for bike, (per, n, w, h, top) in PLATES.items():
        sheet = Image.open(plate_sheet(bike)).convert("RGB"); u, v = sheet.width // 8, sheet.height // 32; O[top // 2 : (top + h * -(-n // per)) // 2] = (1, 0.45, 0)
        for i in range(n): P.paste(unread(sheet.crop((i % 8 * u, (31 - i // 8) * v, (i % 8 + 1) * u, (32 - i // 8) * v)).resize((w, h), Image.LANCZOS), i), (i % per * w, top + i // per * h))
    a = np.asarray(P, np.float32).copy() / 255
    for n, (c, r, m) in {**PLAIN, **WEB_EXTRA}.items():
        u, v = web_cell(n); w, h = CELLS[2:]; x, y = round(u * 2048 - w / 2), round((1 - v) * 2048 - h / 2); a[y : y + h, x : x + w] = rgb(c); O[y // 2 : (y + h) // 2, x // 2 : (x + w) // 2] = (1, r, m * 0.8)
    for name, im in (("paint.png", A), ("parts.png", Image.fromarray((a * 255).round().astype(np.uint8))), ("gloss.png", Image.fromarray((O * 255).round().astype(np.uint8)))): p = os.path.join(TEX, "vehicles_" + name); im.save(p + f".{os.getpid()}.png"); os.replace(p + f".{os.getpid()}.png", p); _page.append(p)
    return _page


def web_surface(name):
    """Materials of the page: CARPAINT_0 plain and CARPAINT_1 metallic paint, both coloured by the vertices, VEHICLE_parts for everything else, LAMP_globe for what shines at night."""
    m = bpy.data.materials.get(name)
    if m: return m
    from surfaces import material
    if name == "LAMP_globe": return material(name, "#eef0ec", 0.3, emit="#ffe6bd", estr=1.0)
    if name.startswith("STREET_"): return material(name, "#ffffff", 0.6, albedo=IMAGES[name[7:]])
    paint, parts, gloss = web_sheets()
    if name == "VEHICLE_glass": m = material(name, "#ffffff", albedo=parts, orm=gloss, metal=1.0, alpha=0.5); m.use_backface_culling = True; return m      # how clear it is stands in the vertices
    if name == "VEHICLE_parts": m = material(name, "#ffffff", albedo=parts, orm=gloss, metal=1.0); m.use_backface_culling = False; return m
    m = material(name, "#ffffff", 0.30, 0.35 if name.endswith("1") else 0.0, albedo=paint); nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = 1.0, 0.06; m.use_backface_culling = False
    vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "tint"; mix = nt.nodes.new("ShaderNodeMix"); mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"; mix.inputs["Factor"].default_value = 1; into = [q for q in mix.inputs if q.type == "RGBA"]; nt.links.new(b.inputs["Base Color"].links[0].from_socket, into[0]); nt.links.new(vc.outputs[0], into[1]); nt.links.new([q for q in mix.outputs if q.type == "RGBA"][0], b.inputs["Base Color"]); return m


SEEN = dict(glass_front=0.50, glass_side=0.74, glass_dark=0.85, lens_clear=0.16, clear=0.20)       # how much a pane hides of what is behind it


def web_mesh(name, M, kind="", paint=None, origin=(0, 0, 0), number=0, clear=False):
    """One mesh for the page with at most two materials for a vehicle. Windows are dark opaque panes among the parts: a GLASS_ name would make them glow at night like the windows of a room. `clear`: panes let the inside show."""
    from kit import lin
    out = Model(); tint = []; i = BODIES.index(kind) if kind in BODIES else 8; white = (np.array((2.5 * 682, 2048 - 2.5 * 682)) / 2048)[None]
    for mat, V, T, N, uv in M.parts:
        c = (1, 1, 1)
        if mat.startswith("t_"): c = uv; m = "VEHICLE_parts"; uv = np.tile(web_cell(mat), (len(V), 1))          # things on a table bring a colour for every point in the place of picture coordinates
        elif mat in ("paint", "carpaint") or mat.startswith("paint_"):
            hue, metal = PAINT[mat[6:] or paint] if mat != "carpaint" else PAINT[paint]; m = f"CARPAINT_{int(metal > 0.3)}"; c = lin(hue)[:3]
            if mat == "paint" and i < 8: q = np.clip(uv, 0.002, 0.998); uv = np.stack([(i % 3 + q[:, 0]) * 682, 2048 - (i // 3 + 1 - q[:, 1]) * 682], 1) / 2048
            else: uv = np.tile(white, (len(V), 1))
        elif mat == "DETAIL":
            m = "VEHICLE_parts"; x, y = uv[:, 0] * 1024, (1 - uv[:, 1]) * 512; rim = np.median(y[T]) > 306; x, y = (i * 204 + x, 1216 + np.clip(y - 308, 1, 203)) if rim else (i % 2 * 1024 + np.clip(x, 1, 1023), i // 2 * 304 + np.clip(y, 1, 303)); uv = np.stack([x, 2048 - y], 1) / 2048
        elif mat in ("plate_car", "plate_bike"): per, n, w, h, top = PLATES[mat == "plate_bike"]; j = number % n; m = "VEHICLE_parts"; uv = np.stack([(j % per + uv[:, 0]) * w, 2048 - top - (j // per + 1 - uv[:, 1]) * h], 1) / 2048
        elif mat == "globe": m = "LAMP_globe"
        elif mat == "town": m = "VEHICLE_town"      # places in the picture of town_vehicles.py
        elif mat.startswith("img_"): m = "STREET_" + mat[4:]
        elif clear and (mat == "lens_clear" or mat.startswith(("glass", "clear"))): m = "VEHICLE_glass"; c = (1, 1, 1, SEEN[mat]); uv = np.tile(web_cell("tint" if mat.startswith("glass") else "clear"), (len(V), 1))
        else: m = "VEHICLE_parts"; uv = np.tile(web_cell("page_glass" if mat.startswith(("GLASS", "glass")) else mat), (len(V), 1))
        out.parts.append([m, V, T, N, uv]); tint.append(np.column_stack([c, np.ones(len(V))]) if len(c) == len(V) and np.ndim(c) == 2 else np.tile((*c, 1)[:4], (len(V), 1)))
    me = out.mesh(name, web_surface, origin)
    if any(p[0].startswith(("CARPAINT", "VEHICLE_glass")) for p in out.parts) or any(p[0].startswith("t_") for p in M.parts): a = me.color_attributes.new("tint", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.vstack(tint).astype(np.float32).ravel()); me.color_attributes.active_color = a
    return me


_light = {}


def _kept(key, make):
    """Light models take up to half a minute each, so they stay on disk until this file changes (its page materials aside)."""
    import glob, hashlib, shutil
    import assets
    d = os.path.join(assets.DIR, "vehicles"); os.makedirs(d, exist_ok=True); src = open(__file__).read(); code = hashlib.md5((src[: src.index("WEB_EXTRA = {")] + src[src.index("_light = {}") :]).encode()).hexdigest()[:10]; base = os.path.join(d, f"{key[0]}{key[1]}."); p = base + code + ".npz"
    if not os.path.exists(p):
        M = make(); pics = {}
        for k, f in getattr(M, "pictures", {}).items(): pics[k] = base + code + "." + k + ".jpg"; shutil.copy(f, pics[k])
        q = {"names": np.array([w[0] for w in M.parts]), "length": np.array(getattr(M, "length", 0.0)), "pics": np.array([f"{k}|{os.path.basename(f)}" for k, f in pics.items()])}
        for i, w in enumerate(M.parts): q.update({f"{c}{i}": a for c, a in zip("vtnu", w[1:])})
        for old in glob.glob(base + "*"):
            if code not in old: os.remove(old)
        np.savez_compressed(p + f".{os.getpid()}.npz", **q); os.replace(p + f".{os.getpid()}.npz", p)
    D = np.load(p); M = Model(); M.parts = [[str(n), *(D[f"{c}{i}"] for c in "vtnu")] for i, n in enumerate(D["names"])]; M.length = float(D["length"])
    if len(D["pics"]): M.pictures = {k: os.path.join(d, f) for k, f in (str(x).split("|") for x in D["pics"])}
    return M


def light(kind, variant=0):
    """Light version of a vehicle as a Model, from the disk if this file has not changed."""
    key = (kind, variant if kind in BIKES else 0)
    if key not in _light:
        def make():
            was, LIGHT[0] = LIGHT[0], True
            try:
                if kind in CARS: M = light_car(kind)
                elif kind in HEAVY: M = slim(HEAVY[kind](), {"truck": 3100, "bus": 3600, "jeepney": 5200}[kind])
                else: f, V, L, mid = BIKES[kind]; M = slim(f(V[variant % len(V)]), {"tricycle": 3600, "bicycle": 700}.get(kind, 1480))
                for w, s, a, track, r in getattr(M, "wheels", ()): i = M.mark(); M.merge(w); M.move(i, turn("x", 40 * a + 20 * s) if s > 0 else turn("z", 180) @ turn("x", 40 * a), (s * track, a, r))
            finally: LIGHT[0] = was
            return M
        _light[key] = _kept(key, make)
    return _light[key]


def web_model(kind, paint="white", variant=0):
    """The same as one object for the page: cars about 3,000 triangles, motorcycles 1,500."""
    M = light(kind, variant); mid = BIKES[kind][3] if kind in BIKES else M.length / 2; paint = BIKES[kind][1][variant % len(BIKES[kind][1])]["paint"] if kind in BIKES else paint; name = f"web_{kind}{variant if kind in BIKES else ''}_{paint}"
    return bpy.data.objects.new(name, bpy.data.meshes.get(name) or web_mesh(name, M, kind, paint, (0, mid, 0), sum(map(ord, name)) * 7 + variant))


def slim(M, target, hold=3):
    """Brings a light model down to its budget. All parts are thinned together, so the edges that change the shape least go first, wherever they are."""
    if M.tris() <= target: return M
    at = np.cumsum([0] + [len(p[1]) for p in M.parts]); V, N, U = (np.vstack([p[i] for p in M.parts]) for i in (1, 3, 4)); k, T, tag = thin(V, np.vstack([p[2] + a for p, a in zip(M.parts, at)]), np.repeat(np.arange(len(M.parts)), [len(p[2]) for p in M.parts]), target, 0.6, hold); out = []
    for i, p in enumerate(M.parts):
        if (tag == i).any(): u, q = np.unique(T[tag == i], return_inverse=True); out.append([p[0], V[k[u]], q.reshape(-1, 3), N[k[u]], U[k[u]]])
    M.parts = out; return M


# variants of the two-wheelers: paint and equipment
SCOOTERS = [dict(paint="white", rim="orange_rim", stripe="grey_plastic", box=True, helmet="bar", steer=24, lean=8), dict(paint="black", rim="black_steel", accent="gloss", steer=33, lean=10), dict(paint="blue", saddle="saddle3", rim="black_steel", stripe="white_plastic", steer=12, spokes="six", lean=7), dict(paint="darkred", saddle="saddle3", rim="black_steel", stripe="gloss", steer=36, lean=9),
            dict(paint="grey", rim="gold", accent="gloss", box=True, steer=20, lean=11), dict(paint="beige", saddle="saddle2", rim="alloy", stripe="grey_plastic", helmet="seat", helmet_mat="gloss", steer=28, spokes="ten", lean=8), dict(paint="silver", rim="black_steel", stripe="blue_plastic", steer=-14, lean=10)]
UNDERBONES = [dict(paint="darkblue", stripe="white_plastic", coil="gold", steer=30, lean=9), dict(paint="black", stripe="red_plastic", rim="black_steel", spokes="ten", dark=True, coil="red_plastic", steer=18, lean=11), dict(paint="green", saddle="saddle2", stripe="white_plastic", rim="alloy", spokes="five", steer=34, box=True, boxmat="grey_plastic", lean=8), dict(paint="grey", rim="gold", spokes="wire", dark=True, helmet="seat", helmet_mat="red_plastic", steer=22, disc=True, lean=10)]
HEAVY = dict(truck=truck, bus=bus, jeepney=jeepney)
BIKES = dict(tricycle=(lambda v: tricycle(), [dict(paint="blue"), dict(paint="red")], 2.30, 1.20), scooter=(scooter, SCOOTERS, 1.86, 0.95), underbone=(underbone, UNDERBONES, 1.90, 0.95), bicycle=(bicycle, [dict(paint="blue"), dict(paint="red")], 1.72, 0.86))
_built = {}


def build(kind, variant=0):
    """Geometry of one kind: [(name, Model, side, axle place)]."""
    key = (kind, variant if kind in BIKES else 0)
    if key not in _built:
        if kind in BIKES: f, V, *_ = BIKES[kind]; _built[key] = [("body", f(V[variant % len(V)]))]
        else: car = HEAVY[kind]() if kind in HEAVY else Car(CARS[kind]).assemble(); _built[key] = [("body", car)] + [(f"wheel{i}", *w) for i, w in enumerate(car.wheels)]
    return _built[key]


def things(car, i):
    """What owners leave in and on a car: the campus pass on the windscreen of all, a folding sun shade behind it (1), or stickers on the rear window and a toy on the dashboard (2)."""
    M, c = Model(), car.c; W = np.array([q[:2] for q in c["windshield"] if q[0] > 0]); z0, z1 = W[:, 1].min() + 0.05, W[:, 1].max() - 0.05; edge = lambda z: float(np.interp(z, *zip(*sorted((float(b), float(a)) for a, b in W))))

    def label(mat, x, z, w, h, front=True, out=-0.004):
        q = []
        for u, v in ((-w, -h), (w, -h), (w, h), (-w, h)): p, n = car.on((x + u / 2, -0.6 if front else c["L"] + 0.6, z + v / 2), (0, 1 if front else -1, 0)); q.append(p + n * out)
        M.flat(mat, [q])

    label("sticker_a", -edge(z0 + 0.06) + 0.16, z0 + 0.07, 0.075, 0.055); label("sticker_b", -edge(z0 + 0.06) + 0.16, z0 + 0.075, 0.05, 0.018, out=-0.002)
    if i == 3:      # somebody drives
        W_ = float(car.f["glass"](c.get("belt", c["H"] * 0.66))) - 0.10; row = c["seats"][0]; sitter(M, (W_ * 0.5, row[0] + 0.10, c.get("hip", 0.52) + 0.05), 0.0, ("cloth_a", "cloth_b", "cloth_d")[len(c["doors"]) % 3], True, 0.18)
    if i == 1:
        rows = []
        for t in np.linspace(0, 1, 9):
            z = z0 + 0.02 + (z1 - z0 - 0.06) * t; e = edge(z) - 0.11; row = []
            for k, u in enumerate(np.linspace(-1, 1, 25)): p, n = car.on((u * e, -0.6, z), (0, 1, 0)); row.append(p - n * (0.045 + 0.022 * (k % 2)))
            rows.append(row)
        M.loft("foil", rows, caps=False, closed=False)
    if i == 2:
        dash = np.array((-0.28, c["dash"] + 0.10, c.get("belt", c["H"] * 0.66) + 0.045)); M.lathe("toy", [(0, 0.0), (0.045, 0.01), (0.05, 0.05), (0.03, 0.08), (0.042, 0.11), (0.0, 0.15)], dash, (0, 0, 1), 12)
        if "rear_glass" in c:
            R = np.array([q[:2] for q in c["rear_glass"] if q[0] > 0]); zb = R[:, 1].min() + 0.10; x = float(R[:, 0].max()) - 0.20
            for m, a, b, w, h in (("sticker_b", x, zb, 0.11, 0.07), ("red_plastic", x - 0.16, zb - 0.01, 0.07, 0.07), ("sticker_a", -x, zb, 0.09, 0.05)): label(m, a, b, w, h, False, 0.003)
    return M


def model(kind, paint="white", variant=0):
    """Blender objects of one vehicle, standing on its origin. Copies in other colours share all meshes except the painted one. `variant` of a car: what lies in it, see things()."""
    body, *wheels = build(kind, variant); M = body[1]; mid = BIKES[kind][3] if kind in BIKES else M.length / 2; v = str(variant) if kind in BIKES else ""
    if kind in BIKES: paint = BIKES[kind][1][variant % len(BIKES[kind][1])]["paint"]
    mats = lambda n: surface("paint_" + paint if n == "paint" else n); out = []
    for part, test in (("paint_" + paint, lambda n: n == "paint"), ("rest", lambda n: n != "paint")):
        name = f"{kind}{v}_{part}"; me = bpy.data.meshes.get(name)
        if me is None:
            S = Model(); S.parts = [p for p in M.parts if test(p[0])]
            if not S.parts: continue
            me = S.mesh(name, mats, (0, mid, 0))
        out.append(bpy.data.objects.new(name, me))
    if kind in CARS:
        name = f"{kind}_things{variant}"; me = bpy.data.meshes.get(name)
        if me is None and (T := things(M, variant)).parts: me = T.mesh(name, mats, (0, mid, 0))
        if me: out.append(bpy.data.objects.new(name, me))
    for name, w, s, a, track, r in wheels:
        me = bpy.data.meshes.get(kind + "_wheel") or w.mesh(kind + "_wheel", mats); o = bpy.data.objects.new(f"{kind}_{name}", me); o.location = (s * track, a - M.length / 2, r); o.rotation_euler = (0.7 * a + s, 0, 0 if s > 0 else math.pi); out.append(o)
    return out
