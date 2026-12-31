"""Chairs, tables, counters, cool boxes, bottles, food and stock of the Trade Center (and the chairs of the library and the School of Management) as they look from one step away.

The models of the buildings hold coarse versions with their light baked in. goods_places.py takes those out and says where the things of this file stand instead.
They look south (-y in Blender), metres, z up. Every point has a place in the shared picture (goods_look.py) and a colour, so all of them share one material.
"""
import math

import numpy as np

import goods_look as L
import tableware as T
import vehicles as V
from vehicles import TAU, bspline, grid_faces, smooth_normals, turn, unit

rgb = T.rgb


class Model(V.Model):
    """The kit of vehicles.py, with every face turned outwards: these things are drawn from one side only."""

    def loft(self, mat, rings, caps=True, closed=True):
        R = np.asarray(rings, float); i = self.mark(); super().loft(mat, R, caps, closed)
        if not closed: return
        side = self.parts[i]; m = R.mean(1); d = side[1].reshape(R.shape) - m[:, None]; e = np.gradient(m, axis=0) if len(m) > 1 else 0 * m; e = V.unit(e); d = (d - (d * e[:, None]).sum(-1, keepdims=True) * e[:, None]).reshape(-1, 3); P, F = side[1], side[2]; f = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
        if (f * d[F].mean(1)).sum() < 0: side[2] = F[:, ::-1]
        if (side[3] * d).sum() < 0: side[3] = -side[3]
        for part, out in zip(self.parts[i + 1 :], (m[0] - m[1], m[-1] - m[-2])):
            w = part[2]; f = np.cross(part[1][w[:, 1]] - part[1][w[:, 0]], part[1][w[:, 2]] - part[1][w[:, 0]]).sum(0)
            if f @ out < 0: part[2] = w[:, ::-1]
            part[3] = np.tile(V.unit(f if f @ out > 0 else -f), (len(part[1]), 1))


# ------------------------------------------------------------------ colour and place in the picture
def dress(M, start, look, colour="#ffffff", uv=False, seed=0, alpha=1.0):
    """Gives what was added since `start` the surface `look` and a colour (or a function of the points). `uv`: the parts bring their own places, 0..1 within the picture of `look`."""
    rng = np.random.default_rng(start * 31 + seed + 7); u0, v0, u1, v1, metres = L.cell(look)
    for p in M.parts[start:]:
        if p[4].shape[1] > 2: continue
        P, N = p[1], np.abs(p[3])
        if uv: q = np.clip(p[4], 0, 1)
        else:
            a = N.mean(0).argmax(); q = P[:, [(1, 2), (0, 2), (0, 1)][a]] if N.mean(0)[a] > 0.62 else np.stack([np.arctan2(P[:, 1] - P[:, 1].mean(), P[:, 0] - P[:, 0].mean()) * 0.05, P[:, 2]], 1)
            q = q - q.min(0); size = np.maximum(q.max(0), 1e-6); s = np.minimum(1 / np.array(metres), 1 / size); q = q * s; q = q + (1 - q.max(0)) * rng.random(2)
        c = colour(P) if callable(colour) else np.tile(rgb(colour), (len(P), 1)); p[4] = np.column_stack([u0 + (u1 - u0) * q[:, 0], v0 + (v1 - v0) * q[:, 1], np.clip(c, 0, 1), np.full(len(P), alpha)]); p[0] = "clear" if alpha < 1 else "goods"
    return M


def mix(a, b, t): t = np.clip(t, 0, 1)[:, None]; return rgb(a) * (1 - t) + rgb(b) * t


def dusty(colour, z0, z1, dust="#8d8272", share=0.5):
    """A colour that gets dustier towards the floor, from height z1 down to z0."""
    return lambda P: rgb(colour) * (1 - share * np.clip((z1 - P[:, 2]) / (z1 - z0), 0, 1) ** 2)[:, None] + rgb(dust) * (share * np.clip((z1 - P[:, 2]) / (z1 - z0), 0, 1) ** 2)[:, None]


def box(M, look, colour, lo, hi, r=0.004, seed=0, turned=None, at=None): i = M.mark(); M.box("x", lo, hi, r); dress(M, i, look, colour, seed=seed); M.move(i, turned, at or (0, 0, 0)) if turned is not None or at else None


def tube(M, look, colour, pts, r, seg=8, smooth=0, caps=True, squash=None): i = M.mark(); M.tube("x", bspline(pts, smooth) if smooth else pts, r, seg, caps, squash); dress(M, i, look, colour)


