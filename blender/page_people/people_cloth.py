"""Clothes for people.py: flat patterns, sewing, and a cloth solver (XPBD with many substeps, compiled with numba).

Garments are cut as flat panels in metres from measurements of the wearer, sewn by sharing seam vertices, and every triangle keeps the
shape it was cut in. Blender's own cloth keeps one rest shape per vertex, which a seam between two flat panels cannot have, and it is
some twenty times slower on one core.
"""
import importlib
import math
import os
import subprocess
import sys
import time

import numpy as np
import scipy.sparse as sp
import shapely
from scipy.spatial import ConvexHull, Delaunay, cKDTree
from functools import partial

import assets
from people_body import Poser, V, blend, rot

try: from numba import njit
except ImportError:                                         # not in requirements.txt: only people.py needs it
    LIB = os.path.join(assets.DIR, "pylib"); os.makedirs(LIB, exist_ok=True); sys.path.append(LIB)
    if not os.path.exists(os.path.join(LIB, "numba")): subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--target", LIB, "--no-deps", "numba", "llvmlite"], check=True)
    importlib.invalidate_caches(); from numba import njit

F = dict(fastmath=True, cache=True)
A = lambda *a: np.array(a, float)


# ---- solver
@njit(**F)
def _closest(p, a, b, c):
    """Barycentric coordinates of the point of triangle abc closest to p."""
    ab0, ab1, ab2 = b[0] - a[0], b[1] - a[1], b[2] - a[2]; ac0, ac1, ac2 = c[0] - a[0], c[1] - a[1], c[2] - a[2]; ap0, ap1, ap2 = p[0] - a[0], p[1] - a[1], p[2] - a[2]
    d1 = ab0 * ap0 + ab1 * ap1 + ab2 * ap2; d2 = ac0 * ap0 + ac1 * ap1 + ac2 * ap2
    if d1 <= 0 and d2 <= 0: return 1.0, 0.0, 0.0
    bp0, bp1, bp2 = p[0] - b[0], p[1] - b[1], p[2] - b[2]; d3 = ab0 * bp0 + ab1 * bp1 + ab2 * bp2; d4 = ac0 * bp0 + ac1 * bp1 + ac2 * bp2
    if d3 >= 0 and d4 <= d3: return 0.0, 1.0, 0.0
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0: v = d1 / (d1 - d3); return 1 - v, v, 0.0
    cp0, cp1, cp2 = p[0] - c[0], p[1] - c[1], p[2] - c[2]; d5 = ab0 * cp0 + ab1 * cp1 + ab2 * cp2; d6 = ac0 * cp0 + ac1 * cp1 + ac2 * cp2
    if d6 >= 0 and d5 <= d6: return 0.0, 0.0, 1.0
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0: w = d2 / (d2 - d6); return 1 - w, 0.0, w
    va = d3 * d6 - d5 * d4
    if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0: w = (d4 - d3) / ((d4 - d3) + (d5 - d6)); return 0.0, 1 - w, w
    k = 1.0 / (va + vb + vc); return 1 - vb * k - vc * k, vb * k, vc * k


@njit(**F)
def _grid(x, T, r, lo, h, n):
    """Triangles sorted into cells of size h, each into every cell that its box, grown by r, touches."""
    cnt = np.zeros(n[0] * n[1] * n[2] + 1, np.int64); m = len(T); box = np.empty((m, 6), np.int32)
    for t in range(m):
        for k in range(3): a, b, c = x[T[t, 0], k], x[T[t, 1], k], x[T[t, 2], k]; box[t, k] = min(max(int((min(a, b, c) - r - lo[k]) / h), 0), n[k] - 1); box[t, k + 3] = min(max(int((max(a, b, c) + r - lo[k]) / h), 0), n[k] - 1)
        for i in range(box[t, 0], box[t, 3] + 1):
            for j in range(box[t, 1], box[t, 4] + 1):
                for l in range(box[t, 2], box[t, 5] + 1): cnt[(i * n[1] + j) * n[2] + l + 1] += 1
    for i in range(1, len(cnt)): cnt[i] += cnt[i - 1]
    out = np.empty(cnt[-1], np.int32); pos = cnt[:-1].copy()
    for t in range(m):
        for i in range(box[t, 0], box[t, 3] + 1):
            for j in range(box[t, 1], box[t, 4] + 1):
                for l in range(box[t, 2], box[t, 5] + 1): c = (i * n[1] + j) * n[2] + l; out[pos[c]] = t; pos[c] += 1
    return cnt, out


@njit(**F)
def _pairs(x, vn, layered, T, r, start, items, lo, h, n, uv, panel, allow, layer, tl, skip, rf, rn, P, Pb, Ps, thick):
    """Vertices lying over triangles closer than r. Of two layers that face the same way the outer one belongs outside; everywhere else, as in
    a fold where two outer sides meet, the present side is kept. vn: normals of the vertices, zero for hair."""
    m = 0; cap = len(P); z = np.empty(3); ball = np.empty((len(T), 4), np.float32)
    for t in range(len(T)):                                  # a sphere round every triangle, because most candidates are too far away
        i0, i1, i2 = T[t, 0], T[t, 1], T[t, 2]; far = 0.0
        for k in range(3): z[k] = (x[i0, k] + x[i1, k] + x[i2, k]) / 3; ball[t, k] = z[k]
        for k in (i0, i1, i2): far = max(far, (x[k, 0] - z[0]) ** 2 + (x[k, 1] - z[1]) ** 2 + (x[k, 2] - z[2]) ** 2)
        ball[t, 3] = (r + np.sqrt(far)) ** 2 * 1.0001
    for i in range(len(x)):
        a = int((x[i, 0] - lo[0]) / h); b = int((x[i, 1] - lo[1]) / h); c = int((x[i, 2] - lo[2]) / h)
        if a < 0 or b < 0 or c < 0 or a >= n[0] or b >= n[1] or c >= n[2]: continue
        cell = (a * n[1] + b) * n[2] + c
        for k in range(start[cell], start[cell + 1]):
            t = items[k]
            if (x[i, 0] - ball[t, 0]) ** 2 + (x[i, 1] - ball[t, 1]) ** 2 + (x[i, 2] - ball[t, 2]) ** 2 > ball[t, 3]: continue
            i0, i1, i2 = T[t, 0], T[t, 1], T[t, 2]
            if i == i0 or i == i1 or i == i2 or not allow[panel[i], panel[i0]]: continue
            if panel[i] == panel[i0]:
                du = uv[i, 0] - (uv[i0, 0] + uv[i1, 0] + uv[i2, 0]) / 3; dv = uv[i, 1] - (uv[i0, 1] + uv[i1, 1] + uv[i2, 1]) / 3
                if du * du + dv * dv < skip * skip: continue
            else:                                            # across a seam the two sheets meet: neighbours there are not in contact
                near = False
                for e in range(rf[i], rf[i + 1]):
                    if rn[e] == i0 or rn[e] == i1 or rn[e] == i2: near = True; break
                if near: continue
            q, B, D = x[i0], x[i1], x[i2]; u, v, w = _closest(x[i], q, B, D); d2 = 0.0
            for e in range(3): z[e] = x[i, e] - u * q[e] - v * B[e] - w * D[e]; d2 += z[e] * z[e]
            if d2 > r * r: continue
            dl = layer[i] - tl[t] if panel[i] != panel[i0] else 0.0; e0, e1, e2 = B[0] - q[0], B[1] - q[1], B[2] - q[2]; f0, f1, f2 = D[0] - q[0], D[1] - q[1], D[2] - q[2]; nx = e1 * f2 - e2 * f1; ny = e2 * f0 - e0 * f2; nz = e0 * f1 - e1 * f0; l = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-15; s = (z[0] * nx + z[1] * ny + z[2] * nz) / l
            if d2 - s * s > 2.3e-6: continue                 # not above this triangle: a neighbour in the same sheet, or past a rim
            if dl != 0 and vn[i, 0] * vn[i, 0] + vn[i, 1] * vn[i, 1] + vn[i, 2] * vn[i, 2] > .25 and vn[i, 0] * nx + vn[i, 1] * ny + vn[i, 2] * nz < .15 * l: dl = 0.0
            if dl == 0:
                if layered or abs(s) > 2.6 * thick: continue
                s = 1.0 if s >= 0 else -1.0
            else: s = 1.0 if dl > 0 else -1.0
            if m < cap: P[m, 0] = i; P[m, 1] = i0; P[m, 2] = i1; P[m, 3] = i2; Pb[m, 0] = u; Pb[m, 1] = v; Pb[m, 2] = w; Ps[m] = s; m += 1
    return m


@njit(**F)
def _around(q, x, T, first, tris, near, r, tri, bary):
    for i in range(len(q)):
        tri[i] = -1; best = r * r; a = near[i, 0]
        if a < len(x) and (q[i, 0] - x[a, 0]) ** 2 + (q[i, 1] - x[a, 1]) ** 2 + (q[i, 2] - x[a, 2]) ** 2 > (r + .012) ** 2: continue
        for a in near[i]:
            if a >= len(x): continue
            for k in range(first[a], first[a + 1]):
                t = tris[k]; A_, B, C_ = x[T[t, 0]], x[T[t, 1]], x[T[t, 2]]; u, v, w = _closest(q[i], A_, B, C_); d = 0.0
                for e in range(3): z = q[i, e] - u * A_[e] - v * B[e] - w * C_[e]; d += z * z
                if d < best: best = d; tri[i] = t; bary[i, 0] = u; bary[i, 1] = v; bary[i, 2] = w


@njit(**F)
def _walk(q, x, nb, nbs, at, second):
    """From the body vertex that was nearest last time step by step to the nearest one now, and the runner-up beside it."""
    for i in range(len(q)):
        a = at[i]; d = (q[i, 0] - x[a, 0]) ** 2 + (q[i, 1] - x[a, 1]) ** 2 + (q[i, 2] - x[a, 2]) ** 2
        while True:
            best = -1; b2 = 1e9; s2 = -1
            for k in range(nb[a], nb[a + 1]):
                j = nbs[k]; e = (q[i, 0] - x[j, 0]) ** 2 + (q[i, 1] - x[j, 1]) ** 2 + (q[i, 2] - x[j, 2]) ** 2
                if e < b2: b2 = e; s2 = j
            if b2 < d: a = s2; d = b2
            else: break
        at[i] = a; second[i] = s2