def bent(pts, r=0.04, n=4):
    """A path with its corners rounded, for bent steel tube."""
    P = np.asarray(pts, float); out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        k = min(r, np.linalg.norm(a - b) * 0.45, np.linalg.norm(c - b) * 0.45); p, q = b + unit(a - b) * k, b + unit(c - b) * k; out += [(1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q for t in np.linspace(0, 1, n)]
    return np.array(out + [P[-1]])


def spin(M, look, colour, prof, seg=24, at=(0, 0, 0), sharp=40, alpha=1.0): i = M.mark(); M.lathe("x", prof, at, (0, 0, 1), seg, sharp); dress(M, i, look, colour, alpha=alpha)


def wrap(M, label, r, z0, z1, at=(0, 0, 0), seg=20, front=0.0, share=1.0, r1=None, colour="#ffffff"):
    """Printed band round a bottle or cup. Its middle looks along -y, turned by `front`."""
    i = M.mark(); a = front + math.pi / 2; k = 1 / math.cos(math.pi / seg); r, r1 = r * k + 0.0002, None if r1 is None else r1 * k + 0.0002; M.lathe("x", [(r, z0), (r if r1 is None else r1, z1)], at, (0, 0, 1), seg + 1, 32, (a - math.pi * share, a + math.pi * share))
    for p in M.parts[i:]: d = p[1] - np.array(at); t = np.arange(seg + 1) / seg; p[4] = np.stack([np.tile(t, len(p[1]) // (seg + 1)), (d[:, 2] - z0) / (z1 - z0)], 1); c = np.cross(p[1][p[2][:, 1]] - p[1][p[2][:, 0]], p[1][p[2][:, 2]] - p[1][p[2][:, 0]]); d[:, 2] = 0; bad = (c * d[p[2]].mean(1)).sum(1) < 0; p[2][bad] = p[2][bad][:, ::-1]; p[3] = unit(d) if r1 is None else p[3] * np.sign((p[3] * d).sum(1))[:, None]
    # angles of the kit may run either way round; print must not be mirrored
    for p in M.parts[i:]:
        d = p[1] - np.array(at); k = seg // 2; mid, side = d[k], d[k + 1]
        if mid[0] * side[1] - mid[1] * side[0] < 0: p[4][:, 0] = 1 - p[4][:, 0]
    dress(M, i, label, colour, uv=True)


def quad(M, look, colour, pts, uv=((0, 0), (1, 0), (1, 1), (0, 1))): i = M.mark(); M.flat("x", [pts], uv); dress(M, i, look, colour, uv=True)


def sheet(M, look, colour, f, u, v, t=0.005, hole=None, cut=(), seed=0):
    """Moulded plate: `f`(u, v) gives points for arrays of parameters, `u` and `v` are its grid lines. It gets the thickness t and closed edges.
    `hole`(middle u, middle v) leaves cells out; `cut`: grid corners (i, j, which side) where only half a cell stays, which rounds the corners of slots."""
    u, v = np.asarray(u, float), np.asarray(v, float); U, W = np.meshgrid(u, v, indexing="ij"); P = np.asarray(f(U.ravel(), W.ravel()), float); n, m = len(u), len(v); F = []
    um, vm = (u[1:] + u[:-1]) / 2, (v[1:] + v[:-1]) / 2
    for i in range(n - 1):
        for j in range(m - 1):
            if hole is not None and hole(um[i], vm[j]): continue
            a, b, c, d = i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1; F += [(a, b, c), (a, c, d)] if (i + j) % 2 else [(a, b, d), (b, c, d)]
    F = np.array(F); g = (P[:, 0].max() - P[:, 0].min()); full = np.array([(a * m + b, (a + 1) * m + b, (a + 1) * m + b + 1) for a in range(n - 1) for b in range(m - 1)] + [(a * m + b, (a + 1) * m + b + 1, a * m + b + 1) for a in range(n - 1) for b in range(m - 1)]); N = smooth_normals(P, full); used, q = np.unique(F, return_inverse=True); P, N, F = P[used], N[used], q.reshape(-1, 3)
    E = {}
    for a, b, c in F.tolist():
        for e in ((a, b), (b, c), (c, a)): E[e] = 1
    rim = [e for e in E if (e[1], e[0]) not in E]; k = M.mark(); h = t / 2; edge = {}
    for a, b in rim: d = np.cross(P[b] - P[a], (N[a] + N[b]) / 2); d = d / max(np.linalg.norm(d), 1e-9); [edge.setdefault(w, []).append(d) for w in (a, b)]
    out = {w: unit(np.sum(d, 0)) for w, d in edge.items()}; S = np.zeros_like(P)
    for w, d in out.items(): S[w] = d
    up, dn = P + N * h - S * h * 0.8, P - N * h - S * h * 0.8; M.add("x", up, F, unit(N + S * 0.5)); M.add("x", dn, F[:, ::-1], unit(-N + S * 0.5)); w = np.array(sorted(out)); at = {x: i for i, x in enumerate(w)}; z = len(w); R = np.array([(at[a], at[b]) for a, b in rim])
    ring = [up[w], P[w] + S[w] * h * 0.4, dn[w]]; nn = [unit(N[w] + S[w] * 0.5), S[w], unit(-N[w] + S[w] * 0.5)]; T_ = []
    for r in (0, 1): T_ += [np.stack([R[:, 0] + z * r, R[:, 0] + z * (r + 1), R[:, 1] + z * (r + 1)], 1), np.stack([R[:, 0] + z * r, R[:, 1] + z * (r + 1), R[:, 1] + z * r], 1)]
    M.add("x", np.vstack(ring), np.vstack(T_), np.vstack(nn)); dress(M, k, look, colour, seed=seed)


lines = lambda *p: np.unique(np.round(np.concatenate([np.linspace(a, b, n) for a, b, n in p]), 6))


# ------------------------------------------------------------------ chairs
def hall_chair(seed=0, paper=False):
    """Stacking chair of the food hall: black shell with a hollow seat and slots in the back, on legs of thin chromed tube. The seat is 0.435 m high."""
    M = Model(); black = lambda P: rgb("#232427") * (0.92 + 0.16 * np.clip((P[:, 2] - 0.40) / 0.4, 0, 1))[:, None]
    def seat(u, v):      # v from the rear edge to the front lip, which rolls down
        w = 0.205 + 0.008 * v; x = u * w * (1 - 0.06 * np.clip(-v, 0, 1) ** 4); r = np.abs(u) ** 6; y = -(v * 0.205 * (1 - 0.10 * r * np.sign(v) * (np.abs(v) > 0.8)))
        z = 0.434 - 0.016 * (1 - u**2) * (1 - (v + 0.1) ** 2).clip(0) + 0.006 * np.abs(u) ** 3 - 0.030 * np.clip((v - 0.72) / 0.28, 0, 1) ** 2 + 0.018 * np.clip((-v - 0.75) / 0.25, 0, 1) ** 2; return np.stack([x, y, z], 1)
    sheet(M, "scuff", black, seat, np.linspace(-1, 1, 15), np.linspace(-1, 1, 14), 0.007, seed=seed)
    s = [(0.505, 0.555), (0.595, 0.640), (0.680, 0.700)]
    def back(u, h):
        w = 0.208 - 0.050 * np.clip((h - 0.775) / 0.045, 0, 1) ** 2 - 0.03 * np.clip((0.50 - h) / 0.04, 0, 1); x = u * w; y = 0.198 + (h - 0.43) * 0.22 + 0.030 * (1 - u**2) - 0.004; return np.stack([x, y, h - 0.010 * u**2 * np.clip((h - 0.7) / 0.1, 0, 1)], 1)
    hs = np.unique(np.round(np.r_[0.462, 0.478, 0.49, s[0], 0.53, 0.575, s[1], 0.618, 0.66, s[2], 0.735, 0.77, 0.795, 0.812, 0.820], 4)); a = 0.70
    sheet(M, "scuff", black, back, np.unique(np.r_[np.linspace(-1, -a, 4), np.linspace(-a, a, 11), np.linspace(a, 1, 4)]), hs, 0.007, lambda u, h: abs(u) < a and any(p < h < q for p, q in s), seed=seed + 1)
    steel = dusty("#c3c6c8", 0.0, 0.16, "#7d766c", 0.45)
    for k in (-1, 1):
        x = 0.178 * k; tube(M, "steel", steel, bent([(0.214 * k, -0.205, 0.004), (0.186 * k, -0.150, 0.408), (x, 0.14, 0.404), (x, 0.213, 0.425), (0.183 * k, 0.285, 0.735)], 0.045, 4), 0.0095, 8); tube(M, "steel", steel, bent([(0.186 * k, -0.02, 0.398), (0.186 * k, 0.12, 0.39), (0.213 * k, 0.245, 0.004)], 0.04, 4), 0.0095, 8)
        for q in ((0.2140, -0.2050), (0.2130, 0.2450)): spin(M, "rubber", "#1b1b1c", [(0.0, 0.0), (0.0125, 0.0), (0.0135, 0.006), (0.0125, 0.026), (0.0098, 0.028)], 9, (q[0] * k, q[1], 0))
        for h in (0.505, 0.70): spin_at(M, "steel", "#8f9294", (x + 0.004 * k, 0.230 + (h - 0.43) * 0.24, h), 0.0065, 0.004)
    tube(M, "steel", steel, [(-0.183, -0.12, 0.398), (0.183, -0.12, 0.398)], 0.0075, 7); tube(M, "steel", steel, [(-0.180, 0.10, 0.396), (0.180, 0.10, 0.396)], 0.0075, 7)
    if paper: q = lambda x, h: (x, 0.198 + (h - 0.43) * 0.22 + 0.0312 - 0.0002, h); quad(M, "tag_a", "#f3f0e4", [q(0.052, 0.718), q(-0.050, 0.716), q(-0.050, 0.782), q(0.052, 0.784)])
    return M


def spin_at(M, look, colour, at, r, h):
    """Flat head of a rivet that looks to the rear."""
    i = M.mark(); M.lathe("x", [(0, h), (r * 0.8, h * 0.8), (r, 0)], (0, 0, 0), (0, 1, 0), 8); dress(M, i, look, colour); M.move(i, None, at)


def bar(M, look, colour, path, widths, t, side=(1, 0, 0), n=8):
    """Moulded strip along a path, `widths` wide along `side`, with round edges."""
    P = bspline(path, n); w = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(widths)), widths); d = unit(np.gradient(P, axis=0)); e = np.array(side, float); R = []
    for p, k, q in zip(P, w, d): s = unit(e - q * (e @ q)); m = np.cross(q, s); R.append([p + s * a * k / 2 + m * b * t / 2 for a, b in ((-1, -0.45), (-0.93, -1), (0.93, -1), (1, -0.45), (1, 0.45), (0.93, 1), (-0.93, 1), (-1, 0.45))])
    i = M.mark(); M.loft("x", R); dress(M, i, look, colour)


def armchair(tone="#e4e3dc", seat=0.450, top=0.845, straps=5, seed=0, dust=0.42):
    """Stacking chair moulded in one piece of plastic: hollow seat, slotted back whose rail runs round into the arms, legs with an L-shaped section."""
    M = Model(); c = dusty(tone, 0.0, 0.30, "#9a8f7d", dust)
    def pan(u, v): x = u * (0.212 + 0.012 * v) * (1 - 0.05 * np.clip(-v, 0, 1) ** 4); y = -v * 0.212 * (1 - 0.05 * np.abs(u) ** 5); z = seat - 0.004 - 0.014 * (1 - u**2) * (1 - v**2) - 0.032 * np.clip((v - 0.78) / 0.22, 0, 1) ** 2 - 0.026 * np.clip((np.abs(u) - 0.88) / 0.12, 0, 1) ** 2; return np.stack([x, y, z], 1)
    sheet(M, "scuff", c, pan, np.r_[-1, -0.94, -0.88, np.linspace(-0.7, 0.7, 9), 0.88, 0.94, 1], np.r_[np.linspace(-1, 0.7, 9), 0.80, 0.90, 1], 0.006, seed=seed)
    # back between the arms: a curved plate with upright slots
    lean = lambda h: 0.205 + 0.085 * np.clip((h - seat) / 0.4, 0, 1.2) ** 1.15; lo, hi = seat + 0.052, top - 0.115; hs = np.array([seat - 0.01, seat + 0.030, lo, lo + 0.075, lo + 0.15, hi, hi + 0.02, top - 0.060, top - 0.020, top - 0.004, top])
    def plate(u, h): w = 0.196 + 0.022 * np.clip((h - seat) / 0.35, 0, 1) - 0.035 * np.clip((h - top + 0.05) / 0.05, 0, 1) ** 2; return np.stack([u * w, lean(h) - 0.055 * u**2, h - 0.012 * u**2 * np.clip((h - seat) / 0.4, 0, 1)], 1)
    e = np.linspace(-0.84, 0.84, 2 * straps + 2); e = np.sort(np.r_[[-0.84 + 1.68 * j / (straps + 1) - w for j in range(straps + 2) for w in (-0.062, 0.062)]])[1:-1]; us = np.unique(np.round(np.r_[-1, -0.93, e, (e[1:] + e[:-1]) / 2, 0.93, 1], 5))      # slots between narrow straps
    sheet(M, "scuff", c, plate, us, hs, 0.006, lambda u, h: lo < h < hi and any(p < u < q for p, q in zip(e[0::2], e[1::2])), seed=seed + 1)
    for s in (-1, 1):
        # arm: a broad strip from the back rail forward and down into the front leg
        bar(M, "scuff", c, [(0.198 * s, 0.208, top - 0.115), (0.232 * s, 0.165, seat + 0.235), (0.248 * s, 0.05, seat + 0.214), (0.250 * s, -0.10, seat + 0.208), (0.246 * s, -0.185, seat + 0.185), (0.236 * s, -0.205, seat + 0.09), (0.222 * s, -0.200, seat - 0.02)], (0.040, 0.050, 0.052, 0.050, 0.046, 0.046, 0.050), 0.011, (1, 0.15 * s, 0), 18)
        for y, o, w in ((-0.200, -0.040, 1), (0.195, 0.062, -1)):
            for side, p in (((1, 0, 0), 0.0), ((0, 1, 0), 1.0)):
                a, b = np.array((0.214 * s, y, seat - 0.01)), np.array((0.240 * s, y + o, 0.004))
                if p == 0: bar(M, "scuff", c, [a - (0.026 * s, 0, 0), (a + b) / 2 - (0.022 * s, 0, 0), b - (0.018 * s, 0, 0)], (0.058, 0.044, 0.036), 0.007, side, 4)
                else: bar(M, "scuff", c, [a + (0, 0.026 * w, 0), (a + b) / 2 + (0, 0.022 * w, 0), b + (0, 0.018 * w, 0)], (0.058, 0.044, 0.036), 0.007, side, 4)
        bar(M, "scuff", c, [(0.212 * s, -0.17, seat - 0.028), (0.206 * s, 0.17, seat - 0.028)], (0.040, 0.040), 0.006, (0, 0, 1), 2)
    return M


def library_chair():
    """Cushioned black seat and back on a frame of one bent steel tube, which carries the seat from the front. The seat is 0.48 m high."""
    M = Model()
    def pad(hx, hy, hz, at, tilt, crown):
        u = np.linspace(0, TAU, 28, False); R = []
        for z, k in ((-1, 0.93), (-0.75, 0.985), (-0.1, 1.0), (0.15, 0.993), (0.18, 1.004), (0.35, 0.995), (0.75, 0.965), (1, 0.86), (1.1, 0.55), (1.14, 0.2)):
            e = lambda c: np.sign(c) * np.abs(c) ** 0.42; R.append(np.stack([hx * k * e(np.cos(u)), hy * k * e(np.sin(u)), np.full(28, hz * z if z < 1 else hz + (z - 1) / 0.14 * crown)], 1))
        i = M.mark(); M.loft("x", R); dress(M, i, "leather", "#26262a"); M.move(i, tilt, at)
    pad(0.230, 0.228, 0.029, (0, -0.010, 0.447), turn("x", 2), 0.010); pad(0.220, 0.225, 0.024, (0, 0.246, 0.750), turn("x", 84), 0.012)
    c = dusty("#c9cccd", 0, 0.1, "#8c867c", 0.25)
    for s in (-1, 1): tube(M, "steel", c, bent([(0.0, 0.242, 0.013), (0.250 * s, 0.242, 0.013), (0.250 * s, -0.240, 0.013), (0.250 * s, -0.240, 0.428), (0.250 * s, 0.215, 0.420), (0.250 * s, 0.283, 0.93)], 0.065, 6), 0.0125, 10); [box(M, "rubber", "#1a1a1b", (0.232 * s - 0.0 if s > 0 else 0.232 * s - 0.036, y - 0.02, 0.0), (0.232 * s + 0.036 if s > 0 else 0.232 * s, y + 0.02, 0.008), 0.002) for y in (-0.17, 0.16)]; [tube(M, "steel", c, [(0.250 * s, y, z), (0.19 * s, y - 0.0, z)], 0.008, 7) for y, z in ((-0.12, 0.424), (0.12, 0.420), (0.258, 0.70))]
    return M


def cafe_chair():
    """Pressed sheet metal chair of the cafe in mustard: seat with a skirt and a hand hole, splayed legs with a crease, one tube bent round the back, a broad slat."""
    M = Model(); c = "#b0905f"; i = M.mark(); r = rounded; M.loft("x", [r(0.172, 0.172, 0.040, 0.402), r(0.178, 0.178, 0.045, 0.405), r(0.180, 0.180, 0.047, 0.436), r(0.176, 0.176, 0.045, 0.4475), r(0.168, 0.168, 0.042, 0.451), r(0.158, 0.158, 0.040, 0.4500), r(0.150, 0.150, 0.038, 0.4465), r(0.004, 0.004, 0.002, 0.4455)]); dress(M, i, "metal", c); M.move(i, None, (0, -0.005, 0)); spin(M, "scuff", "#201a12", [(0.016, 0.4462), (0, 0.4464)], 14, (0, -0.005, 0))
    for a in (-1, 1):
        for b in (-1, 1):
            i = M.mark(); q = lambda z, w: np.array([(0, 0), (w, 0), (w, 0.004), (w * 0.55, 0.0075), (0.0075, w * 0.55), (0.004, w), (0, w)]) * (-a, -b); R = [np.column_stack([np.array((x, y)) + q(z, w), np.full(7, z)]) for x, y, z, w in ((0.168 * a, 0.160 * b - 0.005, 0.425, 0.052), (0.180 * a, 0.180 * b - 0.005, 0.24, 0.042), (0.2115 * a, 0.222 * b, 0.010, 0.030))]; M.loft("x", R); dress(M, i, "metal", c); box(M, "rubber", "#1c1c1d", (min(0.214 * a, 0.180 * a), min(0.225 * b, 0.192 * b), 0), (max(0.214 * a, 0.180 * a), max(0.225 * b, 0.192 * b), 0.014), 0.003)
        tube(M, "metal", c, bent([(0.172 * a, -0.150, 0.415), (0.172 * a, 0.140, 0.415)], 0.01), 0.006, 6)
    hoop = [(-0.172, 0.150, 0.43), (-0.190, 0.200, 0.60), (-0.190, 0.232, 0.71), (-0.155, 0.252, 0.795), (-0.085, 0.268, 0.850), (0, 0.272, 0.866), (0.085, 0.268, 0.850), (0.155, 0.252, 0.795), (0.190, 0.232, 0.71), (0.190, 0.200, 0.60), (0.172, 0.150, 0.43)]; tube(M, "metal", c, hoop, 0.0115, 9, 26)
    sheet(M, "metal", c, lambda u, h: np.stack([u * (0.062 + 0.018 * np.clip((h - 0.45) / 0.4, 0, 1)), 0.158 + (h - 0.45) * 0.272 + 0.005 * (1 - u**2), h], 1), np.r_[-1, -0.8, -0.72, 0, 0.72, 0.8, 1], np.linspace(0.448, 0.853, 8), 0.004); return M


# ------------------------------------------------------------------ tables
def slab(M, look, top, edge, hx, hy, z, t, r=0.02, seed=0, rim=0.003):
    """Table top: printed face, dark or pale edge band, plain underside."""
    k = np.concatenate([np.linspace(q, q + 1, 6) * math.pi / 2 for q in range(4)]); sx = np.repeat((1, -1, -1, 1), 6); sy = np.repeat((1, 1, -1, -1), 6); ring = lambda d, h: np.stack([sx * (hx - r) + (r - d) * np.cos(k), sy * (hy - r) + (r - d) * np.sin(k), np.full(24, h)], 1)
    i = M.mark(); M.flat("x", [ring(rim, z)]); p = M.parts[-1]; p[4] = np.stack([(p[1][:, 0] / hx + 1) / 2, (p[1][:, 1] / hy + 1) / 2], 1)[:, :2]; dress(M, i, look, top, uv=True)
    i = M.mark(); M.loft("x", [ring(rim, z), ring(0.0008, z - 0.0012), ring(0, z - rim), ring(0, z - t + rim), ring(rim, z - t)], caps=False); dress(M, i, "scuff", edge, seed=seed); i = M.mark(); M.flat("x", [ring(rim, z - t)[::-1]]); dress(M, i, "wood", "#7d6a55")


def hall_table(seed=0):
    """Folding table of 1.80 m, laminate with a dark edge band, a steel rim below and two pairs of folding legs. It is 0.74 m high; its length runs along y."""
    M = Model(); slab(M, "top_a", "#dedacf", "#4b4a48", 0.375, 0.896, 0.7400, 0.026, 0.018, seed); c = dusty("#85898b", 0, 0.2, "#6f675c", 0.4)
    for a, b in (((-0.335, -0.85), (0.335, -0.85)), ((-0.335, 0.85), (0.335, 0.85)), ((-0.335, -0.85), (-0.335, 0.85)), ((0.335, -0.85), (0.335, 0.85))): box(M, "metal", c, (min(a[0], b[0]) - 0.009, min(a[1], b[1]) - 0.009, 0.684), (max(a[0], b[0]) + 0.009, max(a[1], b[1]) + 0.009, 0.7146), 0.002)
    for y, s in ((-0.78, -1), (0.78, 1)):
        for x in (-0.30, 0.30): tube(M, "metal", c, [(x, y, 0.700), (x, y, 0.004)], 0.0135, 9); spin(M, "rubber", "#202021", [(0, 0), (0.017, 0), (0.0175, 0.008), (0.0155, 0.03), (0.0136, 0.032)], 10, (x, y, 0)); tube(M, "metal", c, [(x, y - 0.0 * s, 0.42), (x, y - 0.30 * s, 0.692)], 0.0065, 6)
        tube(M, "metal", c, [(-0.30, y, 0.16), (0.30, y, 0.16)], 0.0095, 8); tube(M, "metal", c, [(-0.30, y, 0.60), (0.30, y, 0.60)], 0.0095, 8)
    return M


def yard_table(tone, seed=0):
    """Folding table of the yard, 1.24 x 0.77 m and 0.735 m high, black splayed legs."""
    M = Model(); slab(M, "top_b", tone, "#6b5a47" if seed else "#8c8478", 0.622, 0.387, 0.7350, 0.029, 0.03, seed); c = dusty("#26272a", 0, 0.25, "#7a7062", 0.45)
    for a in (-1, 1):
        for b in (-1, 1): tube(M, "metal", c, [(0.50 * a, 0.29 * b, 0.708), (0.54 * a, 0.325 * b, 0.006)], 0.0135, 9); spin(M, "rubber", "#1b1b1c", [(0, 0), (0.018, 0), (0.018, 0.02), (0.014, 0.03)], 9, (0.54 * a, 0.325 * b, 0)); tube(M, "metal", c, [(0.514 * a, 0.302 * b, 0.46), (0.28 * a, 0.29 * b, 0.704)], 0.006, 6)
        tube(M, "metal", c, [(0.522 * a, -0.305, 0.30), (0.522 * a, 0.305, 0.30)], 0.010, 8)
        box(M, "metal", c, (0.475 * a - 0.012, -0.33, 0.690), (0.475 * a + 0.012, 0.33, 0.7070), 0.002)
    return M


# ------------------------------------------------------------------ cool boxes, drum, bins
def rounded(hx, hy, r, z, n=5): k = np.concatenate([np.linspace(q, q + 1, n) * math.pi / 2 for q in range(4)]); return np.stack([np.repeat((1, -1, -1, 1), n) * (hx - r) + r * np.cos(k), np.repeat((1, 1, -1, -1), n) * (hy - r) + r * np.sin(k), np.full(4 * n, z)], 1)


def cooler(tone="#1f5794", lid="#dfe0da", w=0.37, d=0.23, h=0.50, seed=0):
    """Insulated chest: tapering body with a stepped rim, moulded hand holds with a swinging bail, hinged lid with a sunk panel, drain plug, an old sticker."""
    M = Model(); b = dusty(tone, 0.0, 0.20, "#8b8171", 0.55); i = M.mark(); H = h - 0.10
    M.loft("x", [rounded(w * 0.90, d * 0.86, 0.035, 0.0), rounded(w * 0.925, d * 0.90, 0.045, 0.012), rounded(w * 0.935, d * 0.91, 0.045, H * 0.20), rounded(w * 0.945, d * 0.925, 0.045, H * 0.21), rounded(w * 0.975, d * 0.965, 0.045, H * 0.84), rounded(w * 0.978, d * 0.968, 0.045, H * 0.845), rounded(w * 1.01, d * 1.015, 0.047, H * 0.865), rounded(w * 1.014, d * 1.02, 0.047, H - 0.004), rounded(w * 1.0, d * 1.0, 0.045, H)]); dress(M, i, "cooler", b, seed=seed)
    i = M.mark(); M.loft("x", [rounded(w * 0.99, d * 0.99, 0.045, H), rounded(w * 0.99, d * 0.99, 0.045, H + 0.006)], caps=False); dress(M, i, "scuff", "#20262c")      # shadow gap
    l = lambda P: mix(lid, "#b9b3a4", 0.35 * np.clip((P[:, 2] - h + 0.03) / 0.03, 0, 1)); i = M.mark(); r = rounded
    M.loft("x", [r(w * 1.02, d * 1.03, 0.048, H + 0.006), r(w * 1.045, d * 1.07, 0.05, H + 0.012), r(w * 1.045, d * 1.07, 0.05, H + 0.048), r(w * 1.030, d * 1.045, 0.052, H + 0.072), r(w * 0.985, d * 0.97, 0.052, H + 0.088), r(w * 0.90, d * 0.84, 0.050, H + 0.092), r(w * 0.885, d * 0.815, 0.046, H + 0.080), r(w * 0.60, d * 0.50, 0.04, H + 0.0815), r(0.004, 0.004, 0.002, H + 0.082)]); dress(M, i, "cooler", l, seed=seed + 3)
    for s in (-1, 1):
        x = w * 1.0 * s; i = M.mark(); M.box("x", (-0.012, -0.055, -0.020), (0.012, 0.055, 0.020), 0.006); dress(M, i, "cooler", b); M.move(i, None, (x * 0.985, 0, H * 0.76)); tube(M, "scuff", "#d6d6d0", bent([(x * 1.02, -0.085, H * 0.79), (x + 0.028 * s, -0.080, H * 0.62), (x + 0.028 * s, 0.080, H * 0.62), (x * 1.02, 0.085, H * 0.79)], 0.03, 4), 0.0065, 7)
        for y in (-0.085, 0.085): i = M.mark(); M.lathe("x", [(0, 0.010), (0.013, 0.008), (0.015, 0)], (0, 0, 0), (s, 0, 0), 10); dress(M, i, "scuff", "#d6d6d0"); M.move(i, None, (x * 1.0, y, H * 0.79))
        box(M, "scuff", "#1b3e68", (s * w * 0.55 - 0.028, d * 1.03, H - 0.03), (s * w * 0.55 + 0.028, d * 1.085, H + 0.035), 0.005)      # hinges
    box(M, "scuff", "#d9d9d2", (-0.030, -d * 1.10, H - 0.045), (0.030, -d * 1.055, H + 0.040), 0.006); box(M, "scuff", "#c2c2ba", (-0.022, -d * 1.13, H - 0.036), (0.022, -d * 1.09, H - 0.018), 0.004)
    i = M.mark(); M.lathe("x", [(0, 0.016), (0.012, 0.015), (0.014, 0.004), (0.020, 0.003), (0.021, 0)], (0, 0, 0), (-1, 0, 0), 12); dress(M, i, "scuff", "#d6d6d0"); M.move(i, None, (-w * 0.93, 0.08, 0.045))
    y = lambda z: -d * (0.925 + 0.04 * (z - H * 0.21) / (H * 0.63)) - 0.0012; z0, z1 = H * 0.36, H * 0.70; quad(M, "sticker", "#ffffff", [(-0.115, y(z0), z0), (0.125, y(z0), z0 + 0.004), (0.123, y(z1), z1 + 0.004), (-0.117, y(z1), z1)]); return M


def drum():
    """Green plastic drum with a clamped lid, used as a bin."""
    M = Model(); g = dusty("#17694d", 0.0, 0.30, "#7d7461", 0.5); spin(M, "cooler", g, [(0.0, 0.004), (0.225, 0.004), (0.240, 0.018), (0.248, 0.10), (0.262, 0.23), (0.268, 0.245), (0.268, 0.265), (0.262, 0.28), (0.264, 0.50), (0.271, 0.515), (0.271, 0.535), (0.264, 0.55), (0.262, 0.70), (0.268, 0.735), (0.276, 0.745), (0.276, 0.775)], 40)
    spin(M, "metal", "#6d7072", [(0.278, 0.772), (0.295, 0.774), (0.298, 0.790), (0.295, 0.806), (0.280, 0.808)], 40); spin(M, "cooler", g, [(0.290, 0.806), (0.286, 0.822), (0.262, 0.834), (0.250, 0.822), (0.235, 0.820), (0.225, 0.846), (0.12, 0.853), (0, 0.854)], 40); box(M, "metal", "#5d6062", (-0.05, -0.318, 0.780), (0.05, -0.296, 0.802), 0.004)
    for q in (30, 210): i = M.mark(); M.tube("x", bent([(-0.07, -0.262, 0.655), (-0.07, -0.300, 0.655), (0.07, -0.300, 0.655), (0.07, -0.262, 0.655)], 0.02, 4), 0.010, 7); dress(M, i, "cooler", g); M.move(i, turn("z", q))
    return M


# ------------------------------------------------------------------ bottles and what stands on tables
def squeeze(tone, cap="#f0efe8", seed=0, label="lab_sauce"):
    """Squeeze bottle for sauce with a nozzle and a smear at its tip."""
    M = Model(); s = lambda P: mix(tone, "#2a0d08", 0.35 * np.exp(-(((P[:, 2] - 0.135) / 0.012) ** 2))); spin(M, "gloss", s, [(0, 0.001), (0.026, 0.001), (0.0290, 0.005), (0.0292, 0.030), (0.0280, 0.055), (0.0292, 0.080), (0.0292, 0.098), (0.0262, 0.114), (0.0175, 0.124), (0.0175, 0.128)], 20); spin(M, "scuff", tone if seed else cap, [(0.0190, 0.123), (0.0196, 0.125), (0.0196, 0.137), (0.0160, 0.142), (0.0085, 0.150), (0.0052, 0.170), (0.0040, 0.176), (0, 0.1765)], 16)
    wrap(M, label, 0.0296, 0.026, 0.092, seg=18, share=0.62, front=0.4 * seed); return M


def soy(seed=0):
    """Small bottle of dark sauce with a neck and a red cap."""
    M = Model(); spin(M, "gloss", "#1d0d08", [(0, 0.001), (0.0265, 0.001), (0.0275, 0.004), (0.0275, 0.100), (0.0250, 0.112), (0.0130, 0.130), (0.0118, 0.140), (0.0118, 0.150)], 18); spin(M, "scuff", "#b3261f", [(0.0135, 0.143), (0.0138, 0.145), (0.0138, 0.160), (0.0125, 0.1625), (0, 0.163)], 14); wrap(M, "lab_soy", 0.0279, 0.022, 0.084, seg=18, front=0.7); return M


def water(tall=0.225, cap="#3a8fc0", label="lab_water", seed=0, fill=0.7, tone=None):
    """Clear water bottle with ribs, a wrapped label and what is left in it."""
    M = Model(); k = tall / 0.225; r = 0.0325; p = [(0.0, 0.004), (0.018, 0.002), (0.028, 0.001), (0.0322, 0.008)] + [(r - (0.0016 if j % 2 else 0), z) for j, z in enumerate(np.linspace(0.016, 0.052, 7))] + [(0.0312, 0.056), (0.0312, 0.118), (r, 0.122), (0.0310, 0.128), (r, 0.135), (0.0318, 0.148), (0.026, 0.170), (0.0165, 0.190), (0.0135, 0.197), (0.0135, 0.205)]; p = [(a, z * k) for a, z in p]
    z1 = 0.150 * fill / 0.7 * k; q = [(a * 0.92, z) for a, z in p if z < z1]; spin(M, "gloss", tone or "#c4d6da", q + [(q[-1][0], z1), (0, z1)], 18, alpha=0.17 if tone is None else 1); spin(M, "gloss", "#eef5f6", p, 20, alpha=0.13)
    wrap(M, label, 0.0318, 0.060 * k, 0.114 * k, seg=20, front=seed * 0.5); spin(M, "scuff", cap, [(0.0150, 0.200 * k), (0.0165, 0.2005 * k), (0.0165, 0.214 * k), (0.0155, 0.219 * k), (0, 0.2195 * k)], 18); spin(M, "scuff", cap, [(0.0155, 0.1955 * k), (0.0168, 0.196 * k), (0.0168, 0.1985 * k), (0.015, 0.199 * k)], 18); return M


def napkins():
    """Steel napkin box with a slot and folded paper that sticks out."""
    M = Model(); a, b, h = 0.055, 0.050, 0.075; box(M, "steel", "#c2c5c6", (-a, -b, 0.0), (a, b, h), 0.004); box(M, "scuff", "#33343a", (-a * 0.80, -0.017, h - 0.001), (a * 0.80, 0.017, h + 0.0010), 0.0)
    f = lambda s: lambda u, v: np.stack([u * 0.036, s * (0.004 + 0.010 * v**2 + 0.002 * np.sin(u * 5)), h - 0.004 + v * 0.034 + 0.003 * np.sin(u * 4 + s)], 1); [sheet(M, "paper", "#f4f2ec", f(s), np.linspace(-1, 1, 9), np.linspace(0, 1, 6), 0.0012) for s in (-1, 1)]; return M


def clamshells(n, seed=0):
    """Stack of foam lunch boxes with lids."""
    M = Model(); rng = np.random.default_rng(seed)
    for j in range(n):
        i = M.mark(); e = rounded; M.loft("x", [e(0.078, 0.083, 0.018, 0.0), e(0.082, 0.087, 0.020, 0.004), e(0.0905, 0.0955, 0.022, 0.026), e(0.094, 0.099, 0.022, 0.0265), e(0.094, 0.099, 0.022, 0.0285), e(0.0905, 0.0955, 0.022, 0.0290), e(0.084, 0.089, 0.022, 0.048), e(0.078, 0.083, 0.020, 0.051), e(0.05, 0.055, 0.016, 0.0515)]); dress(M, i, "foam", "#efede6", seed=j); box(M, "foam", "#e4e2da", (-0.015, -0.106, 0.021), (0.015, -0.094, 0.034), 0.002); M.move(i, turn("z", rng.normal(0, 3)), (rng.normal(0, 0.003), rng.normal(0, 0.003), 0.0522 * j))
    return M


def paper_cup(seed=0):
    """Paper cup with halo-halo: shaved ice, milk, coloured jelly and a spoon."""
    M = Model(); spin(M, "paper", "#f2efe6", [(0, 0.003), (0.044, 0.003), (0.0445, 0.0), (0.046, 0.0), (0.060, 0.076), (0.0605, 0.078), (0.0625, 0.0785), (0.0632, 0.0805), (0.0622, 0.0825), (0.0600, 0.0815), (0.0580, 0.070)], 26); wrap(M, "lab_cup", 0.0478, 0.008, 0.070, seg=24, r1=0.0594)
    i = M.mark(); T.heap(M, "t_food", lambda P, s: T.blend("#cfd6d2", "#f7f6ee", s * 1.3), 0.0575, 0.028, 0.0035, seed, 0.071, 28, 10); food(M, i, "ice"); i = M.mark(); T.bits(M, seed, 0.046, 0.074, 0.024, (("#6b2f8a", (0.006, 0.005, 0.004)), ("#c0392b", (0.005, 0.005, 0.004)), ("#4f9a3c", (0.005, 0.004, 0.003)), ("#d8a02c", (0.006, 0.004, 0.003))), 16); food(M, i, "glaze"); i = M.mark(); T.fork(M, (0.022, -0.01, 0.088), -35, 28, "t_plastic", "#f2f2ee", spoon=True, L=0.13); food(M, i, "gloss"); return M


def food(M, start, look):
    """Turns things made with the helpers of tableware.py, whose fifth entry is a colour, into things of this file."""
    c = [p[4] for p in M.parts[start:]]
    for p in M.parts[start:]: p[4] = np.zeros((len(p[1]), 2))
    dress(M, start, look)
    for p, q in zip(M.parts[start:], c): p[4][:, 2:5] = q


# ------------------------------------------------------------------ barbecue
def skewer(kind, seed):
    """Bamboo stick with five pieces of marinated pork that touch each other: charred ridges, glossy marinade, a little fat. The tip of the meat is at the origin, the stick runs along +y."""
    M = Model(); rng = np.random.default_rng(seed); base, dark, fat = dict(raw=("#a8432c", "#7a2a1c", "#d9a08a"), done=("#8a3a16", "#2a0f08", "#c07a3a"), char=("#5f2410", "#160806", "#9a5426"))[kind]; tube(M, "wood", "#c9a469", [(0, 0.004, 0.0), (rng.normal(0, 0.002), 0.235, 0.0)], 0.0019, 6); y = 0.010
    for j in range(5):
        l, a, b = rng.uniform(0.017, 0.020), rng.uniform(0.0165, 0.0205), rng.uniform(0.0085, 0.0115); n, m = 14, 9; i = M.mark(); u = np.arange(n) * TAU / n; k = rng.uniform(0, TAU, 4); tw = rng.normal(0, 14); R = []
        for q in np.linspace(-1, 1, m):
            e = (1 - abs(q) ** 5) ** 0.42 if abs(q) < 1 else 0.30; w = 1 + 0.10 * np.sin(2 * u + k[0] + q * 2) + 0.07 * np.sin(3 * u + k[1] - q * 3) + 0.05 * np.sin(5 * u + k[2] + q * 5); R.append(np.stack([a * e * w * np.sign(np.cos(u)) * np.abs(np.cos(u)) ** 0.8, np.full(n, q * l), b * e * w * np.sign(np.sin(u)) * np.abs(np.sin(u)) ** 0.85 + 0.0015 * np.sin(q * 3 + k[3])], 1))
        M.loft("x", R); p = M.parts[-1]
        def tone(P, k=k, a=a, b=b): g = 0.5 + 0.5 * np.sin(P[:, 1] * 520 + k[0]) * np.sin(P[:, 0] * 380 + k[1]); edge = np.clip(np.hypot(P[:, 0] / a, P[:, 2] / b) - 0.75, 0, 1) * 1.2; f = np.exp(-(((P[:, 0] - a * 0.35 * np.sin(k[2])) / 0.004) ** 2)) * 0.5; return np.clip(mix(base, dark, 0.65 * g * edge + 0.35 * edge) * (1 - f)[:, None] + rgb(fat) * f[:, None], 0, 1)
        dress(M, i, "meat", tone, seed=seed * 9 + j); M.move(i, turn("y", tw) @ turn("z", rng.normal(0, 6)), (rng.normal(0, 0.0015), y + l, 0)); y += l * 1.78
    return M


def grill():
    """Charcoal grill of welded sheet: trough with a folded rim, round end plates, vent slots, grate rods, ash and coals, chimney. It is 1.5 m long along x; the middle of its trough is the origin."""
    M = Model(); L_ = 0.75; soot = lambda P: mix("#3a3938", "#141313", 0.5 + 0.9 * (P[:, 2] - 0.86) / 0.2) * (0.85 + 0.15 * np.sin(P[:, 0] * 9))[:, None]; c = dusty("#2a2a2b", 0, 0.3, "#7a7062", 0.4); outer = [(-0.262, 0.985), (-0.268, 0.905), (-0.232, 0.828), (-0.16, 0.800), (0.16, 0.800), (0.232, 0.828), (0.268, 0.905), (0.262, 0.985)]; O = bspline(outer, 18); I = O * (0.965, 1) + (0, 0.004); ends = (-L_, -0.4, 0, 0.4, L_)
    i = M.mark(); M.loft("x", [[(x, y, z) for y, z in O] for x in ends], caps=False, closed=False); dress(M, i, "metal", soot); [flip_out(p, (0, 0, 0.93)) for p in M.parts[i:]]; i = M.mark(); M.loft("x", [[(x, y, z) for y, z in I] for x in ends], caps=False, closed=False); dress(M, i, "char", "#4a4643"); [flip_out(p, (0, 0, 0.93), -1) for p in M.parts[i:]]
    for s in (-1, 1): tube(M, "metal", soot, [(-L_ - 0.004, 0.266 * s, 0.990), (L_ + 0.004, 0.266 * s, 0.990)], 0.0095, 8)
    for s in (-1, 1): i = M.mark(); M.lathe("x", [(0, 0.006), (0.283, 0.006), (0.288, 0.004), (0.290, 0.0), (0.288, -0.004), (0.283, -0.006), (0, -0.006)], (0, 0, 0), (1, 0, 0), 32); dress(M, i, "metal", soot); M.move(i, None, (s * (L_ + 0.007), 0, 1.04))
    for s in (-1, 1): [box(M, "char", "#0c0b0b", (x - 0.045, 0.2585 * s - 0.006, 0.868), (x + 0.045, 0.2585 * s + 0.0088, 0.878), 0.0) for x in np.linspace(-0.55, 0.55, 6)]
    rods = lambda P: mix("#6a6460", "#2a2422", 0.5 + 0.5 * np.sin(P[:, 1] * 40 + P[:, 0] * 23)); [tube(M, "metal", rods, [(x, -0.268, 0.990), (x, 0.268, 0.990)], 0.0036, 6) for x in np.linspace(-0.70, 0.70, 36)]; [tube(M, "metal", rods, [(-0.72, y, 0.9835), (0.72, y, 0.9835)], 0.0042, 6) for y in (-0.17, 0.17)]
    i = M.mark(); rng = np.random.default_rng(3); T.heap(M, "t_food", lambda P, s: T.blend("#8f8a83", "#cbc7bf", s), 1.0, 0.012, 0.010, 3, 0.912, 44, 12, lambda t: (1 - t**6) ** 0.5, sx=0.72, sy=0.225); food(M, i, "char")
    for _ in range(170):
        x, y, r = rng.uniform(-0.70, 0.70), rng.normal(0, 0.09), rng.uniform(0.012, 0.026); y = np.clip(y, -0.20, 0.20); i = M.mark(); M.box("x", (-r, -r * 0.7, -r * 0.6), (r, r * 0.7, r * 0.6), r * 0.25); hot = rng.random(); dress(M, i, "char", "#d8501c" if hot < 0.10 else "#a39d95" if hot < 0.45 else "#2c2927"); M.move(i, turn("z", rng.uniform(0, 180)) @ turn("x", rng.uniform(-40, 40)), (x, y, 0.922 + rng.uniform(0, 0.022)))
    box(M, "metal", soot, (-L_ - 0.10, -0.04, 1.12), (-L_ - 0.02, 0.04, 1.42), 0.004); box(M, "metal", soot, (-L_ - 0.112, -0.052, 1.415), (-L_ - 0.008, 0.052, 1.428), 0.003); [box(M, "metal", c, (x - 0.018, y - 0.018, 0.0), (x + 0.018, y + 0.018, 0.815), 0.003) for x in (-0.67, 0.67) for y in (-0.2, 0.2)]; return M


def flip_out(p, mid, s=1):
    """Lets a sheet face away from the line through `mid` along x (or towards it)."""
    d = p[1] - np.array(mid); d[:, 0] = 0; c = np.cross(p[1][p[2][:, 1]] - p[1][p[2][:, 0]], p[1][p[2][:, 2]] - p[1][p[2][:, 0]]); bad = (c * d[p[2]].mean(1)).sum(1) * s < 0; p[2][bad] = p[2][bad][:, ::-1]; b = (p[3] * d).sum(1) * s < 0; p[3][b] *= -1


def tray(w, d, h=0.05, seed=0, colour="#c6c8c8", smear=True):
    """Pressed steel tray with a rolled rim and a film of marinade."""
    M = Model(); a, b = w / 2, d / 2; r = rounded; i = M.mark(); M.loft("x", [r(a - 0.020, b - 0.020, 0.030, 0.0), r(a - 0.012, b - 0.012, 0.032, 0.006), r(a - 0.006, b - 0.006, 0.034, h - 0.006), r(a + 0.004, b + 0.004, 0.036, h - 0.003), r(a + 0.006, b + 0.006, 0.036, h), r(a + 0.002, b + 0.002, 0.036, h + 0.002), r(a - 0.008, b - 0.008, 0.033, h - 0.001), r(a - 0.015, b - 0.015, 0.032, 0.010), r(a - 0.024, b - 0.024, 0.030, 0.0045), r(a * 0.3, b * 0.3, 0.03, 0.0045)]); dress(M, i, "steel", lambda P: mix(colour, "#7a4a2a", 0.55 * np.clip((0.014 - P[:, 2]) / 0.01, 0, 1) * smear), seed=seed); return M


def chafer(kind, seed):
    """Serving tray over its burner stand, filled with food, and a spoon. Its rim is 0.05 m above the origin."""
    M = tray(0.55, 0.42, 0.055, seed, smear=False); i = M.mark(); n = 34
    def fill(col, H, rough, look, z=0.022, fine=1.0):
        """The food itself: heaped in the middle, down at the rounded corners of the tray."""
        rng = np.random.default_rng(seed); a, b = (44, 34) if fine == 1 else (70, 54); U, W = np.meshgrid(np.linspace(-1, 1, a), np.linspace(-1, 1, b), indexing="ij"); u, w = U.ravel(), W.ravel(); k, f = rng.uniform(30, 160, (9, 2)) * fine * rng.choice((-1, 1), (9, 2)), rng.random(9) * TAU; x, y = u * 0.252 * (1 - 0.02 * w**6), w * 0.187 * (1 - 0.03 * u**6); g = sum(np.sin(k[j, 0] * x + k[j, 1] * y + f[j]) for j in range(9)) / 5 + rng.normal(0, 0.45, len(u)); e = np.clip((1 - np.maximum(np.abs(u), np.abs(w)) ** 4), 0, 1)
        P = np.stack([x, y, z + H * e**0.6 * (0.80 + 0.25 * np.sin(x * 11 + f[0]) * np.cos(y * 15 + f[1])) + rough * g * np.clip(e * 4, 0, 1)], 1); F = grid_faces(a, b); n = smooth_normals(P, F); i = M.mark(); F, n = (F, n) if n[:, 2].mean() > 0 else (F[:, ::-1], -n); M.add("x", P, F, n); t = np.clip(0.5 + 0.4 * g, 0, 1); dress(M, i, look, (lambda P_: T.blend(col[0], col[1], t)))
    if kind == "noodle":
        fill(("#94621f", "#cf9c48"), 0.030, 0.004, "glaze"); i = M.mark(); rng = np.random.default_rng(seed)
        for j in range(230): c, a0, R = np.array((rng.uniform(-0.21, 0.21), rng.uniform(-0.15, 0.15))), rng.random() * TAU, rng.uniform(0.03, 0.06); a = a0 + np.linspace(0, rng.uniform(2, 4.5), 6); q = np.stack([c[0] + R * np.cos(a), c[1] + R * 0.8 * np.sin(a)], 1); d = np.maximum(np.abs(q[:, 0]) / 0.245, np.abs(q[:, 1]) / 0.182); T.rod(M, "t_glaze", ("#d9a94e", "#c48f38", "#e6c078")[j % 3], bspline(np.column_stack([q, 0.026 + 0.034 * (1 - np.clip(d, 0, 0.99) ** 5) ** 0.6 + rng.uniform(0.002, 0.012, 6)]), 9), 0.0021, 3, False)
        food(M, i, "glaze"); i = M.mark(); scatter(M, seed, (("#4f8a2c", (0.012, 0.007, 0.0015)), ("#d8702a", (0.016, 0.0025, 0.002)), ("#7a3418", (0.013, 0.010, 0.004)), ("#e8e2c8", (0.014, 0.008, 0.002))), 130, 0.058); food(M, i, "glaze")
    elif kind == "rice": fill(("#cfc9b6", "#fcf9f0"), 0.042, 0.0030, "ice", fine=2.6)
    elif kind == "meat": fill(("#34130a", "#6b3214"), 0.022, 0.003, "glaze"); i = M.mark(); scatter(M, seed, (("#7a3414", (0.020, 0.016, 0.011)), ("#93481f", (0.018, 0.015, 0.010)), ("#5a220d", (0.021, 0.014, 0.012)), ("#c79a5a", (0.014, 0.013, 0.010)), ("#3f6a26", (0.012, 0.005, 0.002))), 190, 0.050, 0.45); food(M, i, "meat")
    else: fill(("#3a4a1c", "#66782c"), 0.022, 0.004, "glaze"); i = M.mark(); scatter(M, seed, (("#5f8f2f", (0.022, 0.008, 0.004)), ("#7fae48", (0.016, 0.013, 0.003)), ("#d97a2b", (0.011, 0.010, 0.003)), ("#e7e3c6", (0.014, 0.010, 0.003)), ("#3d6b22", (0.024, 0.010, 0.002))), 260, 0.050); food(M, i, "glaze")
    i = M.mark(); T.fork(M, (0.05, 0.06, 0.075), 205, 30, "t_steel", "#d2d5d6", spoon=True, L=0.30); food(M, i, "steel")
    for x in (-0.245, 0.245): tube(M, "metal", "#2b2b2c", bent([(x, -0.18, -0.15), (x, -0.18, 0.012), (x, 0.18, 0.012), (x, 0.18, -0.15)], 0.02, 3), 0.0055, 7)
    for y in (-0.18, 0.18): tube(M, "metal", "#2b2b2c", [(-0.245, y, -0.09), (0.245, y, -0.09)], 0.0045, 6)
    spin(M, "steel", "#aeb1b2", [(0, -0.148), (0.040, -0.148), (0.042, -0.145), (0.042, -0.110), (0.030, -0.106), (0.0, -0.106)], 18); return M


def scatter(M, seed, kinds, n, z, tumble=0.25):
    """Cut pieces on the food of a serving tray."""
    rng = np.random.default_rng(seed + 50)
    for j in range(n): c, s = kinds[int(rng.integers(len(kinds)))]; s = np.array(s) * rng.uniform(0.8, 1.2); x, y = rng.uniform(-0.225, 0.225), rng.uniform(-0.165, 0.165); d = max(abs(x) / 0.245, abs(y) / 0.182); i = M.mark(); M.box("x", -s, s, min(s) * 0.8); T.tint(M, i, c); M.move(i, turn("z", rng.uniform(0, 360)) @ turn("x", rng.normal(0, 60 * tumble)) @ turn("y", rng.normal(0, 60 * tumble)), (x, y, z - 0.026 * d**4 + rng.uniform(-0.003, 0.004)))


# ------------------------------------------------------------------ stock of the stalls
def carton(seed=0, w=0.17, d=0.20, h=0.19):
    """Cardboard box with flaps, tape and a print that has no words."""
    M = Model(); rng = np.random.default_rng(seed); a, b = w / 2, d / 2; box(M, "carton", "#b98d5a", (-a, -b, 0), (a, b, h), 0.003, seed); quad(M, "carton_p", "#ffffff", [(-a * 0.96, -b - 0.0008, h * 0.12), (a * 0.96, -b - 0.0008, h * 0.12), (a * 0.96, -b - 0.0008, h * 0.86), (-a * 0.96, -b - 0.0008, h * 0.86)])
    for s in (-1, 1): box(M, "carton", "#ad8250", (-a + 0.001, s * b * 0.5 - b * 0.485, h), (a - 0.001, s * b * 0.5 + b * 0.485, h + 0.003), 0.001, seed)
    box(M, "gloss", "#c9a878", (-0.022, -b - 0.0014, h * 0.62), (0.022, b + 0.001, h + 0.0040), 0.0008); return M


def packs(label, n=3, w=0.105, h=0.155, t=0.045, seed=0):
    """Printed boxes that stand one behind the other."""
    M = Model(); rng = np.random.default_rng(seed)
    for j in range(n):
        i = M.mark(); box(M, "paper", {"pack_a": "#b5322a", "pack_b": "#d9d2bf", "pack_c": "#2a5690", "pack_d": "#d97f2a"}[label], (-w / 2, -t / 2, 0), (w / 2, t / 2, h), 0.0015); e = 0.0009; quad(M, label, "#ffffff", [(-w / 2, -t / 2 - e, 0.001), (w / 2, -t / 2 - e, 0.001), (w / 2, -t / 2 - e, h - 0.001), (-w / 2, -t / 2 - e, h - 0.001)]); M.move(i, turn("z", rng.normal(0, 4)), (rng.normal(0, 0.005), -0.055 + j * (t + 0.007), 0))
    return M


def snack(label, seed=0, w=0.125, h=0.170):
    """Pillow bag with crimped ends, creased film."""
    M = Model(); rng = np.random.default_rng(seed); k = rng.uniform(0, TAU, 6); u, v = np.linspace(-1, 1, 11), np.r_[-1, -0.90, np.linspace(-0.76, 0.76, 9), 0.90, 1]; U, W = np.meshgrid(u, v, indexing="ij"); U, W = U.ravel(), W.ravel()
    for s in (-1, 1):
        q = np.clip((1 - np.abs(U) ** 3) * (1 - (np.abs(W) / 0.92) ** 4), 0, 1) ** 0.6; d = 0.026 * q + 0.0022 * np.sin(U * 9 + k[0] + W * 3) * np.clip(np.abs(W) * 1.5 - 0.3, 0, 1) * q + 0.0012 * np.sin(W * 14 + k[1]) * np.abs(U) * q; x = U * w / 2 * (1 - 0.07 * q * np.abs(U)) ; P = np.stack([x, s * (d + 0.0004), (W + 1) * h / 2], 1); F = grid_faces(11, 13); f = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); F = np.where((f[:, 1] * s < 0)[:, None], F[:, ::-1], F); i = M.mark(); M.add("x", P, F, None, np.stack([(U * -s + 1) / 2 if s > 0 else (U + 1) / 2, (W + 1) / 2], 1)); dress(M, i, label, "#ffffff", uv=True)
    return M


def snacks(a, b, n=4, seed=0):
    """Bags that lean on each other."""
    M = Model(); rng = np.random.default_rng(seed)
    for j in range(n): i = M.mark(); M.merge(snack((a, b)[j % 2 if seed % 2 else 0], seed + j)); M.move(i, turn("z", rng.normal(0, 6)) @ turn("x", -9 + rng.normal(0, 3)), (rng.normal(0, 0.006), -0.080 + j * 0.048, 0.002))
    return M


def cans(label, seed=0):
    """Two layers of tins, one with a lid ring that catches the light."""
    M = Model(); r, h = 0.0335, 0.080; rng = np.random.default_rng(seed)
    for x, y, z in [(a, b, 0) for a in (-0.036, 0.036) for b in (-0.071, 0.0, 0.071)] + [(a, b, h + 0.001) for a, b in ((-0.035, -0.071), (0.036, -0.069), (-0.034, 0.002))]: spin(M, "steel", "#c9ccce", [(0, 0.002), (r - 0.002, 0.002), (r - 0.001, 0.0), (r + 0.0008, 0.0015), (r - 0.0004, 0.004), (r - 0.0004, h - 0.004), (r + 0.0008, h - 0.0015), (r - 0.0012, h), (r - 0.0022, h - 0.003), (0, h - 0.003)], 16, (x, y, z)); wrap(M, label, r + 0.0001, 0.0045, h - 0.0045, (x, y, z), 16, rng.uniform(-0.9, 0.9))
    return M


def jar(colour, lid="#b3261f", r=0.045, h=0.14, fill=0.8, chunk=None, seed=0, label=None):
    """Clear jar with a ribbed screw lid."""
    M = Model(); q = [(0, 0.004), (r * 0.90, 0.004), (r * 0.955, 0.010), (r * 0.955, h * 0.78 * fill), (0, h * 0.78 * fill)]; spin(M, "glaze", colour, q, 18)
    if chunk: i = M.mark(); T.heap(M, "t_food", chunk, r * 0.94, 0.010, 0.004, seed, h * 0.78 * fill - 0.003, 18, 6); food(M, i, "glaze")
    spin(M, "gloss", "#f3f7f7", [(0, 0.001), (r * 0.92, 0.0), (r, 0.006), (r, h * 0.76), (r * 0.80, h * 0.86), (r * 0.80, h * 0.90)], 20, alpha=0.14); n = 24; z = (h * 0.865, h * 0.985); spin(M, "scuff", lid, [(r * 0.86, z[0]), (r * 0.875, z[0] + 0.002), (r * 0.875, z[1] - 0.003), (r * 0.82, z[1]), (r * 0.76, z[1] - 0.002), (0, z[1] - 0.002)], n)
    if label: wrap(M, label, r + 0.0006, h * 0.20, h * 0.58, seg=18, share=0.7)
    return M


def jars(seed=0):
    M = Model(); a, b = ((("#b5622a", "#d98a42"), ("#e3d6b0", "#f3ead0")), (("#8f1f3a", "#b8344e"), ("#5f7a2a", "#8aa045")))[seed % 2]
    for x, (c, k) in ((-0.050, a), (0.050, b)): i = M.mark(); M.merge(jar(c, ("#b3261f", "#e8e4d8")[seed % 2], 0.044, 0.150, 0.86, k, seed)); M.move(i, None, (x, 0.005 * seed, 0))
    return M


def sauces(seed=0):
    M = Model(); [M.merge(m, turn("z", 9 * j * (-1) ** j), (-0.062 + j * 0.062, 0.006 * (j % 2), 0)) for j, m in enumerate((squeeze("#b5241c"), soy(), squeeze("#dca428", seed=1)) if not seed else (soy(), soy(), squeeze("#b5241c", seed=1)))]; return M


def cup_stack(n=9, seed=0, clear=False):
    """Nested cups, rims up in a slightly crooked pile, upside down as they come from the sleeve."""
    M = Model(); rng = np.random.default_rng(seed)
    for j in range(n):
        o = (rng.normal(0, 0.0008), rng.normal(0, 0.0008), j * 0.0155); last = j == n - 1; p = [(0.0455, 0.0), (0.0468, 0.0012), (0.0455, 0.0035), (0.0440, 0.0040), (0.0425, 0.0150)] + ([(0.0310, 0.108), (0.0300, 0.110), (0.029, 0.107), (0, 0.107)] if last else [(0.0424, 0.0160)])
        if clear: spin(M, "gloss", "#e9f1f2", p, 18, o, alpha=0.42)
        else:
            spin(M, "paper", "#efece2", p, 18, o)
            if last: wrap(M, "lab_cup", 0.0427, 0.018, 0.100, o, 18, 0.3, r1=0.0322)
    return M


def bowl_stack(n=8, seed=0):
    M = Model(); rng = np.random.default_rng(seed); [spin(M, "paper", ("#efece2", "#e6d9bf")[seed % 2], [(0.046, 0.0), (0.050, 0.002), (0.066, 0.040), (0.070, 0.0415), (0.070, 0.0440), (0.0655, 0.0435)] + ([(0.049, 0.006), (0, 0.006)] if j == n - 1 else []), 22, (rng.normal(0, 0.001), rng.normal(0, 0.001), 0.0125 * j)) for j in range(n)]; return M


def warmer(seed=0):
    """Steel food warmer with a curved glass front, two shelves with bread and fried things, a lamp housing, knobs. 0.5 x 0.38 m."""
    M = Model(); c = "#bfc2c3"; box(M, "steel", c, (-0.25, -0.19, 0.0), (0.25, 0.19, 0.075), 0.005); box(M, "steel", c, (-0.25, -0.17, 0.335), (0.25, 0.19, 0.365), 0.006); box(M, "steel", "#a5a8a9", (-0.248, 0.178, 0.07), (0.248, 0.188, 0.34), 0.0); box(M, "steel", "#aeb1b2", (-0.235, -0.13, 0.205), (0.235, 0.175, 0.211), 0.002)
    for x in (-0.244, 0.244):
        for y in (-0.168, 0.180): box(M, "steel", c, (x - 0.005, y - 0.005, 0.07), (x + 0.005, y + 0.005, 0.338), 0.001)
        i = M.mark(); M.flat("x", [[(x, -0.165, 0.075), (x, 0.178, 0.075), (x, 0.178, 0.335), (x, -0.165, 0.335)]]); M.flat("x", [[(x, -0.165, 0.335), (x, 0.178, 0.335), (x, 0.178, 0.075), (x, -0.165, 0.075)]]); dress(M, i, "gloss", "#eaf2f3", alpha=0.14)
    f = bspline([(-0.182, 0.075), (-0.186, 0.17), (-0.182, 0.28), (-0.168, 0.336)], 8); i = M.mark(); M.loft("x", [[(x, y, z) for y, z in f] for x in (-0.246, 0.246)], caps=False, closed=False); dress(M, i, "gloss", "#eaf2f3", alpha=0.16); p = M.parts[-1]; p[2] = p[2] if (p[3][:, 1].mean() < 0) else p[2][:, ::-1]; p[3] = p[3] if p[3][:, 1].mean() < 0 else -p[3]
    for x in (-0.12, 0.12): i = M.mark(); M.lathe("x", [(0.017, 0), (0.016, 0.014), (0, 0.015)], (0, 0, 0), (0, -1, 0), 14); dress(M, i, "scuff", "#1c1c1e"); M.move(i, None, (x, -0.190, 0.038))
    box(M, "gloss", "#c23a22", (-0.012, -0.1925, 0.030), (0.012, -0.189, 0.046), 0.001); rng = np.random.default_rng(seed)
    for z, kinds in ((0.078, (("#b9702c", "#e0a656"), ("#c98a3e", "#ecc07a"))), (0.212, (("#a5521f", "#cf8038"), ("#c07a34", "#e6b063")))):
        for x in np.linspace(-0.195, 0.195, 6):
            for y in (-0.085, 0.0, 0.09): a, b = kinds[int(rng.integers(2))]; i = M.mark(); s = rng.uniform(0.9, 1.1); T.heap(M, "t_food", lambda P, g, a=a, b=b: T.blend(a, b, g + (P[:, 2] - z) * 12), 0.033 * s, 0.034 * s, 0.0015, int(rng.integers(99)), z, 14, 6, lambda t: (1 - t**2.6) ** 0.55, (x + rng.normal(0, 0.004), y + rng.normal(0, 0.004)), 1.0, rng.uniform(1.0, 1.25)); food(M, i, "glaze")
    return M


def cooker():
    """Large rice cooker: brushed body, black base, lid with a handle, switch."""
    M = Model(); spin(M, "scuff", "#1d1d1f", [(0, 0), (0.128, 0), (0.136, 0.006), (0.138, 0.034), (0.134, 0.040)], 30); spin(M, "steel", "#c9cbcb", [(0.134, 0.040), (0.140, 0.046), (0.142, 0.120), (0.140, 0.190), (0.143, 0.196), (0.143, 0.204), (0.136, 0.208)], 30); spin(M, "steel", "#d6d8d8", [(0.140, 0.206), (0.141, 0.212), (0.125, 0.228), (0.070, 0.243), (0, 0.247)], 30); spin(M, "scuff", "#1d1d1f", [(0.012, 0.244), (0.010, 0.256), (0.022, 0.262), (0.023, 0.274), (0.014, 0.280), (0, 0.281)], 16)
    for s in (-1, 1): box(M, "scuff", "#1d1d1f", (s * 0.158 - 0.022, -0.045, 0.150), (s * 0.158 + 0.022, 0.045, 0.168), 0.006)
    box(M, "scuff", "#262628", (-0.032, -0.150, 0.012), (0.032, -0.132, 0.066), 0.005); box(M, "gloss", "#c9552a", (-0.010, -0.153, 0.044), (0.010, -0.149, 0.052), 0.001); box(M, "scuff", "#e6e4dc", (-0.012, -0.158, 0.022), (0.012, -0.149, 0.034), 0.002); return M


def pot(kind="stew"):
    """Aluminium pot with two loop handles, filled."""
    M = Model(); spin(M, "steel", "#b4b6b6", [(0, 0.0), (0.088, 0.0), (0.098, 0.008), (0.101, 0.100), (0.106, 0.104), (0.107, 0.108), (0.103, 0.110), (0.0975, 0.104), (0.0965, 0.070)], 28); i = M.mark(); T.heap(M, "t_food", (lambda P, s: T.blend("#8a4a1a", "#c98a3c", s)) if kind == "stew" else (lambda P, s: T.blend("#a8752c", "#e0b566", s)), 0.0968, 0.014, 0.004, 4, 0.082, 24, 9); food(M, i, "glaze"); i = M.mark(); T.bits(M, 5, 0.080, 0.086, 0.012, (("#4f8a2c", (0.006, 0.004, 0.0013)), ("#7a3414", (0.013, 0.010, 0.006)), ("#d8702a", (0.009, 0.007, 0.004))), 24); food(M, i, "glaze")
    for s in (-1, 1): tube(M, "steel", "#9fa2a2", bent([(0.100 * s, -0.032, 0.085), (0.128 * s, -0.030, 0.090), (0.128 * s, 0.030, 0.090), (0.100 * s, 0.032, 0.085)], 0.02, 4), 0.0045, 7)
    return M


# ------------------------------------------------------------------ coffee stall
def syrup(tone, seed=0):
    """Glass syrup bottle with a pump."""
    M = Model(); spin(M, "gloss", tone, [(0, 0.001), (0.028, 0.001), (0.031, 0.005), (0.031, 0.150), (0.026, 0.172), (0.0135, 0.196), (0.0130, 0.218), (0.0150, 0.219), (0.0150, 0.224), (0, 0.225)], 18); wrap(M, "syrup", 0.0314, 0.030, 0.128, seg=18, share=0.8, front=0.2 * (seed % 3 - 1)); spin(M, "scuff", "#e9e7df", [(0.0165, 0.214), (0.0170, 0.216), (0.0170, 0.232), (0.0090, 0.238), (0.0045, 0.240), (0.0045, 0.262), (0.0100, 0.264), (0.0105, 0.274), (0.008, 0.277), (0, 0.277)], 14); tube(M, "scuff", "#e9e7df", [(0, 0, 0.270), (0, -0.030, 0.271), (0, -0.046, 0.262)], (0.0052, 0.0042, 0.0032), 7); return M


def toiletry(tone, label, lid="#1c1c1e", tall=0.19):
    """Shampoo bottle with rounded shoulders and a pump or a flip lid."""
    M = Model(); k = tall / 0.19; spin(M, "gloss", tone, [(0, 0.001), (0.026, 0.001), (0.029, 0.005), (0.0295, 0.100 * k), (0.028, 0.125 * k), (0.020, 0.142 * k), (0.0125, 0.147 * k), (0.0125, 0.152 * k), (0, 0.152 * k)], 18); wrap(M, label, 0.0298, 0.026 * k, 0.092 * k, seg=18, share=0.75); spin(M, "scuff", lid, [(0.0145, 0.148 * k), (0.0148, 0.149 * k), (0.0148, 0.163 * k), (0.006, 0.166 * k), (0.004, 0.168 * k), (0.004, 0.182 * k), (0.010, 0.183 * k), (0.010, 0.189 * k), (0, 0.190 * k)], 14); tube(M, "scuff", lid, [(0, 0, 0.186 * k), (0, -0.024, 0.186 * k), (0, -0.034, 0.181 * k)], 0.0036, 6); return M


def airpot():
    """Tall insulated dispenser with a collar, top lever and tap."""
    M = Model(); d = "#212124"; spin(M, "scuff", d, [(0, 0), (0.122, 0), (0.140, 0.012), (0.150, 0.030), (0.158, 0.10), (0.164, 0.44), (0.166, 0.50)], 36); spin(M, "steel", "#c2c5c6", [(0.1665, 0.498), (0.170, 0.502), (0.170, 0.523), (0.1665, 0.527)], 36); spin(M, "scuff", d, [(0.166, 0.526), (0.163, 0.565), (0.150, 0.630), (0.130, 0.682), (0.095, 0.712), (0.050, 0.735), (0, 0.742)], 36)
    box(M, "scuff", "#18181a", (-0.030, -0.15, 0.735), (0.030, 0.045, 0.765), 0.010, turned=turn("x", -14)); box(M, "scuff", "#18181a", (-0.035, -0.205, 0.10), (0.035, -0.150, 0.165), 0.010); spin(M, "steel", "#b9bcbd", [(0.012, 0.060), (0.013, 0.100)], 12, (0, -0.188, 0)); box(M, "gloss", "#b3261f", (-0.010, -0.226, 0.128), (0.010, -0.200, 0.150), 0.004); tube(M, "scuff", d, bent([(-0.155, 0.02, 0.56), (-0.185, 0.02, 0.66), (0.185, 0.02, 0.66), (0.155, 0.02, 0.56)], 0.05, 5), 0.0085, 8); return M


# ------------------------------------------------------------------ clothes shop
def shoe(tone, sole="#1c1b1b", kind="low", seed=0):
    """A pair of shoes, toes towards -y: rounded toe box, collar, tongue, laces, a sole with a welt."""
    M = Model(); n = 18; u = np.arange(n) * TAU / n; L_ = 0.27; top = lambda t: np.interp(t, (0, 0.10, 0.30, 0.45, 0.62, 0.80, 0.94, 1), (0.078, 0.088, 0.084, 0.080, 0.062, 0.046, 0.040, 0.022) if kind == "low" else (0.060, 0.062, 0.050, 0.044, 0.044, 0.042, 0.036, 0.020)); wide = lambda t: np.interp(t, (0, 0.06, 0.25, 0.45, 0.70, 0.88, 0.97, 1), (0.018, 0.029, 0.034, 0.033, 0.043, 0.040, 0.026, 0.010)); bend = lambda t: 0.007 * math.sin(t * math.pi); R, S = [], []
    ts = np.r_[0, 0.02, 0.06, 0.14, 0.25, 0.36, 0.47, 0.58, 0.69, 0.80, 0.89, 0.95, 0.985, 1]
    for t in ts:
        w, h, y = wide(t), top(t), (0.5 - t) * L_; s = np.sin(u); c = np.cos(u); f = np.clip(s, -0.15, 1); body = w * np.sign(c) * np.abs(c) ** 0.75 * np.where(s > 0, 1 - 0.55 * np.clip(s, 0, 1) ** 2 * (t < 0.6), 1); R.append(np.stack([body + bend(t), np.full(n, y), 0.022 + (h - 0.022) * np.where(s > 0, np.abs(s) ** 0.72, 0)], 1))
    i = M.mark(); M.loft("x", R); dress(M, i, "leather" if kind != "low" else "cloth", tone, seed=seed)
    def ring(k, z): return np.array([((wide(t) * k + 0.0) * s + bend(t), (0.5 - (t * 1.02 - 0.01)) * L_, z + 0.006 * max(0, t - 0.8) / 0.2) for s, q in ((1, ts), (-1, ts[::-1])) for t in q])
    i = M.mark(); M.loft("x", [ring(0.98, 0.0), ring(1.07, 0.003), ring(1.09, 0.020), ring(1.05, 0.0245), ring(0.98, 0.0250)]); dress(M, i, "rubber", sole)
    i = M.mark(); M.loft("x", [[(0.5 * a * w + 0.004, y, z) for a, w in zip(np.cos(u), [0.036] * n)] and np.stack([np.cos(u) * 0.019 * k + 0.003, 0.092 + np.sin(u) * 0.036 * k, np.full(n, z) + 0.004 * np.sin(u)], 1) for k, z in ((1.0, top(0.2) - 0.004), (0.92, top(0.2) + 0.0035), (0.80, top(0.2) + 0.002), (0.72, top(0.2) - 0.012))], caps=False); M.flat("x", [np.stack([np.cos(u) * 0.015 + 0.003, 0.092 + np.sin(u) * 0.028, np.full(n, top(0.2) - 0.008)], 1)]); dress(M, i, "cloth", "#17171a")
    if kind == "low":
        for j in range(4): t = 0.40 + 0.065 * j; y = (0.5 - t) * L_; z = top(t) + 0.0015; w = 0.016 - 0.001 * j; tube(M, "cloth", "#e6e3da" if tone != "#e4e1d8" else "#8a8a88", [(-w + bend(t), y, z - 0.006), (bend(t), y - 0.003, z + 0.001), (w + bend(t), y, z - 0.006)], 0.0019, 5, 6)
    out = Model(); out.merge(M, turn("z", 3), (0.055, 0, 0)); k = out.mark(); q = Model(); q.merge(M); out.parts += [[p[0], p[1] * (-1, 1, 1), p[2][:, ::-1], p[3] * (-1, 1, 1), p[4]] for p in M.parts]; out.move(k, turn("z", -4), (-0.055, 0.006, 0)); return out


def folded(tones, seed=0, w=0.25, d=0.29):
    """Stack of folded shirts: soft rolled front edges, sagging sides, no two alike."""
    M = Model(); rng = np.random.default_rng(seed); z = 0.0; n = 9
    for j, tone in enumerate(tones):
        h = rng.uniform(0.024, 0.031); a, b = w / 2 * rng.uniform(0.94, 1.02), d / 2 * rng.uniform(0.95, 1.01); k = rng.uniform(0, TAU, 4); N = 32; q = np.linspace(0, TAU, N, False); e = lambda c, p: np.sign(c) * np.abs(c) ** p; R = []
        for f, s in ((0.0, 0.97), (0.10, 1.0), (0.42, 1.005), (0.52, 0.985), (0.62, 1.005), (0.88, 0.995), (1.0, 0.96), (1.03, 0.80), (1.05, 0.4)): R.append(np.stack([a * s * e(np.cos(q), 0.30), b * s * e(np.sin(q), 0.30), z + h * f * (1 + 0.10 * np.sin(2 * q + k[0]) + 0.05 * np.sin(5 * q + k[1])) - 0.004 * np.abs(np.cos(q)) ** 3 * f], 1))
        i = M.mark(); M.loft("x", R); dress(M, i, tone if tone.startswith("p_") else "cloth", "#ffffff" if tone.startswith("p_") else tone, seed=seed + j); M.move(i, turn("z", rng.normal(0, 1.8)), (rng.normal(0, 0.004), rng.normal(0, 0.004), 0)); z += h * 0.97
    return M


def garment(tone, length=0.68, w=0.45, seed=0, sleeve=0.30):
    """Shirt on a hanger, seen under its rail: the rail runs along x, the shirt spans y. Sloping shoulders, neck opening, sleeves that hang down, folds that run from the shoulders. The rail is at height 0."""
    M = Model(); rng = np.random.default_rng(seed); k = rng.uniform(0, TAU, 6); n = 25; hs = np.r_[-0.058, -0.075, -0.10, -0.14, -0.20, -0.28, -0.36, -0.46, -0.56, -length + 0.03, -length]; look = tone if tone.startswith("p_") else "cloth"; col = "#ffffff" if tone.startswith("p_") else tone; u = np.linspace(-1, 1, n)
    half = lambda h: np.interp(-h, (0.058, 0.075, 0.10, 0.14, 0.20, 0.30, length), (0.055, 0.11, 0.165, 0.205, 0.215, 0.205, 0.225)) * w / 0.45
    for s in (-1, 1):
        P = []
        for h in hs: a = half(h); y = u * a; drop = np.clip((-h - 0.12) / 0.3, 0, 1); x = s * (0.010 + 0.017 * np.clip(1 - np.abs(u) ** 4, 0, 1) * (0.55 + 0.45 * drop)) + drop * (0.010 * np.sin(y * 34 + k[0]) + 0.006 * np.sin(y * 61 + k[1] - h * 3)) + 0.004 * np.sin(h * 13 + k[2]) * drop; x = np.where(np.abs(u) > 0.999, s * 0.002 + drop * (0.010 * np.sin(y * 34 + k[0]) + 0.006 * np.sin(y * 61 + k[1] - h * 3)), x); P.append(np.stack([x, y, np.full(n, h) - 0.010 * np.abs(u) ** 2 * (h > -0.12) + (0.012 * np.sin(y * 20 + k[3]) * 0.4 if h == -length else 0)], 1))
        P = np.array(P); F = grid_faces(len(hs), n); V_ = P.reshape(-1, 3); f = np.cross(V_[F[:, 1]] - V_[F[:, 0]], V_[F[:, 2]] - V_[F[:, 0]]); F = F if (f[:, 0] * s).sum() > 0 else F[:, ::-1]; i = M.mark(); M.add("x", V_, F); dress(M, i, look, col, seed=seed)
        i = M.mark(); a = half(-0.10); q = [np.array((0.0, s * a * 0.97, -0.105)), np.array((0.004, s * (a + 0.045), -0.19)), np.array((0.006, s * (a + 0.052), -0.105 - sleeve))]; M.tube("x", bspline(q, 6), np.interp(np.linspace(0, 1, 6), (0, 0.4, 1), (0.034, 0.048, 0.052)), 10, False, (0.42, 1.0) if True else None); dress(M, i, look, col, seed=seed + 1)
    tube(M, "steel", "#b9bcbe", bspline([(0, 0.0, -0.062), (0, 0.001, -0.030), (0, 0.016, -0.012), (0, 0.017, 0.006), (0, 0.0, 0.0165), (0, -0.014, 0.006)], 10), 0.0019, 5); tube(M, "scuff", "#2a2a2c", [(0, -0.035, -0.066), (0, 0, -0.056), (0, 0.035, -0.066)], 0.005, 6); return M


def handbag(tone, seed=0):
    """Structured handbag, 0.29 m wide: gusset, flap, piping, brass clasp, two stitched handles."""
    M = Model(); w, d, h = 0.145, 0.056, 0.20; r = rounded; i = M.mark(); M.loft("x", [r(w * 0.93, d * 0.94, 0.022, 0.0), r(w * 0.99, d * 1.04, 0.026, 0.010), r(w, d * 1.08, 0.028, h * 0.35), r(w * 0.96, d * 0.86, 0.026, h * 0.72), r(w * 0.90, d * 0.48, 0.016, h * 0.97), r(w * 0.88, d * 0.38, 0.012, h)]); dress(M, i, "leather", tone, seed=seed); dark = lambda P: np.tile(rgb(tone) * 0.62, (len(P), 1))
    f = lambda u, v: np.stack([u * w * (0.90 + 0.05 * v), -(d * (0.44 + 0.50 * v)) - 0.005, h * (0.985 - 0.40 * v) - 0.018 * (1 - u**2) * v], 1); sheet(M, "leather", tone, f, np.linspace(-1, 1, 11), np.linspace(0, 1, 7), 0.0035, seed=seed); box(M, "steel", "#b98f45", (-0.016, -d * 1.0 - 0.012, h * 0.515), (0.016, -d * 1.0 - 0.004, h * 0.60), 0.003)
    for y in (-0.018, 0.018): tube(M, "leather", dark, bspline([(-0.066, y * 1.4, h * 0.93), (-0.068, y, h * 1.22), (-0.035, y, h * 1.50), (0.035, y, h * 1.50), (0.068, y, h * 1.22), (0.066, y * 1.4, h * 0.93)], 16), 0.0055, 7); [box(M, "steel", "#b98f45", (x - 0.006, y * 1.4 - 0.007, h * 0.90), (x + 0.006, y * 1.4 + 0.007, h * 0.96), 0.002) for x in (-0.066, 0.066)]
    return M


def cap(tone, seed=0):
    """Baseball cap: six panels, button, curved visor."""
    M = Model(); q = np.linspace(0, TAU, 25)[:-1]; R = []
    for z, k in ((0.0, 1.0), (0.012, 1.005), (0.040, 0.985), (0.068, 0.88), (0.090, 0.66), (0.102, 0.36), (0.106, 0.08)): R.append(np.stack([0.088 * k * np.cos(q) * (1 - 0.012 * np.cos(6 * q) ** 8), 0.098 * k * np.sin(q) * (1 - 0.012 * np.cos(6 * q) ** 8), np.full(24, z)], 1))
    i = M.mark(); M.loft("x", R, caps=False); dress(M, i, "cloth", tone, seed=seed); spin(M, "cloth", tone, [(0.008, 0), (0.007, 0.004), (0, 0.005)], 8, (0, 0, 0.105)); sheet(M, "cloth", tone, lambda u, v: np.stack([u * (0.080 - 0.018 * v**2), -0.080 * np.sqrt(np.clip(1 - (0.92 * u) ** 2, 0, 1)) - 0.012 - v * 0.066 * np.sqrt(np.clip(1 - u**2 * 0.9, 0, 1)), 0.004 - 0.020 * u**2 - 0.006 * v], 1), np.linspace(-1, 1, 13), np.linspace(0, 1, 5), 0.004); return M


def sunhat(tone):
    """Straw hat with a wide brim and a band."""
    M = Model(); spin(M, "wood", tone, [(0.172, 0.004), (0.176, 0.006), (0.174, 0.010), (0.130, 0.008), (0.100, 0.014), (0.094, 0.030), (0.091, 0.075), (0.080, 0.100), (0.050, 0.111), (0, 0.109)], 32); spin(M, "cloth", "#3a2a22", [(0.0975, 0.017), (0.0955, 0.030), (0.0940, 0.044)], 32); return M


def ball(tone, r=0.045):
    M = Model(); q = np.linspace(-1, 1, 13); spin(M, "gloss", lambda P: np.where((np.abs(np.sin(np.arctan2(P[:, 1], P[:, 0]) * 1.5)) < 0.42)[:, None], rgb("#efece2"), rgb(tone)), [(r * math.sqrt(max(0, 1 - a * a)), r * (1 + a)) for a in np.sin(q * math.pi / 2)], 24, sharp=80); return M


def toybox(label, seed=0): M = Model(); w, d, h = 0.115, 0.075, 0.125; box(M, "paper", {"toybox": "#d8568f", "toybox2": "#2b78b4"}[label], (-w / 2, -d / 2, 0), (w / 2, d / 2, h), 0.0015); quad(M, label, "#ffffff", [(-w / 2, -d / 2 - 0.0008, 0), (w / 2, -d / 2 - 0.0008, 0), (w / 2, -d / 2 - 0.0008, h), (-w / 2, -d / 2 - 0.0008, h)]); return M


def plush(tone):
    """Small stuffed bear."""
    M = Model(); b = lambda at, r, sx=1.0, sz=1.0, c=tone: (spin(M, "cloth", c, [(r * math.sqrt(max(0, 1 - a * a)) * sx, r * a * sz) for a in np.sin(np.linspace(-1, 1, 9) * math.pi / 2)], 14, at, 80)); b((0, 0, 0.045), 0.042, 1, 1.05); b((0, -0.004, 0.112), 0.036); [b((s * 0.027, 0, 0.143), 0.013) for s in (-1, 1)]; [b((s * 0.030, -0.030, 0.016), 0.017) for s in (-1, 1)]; [b((s * 0.042, -0.012, 0.062), 0.014, 1, 1.5) for s in (-1, 1)]; b((0, -0.034, 0.104), 0.013, 1, 0.8, "#efe3cd"); [b((s * 0.012, -0.0355, 0.121), 0.0036, 1, 1, "#141414") for s in (-1, 1)]; b((0, -0.0475, 0.107), 0.0035, 1, 1, "#141414"); return M


SHIRTS = dict(black="#1d1e22", navy="#26314f", red="#a92b32", wine="#5d2230", white="#dedbd2", grey="#8d9093", green="#3d7356", sky="#a9c3d8", brown="#6d4c38", purple="#665086", pink="#c4687d", olive="#77764a", rose="p_rose", stripe="p_navy", plaid="p_plaid", denim="p_denim", floral="p_floral", batik="p_batik", dots="p_dots", tropic="p_tropic")
W_, S_, N_, G_ = "#dedbd2", "#a9c3d8", "#26314f", "#8d9093"
# name -> model, triangles from a few metres away, triangles in the distance (0: the same)
# ------------------------------------------------------------------ stalls
def drape(w, d, h, colour, seed=0, flare=0.03, folds=0.030, dust=0.30, n=176):
    """Table w x d, h high, under a cloth that hangs to the ground: flat top with soft waves, edges that roll over, folds that widen downwards, more cloth at the corners, dust at the hem. Its middle on the ground is the origin."""
    M = Model(); rng = np.random.default_rng(seed); hx, hy = w / 2, d / 2; per = 2 * (w + d); s = np.linspace(0, per, n, endpoint=False)
    # once round the table top, corners rounded, evenly along the edge
    k = 7; r = 0.022; c = np.concatenate([np.linspace(q, q + 1, k) * math.pi / 2 for q in range(4)]); sx, sy = np.repeat((1, -1, -1, 1), k), np.repeat((1, 1, -1, -1), k); P = np.stack([sx * (hx - r) + r * np.cos(c), sy * (hy - r) + r * np.sin(c)], 1); P = np.vstack([P, P[:1]]); L_ = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); per = L_[-1]; s = np.linspace(0, per, n, endpoint=False)
    E = np.stack([np.interp(s, L_, P[:, 0]), np.interp(s, L_, P[:, 1])], 1); N = np.stack([np.interp(s, L_, np.append(np.cos(c), 1)), np.interp(s, L_, np.append(np.sin(c), 0))], 1); N /= np.linalg.norm(N, axis=1)[:, None]
    corner = np.exp(-(np.minimum(np.abs(np.abs(E[:, 0]) - hx), 9) + np.abs(np.abs(E[:, 1]) - hy)) / 0.075); a = np.zeros(n)
    for j in range(5): f = max(2, round(per / rng.uniform(0.13, 0.42))); a += np.sin(s / per * TAU * f + rng.uniform(0, TAU)) * rng.uniform(0.5, 1) / 2.6
    a *= 0.55 + 0.45 * np.sin(s / per * TAU * 3 + seed); wide = np.sin(s / per * TAU * 7 + 1.3 * seed)
    def ring(z, t): out = flare * t + folds * t**0.8 * a + 0.055 * corner * t + 0.006 * wide * t; return np.column_stack([E + N * out[:, None], np.maximum(0.004, np.full(n, z) + (0.012 * wide + 0.006 * a) * (1 if t >= 1 else 0))])
    inner = lambda q: np.column_stack([E * (1 - q), h + 0.0012 * np.sin(E[:, 0] * 17 + seed) * np.cos(E[:, 1] * 23)]); i = M.mark()
    M.loft("x", [inner(0.985), inner(0.5), inner(0.03), *(np.column_stack([E + N * x, np.full(n, h - z)]) for x, z in ((0.002, 0.0015), (0.006, 0.006), (0.008, 0.016))), *(ring(h * (1 - t) - 0.016 * (1 - t) + 0.014 * t, t) for t in (0.10, 0.28, 0.5, 0.75, 1.0))], caps=False)
    p = M.parts[-1]; f = p[2]; g = np.cross(p[1][f[:, 1]] - p[1][f[:, 0]], p[1][f[:, 2]] - p[1][f[:, 0]]); f = f[np.linalg.norm(g, axis=1) > 1e-10]; nn = smooth_normals(p[1], f); p[3] = nn if (nn * (p[1] - (0, 0, h * 0.5))).sum() > 0 else -nn
    deep = lambda Q: dusty(colour, 0, 0.16, "#8d8272", dust)(Q); dress(M, i, "cloth", deep, seed=seed); u0, v0, u1, v1, metres = L.cell("cloth"); q = M.parts[-1]
    # the weave runs down the folds, it would be drawn out if it were laid on from above; every ring mirrors, so nothing jumps
    along = np.abs((np.tile(s, len(q[1]) // n) / 0.35) % 2 - 1); down = np.abs((q[1][:, 2] / 0.35) % 2 - 1); top = q[1][:, 2] > h - 0.004; along[top], down[top] = np.abs((q[1][top, 0] / 0.35) % 2 - 1), np.abs((q[1][top, 1] / 0.35) % 2 - 1); q[4][:, 0], q[4][:, 1] = u0 + (u1 - u0) * along, v0 + (v1 - v0) * down
    return M


def counter(tone, w, top="#efeee8", look="scuff", discs=(), steel=False, seed=0):
    """Counter of a food stall, 0.94 m high and 0.52 m deep, its front to the south: painted boards with narrow joints between thin posts, a kick board, a worktop with a rounded nose. `discs`: middles of the white rounds on the front."""
    M = Model(); a, d, f = w / 2, 0.26, "steel" if steel else look; c = dusty(tone, 0.05, 0.42, "#6f6455", 0.42); n = max(1, round(w / 0.80)); W = w / n
    for j in range(n): box(M, f, c, (-a + j * W + 0.002, -d, 0.095), (-a + (j + 1) * W - 0.002, -d + 0.018, 0.900), 0.0022, seed + j)
    for x in (-a, a - 0.018): box(M, f, c, (x, -d + 0.0185, 0.095), (x + 0.018, d, 0.900), 0.0015, seed + 9)
    box(M, f, c, (-a + 0.0185, d - 0.014, 0.42), (a - 0.0185, d, 0.900), 0.0015, seed + 5); box(M, "wood", "#7b6a55", (-a + 0.019, -d + 0.02, 0.40), (a - 0.019, d - 0.015, 0.418), 0.001); box(M, "scuff", "#2b2a29", (-a + 0.03, -d + 0.035, 0.0), (a - 0.03, -d + 0.05, 0.0945), 0.001)
    for x in np.linspace(-a + 0.03, a - 0.03, n + 1): box(M, "wood", "#6f604d", (x - 0.018, d - 0.055, 0.0), (x + 0.018, d - 0.0145, 0.3995), 0.002)
    worn = lambda P: rgb(top) * (1 - 0.10 * np.clip(np.sin(P[:, 0] * 5 + seed) * np.sin(P[:, 1] * 13 + 1), 0, 1) - 0.12 * (P[:, 2] < 0.915))[:, None]; box(M, "steel" if steel else "scuff", worn, (-a - 0.04, -d - 0.05, 0.900), (a + 0.04, d + 0.05, 0.940), 0.010, seed)
    if steel: box(M, "steel", worn, (-a - 0.04, d + 0.035, 0.9402), (a + 0.04, d + 0.05, 1.02), 0.004)
    for x in discs:
        i = M.mark(); M.lathe("x", [(0, 0.0032), (0.322, 0.0032), (0.3255, 0.0022), (0.3265, 0.0)], (0, 0, 0), (0, -1, 0), 72); [flip_front(p) for p in M.parts[i:]]; dress(M, i, "scuff", dusty("#efece4", -0.3, 0.05, "#9a8f7e", 0.35), seed=3); M.move(i, None, (x, -d, 0.485))
    return M


def flip_front(p):
    """Turns a flat thing so that it is seen from the south."""
    f = p[2]; c = np.cross(p[1][f[:, 1]] - p[1][f[:, 0]], p[1][f[:, 2]] - p[1][f[:, 0]]).sum(0)
    if c[1] > 0: p[2] = f[:, ::-1]
    if p[3][:, 1].sum() > 0: p[3] = -p[3]


def coffee_box():
    """White carton on the counter of the coffee stall, taped along its top and a little pressed in, with a white cap on it. 0.40 x 0.20 x 0.68 m."""
    M = Model(); g = lambda P: rgb("#f0eee7") * (1 - 0.05 * np.clip(np.sin(P[:, 2] * 7 + P[:, 0] * 5), 0, 1) - 0.10 * np.clip(0.05 - P[:, 2], 0, 0.05) * 20)[:, None]
    box(M, "paper", g, (-0.2, -0.1, 0.0), (0.2, 0.1, 0.68), 0.0022)
    box(M, "gloss", "#d9d2bf", (-0.199, -0.024, 0.6796), (0.199, 0.024, 0.6804), 0.0003); [box(M, "gloss", "#d9d2bf", (s * 0.2002 - 0.0004, -0.024, 0.60), (s * 0.2002 + 0.0004, 0.024, 0.6795), 0.0003) for s in (-1, 1)]; box(M, "paper", "#cfcabd", (-0.1985, -0.0012, 0.6803), (0.1985, 0.0012, 0.6808), 0.0002)
    c = cap("#ecebe6", 3); i = M.mark(); M.parts += c.parts; M.move(i, turn("z", -28), (-0.07, 0.0, 0.681)); return M


def pump_jug():
    """Tall amber glass jug with a brass pump: rounded shoulders, a collar, plunger and curved spout. 0.67 m high."""
    M = Model(); spin(M, "gloss", lambda P: mix("#3a1a08", "#8a4a1a", 0.35 + 0.5 * np.sin(P[:, 2] * 6 + 0.6) ** 2), [(0, 0.004), (0.036, 0.003), (0.043, 0.0), (0.046, 0.006), (0.0465, 0.03), (0.0455, 0.045), (0.0455, 0.375), (0.044, 0.398), (0.037, 0.420), (0.026, 0.436), (0.0215, 0.446), (0.0215, 0.462), (0, 0.463)], 28)
    wrap(M, "syrup", 0.0458, 0.13, 0.29, seg=26, share=0.62); b = "#b08a42"
    spin(M, "steel", b, [(0.0225, 0.452), (0.0265, 0.453), (0.0268, 0.476), (0.0255, 0.480), (0.014, 0.483), (0.0125, 0.500), (0.0085, 0.502), (0.0082, 0.575), (0.0125, 0.577), (0.0135, 0.592), (0.0125, 0.606), (0.0085, 0.608), (0.0070, 0.640), (0.020, 0.643), (0.027, 0.650), (0.0275, 0.660), (0.022, 0.667), (0, 0.669)], 20)
    tube(M, "steel", b, [(0.0, -0.006, 0.592), (0.030, -0.018, 0.597), (0.062, -0.030, 0.592), (0.080, -0.037, 0.572), (0.084, -0.0385, 0.552)], 0.0058, 9, 14); return M


def crockery():
    """White table of the second-hand shop, 1.00 x 0.52 m and 0.76 m high, with four piles of plates that do not match and a few cups."""
    M = Model(); w = "#efeee8"; c = lambda P: rgb(w) * (1 - 0.10 * np.clip(0.1 - P[:, 2], 0, 0.1) * 10)[:, None]; rng = np.random.default_rng(5); box(M, "scuff", w, (-0.5, -0.26, 0.722), (0.5, 0.26, 0.760), 0.004)
    for y in (-0.225, 0.225): box(M, "scuff", c, (-0.44, y - 0.009, 0.655), (0.44, y + 0.009, 0.7215), 0.0015)
    for x in (-0.465, 0.465): box(M, "scuff", c, (x - 0.009, -0.20, 0.655), (x + 0.009, 0.20, 0.7215), 0.0015); [box(M, "scuff", c, (x - 0.021, y - 0.021, 0.0), (x + 0.021, y + 0.021, 0.7218), 0.003) for y in (-0.225, 0.225)]
    for x, y, n, r, tone, rim in ((-0.34, -0.08, 6, 0.112, "#f2efe6", "#4f78a8"), (-0.06, -0.12, 4, 0.100, "#e9e4d6", "#a9493c"), (-0.08, 0.12, 7, 0.108, "#f4f3ef", ""), (0.28, -0.06, 5, 0.118, "#dfe6e4", "#5d8a72")):
        for j in range(n):
            q = (x + rng.normal(0, 0.0022), y + rng.normal(0, 0.0022), 0.7604 + j * 0.0078); f = r / 0.11; band = (lambda P, c0=tone, c1=rim, x=q[0], y=q[1], r=r: np.where((np.hypot(P[:, 0] - x, P[:, 1] - y) > r * 0.93)[:, None], rgb(c1), rgb(c0)) * 0.97) if rim else tone; i = M.mark()
            prof = [(0.058 * f, 0.003), (0.060 * f, 0.0), (0.063 * f, 0.003), (0.086 * f, 0.010), (0.108 * f, 0.0175), (0.110 * f, 0.0190), (0.1085 * f, 0.0200)]; inside = [(0.1025 * f, 0.0183), (0.084 * f, 0.0125), (0.068 * f, 0.0068), (0.050 * f, 0.0055), (0, 0.0055)]
            M.lathe("x", prof + inside if j == n - 1 else prof + inside[:1], q, (0, 0, 1), 30); p = M.parts[-1]; dress(M, i, "gloss", band)
    for x, y, t, turned_ in ((0.16, 0.12, "#f1eee6", 40), (-0.36, 0.14, "#8fb3cc", 200), (0.42, -0.12, "#d9a0a4", 110), (0.42, 0.10, "#f1eee6", -20)):
        spin(M, "gloss", t, [(0, 0.004), (0.022, 0.003), (0.024, 0.0), (0.027, 0.003), (0.0285, 0.012), (0.036, 0.034), (0.0405, 0.060), (0.0420, 0.0745), (0.0410, 0.0757), (0.0395, 0.0745), (0.0375, 0.058), (0.033, 0.034), (0.022, 0.011), (0, 0.009)], 24, (x, y, 0.7604)); a = math.radians(turned_); tube(M, "gloss", t, [(x + math.cos(a) * u, y + math.sin(a) * u, 0.7604 + z) for u, z in ((0.0385, 0.060), (0.054, 0.063), (0.064, 0.050), (0.058, 0.032), (0.035, 0.024))], 0.0036, 7, 12)
    return M


KINDS = dict(
    cloth_serving=(lambda: drape(2.60, 0.70, 0.78, "#1b1a1d", 3, folds=0.045, dust=0.12), 1500, 200), cloth_toys=(lambda: drape(2.30, 0.54, 0.80, "#4a78ae", 8, folds=0.050), 1500, 200), coffee_box=(coffee_box, 500, 0), pump_jug=(pump_jug, 600, 0), crockery=(crockery, 1800, 160),
    counter_red=(lambda: counter("#b9bdc0", 1.10, "#c6c9cb", steel=True, seed=1), 420, 60), counter_orange=(lambda: counter("#d9622b", 3.94, discs=(-0.8, 0.8), seed=2), 600, 80), counter_shelves=(lambda: counter("#e9e6dc", 2.44, seed=3), 420, 60), counter_dark=(lambda: counter("#e9e6dc", 2.08, seed=4), 420, 60),
    hall_chair=(lambda: hall_chair(1), 900, 130), hall_chair_b=(lambda: hall_chair(5, True), 900, 130), hall_table=(lambda: hall_table(1), 700, 90), yard_table_a=(lambda: yard_table("#cdb796", 0), 600, 80), yard_table_b=(lambda: yard_table("#d8d3c8", 1), 600, 80),
    armchair_white=(lambda: armchair(), 1300, 180), armchair_blue=(lambda: armchair("#24487c", seed=3), 1300, 180), somin_chair=(lambda: armchair("#f1f0ec", 0.440, 0.835, 5, 2, 0.10), 1300, 180), library_chair=(library_chair, 900, 150), cafe_chair=(cafe_chair, 700, 150),
    cooler_a=(lambda: cooler("#1d5089", "#22588f"), 900, 90), cooler_b=(lambda: cooler("#275f9c", "#2f6aa3", seed=4), 900, 90), cooler_small=(lambda: cooler("#2a6196", "#e3e3dc", 0.13, 0.14, 0.56, 2), 700, 60), drum_bin=(drum, 700, 90),
    squeeze_red=(lambda: squeeze("#b5241c"), 260, 0), squeeze_yellow=(lambda: squeeze("#dca428", seed=1), 260, 0), soy=(soy, 240, 0), water=(lambda: water(), 420, 0), water_green=(lambda: water(0.225, "#e9eae6", "lab_water2", 1, 0.45), 420, 0), juice=(lambda: water(0.235, "#d8622a", "lab_juice", 1, 0.8, "#d9871f"), 420, 0), cola=(lambda: water(0.235, "#a82a20", "lab_cola", 0, 0.75, "#1c0d08"), 420, 0), napkins=(napkins, 260, 0), clamshells=(lambda: clamshells(1, 1), 260, 0), clamshells_2=(lambda: clamshells(2, 2), 420, 0), clamshells_3=(lambda: clamshells(3, 3), 600, 0), halo=(lambda: paper_cup(4), 700, 0),
    **{f"skewer_{k}{j}": (lambda k=k, j=j: skewer(k, 11 * j + len(k)), 420, 0) for k in ("raw", "done", "char") for j in (0, 1)}, grill=(grill, 2600, 200), tray=(lambda: tray(0.60, 0.56, 0.052, 3), 220, 0),
    **{f"chafer_{k}": (lambda k=k: chafer(k, 21), 2400, 160) for k in ("noodle", "rice", "meat", "green")},
    carton=(lambda: carton(1), 90, 0), carton_b=(lambda: carton(4, 0.16, 0.19, 0.12), 90, 0), **{f"pack_{k}": (lambda k=k: packs(f"pack_{k}", 3, seed=ord(k)), 90, 0) for k in "abcd"}, snacks_a=(lambda: snacks("snack_a", "snack_b", seed=1), 420, 0), snacks_b=(lambda: snacks("snack_c", "snack_d", seed=3), 420, 0), **{f"cans_{k}": (lambda k=k: cans(f"can_{k}", ord(k)), 700, 0) for k in "abc"}, jars_a=(lambda: jars(0), 480, 0), jars_b=(lambda: jars(1), 480, 0), sauces_a=(lambda: sauces(0), 600, 0), sauces_b=(lambda: sauces(1), 600, 0),
    cups_paper=(lambda: cup_stack(8, 1), 420, 0), cups_clear=(lambda: cup_stack(9, 2, True), 420, 0), bowls=(lambda: bowl_stack(8, 0), 420, 0), warmer=(warmer, 1400, 100), cooker=(cooker, 600, 60), pot_stew=(lambda: pot("stew"), 700, 0), pot_noodle=(lambda: pot("noodle"), 700, 0),
    **{f"syrup_{k}": (lambda c=c, j=j: syrup(c, j), 420, 0) for j, (k, c) in enumerate(dict(tea="#7a3a12", berry="#7a1a34", lime="#5f8f35", cream="#dccba4", dark="#24130c", ube="#5a3a7a").items())}, airpot=(airpot, 600, 60), toiletry_white=(lambda: toiletry("#e8e6df", "syrup"), 300, 0), toiletry_teal=(lambda: toiletry("#2f7476", "pack_b"), 300, 0), toiletry_dark=(lambda: toiletry("#1f1e22", "can_c", "#8f9294"), 300, 0), toiletry_amber=(lambda: toiletry("#7a4318", "lab_soy"), 300, 0), jar_low=(lambda: jar("#c99a4a", "#b3261f", 0.075, 0.235, 0.95, "#dfb466", 3), 300, 0), jar_dark=(lambda: jar("#33190e", "#d8d8d2", 0.075, 0.235, 0.92, "#4a2817", 4), 300, 0), jar_cream=(lambda: jar("#e4d6b2", "#d8d8d2", 0.075, 0.235, 0.92, "#f0e6c8", 5), 300, 0),
    **{f"shoes_{k}": (lambda c=c, s=s, q=q: shoe(c, s, q), 900, 0) for k, c, s, q in (("black", "#1c1c1f", "#141414", "slip"), ("brown", "#6a4630", "#2a1c14", "slip"), ("white", "#e4e1d8", "#d6d2c6", "low"), ("red", "#a2303a", "#e6e2d8", "low"), ("navy", "#2a3a62", "#e0dcd0", "low"), ("grey", "#7d8184", "#d6d2c6", "low"))},
    **{f"folded_{j}": (lambda c=c, j=j: folded(c, j), 90 * len(c), 0) for j, c in enumerate(((W_, S_, W_, N_), ("#1d1e22", G_, "#4f7db4", W_, S_), (W_, "p_navy", "p_floral"), ("#a92b32", "p_plaid", "p_denim", "#5d2230", "#6d4c38"), ("#3d7356", W_, "#3d7356", G_, N_, W_), ("#dccdae", "#c4576b", "p_denim")))},
    **{f"shirt_{k}": (lambda c=c, j=j: garment(c, *((0.66, 0.44, 0, 0.22), (0.71, 0.46, 1, 0.36), (0.64, 0.43, 2, 0.30))[j % 3]), 420, 0) for j, (k, c) in enumerate(SHIRTS.items())}, **{f"dress_{k}": (lambda c=SHIRTS[k], j=j: garment(c, *((1.12, 0.42, 40, 0.16), (1.19, 0.41, 41, 0.10))[j % 2]), 460, 0) for j, k in enumerate(("batik", "wine", "black", "floral", "rose", "tropic", "dots"))},
    **{f"handbag_{k}": (lambda c=c: handbag(c), 500, 0) for k, c in dict(black="#1c1b1d", brown="#6a4630", red="#9c2a30", navy="#2a3658", teal="#2f7476", pink="#c9748a", mustard="#c0923a").items()}, **{f"cap_{k}": (lambda c=c: cap(c), 300, 0) for k, c in dict(navy="#26314f", green="#3d7356", white="#dedbd2", red="#a92b32", orange="#cc6a34", pink="#cf5f97", mustard="#cfa03c").items()}, sunhat=(lambda: sunhat("#d9c08a"), 260, 0), sunhat_dark=(lambda: sunhat("#4a4038"), 260, 0),
    ball_red=(lambda: ball("#b5282c"), 200, 0), ball_blue=(lambda: ball("#3f8fd0"), 200, 0), ball_yellow=(lambda: ball("#e0aa34"), 200, 0), toybox_a=(lambda: toybox("toybox"), 30, 0), toybox_b=(lambda: toybox("toybox2"), 30, 0), plush_brown=(lambda: plush("#9a6a3e"), 500, 0), plush_pink=(lambda: plush("#d9789e"), 500, 0),
)