_ring = {}
def nearest_on(q, x, T, r):
    """Nearest triangle within r, found through the nearest vertices, which is much quicker than testing triangles."""
    k = (id(T), len(x))
    if k not in _ring: o = np.argsort(T.ravel(), kind="stable"); _ring[k] = (np.r_[0, np.cumsum(np.bincount(T.ravel(), minlength=len(x)))].astype(np.int64), (o // 3).astype(np.int64), T)
    f, t, _ = _ring[k]; _, n = cKDTree(x, balanced_tree=False, compact_nodes=False).query(q, 2, distance_upper_bound=r + .01); tri = np.empty(len(q), np.int64); b = np.zeros((len(q), 3)); _around(q, x, T, f, t, n.astype(np.int64), r, tri, b); return tri, b


@njit(**F)
def _run(x, v, w, E, L, Ea, Q, K, Qa, C, CL, Ca, pin, pinT, pinB, pinO, pink, bT, b0, b1, n0, n1, tri, bary, bthick, P, Pb, Ps, m, thick, sub, dt, g, damp, mu, mus):
    """One frame of `sub` substeps. b0, b1: body vertices at its start and end with normals n0, n1. push: sheets that got through one another are parted gently, never thrown."""
    n = len(x); px = x.copy(); idt2 = 1.0 / (dt * dt); push = .35 * dt; pc = np.empty(3); pn = np.empty(3); d = np.empty(3)
    for s in range(sub):
        f1 = (s + 1) / sub; f0 = s / sub
        for i in range(n):
            if w[i] == 0: continue
            for k in range(3): v[i, k] = v[i, k] * damp + g[k] * dt; px[i, k] = x[i, k]; x[i, k] += v[i, k] * dt
        for j in range(len(pin)):                           # waistbands and hair roots follow the body
            i = pin[j]; t = pinT[j]; i0, i1, i2 = bT[t, 0], bT[t, 1], bT[t, 2]; p0, p1, p2 = pinB[j, 0], pinB[j, 1], pinB[j, 2]
            for k in range(3): a = (b0[i0, k] * p0 + b0[i1, k] * p1 + b0[i2, k] * p2) * (1 - f1) + (b1[i0, k] * p0 + b1[i1, k] * p1 + b1[i2, k] * p2) * f1; q = (n0[i0, k] * p0 + n0[i1, k] * p1 + n0[i2, k] * p2) * (1 - f1) + (n1[i0, k] * p0 + n1[i1, k] * p1 + n1[i2, k] * p2) * f1; x[i, k] += (a + q * pinO[j] - x[i, k]) * pink[j]
        for j in range(len(E)):
            a, b = E[j, 0], E[j, 1]; ws = w[a] + w[b]
            if ws == 0: continue
            d0 = x[a, 0] - x[b, 0]; d1 = x[a, 1] - x[b, 1]; d2 = x[a, 2] - x[b, 2]; l = np.sqrt(d0 * d0 + d1 * d1 + d2 * d2) + 1e-12; e = l - L[j]; al = Ea[j] if e > 0 else Ea[j] * 3          # cloth buckles sooner than it stretches
            if Ea[j] > 1e-3:                                # on the bias it gives easily, but only until the threads jam
                lim = .12 * L[j]
                if e > lim: e -= lim; al = 1e-4
                elif e < -lim: e += lim; al = 1e-4
            q = -e / (ws + al * idt2) / l; qa = w[a] * q; qb = w[b] * q; x[a, 0] += qa * d0; x[a, 1] += qa * d1; x[a, 2] += qa * d2; x[b, 0] -= qb * d0; x[b, 1] -= qb * d1; x[b, 2] -= qb * d2
        for j in range(len(Q)):                             # bending of a flat sheet: linear in the positions
            i0, i1, i2, i3 = Q[j, 0], Q[j, 1], Q[j, 2], Q[j, 3]; k0, k1, k2, k3 = K[j, 0], K[j, 1], K[j, 2], K[j, 3]; w0 = w[i0] * k0; w1 = w[i1] * k1; w2 = w[i2] * k2; w3 = w[i3] * k3; den = w0 * k0 + w1 * k1 + w2 * k2 + w3 * k3 + Qa[j] * idt2
            for k in range(3): q = -(k0 * x[i0, k] + k1 * x[i1, k] + k2 * x[i2, k] + k3 * x[i3, k]) / den; x[i0, k] += w0 * q; x[i1, k] += w1 * q; x[i2, k] += w2 * q; x[i3, k] += w3 * q
        for j in range(len(C)):                             # pressed creases, stitched-down folds, hair
            a, b = C[j, 0], C[j, 1]; ws = w[a] + w[b]
            if ws == 0: continue
            d0 = x[a, 0] - x[b, 0]; d1 = x[a, 1] - x[b, 1]; d2 = x[a, 2] - x[b, 2]; l = np.sqrt(d0 * d0 + d1 * d1 + d2 * d2) + 1e-9; q = -(l - CL[j]) / (ws + Ca[j] * idt2) / l; qa = w[a] * q; qb = w[b] * q; x[a, 0] += qa * d0; x[a, 1] += qa * d1; x[a, 2] += qa * d2; x[b, 0] -= qb * d0; x[b, 1] -= qb * d1; x[b, 2] -= qb * d2
        for j in range(m):                                  # cloth on cloth
            i, i0, i1, i2 = P[j, 0], P[j, 1], P[j, 2], P[j, 3]; u, vv, ww = Pb[j, 0], Pb[j, 1], Pb[j, 2]; a0 = x[i1, 0] - x[i0, 0]; a1 = x[i1, 1] - x[i0, 1]; a2 = x[i1, 2] - x[i0, 2]; c0 = x[i2, 0] - x[i0, 0]; c1 = x[i2, 1] - x[i0, 1]; c2 = x[i2, 2] - x[i0, 2]
            nx = a1 * c2 - a2 * c1; ny = a2 * c0 - a0 * c2; nz = a0 * c1 - a1 * c0; l = Ps[j] / (np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-12); nx *= l; ny *= l; nz *= l
            d0 = x[i, 0] - u * x[i0, 0] - vv * x[i1, 0] - ww * x[i2, 0]; d1 = x[i, 1] - u * x[i0, 1] - vv * x[i1, 1] - ww * x[i2, 1]; d2 = x[i, 2] - u * x[i0, 2] - vv * x[i1, 2] - ww * x[i2, 2]; c = d0 * nx + d1 * ny + d2 * nz - thick
            if c >= 0 or c < -6 * thick: continue
            tx = d0 - (c + thick) * nx; ty = d1 - (c + thick) * ny; tz = d2 - (c + thick) * nz
            if tx * tx + ty * ty + tz * tz > 1.6e-4: continue          # slid off this triangle since the pairs were found
            ws = w[i] + w[i0] * u * u + w[i1] * vv * vv + w[i2] * ww * ww
            if ws == 0: continue
            q = min(-c * .8, push) / ws; r0 = (x[i, 0] - px[i, 0]) - u * (x[i0, 0] - px[i0, 0]) - vv * (x[i1, 0] - px[i1, 0]) - ww * (x[i2, 0] - px[i2, 0]); r1 = (x[i, 1] - px[i, 1]) - u * (x[i0, 1] - px[i0, 1]) - vv * (x[i1, 1] - px[i1, 1]) - ww * (x[i2, 1] - px[i2, 1]); r2 = (x[i, 2] - px[i, 2]) - u * (x[i0, 2] - px[i0, 2]) - vv * (x[i1, 2] - px[i1, 2]) - ww * (x[i2, 2] - px[i2, 2])
            rn = r0 * nx + r1 * ny + r2 * nz; r0 -= rn * nx; r1 -= rn * ny; r2 -= rn * nz; rl = np.sqrt(r0 * r0 + r1 * r1 + r2 * r2) + 1e-12; fr = min(1.0, mus * (-c) / rl) / ws; d0 = q * nx - fr * r0; d1 = q * ny - fr * r1; d2 = q * nz - fr * r2
            for ii, kk in ((i, w[i]), (i0, -u * w[i0]), (i1, -vv * w[i1]), (i2, -ww * w[i2])): x[ii, 0] += kk * d0; x[ii, 1] += kk * d1; x[ii, 2] += kk * d2
        for i in range(n):                                  # cloth on body
            t = tri[i]
            if t < 0 or w[i] == 0: continue
            i0, i1, i2 = bT[t, 0], bT[t, 1], bT[t, 2]; u, vv, ww = bary[i, 0], bary[i, 1], bary[i, 2]; c = 0.0; l = 0.0
            for k in range(3):
                p0 = u * b0[i0, k] + vv * b0[i1, k] + ww * b0[i2, k]; p1 = u * b1[i0, k] + vv * b1[i1, k] + ww * b1[i2, k]; pc[k] = p0 + (p1 - p0) * f1; d[k] = (x[i, k] - px[i, k]) - (p1 - p0) * (f1 - f0)
                pn[k] = (u * n0[i0, k] + vv * n0[i1, k] + ww * n0[i2, k]) * (1 - f1) + (u * n1[i0, k] + vv * n1[i1, k] + ww * n1[i2, k]) * f1; l += pn[k] * pn[k]
            l = 1 / np.sqrt(l + 1e-12)
            for k in range(3): pn[k] *= l; c += (x[i, k] - pc[k]) * pn[k]
            c -= bthick[i]
            if c >= 0: continue
            rn = d[0] * pn[0] + d[1] * pn[1] + d[2] * pn[2]; rl = 0.0
            for k in range(3): d[k] -= rn * pn[k]; rl += d[k] * d[k]
            fr = min(1.0, mu * (-c) / (np.sqrt(rl) + 1e-12)); c = max(c, -3.0 * dt)
            for k in range(3): x[i, k] += -c * pn[k] - fr * d[k]
        for i in range(n):
            if w[i] == 0: continue
            sp = 0.0
            for k in range(3): v[i, k] = (x[i, k] - px[i, k]) / dt; sp += v[i, k] * v[i, k]
            if sp > 36.0:
                sp = 6.0 / np.sqrt(sp)
                for k in range(3): v[i, k] *= sp


@njit(**F)
def _vnormals(v, t, n):
    for i in range(len(n)): n[i, 0] = n[i, 1] = n[i, 2] = 0.0
    for k in range(len(t)):
        a, b, c = t[k, 0], t[k, 1], t[k, 2]; e0, e1, e2 = v[b, 0] - v[a, 0], v[b, 1] - v[a, 1], v[b, 2] - v[a, 2]; f0, f1, f2 = v[c, 0] - v[a, 0], v[c, 1] - v[a, 1], v[c, 2] - v[a, 2]; x, y, z = e1 * f2 - e2 * f1, e2 * f0 - e0 * f2, e0 * f1 - e1 * f0
        for i in (a, b, c): n[i, 0] += x; n[i, 1] += y; n[i, 2] += z
    for i in range(len(n)): l = np.sqrt(n[i, 0] ** 2 + n[i, 1] ** 2 + n[i, 2] ** 2) + 1e-12; n[i, 0] /= l; n[i, 1] /= l; n[i, 2] /= l


def vnormals(v, t): n = np.empty((len(v), 3)); _vnormals(np.ascontiguousarray(v, float), np.ascontiguousarray(t, np.int64), n); return n


WORN = 5.0                                                  # how creased clothes are; long stitches crease more by themselves, see people.dress


def lifted(p, x, T, clear, reach=.05):
    """Points, moved outwards where they lie less than `clear` above a cloth or up to `reach` below it."""
    n = vnormals(x, T); p = p.copy()
    for _ in range(3): t, b = nearest_on(p, x, T, reach); q = T[np.maximum(t, 0)]; c = (x[q] * b[:, :, None]).sum(1); m = (n[q] * b[:, :, None]).sum(1); m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9; o = ((p - c) * m).sum(1); k = (t >= 0) & (o < clear); p[k] += m[k] * (clear - o[k])[:, None]
    return p


def waves(p, rng, size=.075, n=26):
    """Smooth random patches, about -1..1; longer along the threads that hang down than across them."""
    a = rng.uniform(0, 2 * np.pi, n); k = 2 * np.pi / size * rng.uniform(.45, 1.7, n); return sum(np.sin(p[:, 0] * c * q + p[:, 1] * s_ * q * .45 + h) for c, s_, q, h in zip(np.cos(a), np.sin(a), k, rng.uniform(0, 2 * np.pi, n))) / math.sqrt(n)


class Cloth:
    """All garments, and hair that hangs, of one person in one system."""

    def __init__(s, seed=1):
        s.near = None; s.x = np.zeros((0, 3)); s.T = np.zeros((0, 3), int); s.uv = np.zeros((0, 2)); s.panel = np.zeros(0, int); s.layer = np.zeros(0); s.tl = np.zeros(0); s.mass = np.zeros(0); s.bt = np.zeros(0); s.E, s.L, s.Ea, s.Q, s.K, s.Qa, s.C = ([] for _ in range(7)); s.pins = []; s.mute = []; s.parts = {}; s.rng = np.random.default_rng(seed)

    def points(s, name, x, uv, panel, layer, mass, thick):
        o, n = len(s.x), len(x); s.parts[name] = slice(o, o + n); s.x = np.r_[s.x, x]; s.uv = np.r_[s.uv, uv]; s.panel = np.r_[s.panel, np.zeros(n, int) + panel + (s.panel.max() + 1 if len(s.panel) else 0)]; s.layer = np.r_[s.layer, np.zeros(n) + layer]; s.mass = np.r_[s.mass, np.zeros(n) + mass]; s.bt = np.r_[s.bt, np.full(n, thick)]; return o

    def add(s, name, x, T, rest, uv, panel, layer=1, tl=None, flip=None, rho=.16, bend=1e-5, bendT=None, stretch=2e-7, shear=1.5e-4, thick=.0025, tape=(), worn=0.0):
        """rest: (triangles, 3, 2), the flat shape of every triangle as it was cut. bendT: bending stiffness per triangle in newton metres.
        Threads hardly stretch, but a woven sheet gives easily on the bias: that is what lets it fall in folds. tape: edges along seams and hems, which are sewn and do not give in any direction.
        worn: cloth that has been worn and washed is nowhere quite as long as it was cut; so much longer or shorter in patches of a few centimetres, which is what makes it crease."""
        n = len(x); T = np.asarray(T, int); e1, e2 = rest[:, 1] - rest[:, 0], rest[:, 2] - rest[:, 0]; area = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2; a = np.bincount(T.ravel(), np.repeat(area / 3, 3), n); o = s.points(name, x, uv, panel, layer, a * rho, thick)
        s.tl = np.r_[s.tl, np.zeros(len(T)) + (layer if tl is None else tl)]; bT = np.full(len(T), bend) if bendT is None else bendT; ed = {}
        cot = np.stack([((rest[:, (k + 1) % 3] - rest[:, k]) * (rest[:, (k + 2) % 3] - rest[:, k])).sum(1) / (2 * area + 1e-12) for k in range(3)], 1)
        for k in range(3):                                  # edges: length from the pattern, stiffer along the threads than across them
            i, j = T[:, k], T[:, (k + 1) % 3]; d = rest[:, (k + 1) % 3] - rest[:, k]; l = np.linalg.norm(d, axis=1); c = np.abs(d).max(1) / (l + 1e-12); key = np.minimum(i, j) * n + np.maximum(i, j); ci = np.where(i < j, cot[:, k], cot[:, (k + 1) % 3]); cj = np.where(i < j, cot[:, (k + 1) % 3], cot[:, k])
            for q in zip(key.tolist(), l.tolist(), c.tolist(), range(len(T)), T[:, (k + 2) % 3].tolist(), ci.tolist(), cj.tolist()): ed.setdefault(q[0], []).append(q[1:])
        tape = {min(a, b) * n + max(a, b) for a, b in tape}
        mid = np.array([uv[k // n] + uv[k % n] for k in ed]) / 2; wx = 1 + worn * waves(mid + np.asarray(panel)[[k // n for k in ed]][:, None] * 1.7, s.rng); at = -1
        for key, r in ed.items():
            i, j = divmod(key, n); at += 1; m = sum(q[0] for q in r) / len(r) * wx[at]; f = 1. if key in tape else min(1., max(0., (max(q[1] for q in r) - .72) / .22)); s.E.append((i + o, j + o)); s.L.append(m); s.Ea.append((shear * (1 - f) + stretch * f) / max(m, 1e-4))
            if len(r) == 2: (_, _, t0, p0, c01, c03), (_, _, t1, p1, c02, c04) = r; s.Q.append((i + o, j + o, p0 + o, p1 + o)); s.K.append((c03 + c04, c01 + c02, -c01 - c03, -c02 - c04)); s.Qa.append((area[t0] + area[t1]) / (3 * max(1e-9, (bT[t0] + bT[t1]) / 2)))
        s.T = np.r_[s.T, (T if flip is None else np.where(flip[:, None], T[:, ::-1], T)) + o]; return o

    def link(s, a, b, l, compliance=1e-6): s.C.append((int(a), int(b), float(l), compliance))

    def start(s):
        cl = s.mass > 0; s.w = np.where(cl, 1 / np.maximum(s.mass, 1e-9), 0); s.w = np.minimum(s.w, 3 / np.median(s.mass[cl])); s.v = np.zeros_like(s.x); B = lambda q, t: np.array(q, t); p = s.rng.permutation(len(s.E)); s.eE, s.eL, s.eA = B(s.E, np.int64)[p], B(s.L, float)[p], B(s.Ea, float)[p]
        p = s.rng.permutation(len(s.Q)); s.eQ, s.eK, s.eQa = B(s.Q, np.int64)[p], B(s.K, float)[p], B(s.Qa, float)[p]; c = s.C or [(0, 0, 0., 1e9)]; s.cC, s.cL, s.cA = B([q[:2] for q in c], np.int64), B([q[2] for q in c], float), B([q[3] for q in c], float)
        s.h = float(np.median(s.eL)); s.P = np.empty((len(s.x) * 14, 4), np.int64); s.Pb = np.empty((len(s.P), 3)); s.Ps = np.empty(len(s.P)); s.m = 0; s.count = 0; k = int(s.panel.max()) + 1; s.allow = np.ones((k, k), np.bool_)
        for a, b in s.mute: s.allow[a, b] = s.allow[b, a] = False
        n = len(s.x); a, b = s.eE.T; M = sp.csr_matrix((np.ones(2 * len(a)), (np.r_[a, b], np.r_[b, a])), (n, n)); M = (M + M @ M).tocsr(); s.rf, s.rn = M.indptr.astype(np.int64), M.indices.astype(np.int64)

    def pin(s, idx, body, bT, offset=None, k=1.0):
        """Ties vertices to the nearest place on the body, keeping their present distance unless an offset is given."""
        idx = np.asarray(idx); t, b = nearest_on(s.x[idx], body, bT, .12); ok = t >= 0; idx, t, b = idx[ok], t[ok], b[ok]; n = vnormals(body, bT); c = (body[bT[t]] * b[:, :, None]).sum(1); m = (n[bT[t]] * b[:, :, None]).sum(1); s.pins.append((idx, t, b, ((s.x[idx] - c) * m).sum(1) if offset is None else np.full(len(idx), offset), np.full(len(idx), k)))

    def touch(s, x, T, r):
        """Nearest triangle of the body for every point. Cloth moves little from frame to frame, so the search starts at the last answer; every eighth frame it starts afresh, or an arm close to the chest would be missed."""
        n = s.near
        if n is None or n["k"] != (id(T), len(x), len(s.x)):
            e = np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]; e = np.r_[e, e[:, ::-1]]; M = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(x), len(x))); o = np.argsort(T.ravel(), kind="stable"); n = s.near = dict(k=(id(T), len(x), len(s.x)), T=T, nb=M.indptr.astype(np.int64), nbs=M.indices.astype(np.int64), first=np.r_[0, np.cumsum(np.bincount(T.ravel(), minlength=len(x)))].astype(np.int64), tris=(o // 3).astype(np.int64), used=np.unique(T), count=0)
        if n["count"] % 8 == 0: _, i = cKDTree(x[n["used"]], balanced_tree=False, compact_nodes=False).query(s.x); n["at"] = n["used"][i].astype(np.int64); n["second"] = n["at"].copy()
        n["count"] += 1; _walk(s.x, x, n["nb"], n["nbs"], n["at"], n["second"]); tri = np.empty(len(s.x), np.int64); b = np.zeros((len(s.x), 3)); _around(s.x, x, T, n["first"], n["tris"], n["at"][:, None], r, tri, b); return tri, b

    def frame(s, b0, b1, bT, sub=20, fps=60, g=(0, 0, -9.81), damp=.9985, mu=.35, mus=.25, thick=.0019, layered=False, reach=.022):
        """The body moves from b0 to b1 while this frame passes. layered: only sheets of different layers keep apart, for the time in which seams close."""
        tri, bary = s.touch(b1, bT, reach); n0, n1 = vnormals(b0, bT), vnormals(b1, bT); s.count += 1
        if s.count % 2 or not s.m:                          # finding the pairs costs as much as everything else, every other frame is enough
            r = 3.6 * thick; h = max(.012, 1.6 * s.h); lo = s.x.min(0) - 2 * h - r; n = np.minimum(((s.x.max(0) - lo) / h + 3 + r / h).astype(np.int64), 220); start, items = _grid(s.x, s.T, r, lo, h, n); s.m = _pairs(s.x, vnormals(s.x, s.T), layered, s.T, r, start, items, lo, h, n, s.uv, s.panel, s.allow, s.layer, s.tl, 1.9 * s.h, s.rf, s.rn, s.P, s.Pb, s.Ps, thick)
        p = [np.concatenate([q[k] for q in s.pins]) for k in range(5)] if s.pins else [np.zeros(0), np.zeros(0), np.zeros((0, 3)), np.zeros(0), np.zeros(0)]
        _run(s.x, s.v, s.w, s.eE, s.eL, s.eA, s.eQ, s.eK, s.eQa, s.cC, s.cL, s.cA, p[0].astype(np.int64), p[1].astype(np.int64), p[2], p[3], p[4], bT, b0, b1, n0, n1, tri, bary, s.bt, s.P, s.Pb, s.Ps, s.m, thick, sub, 1 / fps / sub, np.array(g, float), damp, mu, mus)


# ---- patterns
def bez(p0, p1, p2, p3, n=24): t = np.linspace(0, 1, n)[:, None]; p0, p1, p2, p3 = map(np.asarray, (p0, p1, p2, p3)); return (1 - t) ** 3 * p0 + 3 * t * (1 - t) ** 2 * p1 + 3 * t * t * (1 - t) * p2 + t ** 3 * p3
def seg(*p): return np.array(p, float)
def length(c): return float(np.linalg.norm(np.diff(c, axis=0), axis=1).sum())
def resample(c, n): s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; t = np.linspace(0, s[-1], n + 1); return np.stack([np.interp(t, s, c[:, k]) for k in range(c.shape[1])], 1)


class Panel:
    """edges: (name, polyline) running round the outline without gaps. place(points) -> positions round the body and outward hints."""
    def __init__(s, name, edges, place, h=None): s.name, s.edges, s.place, s.h = name, edges, place, h          # h: finer stitches than the rest of the garment


def sew(panels, seams, h):
    """seams: ((panel, edge), (panel, edge), reversed). The vertices of both edges become one."""
    P = {p.name: dict(p.edges) for p in panels}; cnt = {}
    for a, b, _ in seams: cnt[a] = cnt[b] = max(2, int(round((length(P[a[0]][a[1]]) + length(P[b[0]][b[1]])) / 2 / h)))
    x, T, rest, pid, uv, E, lines, o = [], [], [], [], [], {}, [], 0
    for k, p in enumerate(panels):
        pts, ids = [], {}; whole, h = h, p.h or h
        for n, c in p.edges: m = cnt.get((p.name, n), max(1, int(round(length(c) / h)))); ids[n] = (len(pts), m); pts += list(resample(c, m)[:-1])
        nb = len(pts); pts = np.array(pts); poly = shapely.Polygon(pts); lo, hi = pts.min(0), pts.max(0); gx, gy = np.meshgrid(np.arange(np.floor(lo[0] / h) * h, hi[0] + h, h), np.arange(np.floor(lo[1] / h) * h, hi[1] + h, h)); g = np.stack([gx.ravel(), gy.ravel()], 1); q = shapely.points(g)
        q = np.r_[pts, g[shapely.contains(poly, q) & (shapely.distance(poly.exterior, q) > .62 * h)]]; t = Delaunay(q + np.random.default_rng(1).normal(0, h * 1e-3, q.shape)).simplices; e1, e2 = q[t[:, 1]] - q[t[:, 0]], q[t[:, 2]] - q[t[:, 0]]; ar = (e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2
        ok = shapely.contains(poly, shapely.points(q[t].mean(1))) & (np.abs(ar) > .04 * h * h); t = np.where(ar[ok][:, None] < 0, t[ok][:, ::-1], t[ok]); X, N = p.place(q)
        if (np.cross(X[t[:, 1]] - X[t[:, 0]], X[t[:, 2]] - X[t[:, 0]]) * N[t].mean(1)).sum() < 0: t = t[:, ::-1]
        for n, (i, m) in ids.items(): E[(p.name, n)] = [o + (i + j) % nb for j in range(m + 1)]
        x.append(X); T.append(t + o); rest.append(q[t]); pid += [k] * len(q); uv.append(q); o += len(q); h = whole
    x, T, rest, pid, uv = np.vstack(x), np.vstack(T), np.vstack(rest), np.array(pid), np.vstack(uv); par = np.arange(o)
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for a, b, rev in seams:
        for p, q in zip(E[a], E[b][::-1] if rev else E[b]): p, q = find(p), find(q); par[max(p, q)] = min(p, q)
    u, inv = np.unique([find(i) for i in range(o)], return_inverse=True); tp = pid[T[:, 0]]
    X = np.stack([np.bincount(inv, x[:, k]) for k in range(3)], 1) / np.bincount(inv)[:, None]; return dict(x=X, T=inv[T], rest=rest, tp=tp, panel=pid[u], uv=uv[u], edges={k: inv[np.array(v)] for k, v in E.items()}, names=[p.name for p in panels], outline={p.name: dict(p.edges) for p in panels}, seams=[(a, b) for a, b, _ in seams], h=h)


# ---- measuring
def hull_at(v, T, z, wide=9):
    """Tape-measure outline at height z: a closed curve from the front centre round by the left side."""
    a, b = v[T], v[np.roll(T, -1, 1)]; za, zb = a[..., 2] - z, b[..., 2] - z; k = za * zb < 0; t = za[k] / (za[k] - zb[k]); p = (a[k] + t[:, None] * (b[k] - a[k]))[:, :2]; p = p[np.abs(p[:, 0]) < wide]; p = np.r_[p, p * [-1, 1]]; h = p[ConvexHull(p).vertices]
    h = np.roll(h, -np.lexsort((np.abs(h[:, 0]), h[:, 1] > h[:, 1].mean()))[0], 0); h = np.roll(h, -1, 0) if h[0, 0] < -1e-6 else h; a, b = h[-1], h[0]; f = b if abs(b[0]) < 1e-6 else a + (b - a) * (a[0] / (a[0] - b[0])); return np.r_[[f], h[1:] if abs(b[0]) < 1e-6 else h, [f]]


def ring_point(h, s, off=0.0):
    """Point and outward normal at the share s of a closed outline (0 front, .25 left side, .5 back)."""
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(h, axis=0), axis=1))]; s = np.mod(s, 1) * l[-1]; f = lambda t: np.stack([np.interp(np.mod(t, l[-1]), l, h[:, k]) for k in (0, 1)], 1); q = f(s + .01) - f(s - .01); n = np.stack([q[:, 1], -q[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; return f(s) + n * off, n


class Measures:
    """What a tailor would write down, taken from the dummy in its rest pose."""
    def __init__(s, p, v, T):
        J = p.rig.bn; bad = (p.part["hand"] | p.part["arm"] | p.part["head"]).astype(float); s.v, s.J = v, J; s.tT = T[(p.dummy()[0] @ bad)[T].max(1) < .5]; s.sh, s.el = J["upperarm01.L"][0], J["lowerarm01.L"][0]; s.ax = (s.el - s.sh) / np.linalg.norm(s.el - s.sh); xs, za = abs(s.sh[0]) * .93, s.sh[2] - .17
        s.hull = lambda z: hull_at(v, s.tT, z, xs if z > za else 9); s.girth = lambda z: length(s.hull(z)); c = v[np.unique(s.tT)]; m = c[np.abs(c[:, 0]) < .006]; s.crotch = m[m[:, 2] > .4 * p.height][:, 2].min(); zs = np.linspace(s.crotch + .06, s.sh[2] - .08, 48); g = np.array([s.girth(z) for z in zs]); s.sex = p.sex
        i = int(np.argmin(np.where((zs > s.crotch + .15) & (zs < s.crotch + .27), g, 9))); s.waist_z, s.waist = zs[i], g[i]; j = int(np.argmax(np.where(zs < s.waist_z, g, 0))); s.hip_z, s.hip = zs[j], g[j]; j = int(np.argmax(np.where(zs > s.waist_z + .06, g, 0))); s.chest_z, s.chest = zs[j], g[j]
        k = (np.abs(np.abs(c[:, 0]) - .075) < .012) & (c[:, 2] > s.sh[2] - .05); s.hps = c[k][:, 2].max()


# ---- garments
def torso_place(M, back, lift=.02):
    """Wraps half a garment round an oval a little wider than the chest, and wide enough lower down to start outside skirt or trousers."""
    h = M.hull(M.chest_z); a = np.abs(h[:, 0]).max() + .035; b = np.ptp(h[:, 1]) / 2 + .035; cy = (h[:, 1].max() + h[:, 1].min()) / 2; th = np.linspace(0, np.pi / 2, 200); l = np.r_[0, np.cumsum(np.hypot(np.diff(a * np.sin(th)), np.diff(b * np.cos(th))))]; sg = 1 if back else -1
    zs = np.linspace(M.crotch + .03, M.waist_z + .08, 12); hs = [M.hull(z) for z in zs]; wa = np.array([max(1, (np.abs(q[:, 0]).max() + .048) / a) for q in hs]); wb = np.array([max(1, (np.abs(q[:, 1] - cy).max() + .048) / b) for q in hs]); wa, wb = np.r_[wa, 1], np.r_[wb, 1]; zs = np.r_[zs, M.waist_z + .16]
    def f(p): w = np.sign(p[:, 0]) * np.interp(np.abs(p[:, 0]), l * f.k, th); z = M.hps + lift + p[:, 1]; return np.stack([a * np.interp(z, zs, wa) * np.sin(w), cy + sg * b * np.interp(z, zs, wb) * np.cos(w), z], 1), np.stack([np.sin(w), sg * np.cos(w), 0 * w], 1)
    f.quarter = l[-1]; f.k = 1.0; return f


def again(f):
    """Lets a garment be cut a second time with other stitches: g["again"](h)."""
    def cut(M, **kw): g = f(M, **kw); g["again"] = lambda h: f(M, **{**kw, "h": h}); return g
    return cut


@again
def shirt(M, ease=.15, long=.62, sleeve=.235, sleeve_w=.70, hem_w=.93, neck_d=.080, v_neck=0.0, slit=0.0, drop=.008, neck_w=None, flare=0.0, waist_in=0.0, band=.022, nip=None, cuff=0.0, yoke=None, tucks=(), creased=True, h=.0055):
    """Short-sleeved top without its collar, which people_trim lays on afterwards: two fronts that meet in the middle, a back and two sleeves.
    v_neck: draws the round neck down to a point. slit: how far the front stays open below the neck. band: depth of the hem, which is double and stiff; with nip it is a separate band, that much wider than the hips, and the top falls over it.
    cuff: height of the turned-up sleeve end. yoke, tucks: seams that are only drawn."""
    q = (M.chest + ease) / 4; sw = M.sh[0] + .026 + drop; nw = neck_w or (.082 if M.sex == "m" else .078); sdf, sdb = .046, .040; ad = .205 + (q - .23) * .55 + (M.hps - M.sh[2] - .06) * .5; N, S, Sb, U = A(nw, 0), A(sw, -sdf), A(sw, -sdb), A(q, -ad); low = max(M.hps - long + .02, M.crotch + .05); qh = max(q + flare, (M.girth(max(low, M.hip_z)) + .045) / 4) if nip is None else min(q - .004, (M.girth(low) + nip) / 4); H = A(qh, -long)
    side = seg(U, A(q - waist_in, -(ad + long) / 2), H) if nip is None else seg(U, A(q, -long + band + .050), A(q * .55 + qh * .45, -long + band + .014), A(qh, -long + band), H); nb = .021; m = lambda c: (c * [-1, 1])[::-1]
    armf = bez(S, S + A(-.022, -.075), A(q - .070, -ad - .002), U); armb = bez(Sb, Sb + A(-.014, -.085), A(q - .055, -ad - .002), U); neckf = bez(A(0, -neck_d), A(nw * .60, -neck_d), A(nw, -neck_d * .52), N) if not v_neck else np.r_[seg(A(0, -neck_d - v_neck)), bez(A(nw * .10, -neck_d - v_neck * .86), A(nw * .62, -neck_d - v_neck * .12), A(nw * .98, -neck_d * .60), N)]
    neckb = np.r_[bez(A(-nw, 0), A(-nw * .8, -nb * .9), A(-nw * .45, -nb), A(0, -nb), 12), bez(A(0, -nb), A(nw * .45, -nb), A(nw * .8, -nb * .9), N, 12)[1:]]; pf, pb = torso_place(M, False), torso_place(M, True); pf.k = pb.k = q / pf.quarter; B, O = A(0, -long), A(0, -neck_d - v_neck); V_ = O - A(0, slit)
    fr = [("neck_hem", neckf), ("shoulder", seg(N, S)), ("arm", armf), ("side", side), ("hem", seg(H, B)), ("cf", seg(B, V_))] + ([("open", seg(V_, O))] if slit else []); P = [Panel("front_L", fr, pf), Panel("front_R", [(n, m(c)) for n, c in fr[::-1]], pf)]; Z = [(("front_L", "cf"), ("front_R", "cf"), True)]
    P.append(Panel("back", [("neck_hem", neckb), ("shoulder_L", seg(N, Sb)), ("arm_L", armb), ("side_L", side), ("hem", seg(H, H * [-1, 1])), ("side_R", m(side)), ("arm_R", m(armb)), ("shoulder_R", m(seg(N, Sb)))], pb)); sW = 2 * q * sleeve_w; hW = sW * hem_w
    cap = lambda c, s, k: bez(A(0, 0), A(s * sW * .20, -.002), A(s * (sW / 2 - (.075 if k else .085)), -c), A(s * sW / 2, -c))
    def fit(L, s, k):                                       # the height of the sleeve head follows from the length of the armhole
        lo, hi = .02, .22
        for _ in range(40): c = (lo + hi) / 2; lo, hi = (c, hi) if length(cap(c, s, k)) < L else (lo, c)
        return c
    ch = (fit(length(armf) + .004, 1, 1) + fit(length(armb) + .004, -1, 0)) / 2; ch = min(ch, sleeve - cuff - .030)
    under = seg(A(sW / 2, -ch), A(hW / 2, -sleeve)) if not cuff else seg(A(sW / 2, -ch), A(hW * .53, -sleeve + cuff + .034), A(hW / 2, -sleeve + cuff), A(hW / 2, -sleeve))
    for s, sd in ((1, "L"), (-1, "R")):
        J, ax = M.sh * [s, 1, 1], M.ax * [s, 1, 1]; up = np.cross(A(0, -1, 0), ax); up *= np.sign(up[2]) / np.linalg.norm(up); fw = A(0, -1, 0) - ax * (A(0, -1, 0) @ ax); fw /= np.linalg.norm(fw); R = sW / 2 / np.pi
        def place(p, J=J, ax=ax, up=up, fw=fw): w = p[:, 0] / R; n = np.cos(w)[:, None] * up + np.sin(w)[:, None] * fw; return J + ax * (-p[:, 1] - .035)[:, None] + n * R + up * .012, n
        P.append(Panel(f"sleeve_{sd}", [("cap_b", cap(ch, -1, 0)[::-1]), ("cap_f", cap(ch, 1, 1)), ("under_f", under), ("hem", seg(A(hW / 2, -sleeve), A(0, -sleeve - .004), A(-hW / 2, -sleeve))), ("under_b", m(under))], place)); f = f"front_{sd}"
        Z += [((f"sleeve_{sd}", "under_f"), (f"sleeve_{sd}", "under_b"), True), ((f"sleeve_{sd}", "cap_f"), (f, "arm"), sd == "R"), ((f"sleeve_{sd}", "cap_b"), ("back", f"arm_{sd}"), sd == "L"), ((f, "shoulder"), ("back", f"shoulder_{sd}"), False), ((f, "side"), ("back", f"side_{sd}"), False)]
    g = sew(P, Z, h); names = g["names"]; nm = np.array(names)[g["tp"]]; y = g["rest"][:, :, 1].mean(1); xm = np.abs(g["rest"][:, :, 0].mean(1)); body = ~np.char.startswith(nm, "sleeve"); rib = np.zeros(len(nm), bool)
    for n_, c in (("front_L", neckf), ("front_R", m(neckf)), ("back", neckb)): k = np.where(nm == n_)[0]; rib[k] = shapely.distance(shapely.LineString(c), shapely.points(g["rest"][k].mean(1))) < .018
    g.update(kind="shirt", links=[], layer=np.zeros(len(g["x"])), tl=np.zeros(len(nm)), flip=np.zeros(len(nm), bool), mute=[(names.index("front_L"), names.index("front_R"))] if slit else [], stiff=np.where(rib, 14., 1.) * np.where(body & (y < -long + band) | ~body & (y < -sleeve + max(cuff, .022)), 4., 1.) * np.where((np.char.startswith(nm, "front")) & (xm < .016) & (slit > 0), 5., 1.),
             info=dict(q=q, ad=ad, sw=sw, nw=nw, neck_d=neck_d + v_neck, long=long, slit=slit, sleeve=sleeve, cap=ch, sW=sW, hW=hW, band=band, neckf=neckf, neckb=neckb))
    if creased:                                             # sleeves are pressed flat: a fold runs down the outside from the shoulder
        for sd in "LR": g["links"] += pressed(g, f"sleeve_{sd}", lambda y: y < -.03, .80)
    d = g["drawn"] = {"back": [seg(A(-q, -yoke), A(q, -yoke))] if yoke else [], "front_L": [seg(A(x, y0), A(x, -long + band)) for x, y0 in tucks], "front_R": [seg(A(-x, y0), A(-x, -long + band)) for x, y0 in tucks]}
    if nip is not None: [d[n].append(seg(A(-q, -long + band), A(q, -long + band))) for n in ("back", "front_L", "front_R")]
    if cuff: d["sleeve_L"] = d["sleeve_R"] = [seg(A(-hW / 2, -sleeve + cuff), A(0, -sleeve + cuff - .004), A(hW / 2, -sleeve + cuff))]
    return g


def pressed(g, panel, where, sharp, give=4e-5):
    """A crease ironed down the middle column of a panel: its neighbours on both sides stand closer together than flat cloth would, sharp = 1 being flat. Remembers the column for sharp shading."""
    h, k = g["h"], g["names"].index(panel); u, y = g["uv"].T; on = (g["panel"] == k) & where(y); i, j, c = (np.where(on & (np.abs(u - x) < 1e-4))[0] for x in (h, -h, 0)); out = []
    if len(i) and len(j): d, q = cKDTree(y[j][:, None]).query(y[i][:, None]); out = [(a, j[b], 2 * h * sharp, give) for a, b, e in zip(i, q, d) if e < 1e-4]
    c = c[np.argsort(y[c])]; g.setdefault("sharp", []).extend(zip(c[:-1].tolist(), c[1:].tolist())); return out


@again
def trousers(M, rise=.205, ease_hip=.055, knee=.405, hem=.345, hem_z=.056, waist_ease=.004, creased=.88, cut=None, h=.008):
    """Two legs, each a front and a back panel; the waist is as long as the body is round where it sits. creased: how sharply they are pressed down the middle (1 is flat). cut: shorts end so far above the knee joint."""
    zc = M.crotch - .012; zw = zc + rise; Wp = M.girth(zw) + waist_ease; hq = (max(M.hip, M.girth(zw - .10)) + ease_hip) / 4; fe, be = M.hip * .050, M.hip * .098; Li = zc - hem_z; H0, K0, F0 = (M.J[n][0] for n in ("upperleg01.L", "lowerleg01.L", "foot.L")); top = H0 + (K0 - H0) * (H0[2] - zc) / (H0[2] - K0[2]); ky = -(top[2] - K0[2]) * .96
    if cut is not None: Li = zc - (M.J["lowerleg01.L"][0][2] + cut); ky = -Li * .6; knee = hem * .6 + (2 * hq + fe + be) * .4
    def axis(y): a = np.linalg.norm(K0 - top); d = -y; u = (K0 - top) / a; w = (F0 - K0) / np.linalg.norm(F0 - K0); return np.where((d < a)[:, None], top + u * np.minimum(d, a)[:, None], K0 + w * np.maximum(d - a, 0)[:, None])
    P, Z, links = [], [], []; info = dict(rise=rise, long=Li, zc=zc, zw=zw)
    for nm, w0, ext, wq, tilt, up, kn, hm in (("front", hq - .004, fe, Wp / 4 + .002, .004, 0.0, knee / 2 - .010, hem / 2 - .008), ("back", hq + .004, be, Wp / 4 - .002, .034, .022, knee / 2 + .010, hem / 2 + .008)):
        full = w0 + ext; xi, xo = -full / 2, full / 2; xc = xi + ext; low = 0.0 if nm == "front" else -.006; xw0 = xc + tilt; xw1 = xw0 + wq; f = -1. if nm == "front" else 1.
        risec = np.r_[bez(A(xi, low), A(xi + ext * .55, low + .002), A(xc - .002, .030), A(xc, .075), 14), [A(xw0, rise + up)]]; out = np.r_[bez(A(xw1, rise), A(xw1 + (xo - xw1) * .75, rise - .075), A(xo, .105), A(xo, .055), 16), bez(A(xo, .055), *((A(xo, -.06), A(kn / 2 + .006, ky + .14)) if cut is None else (A(xo, -.01), A(kn / 2 + .003, ky + .05))), A(kn / 2, ky), 16)[1:], [A(hm / 2, -Li)]]; ins = np.r_[[A(-hm / 2, -Li)], bez(A(-kn / 2, ky), *((A(-kn / 2 - .006, ky + .14), A(xi + .012, -.09)) if cut is None else (A(-kn / 2 - .003, ky + .05), A(xi + .006, -.05))), A(xi, low), 16)]
        for sg, sd in ((1, "L"), (-1, "R")):
            def place(p, nm=nm, sg=sg, xi=xi, xo=xo, xc=xc, xw0=xw0, xw1=xw1, up=up, kn=kn, hm=hm, full=full, f=f):
                x, y = p.T; yl = np.minimum(y, 0); w = np.interp(-yl, [0, -ky, Li], [full, kn, hm]); ph = np.clip(x / w, -.5, .5) * np.pi; n1 = np.sin(ph)[:, None] * A(1, 0, 0) + np.cos(ph)[:, None] * A(0, f, 0); leg = axis(yl) + (w / np.pi * 1.05)[:, None] * n1
                yp = np.maximum(y, 0); z = zc + yp; xl = np.interp(yp, [0, .075, rise + up], [xc, xc, xw0]); xr = np.interp(yp, [0, .055, .105, rise], [xo, xo, xo - .002, xw1]); s = np.clip((x - xl) / (xr - xl), 0, 1); pel = np.zeros((len(p), 3)); n2 = np.zeros((len(p), 3)); zr = np.round(z, 2)
                for q in np.unique(zr): k = zr == q; pt, nn = ring_point(M.hull(max(q, zc + .03)), s[k] * .25 if nm == "front" else .5 - s[k] * .25, .018 * (1 - np.clip((q - zc) / rise, 0, 1)) + .004); pel[k, :2] = pt; n2[k, :2] = nn
                back = np.maximum(xl - x, 0); pel[:, 2] = z; pel[:, 1] -= f * back; pel[back > 0, 0] = 0; b = np.clip(y / .06, 0, 1); b = (b * b * (3 - 2 * b))[:, None]; return (leg * (1 - b) + pel * b) * A(sg, 1, 1), (n1 * (1 - b) + n2 * b) * A(sg, 1, 1)
            P.append(Panel(f"{nm}_{sd}", [("rise", risec), ("waist", seg(A(xw0, rise + up), A(xw1, rise))), ("out", out), ("hem", seg(A(hm / 2, -Li), A(-hm / 2, -Li))), ("in", ins)], place))
    for sd in "LR": Z += [((f"front_{sd}", "out"), (f"back_{sd}", "out"), False), ((f"front_{sd}", "in"), (f"back_{sd}", "in"), False)]
    g = sew(P, Z + [((f"{n}_L", "rise"), (f"{n}_R", "rise"), False) for n in ("front", "back")], h); u, y = g["uv"].T
    for n in g["names"] if creased < 1 else (): links += pressed(g, n, lambda y: (y < rise - .09) & (y > -Li + .01), creased)
    y = g["rest"][:, :, 1].mean(1); g.update(kind="trousers", info=info, links=links, stiff=np.where(y < -Li + .03, 3., 1.) * np.where(y > rise - .035, 6., 1.)); return g


def skirt(M, pleats=4, depth=.056, below=.072, kind="box", flare=.15, stitched=.125, turn_=-.125, waist_ease=.004, hip_ease=.035, gap=.0021, h=.009):
    """Pleated skirt as one ring of cloth whose columns lie on the folds. depth is how far a fold goes under. turn_ moves the pleats round the body as a share of its girth:
    four inverted pleats stand at both sides of the front and of the back, sewn down over the hips and open below, as in the photographs."""
    zw = M.waist_z + .005; long = zw - (M.J["lowerleg01.L"][0][2] - below); W = M.girth(zw) + waist_ease; n = pleats; hipd = max(.10, zw - M.hip_z); Hp = M.hip + hip_ease; k = max(2, int(round(depth / h))); vis = max(3, int(round(Hp / n / h))); under = [(-1, k, 1), (1, 2 * k, 2), (-1, k, 1)] if kind == "box" else [(-1, k, 1), (1, k, 2)]; col, segm = [], []
    for p in range(n):                                      # column: pleat, share of the visible part, distance under, layer; segm: the strip that follows it
        col += [(p, i / vis, 0, 0) for i in range(vis + 1)]; segm += [0] * vis; d = 0.0
        for q, (sg, m, l) in enumerate(under):
            nxt = under[q + 1][2] if q + 1 < len(under) else 0; last = q == len(under) - 1; col += [(p, 1.0, d + sg * i / k, l if i < m else (l + nxt) / 2) for i in range(1, m + (0 if last else 1))]; segm += [sg * l] * m; d += sg * m / k
    col = np.array(col, float); segm = np.array(segm); m = len(col); rows = int(round(long / h)) + 1; ys = np.linspace(0, long, rows); X, R = [], []
    for y in ys:
        ring = np.interp(y, [0, hipd, long], [W, Hp, Hp + flare]); d = depth + np.interp(y, [0, hipd], [(Hp - W) / n / (4 if kind == "box" else 2), 0]); s = (col[:, 0] + col[:, 1] + n * turn_) * ring / n + col[:, 2] * d; z = zw - y; h_ = M.hull(max(z, M.crotch + .05)); pt, nn = ring_point(h_, s / ring); r = max(0, ring - length(h_)) / (2 * np.pi) + .004 + (2 - col[:, 3]) * gap
        X.append(np.c_[pt + nn * r[:, None], np.full(m, z)]); R.append(np.r_[0, np.cumsum(np.abs(np.diff(np.r_[s, s[0] + ring])))])
    X, R = np.array(X), np.array(R); W_ = np.diff(R, axis=1) / 2; T, rest, st, cuv = [], [], [], []; U = R[int(rows * .4)]
    for i in range(rows - 1):
        for j in range(m):
            q = [i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m]; a, b = W_[i, j], W_[i + 1, j]; r4 = [(-a, -ys[i]), (-b, -ys[i + 1]), (b, -ys[i + 1]), (a, -ys[i])]; u4 = [(U[j], -ys[i]), (U[j], -ys[i + 1]), (U[j + 1], -ys[i + 1]), (U[j + 1], -ys[i])]      # each cell is cut upright, so that the cloth has no twist of its own
            for t in (((0, 1, 2), (0, 2, 3)) if (i + j) % 2 else ((0, 1, 3), (1, 2, 3))): T.append([q[c] for c in t]); rest.append([r4[c] for c in t]); cuv.append([u4[c] for c in t]); st.append(segm[j])
    st = np.array(st); turn = [j for j in range(m) if np.sign(segm[j - 1] or 1) != np.sign(segm[j] or 1)]; links = [(i * m + (j - 1) % m, i * m + (j + 1) % m, .0035, 3e-4 if ys[i] > stitched else 1e-5) for i in range(rows) for j in turn]
    x = X.reshape(-1, 3); lay = np.tile(col[:, 3], rows); sewn = np.repeat(ys, m) < stitched; o = np.where((lay == 0) & sewn)[0]; u = np.where((lay > 0) & sewn)[0]; dd, ii = cKDTree(x[o]).query(x[u]); links += [(a, o[b], c, 1e-5) for a, b, c in zip(u, ii, dd) if c < .02]; T, rest = np.array(T), np.array(rest)
    return dict(x=x, T=T, rest=rest, cuv=np.array(cuv), tp=np.zeros(len(T), int), panel=np.round(lay * 2).astype(int), uv=np.c_[np.tile(U[:-1], rows), -np.repeat(ys, m)], layer=-lay * .1, tl=-np.abs(st) * .1, flip=st < 0, edges={("skirt", "waist"): np.arange(m), ("skirt", "hem"): np.arange(m) + (rows - 1) * m}, names=["skirt"], links=links, stiff=np.where(rest[:, :, 1].mean(1) < -long + .03, 3., 1.),
                outline={"skirt": {"hem": seg(A(0, -long), A(U[-1], -long)), "waist": seg(A(0, 0), A(U[-1], 0))}}, seams=[], h=h, info=dict(rows=rows, cols=m, long=long, zw=zw, turn=turn, col=col), kind="skirt", sharp=[(i * m + j, (i + 1) * m + j) for j in turn for i in range(rows - 1)])


FABRIC = dict(shirt=dict(rho=.13, bend=0.6e-5, thick=.0020, shear=2.0e-4, worn=.022), trousers=dict(rho=.24, bend=1.4e-5, shear=2.0e-4, worn=.016), skirt=dict(rho=.21, bend=1.8e-5, shear=1.5e-4, worn=.006))


class Dressed:
    """A person with garments sewn on in the rest pose, ready to be moved."""

    def __init__(s, p, garments, extra=None, hair=None, hung=(), sub=20, log=print):
        """garments: (name, function of Measures, layer, fabric). extra: rest vertices, triangles, bones and weights of solid things that cloth touches, such as shoes.
        hair: function(self) that adds hanging hair. hung: functions(self) that add what hangs on the finished clothes, such as a tie; each stores what it needs in self.hung."""
        s.p, s.log, s.sub = p, log, sub; s.S, T = p.dummy(); s.extra = extra; s.slab = None; s.hung = {}          # slab: a seat, as vertices before and after this step and triangles
        if extra is not None: foot = (s.S @ p.part["foot"].astype(float))[T].max(1) > .4; T = np.r_[T[~foot], extra[1] + s.S.shape[0]]
        s.T = T; s.rest = s.body(p.v, None); s.M = Measures(p, s.rest[:s.S.shape[0]], p.dummy()[1]); s.C = Cloth(); s.g = {}
        for name, f, layer, kw in garments:
            g = f(s.M); s.g[name] = g; fab = {**FABRIC[g["kind"]], **kw}; first = int(s.C.panel.max()) + 1 if len(s.C.panel) else 0; s.C.mute += [(a + first, b + first) for a, b in g.get("mute", ())]
            o = g["o"] = s.C.add(name, g["x"], g["T"], g["rest"], g["uv"], g.get("sheet", g["panel"]), layer=layer + g.get("layer", 0), tl=layer + g["tl"] if "tl" in g else None, flip=g.get("flip"), bendT=g["stiff"] * fab["bend"], rho=fab["rho"], thick=fab.get("thick", .0025), shear=fab["shear"], worn=fab["worn"] * float(os.environ.get("NEU_WORN", WORN)), tape=[q for e in g["edges"].values() for q in zip(e[:-1].tolist(), e[1:].tolist())])
            for a, b, l, c in g["links"]: s.C.link(a + o, b + o, l, c)
        s.hair = hair(s) if hair else None; s.C.start()
        for name, g in s.g.items():
            w = [v for k, v in g["edges"].items() if k[1] == "waist"]
            if w: s.C.pin(np.unique(np.concatenate(w)) + g["o"], s.rest, s.T, .0035)
        if s.hair: s.hair["pin"](s)
        t = time.time()
        for f in range(int(os.environ.get("NEU_SEW", 50))): s.C.frame(s.rest, s.rest, s.T, sub=sub, g=(0, 0, -9.81 * min(1, f / 15)), damp=.990, layered=f <= 10)
        s.say("sewn", t)
        if s.hair: s.out_of_collar()
        if hung:
            for f in hung: f(s)
            v = s.C.v; s.C.start(); s.C.v[:len(v)] = v; t = time.time()
            for f in range(int(os.environ.get("NEU_SEW", 24))): s.C.frame(s.rest, s.rest, s.T, sub=sub, damp=.990)
            s.say("hung", t)
        s.prev = s.rest; s.vert = p.v; s.G = p.rig.fk({}); s.state = (s.C.x.copy(), s.C.v.copy())

    def out_of_collar(s, clear=.013):
        """Long hair falls outside the clothes. They are sewn round the body with the hair already there, so what is caught inside is laid on top."""
        g = [g for g in s.g.values() if g["kind"] == "shirt"][-1]; o = g["o"]; cx = s.C.x[o:o + len(g["x"])]; n = vnormals(cx, g["T"]); at = np.arange(len(s.C.x))[s.C.parts["hair"]]; h, q = s.hair["shape"]; caught = 0
        for _ in range(6):
            p = s.C.x[at]; t, b = nearest_on(p, cx, g["T"], .09); T = g["T"][np.maximum(t, 0)]; c = (cx[T] * b[:, :, None]).sum(1); m = (n[T] * b[:, :, None]).sum(1); m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9; over = ((p - c) * m).sum(1); k = (t >= 0) & (over < clear) & (np.tile(np.arange(q), h) > 1); caught = max(caught, int((over[t >= 0] < 0).sum())); s.C.x[at[k]] = p[k] + m[k] * (clear + .001 - over[k])[:, None]
        s.C.v[at] = 0
        if s.log: s.log(f"  {caught} points of hair were inside the clothes")

    def body(s, v, G):
        b = s.S @ v
        if s.extra is None: return b
        e = s.extra; return np.r_[b, e[0] if G is None else s.p.rig.skin(e[0], G, e[2], e[3])]

    def say(s, what, t):
        l = np.linalg.norm(s.C.x[s.C.eE[:, 0]] - s.C.x[s.C.eE[:, 1]], axis=1) / s.C.eL
        if s.log: s.log(f"  {what} {time.time() - t:.1f} s, contacts {s.C.m}, stretch {np.percentile(l, (1, 50, 99, 100)).round(2)}, fastest {np.linalg.norm(s.C.v, axis=1).max():.2f} m/s")

    def rewind(s): s.C.x[:], s.C.v[:] = s.state; s.prev = s.rest; s.slab = None

    def step(s, P, k=1.0, damp=.9985):
        """One sixtieth of a second towards the pose P (k of the way from the rest pose)."""
        s.G = s.p.rig.fk(P.L if k >= 1 else blend(P.L, k), P.root * k); s.vert = s.p.rig.skin(s.p.v, s.G); b = s.body(s.vert, s.G); c = s.slab
        if c is None: s.C.frame(s.prev, b, s.T, sub=s.sub, damp=damp)
        else: s.C.frame(np.r_[s.prev, c[0]], np.r_[b, c[1]], np.r_[s.T, c[2] + len(b)], sub=s.sub, damp=damp)
        s.prev = b

    def to_pose(s, P, move=66, settle=54):
        t = time.time()
        for f in range(move + settle): k = min(1, (f + 1) / move); s.step(P, k * k * (3 - 2 * k), .9985 if f < move + settle * .4 else .99)
        s.say("posed", t)
