"""The neighbourhood: about five thousand houses, lanes, trees and the skyline.

Footprints, heights and roads are real (around.json, see its attribution); colours, roofs, windows and clutter are drawn at random
with the mix seen on aerial photographs. Detail falls with the distance from where visitors walk: NEAR, MID, then plain blocks.
Groups are 120 m squares, around_<i>_<j> and around_<i>_<j>_d, and 360 m squares around_f<i>_<j> beyond MID. Walls that face away from the
campus are left out where nobody can see them. Every house stands level at the height of the ground at its middle: the lift
that terrain.py adds to each corner afterwards is taken off in settle(), and walls end just below the ground at both of their ends.
"""
import json
import math
import os

import mapbox_earcut as earcut
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree

import around_art as art
import look
import parts
import relief
import site_plan as P
import terrain

HERE = os.path.dirname(os.path.abspath(__file__))
NEAR, MID, SQUARE = 60.0, 250.0, 120.0
BEHIND = 120.0                     # beyond this distance the backs of houses are left out
LOW = P.LOW
#            new grey, grey, rust, rust and grey, patched, red, faded red, teal, dark green, blue, royal, brown, cream, deck, deck with junk, junk
# shares as measured on two drone photographs of February 2026: grey brown sheets, a tenth red or rust, little teal, hardly any blue or white
ROOF_MIX = np.array([11, 21, 13, 15, 6, 3.5, 5, 4, 3, 2, 0.6, 8, 3, 4, 4, 9], float)
WALL_MIX = np.array([8, 8, 6, 8, 7, 7, 3, 4, 2, 2, 1.5, 3, 3, 1, 5, 3, 2.5, 2, 1.5, 2, 1.2, 2.5, 1, 5, 6, 1, 1.5, 1, 0.8, 4, 3.5, 2], float)
LIGHT = [6, 7, 8, 9, 10, 11]                                                                            # iron and board walls, for upper floors


def square(x, z, far): s = SQUARE * 3 if far else SQUARE; return f"around_{'f' if far else ''}{math.floor(x / s)}_{math.floor(z / s)}"


def _open(c, k=1):
    q = np.array(c[k:], float).reshape(-1, 2).cumsum(0) / 10; return q


class Town:
    def __init__(self, K, seed=1975):
        self.K, self.rng = K, np.random.default_rng(seed); sheets = art.sheets()
        for n, p, r in (("ar_roofs", "roofs", 0.55), ("ar_walls", "walls", 0.85), ("ar_openings", "openings", 0.5)): look.define(n, "image", "#ffffff", image=sheets[p], roughness=r)
        self.y0 = LOW; self.c = (0.0, 0.0); self.far = False; self.low = None; self.mid = {}; self.shops = {}

    # ---- faces
    def at(self, x, z):
        """Starts a building with its middle at (x, z)."""
        self.square = square(x, z, self.far); self.c = (x, z); self.y0 = P.ground(x, z)

    def settle(self):
        """Takes off what terrain.shape adds at each corner and adds the lift of the ground at the middle of the house."""
        for key, mid in self.mid.items():
            V = self.K.parts[key][0]; v, m = np.array(V), np.array(mid); at, back = np.unique(m, axis=0, return_inverse=True); v[:, 1] += terrain.ground(at[:, 0], at[:, 1])[back.ravel()] - terrain.building(v[:, 0], v[:, 2]); V[:] = [tuple(p) for p in v.tolist()]

    def face(self, mat, pts, uv, detail=False, both=False):
        self.K.group = self.square + ("_d" if detail else ""); V, F, U, S = self.K._p(mat); mid = self.mid.setdefault((self.K.group, mat), [])
        q = [(float(x), float(y) + self.y0, float(z)) for x, y, z in pts]
        for c, w in ((q, uv), (q[::-1], list(reversed(uv))))[: 2 if both else 1]: i = len(V); V.extend(c); mid.extend([self.c] * len(c)); F.append(tuple(range(i, i + len(c)))); U.extend((float(a), float(b)) for a, b in w); S.append(False)

    def plain(self, k): return art.uv("openings", 56 + k, 0.2, 0.8, 0.2, 0.8)

    def box(self, k, x0, x1, y0, y1, z0, z1, detail=True, bottom=False):
        """Small thing in one plain colour."""
        uv = self.plain(k); f = self.face
        f("ar_openings", [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], uv, detail); f("ar_openings", [(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], uv, detail)
        f("ar_openings", [(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], uv, detail); f("ar_openings", [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], uv, detail); f("ar_openings", [(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], uv, detail)
        if bottom: f("ar_openings", [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], uv, detail)

    def tank(self, k, x, y, z, r=0.55, h=1.3, n=9):
        uv = self.plain(k); a = [2 * math.pi * i / n for i in range(n)]; p = [(x + r * math.cos(t), z + r * math.sin(t)) for t in a]
        for i in range(n): (ax, az), (bx, bz) = p[i], p[(i + 1) % n]; self.face("ar_openings", [(bx, y, bz), (ax, y, az), (ax, y + h, az), (bx, y + h, bz)], uv, True)
        self.face("ar_openings", [(bx, y + h, bz) for bx, bz in reversed(p)], [uv[0]] * n, True)

    def sheet(self, k, a, b, c, d, detail=False, under=False, unit=6.4):
        """Roof plane with eave a-b (seen from outside: left, right) and ridge d-c, cut into pieces no larger than a tile."""
        a, b, c, d = (np.array(p, float) for p in (a, b, c, d)); w, h = max(np.linalg.norm(b - a), np.linalg.norm(c - d)), max(np.linalg.norm(d - a), np.linalg.norm(c - b)); n, m = max(1, math.ceil(w / unit - 0.05)), max(1, math.ceil(h / unit - 0.05)); r = self.rng; e = (b - a) / max(1e-6, np.linalg.norm(b - a)); g = (c + d) / 2 - (a + b) / 2; g = g - e * np.dot(g, e); g = g / max(1e-6, np.linalg.norm(g))
        L = lambda s, t: (a + (b - a) * s) * (1 - t) + (d + (c - d) * s) * t
        for i in range(n):
            for j in range(m):
                p = [L(i / n, j / m), L((i + 1) / n, j / m), L((i + 1) / n, (j + 1) / m), L(i / n, (j + 1) / m)]; q = np.array([[np.dot(v - p[0], e), np.dot(v - p[0], g)] for v in p]); q -= q.min(0); q = q / np.maximum(q.max(0), 6.4); q += r.uniform(0, 1, 2) * (1 - q.max(0)); self.face("ar_roofs", p, art.spot("roofs", k, q), detail)
        if under: u = art.uv("walls", 9, 0, min(1, w / 6.4), 0, min(1, h / 3.2)); down = np.array([0, 0.012, 0]); self.face("ar_walls", [b - down, a - down, d - down, c - down], u, detail)

    def cover(self, k, poly, top):
        """Roof over any outline; `top(x, z)` gives its height."""
        r = np.array(poly.exterior.coords)[:-1, :2]; e = max(np.ptp(r[:, 0]), np.ptp(r[:, 1]), 6.4); o = r.min(0); i, j = k % 4, k // 4; m = 0.01
        for t in np.asarray(earcut.triangulate_float64(r, np.array([len(r)], np.uint32))).reshape(-1, 3):
            q = r[t]
            if (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0]) > 0: q = q[::-1]
            self.face("ar_roofs", [(x, top(x, z), z) for x, z in q], [((i + m + (x - o[0]) / e * (1 - 2 * m)) / 4, 1 - (j + m + (z - o[1]) / e * (1 - 2 * m)) / 4) for x, z in q])

    def wall(self, k, a, b, v0, v1, w0=None, w1=None, stretch=0.0, holes=()):
        """One storey of wall from b to a (left to right seen from outside); w0, w1 are the heights of the top at a and b, v0 may be a pair for the foot.

        `holes` (left, right, bottom, top) are left open: doors, shutters and signs stand there. The web page takes the light of a wall
        near its corners, and a corner behind a sign would turn the wall black.
        """
        fa, fb = v0 if isinstance(v0, tuple) else (v0, v0)
        L = math.hypot(b[0] - a[0], b[1] - a[1]); n = 1 if self.far else max(1, math.ceil(L / (6.4 if self.lod == 0 else 9.0) - 0.05)); f = min(1, L / n / 6.4); w0, w1 = v1 if w0 is None else w0, v1 if w1 is None else w1; r = self.rng
        at = lambda x, y: (b[0] + (a[0] - b[0]) * x / L, y, b[1] + (a[1] - b[1]) * x / L); foot = lambda x: fb + (fa - fb) * x / L; top = lambda x: w1 + (w0 - w1) * x / L; part = lambda x, y: stretch + (1 - stretch) * (y - foot(x)) / max(0.1, top(x) - foot(x))
        for i in range(n):
            s, t = L * i / n, L * (i + 1) / n; o = r.uniform(0, 1 - f); cuts = sorted({s, t, *(min(max(q, s), t) for h in holes for q in h[:2])})
            for p, q in zip(cuts, cuts[1:]):
                if q - p < 0.02: continue
                low = (foot(p), foot(q)); u0, u1 = o + (p - s) / (t - s) * f, o + (q - s) / (t - s) * f
                for h0, h1 in [*sorted(h[2:] for h in holes if h[0] < (p + q) / 2 < h[1]), (None, None)]:
                    high = (top(p), top(q)) if h0 is None else (h0, h0)
                    if h0 is None and min(high) < max(low) < max(high) - 0.05:
                        x = p + (low[0] - high[0]) / (high[1] - high[0]) * (q - p); g = (at(q, low[1]), at(q, high[1])) if high[1] > high[0] else (at(p, high[0]), at(p, low[0])); u = o + (x - s) / (t - s) * f; e = art.uv("walls", k, min(u, u1), max(u, u1), 0.8, 1) if high[1] > high[0] else art.uv("walls", k, min(u, u0), max(u, u0), 0.8, 1)
                        self.face("ar_walls", [at(x, low[0]), *g], [e[0], e[1], e[2]]); continue
                    if min(high) > max(low) + 0.03: self.face("ar_walls", [at(p, low[0]), at(q, low[1]), at(q, high[1]), at(p, high[0])], art.uv("walls", k, u0, u1, min(1, max(0, part(p, low[0]))), min(1, max(0, part(p, high[0])))))
                    low = (h1, h1)

    def opening(self, k, a, b, u, w, v0, v1, out=0.04, detail=False, tilt=0.0):
        """Picture k on the wall from b to a: centre u metres from b, width w, between heights v0 and v1."""
        L = math.hypot(a[0] - b[0], a[1] - b[1]); d = ((a[0] - b[0]) / L, (a[1] - b[1]) / L); n = (-d[1], d[0]); p = lambda t, v, o: (b[0] + d[0] * t + n[0] * o, v, b[1] + d[1] * t + n[1] * o)
        self.face("ar_openings", [p(u - w / 2, v0, out + tilt), p(u + w / 2, v0, out + tilt), p(u + w / 2, v1, out), p(u - w / 2, v1, out)], art.uv("openings", k), detail, both=tilt != 0)

    def edges(self, a, b, u, w, v0, v1, out):
        """Closes the edges of a sign that hangs in front of a wall."""
        L = math.hypot(a[0] - b[0], a[1] - b[1]); d = ((a[0] - b[0]) / L, (a[1] - b[1]) / L); n = (-d[1], d[0]); p = lambda t, v, o: (b[0] + d[0] * t + n[0] * o, v, b[1] + d[1] * t + n[1] * o); l, r = u - w / 2, u + w / 2; uv = self.plain(1)
        for q in ([p(l, v0, 0), p(l, v0, out), p(l, v1, out), p(l, v1, 0)], [p(r, v0, out), p(r, v0, 0), p(r, v1, 0), p(r, v1, out)], [p(l, v0, 0), p(r, v0, 0), p(r, v0, out), p(l, v0, out)], [p(l, v1, out), p(r, v1, out), p(r, v1, 0), p(l, v1, 0)]): self.face("ar_openings", q, uv)

    # ---- houses
    def house(self, poly, h, lod, hidden, away, dist, lane=None, roof=None, kind=None, walls=None, shop=None, storeys=None, front=None):
        """`hidden` gives, for every edge, the height up to which a neighbour covers it, `away` the direction out from the campus."""
        self.lod, self.far = lod, lod == 2; r = self.rng; c = poly.centroid; self.at(c.x, c.y); q = np.array(poly.exterior.coords)[:-1, :2]; n = len(q); A = poly.area; rect = np.array(poly.minimum_rotated_rectangle.exterior.coords)[:4]; square = n <= 6 and A / max(1e-3, poly.minimum_rotated_rectangle.area) > 0.84
        e0, e1 = rect[1] - rect[0], rect[2] - rect[1]
        if np.linalg.norm(e0) < np.linalg.norm(e1): rect = np.roll(rect, -1, 0); e0, e1 = rect[1] - rect[0], rect[2] - rect[1]
        L, W = np.linalg.norm(e0), np.linalg.norm(e1); ux, uz = e0 / L, e1 / W; m = rect.mean(0); big = A > 330 or h > 11.5
        kind = kind or ("deck" if (big and h > 8.5) or r.random() < (0.14 if h > 5 else 0.05) else "gable" if square and r.random() < 0.42 else "hip" if square and A > 90 and r.random() < 0.3 else "shed"); k = roof if roof is not None else (int(r.choice([13, 14])) if kind == "deck" else int(r.choice(16, p=ROOF_MIX / ROOF_MIX.sum())))
        if kind != "deck" and k in (13, 14): k = 1
        if big and k == 14: k = 13                                       # the sheet with tyres would be stretched over the whole roof
        s = storeys or max(1, round(h / 2.9)); H = h * (0.9 if kind in ("gable", "hip") else 0.94); rise = min(1.9, W / 2 * math.tan(math.radians(r.uniform(9, 19)))) if kind in ("gable", "hip") else min(1.5, W * math.tan(math.radians(r.uniform(4, 11)))) if kind == "shed" else 0.0
        way = uz * r.choice([-1, 1]) if W > 0 else ux; top = (lambda x, z: H + rise * (np.dot(np.array([x, z]) - m, way) / W + 0.5)) if kind == "shed" else (lambda x, z: H)
        g = int(r.choice(32, p=WALL_MIX / WALL_MIX.sum())) if walls is None else walls[0]; ks = [g] + [(int(r.choice(LIGHT)) if j == s - 1 and s > 1 and r.random() < 0.28 else g if r.random() < 0.72 else int(r.choice(32, p=WALL_MIX / WALL_MIX.sum()))) for j in range(1, s)]
        if walls is not None: ks = (list(walls) + [walls[-1]] * s)[:s]
        if big and walls is None: ks = [int(r.choice([14, 24, 29, 23, 3, 4, 12, 15, 30, 5]))] * s
        door = None; face_ = front or str(r.choice(["ar_far_white", "ar_far_beige", "ar_far_sand", "ar_far_cement", "ar_far_dark", "ar_far_rose"], p=[0.2, 0.22, 0.2, 0.2, 0.1, 0.08]))
        if lane is not None and lod < 2: d = [lane.distance(Point((q[i] + q[(i + 1) % n]) / 2)) - 0.12 * np.linalg.norm(q[(i + 1) % n] - q[i]) + (99 if hidden[i] > 2 else 0) for i in range(n)]; door = int(np.argmin(d))
        for i in range(n):
            a, b = q[i], q[(i + 1) % n]; l = math.hypot(*(b - a)); cover = hidden[i]
            if l < 0.35 or cover >= H - 0.35: continue
            back = (b[1] - a[1]) / l * away[0] - (b[0] - a[0]) / l * away[1]                     # 1: the wall looks straight away from the campus
            if back > 0.3 and dist > BEHIND: continue
            ta, tb = top(*a), top(*b); foot = float(self.low[i]) - 0.12, float(self.low[(i + 1) % n]) - 0.12; ground = (foot[0] + foot[1]) / 2 + 0.12
            if lod == 2 and big: u, v = max(1, round(l / 3.2)) / 8, max(1, round(H / 3.1)) / 8; o, w = r.integers(8, size=2) / 8; self.face(face_, [(b[0], foot[1], b[1]), (a[0], foot[0], a[1]), (a[0], ta, a[1]), (b[0], tb, b[1])], [(o, w), (o + u, w), (o + u, w + v), (o, w + v)]); continue
            if lod == 2: self.wall(ks[0], a, b, foot if cover <= 0 else cover, H, ta, tb, 0.0); continue
            pitch, broad, tall = r.uniform(2.9, 4.4), r.uniform(1.2, 2.3), r.uniform(1.05, 1.6)
            plain = lod == 1 and dist > 150                       # one piece of wall over all floors
            if plain: self.wall(ks[0], a, b, foot if cover <= 0 else cover, H, ta, tb, 0.0)
            signs = []                                            # a sign may reach up to the next floor
            for j in range(s):
                v0, v1 = H * j / s, H * (j + 1) / s
                if v1 <= cover + 0.05: continue
                lo = -0.1 if j == 0 and cover <= 0 else max(v0, cover); holes = [*signs]
                def wall(): plain or self.wall(ks[j], a, b, foot if j == 0 and cover <= 0 else lo, v1, ta if j == s - 1 else None, tb if j == s - 1 else None, 0.0 if j == 0 else (lo - v0) / (v1 - v0) * 0.9, holes if lod == 0 else ())
                if l < 1.7 or lo > v0 + 0.6 or (lod and back > 0.1): wall(); continue
                step = pitch if big else r.uniform(2.2, 3.1) if lod == 0 else r.uniform(2.9, 4.2) if dist < 160 else r.uniform(3.8, 5.4); c_ = max(1, int(l / step)); fh = v1 - v0
                for t in range(c_):
                    u = l * (t + 0.5) / c_ + (0 if big else r.uniform(-0.25, 0.25))
                    if j == 0 and i == door and t == c_ // 2:
                        w = min(l - 0.4, 2.7); g_ = ground; out = 0.05 if lod else 0.0          # flush where the wall is left open
                        if shop is not None and l > 2.6: m_ = min(max(u, min(l, 3.6) / 2), l - min(l, 3.6) / 2); u = min(max(u, w / 2 + 0.1), l - w / 2 - 0.1); sign = min(g_ + 3.25, min(ta, tb) - 0.06 if s == 1 else 99.0); tall = min(0.8, sign - g_ - 2.05); holes += [(u - w / 2, u + w / 2, g_ + 0.02, min(g_ + 2.32, sign - tall - 0.06)), (m_ - min(l, 3.6) / 2, m_ + min(l, 3.6) / 2, sign - tall, sign)]; signs = holes[-1:]; n_ = self.shops.get(shop, 0); self.shops[shop] = n_ + 1; self.opening(40 + FRONT[shop][n_ % len(FRONT[shop])], a, b, u, min(l - 0.4, 2.7), ground + 0.02, min(ground + 2.32, sign - tall - 0.06), out); self.opening(48 + shop, a, b, min(max(u, min(l, 3.6) / 2), l - min(l, 3.6) / 2), min(l, 3.6), sign - tall, sign, 0.12); self.edges(a, b, min(max(u, min(l, 3.6) / 2), l - min(l, 3.6) / 2), min(l, 3.6), sign - tall, sign, 0.12)
                        elif r.random() < 0.12 and l > 3: u = min(max(u, 1.3), l - 1.3); holes += [(u - 1.2, u + 1.2, g_, g_ + 2.3)]; self.opening(int(r.choice([40, 43, 46])), a, b, u, 2.4, ground, ground + 2.3, out)
                        else: holes += [(u - 0.475, u + 0.475, g_, g_ + 2.05)]; self.opening(32 + int(r.integers(8)), a, b, u, 0.95, ground, ground + 2.05, out)
                        continue
                    if not big and r.random() < (0.30 if ks[j] in LIGHT else 0.20): continue
                    if big and r.random() < 0.09: continue
                    w = broad * (0.55 if big and r.random() < 0.15 else 1) if big else r.uniform(0.8, 1.5); hh = min(fh * 0.55, tall if big else r.uniform(0.8, 1.25)); y = v0 + fh * (0.36 if big else r.uniform(0.30, 0.38)); kk = int(r.integers(32)) if not big else 8 + int(r.choice([1, 4, 7, 1, 4, 0, 2, 5])); self.opening(kk, a, b, u, w, y, y + hh, 0.04)
                    if lod == 0 and r.random() < 0.30: z = r.uniform(0.45, 0.8); self.opening(56 + int(r.choice([1, 3, 6, 0, 7])), a, b, u, w + 0.5, y + hh + 0.05, y + hh + 0.42, 0.03, True, z)
                    elif lod == 0 and j and r.random() < 0.12:
                        for z in range(int(r.integers(2, 5))): self.opening(56 + int(r.integers(8)), a, b, min(l - 0.3, max(0.3, u + 0.45 * (z - 1.5))), 0.36, y - 0.75, y - 0.05, 0.28, True)
                wall()
        # ---- roof
        o = 0.38 if lod == 0 else 0.16 if lod == 1 else 0.0; o = 0.0 if kind == "deck" else o; pt = lambda s_, t_, y: (m[0] + ux[0] * s_ + uz[0] * t_, y, m[1] + ux[1] * s_ + uz[1] * t_); X, Z_ = L / 2 + o, W / 2 + o; under = lod == 0; unit = 6.4 if lod < 2 else 99.0; turn = ux[0] * uz[1] - ux[1] * uz[0] > 0
        def plane(a, b, c, d): self.sheet(k, *((a, b, c, d) if turn else (b, a, d, c)), under=under, unit=unit)
        if kind == "gable":
            drop = rise * o / (W / 2)
            plane(pt(-X, Z_, H - drop), pt(X, Z_, H - drop), pt(X, 0, H + rise), pt(-X, 0, H + rise)); plane(pt(X, -Z_, H - drop), pt(-X, -Z_, H - drop), pt(-X, 0, H + rise), pt(X, 0, H + rise))
            for s_ in (-1, 1): t = [pt(s_ * L / 2, -W / 2, H - 0.02), pt(s_ * L / 2, W / 2, H - 0.02), pt(s_ * L / 2, 0, H + rise - 0.03)]; t = t if (s_ > 0) != turn else t[::-1]; uv = art.uv("walls", ks[-1], 0, min(1, W / 6.4), 0, 0.5); self.face("ar_walls", t, [uv[0], uv[1], ((uv[2][0] + uv[3][0]) / 2, uv[2][1])])
        elif kind == "hip":
            drop = rise * o / (W / 2); X2 = max(0.1, L / 2 - W / 2)
            plane(pt(-X, Z_, H - drop), pt(X, Z_, H - drop), pt(X2, 0, H + rise), pt(-X2, 0, H + rise)); plane(pt(X, -Z_, H - drop), pt(-X, -Z_, H - drop), pt(-X2, 0, H + rise), pt(X2, 0, H + rise)); plane(pt(X, Z_, H - drop), pt(X, -Z_, H - drop), pt(X2, -0.02, H + rise), pt(X2, 0.02, H + rise)); plane(pt(-X, -Z_, H - drop), pt(-X, Z_, H - drop), pt(-X2, 0.02, H + rise), pt(-X2, -0.02, H + rise))
        elif kind == "shed" and square:
            f = lambda s_, t_: float(H + rise * (np.dot(ux * s_ + uz * t_, way) / W + 0.5)) + 0.02; low = -1 if np.dot(uz, way) > 0 else 1
            plane(pt(-low * -X, low * Z_, f(0, low * Z_)), pt(low * -X * -1 * -1, low * Z_, f(0, low * Z_)), pt(low * -X, -low * Z_, f(0, -low * Z_)), pt(low * X, -low * Z_, f(0, -low * Z_))) if False else plane(*((pt(-X, Z_, f(0, Z_)), pt(X, Z_, f(0, Z_)), pt(X, -Z_, f(0, -Z_)), pt(-X, -Z_, f(0, -Z_))) if low > 0 else (pt(X, -Z_, f(0, -Z_)), pt(-X, -Z_, f(0, -Z_)), pt(-X, Z_, f(0, Z_)), pt(X, Z_, f(0, Z_)))))
        else: self.cover(k, poly, lambda x, z: top(x, z) + 0.01)
        if lod == 0: self.clutter(poly, kind, H, rise, m, ux, uz, L, W, k, ks)
        elif lod == 1 and r.random() < (0.6 if kind == "deck" else 0.16): x, z = m + ux * r.uniform(-L / 4, L / 4) + uz * r.uniform(-W / 4, W / 4); self.tank(int(r.choice([0, 1, 1])), x, H + (0 if kind == "deck" else rise * 0.5), z, 0.6, 1.5, 7)

    def clutter(self, poly, kind, H, rise, m, ux, uz, L, W, k, ks):
        """Tanks, aerials, posts with reinforcing bars, clothes lines and things kept on roofs."""
        r = self.rng; spot = lambda f=0.36: m + ux * r.uniform(-L * f, L * f) + uz * r.uniform(-W * f, W * f)
        if kind == "deck":
            rect = [m + ux * s * L / 2 + uz * t * W / 2 for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            if r.random() < 0.55:
                for x, z in rect: x, z = x + (m[0] - x) * 0.06, z + (m[1] - z) * 0.06; h = r.uniform(0.3, 1.6); self.box(1, x - 0.11, x + 0.11, H, H + h, z - 0.11, z + 0.11); [self.box(6, x + a - 0.012, x + a + 0.012, H + h, H + h + r.uniform(0.3, 0.8), z + b - 0.012, z + b + 0.012) for a, b in ((-0.07, -0.07), (0.07, 0.07))]
            if L > 4 and r.random() < 0.6:
                a, b = spot(), spot(); d = np.linalg.norm(b - a)
                if d > 2.2:
                    n = (b - a) / d; [self.box(1, p[0] - 0.02, p[0] + 0.02, H, H + 1.7, p[1] - 0.02, p[1] + 0.02) for p in (a, b)]; u = 0.2
                    while u < d - 0.5: w = r.uniform(0.35, 0.7); p, q = a + n * u, a + n * (u + w); self.face("ar_openings", [(p[0], H + 0.8, p[1]), (q[0], H + 0.8, q[1]), (q[0], H + 1.65, q[1]), (p[0], H + 1.65, p[1])], self.plain(int(r.integers(8))), True, True); u += w + r.uniform(0.03, 0.25)
        if r.random() < 0.26: x, z = spot(0.3); y = H + (rise * 0.6 + 0.25 if kind != "deck" else 0); kind != "deck" and self.box(1, x - 0.36, x + 0.36, H, y + 0.01, z - 0.36, z + 0.36); self.tank(int(r.choice([0, 1, 1, 1])), x, y, z, r.uniform(0.42, 0.62), r.uniform(1.0, 1.5))
        if r.random() < 0.22: x, z = spot(0.4); y = H + rise * 0.5; self.box(1, x - 0.018, x + 0.018, y, y + r.uniform(1.4, 2.8), z - 0.018, z + 0.018)
        if r.random() < 0.16:                                                              # small satellite dish
            x, z = spot(0.42); y = H + rise * 0.6 + 0.7; a = math.radians(r.uniform(200, 280)); d = np.array([math.sin(a) * 0.75, 0.66, -math.cos(a) * 0.75]); u = np.cross(d, (0, 1, 0)); u /= np.linalg.norm(u); v = np.cross(u, d); p = [np.array([x, y, z]) + (u * math.cos(t) + v * math.sin(t)) * 0.33 for t in np.linspace(0, 2 * math.pi, 9)[:-1]]; self.face("ar_openings", p, [self.plain(1)[0]] * 8, True, True); self.box(2, x - 0.015, x + 0.015, y - 0.8, y, z - 0.015, z + 0.015)
        if kind != "deck" and k in (1, 2, 3, 4, 15) and r.random() < 0.5:                       # stones, tyres and timber that hold the sheets down
            for _ in range(int(r.integers(2, 6))): x, z = spot(0.42); y = H + rise * 0.5; self.box(int(r.choice([2, 6, 1])), x - r.uniform(0.1, 0.6), x + r.uniform(0.1, 0.6), y - 0.4, y + 0.22 + rise * 0.25, z - 0.09, z + 0.09)


# ------------------------------------------------------------------ what is known house by house
# centre of the building -> settings, read off the satellite view and photographs
KNOWN = [((-166.0, -214.3), dict(kind="shed", roof=7, storeys=1)), ((-168.9, -219.4), dict(kind="shed", roof=9)), ((-174.6, -245.6), dict(kind="gable", roof=6)), ((-309.1, -105.4), dict(kind="shed", roof=1, storeys=1)), ((-307.7, -99.7), dict(kind="shed", roof=0, storeys=1)), ((-298.7, -100.9), dict(kind="shed", roof=3, storeys=1)), ((-290.3, -99.3), dict(kind="shed", roof=2, storeys=1)), ((-277.0, -94.1), dict(kind="shed", roof=15, storeys=1)), ((-93.6, -110.6), dict(kind="gable", roof=12, storeys=1)), ((-92.0, -121.6), dict(kind="shed", roof=9, storeys=1)), ((-239.1, -269.7), dict(kind="deck", roof=13, walls=[29], storeys=5)), ((34.5, -223), dict(roof=9, kind="gable", walls=[6], storeys=1)), ((146, -121), dict(roof=9, kind="hip", walls=[29], storeys=2)), ((140, -142), dict(roof=5, kind="gable", walls=[24])), ((132, -157), dict(roof=5, kind="gable", walls=[24])), ((148, -160), dict(roof=6, kind="shed")), ((123, -172), dict(kind="deck", roof=13, walls=[29])),
         ((-51, -88), dict(roof=9, kind="gable")), ((-60, -87), dict(roof=9, kind="shed")), ((6, -104), dict(roof=10, kind="gable")), ((-6, -86), dict(roof=12, kind="shed")), ((-10, -86), dict(roof=12, kind="shed")), ((-33, -86), dict(roof=7, kind="gable")), ((12, -134), dict(roof=11, kind="hip")), ((-76, -113), dict(roof=9, kind="hip")), ((-76, -106), dict(roof=11, kind="shed")), ((-68, -98), dict(roof=6, kind="shed")),
         ((-34, -204), dict(roof=11, kind="hip")), ((-26, -207), dict(roof=7, kind="shed")), ((-34, -143), dict(roof=9, kind="gable")), ((37, -121), dict(roof=12, kind="deck")), ((84, -103), dict(kind="deck", roof=13, walls=[13])), ((101, -84), dict(roof=5, kind="shed")), ((102, -98), dict(roof=11, kind="hip")), ((130, -181), dict(roof=10, kind="gable")), ((104, -205), dict(kind="deck", roof=13)), ((97, -193), dict(roof=5, kind="gable")), ((101, -181), dict(roof=7, kind="gable"))]
# pictures of the shop fronts, by sign: open stalls for the two sari-sari stores, a glass case for the bakery, roller shutters for the rest
FRONT = {0: (1, 5), 1: (2,), 2: (3,), 3: (0,), 4: (7, 4), 5: (6,), 6: (4,), 7: (3,)}
PINK, RED = dict(roof=6, kind="hip", front="ar_far_mint"), dict(roof=5, kind="hip", front="ar_far_white")          # apartment rows in the west, seen from the recreation centre
KNOWN += [(c, PINK) for c in ((-444, -63), (-437, -84), (-431, -105), (-417, -157), (-403, -178), (-390, -197), (-383, -222), (-425, -233), (-462, -267), (-370, -242), (-356, -261))] + [(c, RED) for c in ((-460, -18), (-623, -71), (-514, -103), (-557, -187))]
# shops and houses along the north side of the avenue: x0, z0, x1, z1, height, roof, kind, wall, sign (or None)
# (the houses west of x -101 beside the UNLAD yard are part of b_unlad)
SHOPS = [(-103.4, 180.2, -99.8, 185.4, 3.2, 6, "shed", 21, 2), (-99.6, 179.0, -93.8, 185.4, 3.4, 4, "shed", 19, 3), (-99.4, 172.0, -94.0, 178.6, 3.2, 1, "shed", 0, None), (-93.6, 178.8, -90.6, 185.3, 5.8, 9, "shed", 20, 7), (-90.4, 172.8, -86.8, 185.2, 5.6, 8, "shed", 4, 6),
         (-84.4, 174.4, -75.4, 185.4, 5.4, 6, "gable", 14, 1), (-84.2, 167.4, -76.4, 172.4, 3.8, 6, "shed", 3, None), (-84.0, 161.0, -77.0, 167.0, 3.4, 2, "shed", 1, None), (-90.8, 166.6, -87.4, 171.6, 3.0, 2, "shed", 8, None), (-87.2, 167.6, -84.6, 172.0, 3.0, 12, "shed", 0, None), (-95.6, 164.0, -92.0, 169.4, 3.2, 8, "shed", 17, None), (-97.7, 157.0, -94.0, 161.8, 3.4, 6, "shed", 15, None),
         (-62.8, 150.4, -57.8, 171.4, 6.4, 12, "shed", 13, None), (-69.8, 161.0, -63.2, 164.2, 3.2, 7, "shed", 0, None), (-69.8, 164.6, -63.2, 169.8, 3.2, 15, "shed", 2, None), (-55.4, 157.6, -46.8, 169.2, 6.2, 6, "gable", 14, None), (-54.8, 169.8, -46.4, 176.0, 3.4, 3, "shed", 1, None), (-52.4, 176.2, -46.6, 182.6, 3.3, 12, "shed", 23, 5), (-44.6, 176.0, -36.4, 182.4, 3.4, 8, "shed", 17, 0), (-43.4, 169.8, -37.8, 175.6, 5.6, 13, "deck", 14, None), (-43.6, 157.2, -37.4, 169.0, 5.8, 1, "shed", 3, None), (-43.6, 145.0, -38.4, 156.4, 5.6, 2, "gable", 0, None),
         (-35.6, 162.6, -30.2, 171.6, 5.4, 8, "shed", 5, None), (-29.6, 163.0, -24.8, 173.0, 2.8, 15, "shed", 7, None), (-27.4, 151.6, -18.2, 155.2, 3.0, 1, "shed", 1, None), (-22.2, 155.6, -15.8, 165.8, 5.6, 8, "shed", 17, None), (-33.6, 174.4, -27.0, 181.6, 2.7, 4, "shed", 11, 4),
         # houses behind the east car park and in the gardens west of the driveway
         (27.0, 94.6, 37.4, 104.4, 3.6, 2, "shed", 0, None), (38.0, 92.0, 53.4, 107.0, 4.6, 1, "gable", 6, None), (41.4, 89.0, 51.6, 95.4, 4.2, 12, "gable", 24, None), (54.0, 95.0, 66.0, 105.0, 4.0, 1, "shed", 3, None), (69.6, 93.2, 76.0, 100.4, 3.6, 12, "deck", 13, None), (-108.6, 37.8, -101.4, 49.6, 3.2, 12, "shed", 7, None), (-96.8, 62.0, -82.2, 76.8, 3.6, 8, "gable", 8, None), (-81.0, 61.0, -75.4, 78.0, 3.2, 0, "shed", 6, None), (-123.6, 94.0, -112.8, 103.0, 3.0, 13, "deck", 1, None), (-86.2, 122.6, -80.4, 138.6, 3.4, 1, "shed", 0, None), (-117.4, 70.6, -109.6, 78.0, 2.8, 15, "shed", 7, None)]


# cream four-storey apartments beside the avenue in the west, seen from the recreation centre
KNOWN += [(c, dict(kind="hip", roof=12, walls=[12], storeys=4)) for c in ((-541.3, 178.7), (-550.7, 178.6), (-551.0, 160.2), (-541.7, 160.0), (-559.0, 132.1), (-540.0, 131.7), (-601.0, 134.2), (-587.7, 176.5), (-571.1, 176.0), (-570.4, 184.7), (-587.4, 185.3), (-557.9, 141.1), (-539.5, 140.2), (-578.6, 133.7), )]
# middle line of Central Avenue west and east of the shops, beyond the traced stretch as in b_ground.surroundings(); the road and its pavements reach 9.8 m to both sides
AVENUE = unary_union([LineString(p).buffer(9.8, cap_style=2) for p in ([(-345, 197.1), (-420, 197.75), (-500, 198.8), (-700, 200.6)], [(177, 192.5), (200, 192.15), (240, 191.05), (390, 192.4), (534, 193.1), (581, 190.0), (665, 185.1), (700, 183.2)])])
OWN = unary_union([box(-364, 160, -340, 187), box(36, 112, 58, 121), box(224, 111, 244, 132)])      # built by station(); the second is only in the map data, not on the satellite view; the third is the foot of the radio mast


def houses(T, walkable):
    d = json.load(open(os.path.join(HERE, "around.json"))); poly, high = [], []
    for r in d["buildings"]:
        p = Polygon(_open(r))
        if p.is_valid and Point(-80, 40).distance(p) > 560 and p.area > 0.72 * p.minimum_rotated_rectangle.area: p = p.minimum_rotated_rectangle
        if p.is_valid and OWN.intersects(p.centroid): continue
        if p.is_valid and p.intersects(AVENUE):                              # map outlines are a few metres off here
            p = p.difference(AVENUE.buffer(0.4)); p = max(getattr(p, "geoms", [p]), key=lambda q: q.area).simplify(0.3)
            if p.area < 14: continue
        if p.is_valid and p.area > 5: poly.append(shapely.geometry.polygon.orient(p)); high.append(r[0] / 10)
    first = len(poly)
    for s in SHOPS: poly.append(shapely.geometry.polygon.orient(box(*s[:4]))); high.append(s[4])
    lanes = unary_union([LineString(_open(r)) for r in d["roads"]] + [LineString([(-130, 187), (30, 187)])]); tree = STRtree(poly); high = np.array(high); cent = np.array([[p.centroid.x, p.centroid.y] for p in poly]); dist = shapely.distance(walkable, shapely.points(cent)); known = {}
    foot = np.array([q.coords[0] for q in shapely.get_point(shapely.shortest_line(walkable, shapely.points(cent)), 0)]); out = (cent - foot) / np.maximum(1e-6, np.hypot(*(cent - foot).T))[:, None]
    for c, s in KNOWN:
        i = int(np.argmin(np.hypot(*(cent[:first] - c).T)))
        if np.hypot(*(cent[i] - c)) < 6: known[i] = s
    corner = [np.array(p.exterior.coords)[:-1, :2] for p in poly]; low = terrain.ground(*np.concatenate(corner).T); at = np.cumsum([0] + [len(c) for c in corner]); middle = terrain.ground(*cent.T)
    # a wall is left out as far up as neighbours stand close to it along its whole length (far away: at its middle)
    spot, own = [], []
    for i, p in enumerate(poly):
        q = np.array(p.exterior.coords)[:, :2]; a, b = q[:-1], q[1:]; e = b - a; l = np.hypot(*e.T)[:, None] + 1e-9; n = np.c_[e[:, 1], -e[:, 0]] / l; far = dist[i] > MID
        for t in (0.5,) if far else (0.01, 0.26, 0.5, 0.74, 0.99) if dist[i] < NEAR else (0.03, 0.26, 0.5, 0.74, 0.97): spot.append(a + e * t + n * (0.45 if far else 0.3)); own += [(i, k, t) for k in range(len(a))]
    at_ = {o: 0.0 for o in own}; cover = {}
    for a, b in zip(*tree.query(shapely.points(np.concatenate(spot)), predicate="within")):
        o = own[a]
        if b != o[0]: at_[o] = max(at_[o], high[b] * 0.88 + middle[b] - middle[o[0]])
    for (i, k, _), v in at_.items(): cover[i, k] = min(cover.get((i, k), 1e9), v)
    count = [0, 0, 0]
    for i, p in enumerate(poly):
        n = len(p.exterior.coords) - 1; s = dict(known.get(i, {})); lod = 0 if dist[i] < NEAR else 1 if dist[i] < MID else 2; count[lod] += 1
        if i >= first: q = SHOPS[i - first]; s = dict(roof=q[5], kind=q[6], walls=[q[7]], shop=q[8]); lod = 0
        T.low = low[at[i] : at[i + 1]] - middle[i]; T.rng = np.random.default_rng([1975, *(int(v * 5) + 9000 for v in cent[i])]);          # by place, so that a change of one house leaves the others alone
        T.house(p, float(high[i]), lod, [cover.get((i, k), 0.0) for k in range(n)], out[i], float(dist[i]), lanes, **s)
    for x0, z0, x1, z1, h, *_ in SHOPS:                                     # people walk past these on the sidewalk
        if z1 > 181: parts.col(T.K, x0, x1, LOW - 0.5, LOW + h, z0, z1)
    print("  around houses", dict(zip(("near", "mid", "far"), count))); return poly, tree, lanes, d


def mosque(T):
    """Ribbed dome of the small mosque in the barangay and a low drum under it."""
    x, z = 124.2, -172.0; T.far = False; T.at(x, z); n = 16; uv = T.plain(1)[0]; prof = [(4.1, 9.4), (4.2, 10.4), (3.9, 11.6), (3.0, 12.8), (1.7, 13.6), (0.1, 14.0)]
    for (r0, y0), (r1, y1) in zip(prof, prof[1:]):
        for i in range(n): a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; T.face("ar_openings", [(x + r0 * math.cos(b), y0, z + r0 * math.sin(b)), (x + r0 * math.cos(a), y0, z + r0 * math.sin(a)), (x + r1 * math.cos(a), y1, z + r1 * math.sin(a)), (x + r1 * math.cos(b), y1, z + r1 * math.sin(b))], [uv] * 4)


def wires(K, d, poly, tree, walkable):
    """Poles with bundles of sagging wires along the lanes between the nearer houses, outside the campus and the avenue."""
    K.group = "around_wires"; r = np.random.default_rng(8); n = 0; keep = box(-347, 176, 172, 217)
    for c in d["roads"]:
        l = LineString(_open(c)); w = c[0] / 10
        if l.length < 40 or l.distance(walkable) > 120: continue
        k = max(1, round(l.length / 32)); q = []
        for i in range(k + 1):
            p = l.interpolate(i / k, normalized=True); e = l.interpolate(min(1, i / k + 0.02), normalized=True); a = l.interpolate(max(0, i / k - 0.02), normalized=True); t = np.array([e.x - a.x, e.y - a.y]); t /= max(1e-6, np.linalg.norm(t)); q.append((p.x - t[1] * (w / 2 + 0.4), p.y + t[0] * (w / 2 + 0.4)))
        q = [p if not AVENUE.buffer(0.6).contains(Point(p)) else tuple(shapely.get_coordinates(shapely.shortest_line(AVENUE.buffer(0.7).boundary, Point(p)))[0]) for p in q]
        good = [9 < walkable.distance(Point(p)) < 150 and not keep.contains(Point(p)) and not len(tree.query(Point(p), predicate="dwithin", distance=0.3)) for p in q]; y = [P.ground(*p) for p in q]; h = [float(r.uniform(6.6, 8.2)) for _ in q]
        for i, (x, z) in enumerate(q):
            if not good[i]: continue
            K.cyl("ar_pole", (x, z), 0.13, y[i] - 0.5, y[i] + h[i], 5, 0.09, caps=False); n += 1
            if i + 1 < len(q) and good[i + 1]:
                a, b = np.array([x, y[i] + h[i], z]), np.array([q[i + 1][0], y[i + 1] + h[i + 1], q[i + 1][1]])
                for drop, sag, thick in ((0.2, 0.7, 0.03), (1.2, 1.1, 0.07)):
                    m = [a + (b - a) * u - [0, drop + sag * 4 * u * (1 - u), 0] for u in (0, 0.33, 0.67, 1)]
                    for p, o in zip(m, m[1:]): v = [0, thick, 0]; side = (float((b - a)[2]), 0, -float((b - a)[0])); K.poly("ar_wire", [p, o, o + v, p + v], side); K.poly("ar_wire", [p, o, o + v, p + v], tuple(-t for t in side))
    print("  around poles", n)


def level(x, z, turn=lambda a, b, c: (a, b, c)):
    """For K.transform: moves a building that is made at the origin or in place, and keeps it level on the slope at (x, z)."""
    y = P.ground(x, z) + terrain.lift(x, z)
    def f(a, b, c): p = turn(a, b, c); return p[0], p[1] + y - float(terrain.building(p[0], p[2])[0]), p[2]
    return f


def depot(K):
    """Garage east of the open field: one storey, 3.8 m by its shadow on the satellite view, two open bays towards the field (fair_7.jpg), a flat deck with low cross walls."""
    x0, x1, z0, z1, top, dk = -110.4, -102.3, -131.0, -119.9, 3.8, 3.2; bays = ((-129.9, -126.6), (-126.0, -122.7)); w = "ar_white_old"
    K.box(w, x0, x1, -1, top, z0, z1, "xyY"); K.box("ar_deck", x0 + 0.2, x1 - 0.2, dk - 0.1, dk, z0 + 0.2, z1 - 0.2, "yxXzZ")
    for a, b in ((z0, bays[0][0]), (bays[0][1], bays[1][0]), (bays[1][1], z1)): K.box(w, x0, x0 + 0.25, -1, 2.4, a, b, "yYX" + ("z" if a == z0 else "") + ("Z" if b == z1 else ""))
    K.box(w, x0, x0 + 0.2, 2.4, top, z0, z1, "zZ"); K.box(w, x1 - 0.2, x1, dk, top, z0, z1, "yXzZ"); K.box(w, x0 + 0.2, x1 - 0.2, dk, top, z0, z0 + 0.2, "yzxX"); K.box(w, x0 + 0.2, x1 - 0.2, dk, top, z1 - 0.2, z1, "yZxX")
    K.box(w, -106.3, -106.1, dk, dk + 0.35, z0 + 0.2, z1 - 0.2, "yzZ"); K.box(w, x0 + 0.2, x1 - 0.2, dk, dk + 0.33, -125.6, -125.4, "yxX")
    a, b, c = bays[0][0] - 0.5, bays[1][1] + 0.5, -104.6                                              # the room behind the bays
    K.poly("ar_clad_base", [(c, 0, a), (c, 0, b), (c, 2.8, b), (c, 2.8, a)], (-1, 0, 0)); K.poly("ar_clad_base", [(x0, 0.03, a), (c, 0.03, a), (c, 0.03, b), (x0, 0.03, b)], (0, 1, 0)); K.poly("ar_clad_base", [(x0 + 0.2, 2.8, a), (c, 2.8, a), (c, 2.8, b), (x0 + 0.2, 2.8, b)], (0, -1, 0))
    for z, s in ((a, 1), (b, -1)): K.poly("ar_clad_base", [(x0 + 0.25, 0, z), (c, 0, z), (c, 2.8, z), (x0 + 0.25, 2.8, z)], (0, 0, s))
    K.box("ar_clad_base", x0 + 0.2, -102.6, -1, 2.9, -133.6, z0, "yZ", "ar_deck"); K.poly("ar_dark", [(x0 + 0.19, 0.1, -133.1), (x0 + 0.19, 0.1, -131.4), (x0 + 0.19, 2.3, -131.4), (x0 + 0.19, 2.3, -133.1)], (-1, 0, 0))
    g = K.group; K.group = g.removesuffix("_d") + "_d"; parts.rail(K, "ar_steel", [(x0 + 0.1, top, z0 + 0.1), (x0 + 0.1, top, z1 - 0.1)], 0.9, 0.02, 2, 4); K.group = g


def long_shed(K):
    """Long shed south-west of the Professional Schools Building: outline from the satellite view, height from its shadow there."""
    from b_around import gable, Wall
    K.group = "around_long_shed"; a, c, H, r = 17.0, 4.35, 6.3, 1.0; x, z = -331.95, -112.5
    with K.transform(level(x, z, parts.turned(x, z, 21.4))):
        K.box("ar_white_old", -a + 0.2, a - 0.2, -1.6, H, -c + 0.15, c - 0.15, "yY"); gable(K, "ar_roof_shed", -a, a, -c, c, H, r, along="x", soffit="ar_roof_shed", thick=0.08)
        for q, s in ((-a + 0.2, -1), (a - 0.2, 1)): K.poly("ar_white_old", [(q, H, -c + 0.15), (q, H, c - 0.15), (q, H + r - 0.08, 0)], (s, 0, 0))
        K.box("ar_white", -a, a, H + r - 0.02, H + r + 0.1, -0.25, 0.25, "y")
        for f, q in (("X", a - 0.2), ("x", -a + 0.2)): Wall(K, q, 0, c if f == "X" else -c, f).quad("ar_shutter", 2.6, 6.1, 0, 3.6, 0.04)


def station(K):
    """Petrol station west of the School for Ministers: flat canopy with a coloured edge, a small shop, a tall sign without a name."""
    x0, x1, z0, z1 = -363.0, -341.5, 172.2, 182.0; K.group = "around_station"
    with K.transform(level(-352, 178)):
        K.box("ar_sign_white", x0, x1, 4.6, 5.5, z0, z1, "", "ar_far_roof"); K.box("ar_navy_paint", x0 - 0.03, x1 + 0.03, 4.75, 5.0, z0 - 0.03, z1 + 0.03, "yY"); K.box("ar_red_paint", x0 - 0.03, x1 + 0.03, 5.08, 5.18, z0 - 0.03, z1 + 0.03, "yY")
        for x in (-359.5, -345.0): K.box("ar_sign_white", x - 0.25, x + 0.25, -1.2, 4.6, 176.9, 177.4, "yY"); K.box("ar_red_paint", x + 1.2, x + 2.0, -1, 1.7, 176.8, 177.5, "y")
        K.box("ar_sign_white", -361.0, -346.0, -1.5, 3.6, 161.0, 167.0, "y", "ar_far_roof"); K.box("ar_glass_grey", -360.4, -349.0, 0.2, 2.6, 167.0, 167.03, "z"); K.box("ar_steel", -339.6, -339.3, -1.5, 9.5, 184.0, 184.3, "y"); K.box("ar_navy_paint", -340.6, -338.3, 6.6, 9.4, 183.9, 184.4)


def pale_wall(K):
    """Tall concrete wall with buttresses behind the barangay, as on the aerial photograph from the south-west."""
    K.group = "around_wall"; q = [(150, -434), (258, -296), (238, -254)]
    for (ax, az), (bx, bz) in zip(q, q[1:]):
        L = math.hypot(bx - ax, bz - az); n = round(L / 8.5); u = ((bx - ax) / L, (bz - az) / L); m = (-u[1], u[0]) if u[1] * (80 + ax) - u[0] * az > 0 else (u[1], -u[0])
        for i in range(n):
            a, b = L * i / n, L * (i + 1) / n; p, r = ((ax + u[0] * t, az + u[1] * t) for t in (a, b)); g = [relief.relief(*p), relief.relief(*r)]; top = LOW + max(g) + 8.6; c = (p[0] + m[0] * 0.45, p[1] + m[1] * 0.45)
            def side(s, t, n_, d=0.0): K.poly("ar_wall_pale", [(s[0], LOW - 0.12, s[1]), (t[0], LOW - 0.12, t[1]), (t[0], top - d - relief.relief(*t), t[1]), (s[0], top - d - relief.relief(*s), s[1])], (n_[0], 0, n_[1]))
            e = [(q_[0] + u[0] * 0.3 * k, q_[1] + u[1] * 0.3 * k) for q_ in (p, c) for k in (-1, 1)]; side(p, r, m); side(e[2], e[3], m, 0.4); side(e[0], e[2], (-u[0], -u[1]), 0.4); side(e[1], e[3], u, 0.4)


# ------------------------------------------------------------------ lanes, trees and skyline
def lanes(K, poly, tree, d, walkable):
    """Concrete of the barangay's lanes and yards, a hand above the soil; goes with the ground groups because it follows the slope."""
    K.group = "ground_around"; quarter = Polygon([(-101, -167), (-96, -142), (-84, -116), (-62, -78), (-40, -77.5), (20, -77), (70, -78), (118, -82), (140, -104), (160, -110), (168, -160), (176, -236), (90, -262), (40, -246), (-30, -238), (-52, -212), (-84, -190)])
    y = lambda x, z: P.ground(x, z) + 0.05; streets = []
    for r in d["roads"]:
        l = LineString(_open(r)); w = r[0] / 10
        if w >= 3 and l.distance(walkable) < 260: streets.append(l.simplify(0.8).buffer(w / 2, 2, cap_style=2))
    try: from b_ground import outlines; ext = outlines()["extent"].buffer(0.3)
    except ImportError: ext = Polygon()
    road = unary_union(streets).difference(ext).buffer(0).simplify(0.5); yard = quarter.difference(road).difference(ext)
    # paved ground round the dormitories in the east, trodden earth behind the shops on the avenue, forecourts in the west
    paved = unary_union([box(101.5, 101, 177, 183.4), box(56, 141, 101.5, 183.4), box(98.4, 68, 178, 96)]).difference(ext).difference(road); earth = Polygon([(-114, 186.4), (-106, 165), (-90, 140), (-60, 141), (-34, 143), (-14, 142), (-12.4, 186.4)]).difference(ext)
    town = unary_union([p.buffer(6.5, 1, join_style=2) for p in poly if p.distance(walkable) < 330]).buffer(3, 1).buffer(-3, 1).simplify(2.0).difference(unary_union([quarter, ext, road, paved, earth])).difference(box(-347, -242, 172, 217))
    # Nothing lies under the houses. Near the campus the slope step cuts the surface finely; farther out it is a mesh of its own, as coarse as the slope allows.
    solid = unary_union([p.buffer(-0.2, join_style=2) for p in poly if p.distance(walkable) < 345]); near = walkable.buffer(60, 4).simplify(1.0); shapely.prepare(near); far = "around_yards"

    def piece(mat, q, x, z, size):
        """One square of the far mesh, divided until it is flat to within 5 cm."""
        q = q.intersection(box(x, z, x + size, z + size))
        if q.is_empty or q.area < 0.4: return
        if size > 7:
            X, Z = np.meshgrid(np.linspace(x, x + size, max(3, int(size / 4) + 1)), np.linspace(z, z + size, max(3, int(size / 4) + 1))); h = terrain.ground(X.ravel(), Z.ravel()); A = np.c_[X.ravel() - x, Z.ravel() - z, np.ones(X.size)]; k, *_ = np.linalg.lstsq(A, h, rcond=None)
            if np.abs(A @ k - h).max() > 0.05: [piece(mat, q, x + i * size / 2, z + j * size / 2, size / 2) for i in (0, 1) for j in (0, 1)]; return
        K.group = far; K.flat(mat, q.simplify(0.2), lambda x, z: P.ground(x, z) + 0.16)

    for g, mat, step in ((town, "ar_yard", 48.0), (yard, "ar_yard", 24.0), (paved, "ar_yard", 24.0), (earth, "ar_earth", 24.0), (road, "ar_lane", 24.0)):
        g = g.difference(solid).difference(AVENUE); x0, z0, x1, z1 = g.bounds
        for i in range(int((x1 - x0) // step) + 1):
            for j in range(int((z1 - z0) // step) + 1):
                q = g.intersection(box(x0 + i * step, z0 + j * step, x0 + (i + 1) * step, z0 + (j + 1) * step))
                if q.is_empty: continue
                a, b = q.intersection(near), q.difference(near)
                if a.area > 0.4: K.group = "ground_around"; K.flat(mat, a.simplify(0.25), y)
                if b.area > 0.4: piece(mat, b, x0 + i * step, z0 + j * step, step)
    for (g, _), (V, *_) in K.parts.items():                                   # the far mesh follows the ground, not the level areas of buildings
        if g == far: v = np.array(V); v[:, 1] += terrain.ground(v[:, 0], v[:, 2]) - terrain.building(v[:, 0], v[:, 2]); V[:] = [tuple(p) for p in v.tolist()]


LEAVES = ("ar_canopy", "ar_canopy_b", "ar_canopy_c")
KINDS = ["mango", "mango_young", "narra", "narra_young", "small_tree", "talisay", "palm_coconut", "banana", "airy_tree"]


def trees(T, K, D, poly, tree, walkable, d):
    """Copies of the campus trees near by, rough crowns farther out, and a closed canopy where woods are not seen from the ground."""
    r = np.random.default_rng(5); clear = [Polygon(_open(c, 0)).buffer(0) for c in d["open"]]; clear = unary_union([AVENUE.buffer(1.5)] + clear + [LineString(_open(c)).buffer(c[0] / 20 + 1) for c in d["roads"]]); shapely.prepare(clear); shapely.prepare(walkable)
    # every tree inside this rectangle is listed by the plants module
    keep = unary_union([box(-347, -242, 172, 217), box(-2, 222, 72, 272), box(133, 25, 180, 96), Polygon([(-101, -167), (118, -82), (160, -110), (176, -236), (40, -262), (-84, -250)])]); shapely.prepare(keep); area = shapely.area(np.array(poly, dtype=object)); count = 0

    def add(mat, group, pts, smooth=True):
        p = np.array(pts[:3], float)
        if np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) < 1e-4: return
        K.group = group; V, F, U, S = K._p(mat); a = len(V); V.extend(pts); F.append(tuple(range(a, a + len(pts)))); U.extend((p[0] / 8, (p[2] + p[1]) / 8) for p in pts); S.append(smooth)

    share = np.array([[int(v) for v in row] for row in d["green"]["rows"]]) / 9.0                          # tree tops as seen from the air
    seen = lambda x, z: share[np.clip((z + 960) // 60, 0, share.shape[0] - 1).astype(int), np.clip((x + 1080) // 60, 0, share.shape[1] - 1).astype(int)]

    def crown(x, z, R_, H, seed):
        """Round tree top of uneven outline, seven sides, on a dark foot."""
        q = np.random.default_rng(seed); g = square(x, z, True); m = LEAVES[seed % 3]; n = 7; t = 2 * math.pi * (np.arange(n) + q.uniform(-0.2, 0.2, n)) / n + q.uniform(0, 6); ring = lambda a, b, w: [(x + R_ * a * k * math.cos(e), LOW + H * b * l, z + R_ * a * k * math.sin(e)) for e, k, l in zip(t + w, q.uniform(0.68, 1.22, n), q.uniform(0.8, 1.15, n))]
        lo, hi = ring(0.95, 0.30, 0.0), ring(0.62, 0.86, math.pi / n); top = (x + R_ * q.uniform(-0.2, 0.2), LOW + H, z + R_ * q.uniform(-0.2, 0.2))
        for i in range(n): j = (i + 1) % n; add(m, g, [lo[j], lo[i], hi[i]]); add(m, g, [lo[j], hi[i], hi[j]]); add(m, g, [hi[j], hi[i], top])

    from kit import fbm
    noise = fbm(256, 20, 3, 77); rank = np.argsort(np.argsort(noise.ravel())).reshape(noise.shape) / noise.size; patch = lambda x, z: 0.86 * rank[((z + 960) / 8).astype(int) % 256, ((x + 1080) / 8).astype(int) % 256] + 0.14 * r.random(len(x))      # even from 0 to 1, but in patches
    step = 21.0; xs, zs = np.arange(-1080, 900, step), np.arange(-960, 960, step); X, Z = np.meshgrid(xs, zs); X = (X + r.uniform(-0.4, 0.4, X.shape) * step).ravel(); Z = (Z + r.uniform(-0.4, 0.4, Z.shape) * step).ravel(); pts = shapely.points(X, Z); away = shapely.distance(walkable, pts)
    ok = (away >= 250) & (away < 900) & ~shapely.contains_xy(keep, X, Z) & ~shapely.contains_xy(clear, X, Z) & (patch(X, Z) < np.clip(1.35 * seen(X, Z) - 0.12, 0.03, 1)); i = np.nonzero(ok)[0]; ok[i[tree.query(pts[i], predicate="dwithin", distance=0.8)[0]]] = False
    for i in np.nonzero(ok)[0]: crown(float(X[i]), float(Z[i]), min(4.5 + 9.5 * r.random() ** 1.5, 1.5 + 0.8 * float(AVENUE.distance(pts[i]))), r.uniform(6.0, 13.5), int(i))
    print("  around far trees", int(ok.sum()))
    for step, a0, a1 in ((11.0, 0, 250),):
        xs, zs = np.arange(-1080, 900, step), np.arange(-960, 960, step); X, Z = np.meshgrid(xs, zs); X = X + r.uniform(-0.27, 0.27, X.shape) * step; Z = Z + r.uniform(-0.27, 0.27, Z.shape) * step; pts = shapely.points(X, Z); away = shapely.distance(walkable, pts); ok = (away >= a0) & (away < a1) & ~shapely.contains_xy(keep, X, Z) & ~shapely.contains_xy(clear, X, Z)
        idx = np.nonzero(ok.ravel())[0]; near = tree.query(pts.ravel()[idx], predicate="dwithin", distance=2.2); full = np.zeros(ok.size, bool); full[idx[near[0]]] = True; free = ok & ~full.reshape(ok.shape); dens = np.zeros(ok.shape); q = tree.query(pts.ravel()[idx], predicate="dwithin", distance=32); np.add.at(dens.reshape(-1), idx[q[0]], area[q[1]]); green = free & (dens / (math.pi * 32 ** 2) < 0.22)
        pad = np.pad(green.astype(int), 1); around = sum(pad[1 + a : pad.shape[0] - 1 + a, 1 + b : pad.shape[1] - 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)) - green; wood = green & (around >= 5) & (away > 95)
        # skin of domes: high over each trunk, lower between two, lowest where four meet, down to the ground at the edge
        I_, J_ = wood.shape; H = r.uniform(7.0, 11.0, wood.shape); big = lambda a, m: np.pad(a, 1, mode=m); w, h, x_, z_ = big(wood, "constant"), big(H, "edge"), big(X, "reflect"), big(Z, "reflect")
        four = lambda a: a[:-1, :-1] + a[1:, :-1] + a[:-1, 1:] + a[1:, 1:]; n4 = four(w.astype(int)); cx, cz = four(x_) / 4, four(z_) / 4; ch = np.where(n4 == 4, four(h) / 4 * r.uniform(0.50, 0.68, n4.shape), four(h) / 4 * 0.36)
        side = w[1:-1, :-1] & w[1:-1, 1:]; sh = (h[1:-1, :-1] + h[1:-1, 1:]) / 2 * np.where(side, r.uniform(0.70, 0.86, side.shape), 0.42); flat = w[:-1, 1:-1] & w[1:, 1:-1]; fh = (h[:-1, 1:-1] + h[1:, 1:-1]) / 2 * np.where(flat, r.uniform(0.70, 0.86, flat.shape), 0.42)
        for i, j in zip(*np.nonzero(wood)):
            C = lambda a, b: (cx[a, b], LOW + ch[a, b], cz[a, b]); M = lambda p, q, y: ((p[0] + q[0]) / 2, LOW + y, (p[2] + q[2]) / 2); c = [C(i, j), C(i + 1, j), C(i + 1, j + 1), C(i, j + 1)]; e = [M(c[0], c[1], sh[i, j]), M(c[1], c[2], fh[i + 1, j]), M(c[2], c[3], sh[i, j + 1]), M(c[3], c[0], fh[i, j])]
            ring = [p for pair in zip(c, e) for p in pair]; g = square(X[i, j], Z[i, j], step > 12); m = LEAVES[int(r.integers(3))]; top = (X[i, j], LOW + H[i, j], Z[i, j])
            for k in range(8): add(m, g, [ring[k], ring[(k + 1) % 8], top])
            for k, there in enumerate((side[i, j], flat[i + 1, j], side[i, j + 1], flat[i, j])):
                if not there: [add("ar_canopy_dark", g, [q, p, (p[0], LOW - 1, p[2]), (q[0], LOW - 1, q[2])], False) for p, q in ((c[k], e[k]), (e[k], c[(k + 1) % 4]))]
        for i, j in zip(*np.nonzero(free & ~wood)):
            x, z = float(X[i, j]), float(Z[i, j])
            if r.random() > (0.62 if green[i, j] and away[i, j] < 95 else 0.42 * float(seen(np.array(x), np.array(z)))): continue
            k = str(r.choice(KINDS, p=[0.22, 0.2, 0.12, 0.13, 0.12, 0.06, 0.05, 0.04, 0.06])); D.put(k, x, z, float(r.uniform(0, 6.28)), float(r.uniform(0.75, 1.1)), y=P.ground(x, z)); count += 1
    print("  around trees as copies", count)


def slab_block(K, x, z, w, d, h, turn, mat, base=0.0, cell=(3.2, 3.1), roof="ar_far_roof"):
    """Block with a picture of windows, repeated. (x, z) is its middle, base its foot above the road in front of the Main Building."""
    a = math.radians(turn); u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a)); c = [(x + u[0] * s * w / 2 + v[0] * t * d / 2, z + u[1] * s * w / 2 + v[1] * t * d / 2) for s, t in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    for (ax, az), (bx, bz), L in zip(c, c[1:] + c[:1], (w, d, w, d)): r = round(L / cell[0]) / 8, round(h / cell[1]) / 8; K.poly(mat, [(ax, base, az), (bx, base, bz), (bx, base + h, bz), (ax, base + h, az)], ((ax + bx) / 2 - x, 0, (az + bz) / 2 - z), [(0, 0), (r[0], 0), r, (0, r[1])])
    K.poly(roof, [(px, base + h, pz) for px, pz in c], (0, 1, 0), [(0, 0)] * 4)


def _land(path):
    """City seen from far away: tree tops with roofs between them."""
    from PIL import Image, ImageDraw
    from kit import fbm
    n = 1024; a = fbm(n, 24, 5, 91); b = fbm(n, 5, 4, 92); r = np.random.default_rng(12); g = (np.array([0.20, 0.25, 0.16]) + (a[..., None] - 0.5) * 0.34 + (b[..., None] - 0.5) * 0.10); im = Image.fromarray((np.clip(g, 0.03, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for _ in range(5200):
        x, y = r.uniform(0, n, 2)
        if b[int(y), int(x)] < 0.47: continue
        w, h = r.uniform(4, 13), r.uniform(4, 11); c = r.choice([(176, 172, 164), (142, 138, 131), (122, 88, 70), (150, 84, 74), (118, 146, 150), (206, 202, 194), (108, 124, 148), (98, 74, 60)]); d.rectangle([x + 1, y - 2, x + w + 1, y + h - 2], fill=(30, 34, 28)); d.rectangle([x, y, x + w, y + h], fill=tuple(int(v * r.uniform(0.8, 1.05)) for v in c))
    im.save(path); return path


def _facade(path):
    from PIL import Image, ImageDraw
    n = 1024; im = Image.new("RGB", (n, n), (232, 229, 222)); d = ImageDraw.Draw(im); r = np.random.default_rng(3); s = n // 8
    cloth = [(150, 90, 80), (110, 130, 150), (190, 180, 160), (120, 140, 110)]
    for i in range(8):
        for j in range(8):
            x, y = i * s, j * s; t = r.uniform(0.65, 1.3); g = tuple(int(v * t) for v in (54, 64, 70)); k = r.random(); d.line([(x, y + s - 3), (x + s, y + s - 3)], fill=(196, 192, 184), width=5)
            u = x + s * r.uniform(0.05, 0.95); d.line([(u, y), (u, y + s * r.uniform(0.1, 0.9))], fill=(212, 208, 199), width=6)      # rain run
            if k < 0.12: continue                                                            # blank wall
            l, w, top, low = (r.uniform(0.08, 0.2), r.uniform(0.62, 0.8), 0.24, 0.72) if k < 0.6 else (r.uniform(0.2, 0.42), r.uniform(0.3, 0.42), r.uniform(0.22, 0.34), 0.7) if k < 0.85 else (0.05, 0.9, 0.16, 0.86)
            q = [x + s * l, y + s * top, x + s * min(0.97, l + w), y + s * low]; d.rectangle(q, fill=g); [d.line([(u, q[1]), (u, q[3])], fill=(188, 186, 178), width=4) for u in np.linspace(q[0], q[2], 2 + int(w * 4))[1:-1]]
            if r.random() < 0.35: u = q[0] + (q[2] - q[0]) * r.uniform(0.3, 0.6); d.rectangle([q[0] + 3, q[1] + 3, u, q[3] - 3], fill=tuple(int(v) for v in r.choice([(160, 150, 134), (110, 124, 132), (184, 178, 164)])))
            if k >= 0.85: d.rectangle([x + s * 0.03, y + s * 0.62, x + s * 0.97, y + s * 0.88], fill=(212, 207, 196)); [d.rectangle([x + s * o, y + s * 0.42, x + s * (o + 0.1), y + s * 0.62], fill=cloth[int(r.integers(4))]) for o in r.uniform(0.1, 0.8, int(r.integers(0, 4)))]      # balcony, washing
            elif r.random() < 0.3: d.rectangle([x + s * 0.55, y + s * 0.75, x + s * 0.78, y + s * 0.89], fill=(176, 174, 168))
    im.save(path); return path


def skyline(K):
    """Towers and landmarks beyond the houses. Directions and heights were measured in photographs taken from a drone."""
    K.group = "around_far"; B = lambda *a, **k: slab_block(K, *a, **k); L = np.linspace(-1, 1, 13); ring = [(t, -1) for t in L[:-1]] + [(1, t) for t in L[:-1]] + [(-t, 1) for t in L[:-1]] + [(-1, -t) for t in L[:-1]]
    for (r0, r1, m) in ((698, 1150, "ar_land"), (1150, 2000, "ar_land"), (2000, 4200, "ar_land")):         # land beyond the modelled square
        for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]): q = [(a * r0, -1.7, b * r0), (c * r0, -1.7, d * r0), (c * r1, -1.7, d * r1), (a * r1, -1.7, b * r1)]; K.poly(m, q, (0, 1, 0), [(x / 420, z / 420) for x, _, z in q])
    with K.transform(lambda x, y, z: (x, y - relief.relief(x, z), z)): towers(K, B); horizon(K)


def _stripes(path):
    """Front of a residential tower: upright bands of glass and balconies between pale piers."""
    from PIL import Image, ImageDraw
    n = 1024; im = Image.new("RGB", (n, n), (226, 224, 218)); d = ImageDraw.Draw(im); r = np.random.default_rng(9); s = n // 8
    for i in range(8):
        x = i * s; a, b = x + s * r.uniform(0.12, 0.3), x + s * r.uniform(0.66, 0.9); g = tuple(int(v * r.uniform(0.75, 1.25)) for v in (70, 82, 92)); d.rectangle([a, 0, b, n], fill=g)
        for j in range(8): d.rectangle([a, j * s, b, j * s + s * (0.34 if i % 3 == 1 else 0.12)], fill=(204, 201, 193)); r.random() < 0.3 and d.rectangle([a + 5, j * s + s * 0.4, (a + b) / 2, (j + 1) * s - 5], fill=(156, 152, 142))
    im.save(path); return path


def _bands(path):
    """Front of the flats in the west: rows of windows between white bands."""
    from PIL import Image, ImageDraw
    n = 1024; s = n // 8; im = Image.new("RGB", (n, n), (243, 236, 216)); d = ImageDraw.Draw(im); r = np.random.default_rng(6)
    for j in range(8):
        d.rectangle([0, j * s + s * 0.74, n, j * s + s * 0.92], fill=(250, 248, 242))
        for i in range(8): g = int(r.uniform(60, 105)); d.rectangle([i * s + s * 0.1, j * s + s * 0.26, i * s + s * 0.92, j * s + s * 0.74], fill=(g, g + 6, g + 6)); d.line([(i * s + s * 0.5, j * s + s * 0.26), (i * s + s * 0.5, j * s + s * 0.74)], fill=(214, 210, 198), width=6); r.random() < 0.35 and d.rectangle([i * s + s * 0.12, j * s + s * 0.3, i * s + s * 0.48, j * s + s * 0.72], fill=(188, 180, 162))
    im.save(path); return path


def horizon(K):
    """City beyond the modelled square, out to 4 km: fronts of houses and tree tops, fewer and wider with distance, and the mountains in the east as a far line."""
    r = np.random.default_rng(44); n = 3500; az = r.uniform(0, 2 * math.pi, n); far = 760 * (4100 / 760) ** r.uniform(0, 1, n); roofs = ["ar_far_roof", "ar_far_rust", "ar_far_grey", "ar_far_grey", "ar_far_red"]; walls = ["ar_far_white", "ar_far_beige", "ar_far_sand", "ar_far_cement", "ar_far_cement", "ar_far_rose"]
    for a, d, tree in zip(az, far, r.random(n) < 0.5):
        x, z = -80 + d * math.sin(a), 40 - d * math.cos(a); u, v = (math.cos(a), math.sin(a)), (math.sin(a), -math.cos(a)); at = lambda s, h, t=0.0: (x + u[0] * s + v[0] * t, h, z + u[1] * s + v[1] * t)
        if tree:                                                                          # a row of tree tops, seen from the campus
            w = r.uniform(12, 40) * (0.8 + d / 1900); h = r.uniform(6, 12) * (0.9 + d / 7000); k = 6; top = [at((i / k - 0.5) * w, -1.7 + h * (0.3 if i in (0, k) else r.uniform(0.62, 1.0)), w * 0.2 * (i % 2)) for i in range(k + 1)]; m = LEAVES[int(r.integers(3))]
            K.poly(m, [at(-w * 0.5, -1.9), at(w * 0.5, -1.9), *top[::-1]], (-v[0], 0.4, -v[1]), [(p[0] / 9 + p[2] / 9, p[1] / 9) for p in (at(-w * 0.5, -1.9), at(w * 0.5, -1.9), *top[::-1])])
        else:
            w = r.uniform(9, 24) * (0.8 + d / 2200); h = (r.uniform(4, 9) if r.random() < 0.86 else r.uniform(11, 24)) * (0.9 + d / 7000); q = r.uniform(-0.5, 0.5) * w; b = r.integers(8) / 8; uv = lambda W: [(b, b), (b + round(W / 3.2) / 8, b), (b + round(W / 3.2) / 8, b + max(1, round(h / 3.1)) / 8), (b, b + max(1, round(h / 3.1)) / 8)]
            K.poly(str(r.choice(walls)), [at(-w / 2, -1.9), at(w / 2, -1.9, q), at(w / 2, -1.7 + h, q), at(-w / 2, -1.7 + h)], (-v[0], 0, -v[1]), uv(w)); K.poly(str(r.choice(roofs)), [at(-w / 2 - 0.5, -1.7 + h, -0.5), at(w / 2 + 0.5, -1.7 + h, q - 0.5), at(w / 2 + 0.5, 0.6 + h, q + w * 0.6), at(-w / 2 - 0.5, 0.6 + h, w * 0.6)], (-v[0] * 0.3, 1, -v[1] * 0.3))
    # mountains 15 to 25 km away stand at the edge of the model, so their bluish colour already holds the air in front of them
    N = 150; line = lambda t: sum(c * math.sin(k * t * 2 * math.pi + p) for k, c, p in ((3, 0.30, 1.0), (7, 0.22, 2.1), (13, 0.13, 0.4), (29, 0.07, 3.0))); H = [6 + (62 + 70 * line(i / N)) * math.sin(math.pi * i / N) ** 0.5 for i in range(N + 1)]; A = [math.radians(8 + 142 * i / N) for i in range(N + 1)]; p = [(4150 * math.sin(a), -4150 * math.cos(a)) for a in A]
    for i in range(N): K.poly("ar_mountain", [(p[i][0], -2, p[i][1]), (p[i + 1][0], -2, p[i + 1][1]), (p[i + 1][0], max(4, H[i + 1]), p[i + 1][1]), (p[i][0], max(4, H[i]), p[i][1])], (-p[i][0], 0, -p[i][1]))


def towers(K, B):
    """Heights here count from the road in front of the Main Building."""
    # west, along the avenue towards Commonwealth
    
    for (ax, az), (bx, bz), h in (((-850, 79.5), (-848, 56), 49), ((-848, 56), (-882, 5), 49), ((-883, 110), (-852, 84), 47)):      # condominium of three wings, edges measured on two solved drone photographs
        L = math.hypot(bx - ax, bz - az); u = ((bx - ax) / L, (bz - az) / L); m = (u[1], -u[0]) if u[1] < 0 or abs(u[1]) > 2 else (-u[1], u[0]); m = m if m[0] < 0 else (-m[0], -m[1]); x, z = (ax + bx) / 2 + m[0] * 8, (az + bz) / 2 + m[1] * 8; T = math.degrees(math.atan2(u[1], u[0])); B(x, z, L, 16, h, T, "ar_flats", -6, cell=(3.2, 3.0)); [(B(x + u[0] * o, z + u[1] * o, 9, 9, 3.4, T, "ar_flats", h - 6), B(x + u[0] * o, z + u[1] * o, 5, 5, 6.2, T, "ar_flats", h - 6)) for o in ((-L * 0.3, L * 0.3) if L > 40 else (0,))]
    B(-1010, 150, 150, 26, 40, -26, "ar_office", -6); B(-1010, 150, 151, 27, 6, -26, "ar_far_white", 34); B(-960, 160, 90, 40, 27, -8, "ar_far_blue", -6)
    B(-832, -172, 12, 26, 50, 8, "ar_far_white", -6); B(-1210, -479, 24, 30, 84, 20, "ar_far_cement", -6); [B(-1888 + 9 * math.cos(i * 2.0), 322 + 37 * i, 30, 27, h, 12 + 9 * (i % 2), "ar_tower_pale" if i % 2 else "ar_tower_grey", -8) for i, h in enumerate((84, 92, 78, 90, 70))]
    for az, el, wide, dist in ((221.5, 3.36, 0.85, 2400), (224.3, 2.27, 1.0, 2400), (226.6, 1.25, 2.7, 2300), (234.0, 0.70, 1.5, 2000), (237.3, 1.07, 3.7, 2100), (250.0, 0.42, 3.8, 1900), (243.0, 0.15, 1.2, 2300), (268.0, 0.25, 1.6, 2600), (275.0, 0.12, 2.2, 2700), (304.0, 0.15, 1.5, 2500), (318.0, 0.10, 2.4, 2300), (331.0, 0.18, 1.6, 2600), (352.0, 0.10, 2.8, 2700), (12.0, 0.12, 1.4, 2700), (31.0, 0.2, 1.8, 2500), (56.8, 1.07, 0.75, 1900), (62.5, 0.5, 2.6, 1700), (108.0, 0.6, 2.2, 1800), (131.0, 0.9, 1.4, 2000), (158.0, 0.5, 3.0, 1900), (171.0, 0.8, 1.0, 2100), (196.0, 0.7, 2.4, 2000)):
        a = math.radians(az); h = 50 + dist * math.tan(math.radians(el)); W = dist * math.radians(wide); q = np.random.default_rng(int(az * 10)); n = int(np.clip(round(W / 26), 2, 6)); W = max(W, 62.0)
        for i in range(n):                                                               # a group of towers of uneven height, width and depth
            o = (i + 0.5) / n - 0.5; w = W / n * q.uniform(0.6, 0.9); t = h + 8 if i == n // 2 else (h + 8) * q.uniform(0.5, 0.96); c = str(q.choice(["ar_tower_pale", "ar_tower_pale", "ar_tower_grey", "ar_tower_blue"])); e = q.uniform(-60, 60); x, z = -173 + (dist + e) * math.sin(a) + math.cos(a) * o * W, 47 - (dist + e) * math.cos(a) + math.sin(a) * o * W; T = az + q.uniform(-25, 25); B(x, z, w, q.uniform(18, 30), t, T, c, -8); k = q.random()
            if k < 0.35: B(x, z, w * q.uniform(0.3, 0.8), 12, q.uniform(3, 9), T, "ar_far_cement", t - 8)
            elif k < 0.55: B(x, z, w * 0.75, 16, t * 0.1, T, c, t - 8)
            elif k < 0.65: K.cyl("ar_steel", (x, z), 0.8, t - 8, t + 14, 4, 0.2, caps=False)
    # east: offices with great arches, temple with its spires, round pavilion, single spire
    B(640, -58, 34, 64, 30, 0, "ar_far_white", 11); B(690, 18, 40, 60, 24, 0, "ar_far_white", 12)
    for i in range(5):                                                                    # arches on the west front
        c = -82 + 12.0 * i; q = [(622.7, 13, c - 4.4), (622.7, 13, c + 4.4)] + [(622.7, 31 + 4.4 * math.sin(math.pi * k / 8), c + 4.4 * math.cos(math.pi * k / 8)) for k in range(9)]; K.poly("ar_glass_grey", q, (-1, 0, 0))
    spire = lambda x, z, r, y0, y1, y2, m="ar_far_wall": (K.cyl(m, (x, z), r, y0, y1, 10, r * 0.42, caps=False), K.cyl(m, (x, z), r * 0.42, y1, y1 + (y2 - y1) * 0.45, 8, r * 0.16, caps=False), K.cyl(m, (x, z), r * 0.12, y1 + (y2 - y1) * 0.45, y2, 6, 0.05, caps=False))
    K.box("ar_far_wall", 745, 806, 12, 38, -22, 40, "y"); [spire(x, z, r, y, y + 20, h) for x, z, r, y, h in ((772, 6, 9, 38, 82), (756, 2, 6, 36, 66), (790, 12, 5, 36, 62), (750, -18, 3.5, 34, 56), (750, 34, 3.5, 34, 56))]
    x, z = 706, 36; K.cyl("ar_far_wall", (x, z), 6, 12, 44, 14, caps=False); K.cyl("ar_far_wall", (x, z), 6, 44, 49, 18, 11, caps=False); K.cyl("ar_far_wall", (x, z), 11, 49, 51, 18); K.cyl("ar_far_wall", (x, z), 11.5, 53, 57, 18, 1.0); [spire(a, b, 0.8, 51, 55, 64) for a, b in ((x - 9, z - 5), (x - 9, z + 6))]; spire(x, z, 1.2, 56, 59, 66)
    K.box("ar_far_wall", 570, 596, 10, 24, 98, 124, "y"); spire(583, 111, 4.5, 24, 40, 68); [spire(a, b, 0.9, 24, 27, 34) for a in (571, 595) for b in (99, 123)]
    # white dome in the grounds of the research institute
    x, z = -163, 292; K.cyl("ar_far_wall", (x, z), 5.2, 7, 14.5, 18, caps=False)
    for i in range(4): a, b = i / 4 * math.pi / 2, (i + 1) / 4 * math.pi / 2; K.cyl("ar_far_wall", (x, z), 5.2 * math.cos(a), 14.5 + 5.0 * math.sin(a), 14.5 + 5.0 * math.sin(b), 18, max(0.03, 5.2 * math.cos(b)), caps=False)


def masts(K):
    """The television mast in the north-west, 237 m of red and white lattice, the radio mast by the transmitters and some lattice masts for phones."""
    from b_around import lattice
    with K.transform(lambda x, y, z: (x, y - relief.relief(x, z), z)): _masts(K, lattice)


def radio_mast(K):
    """Broadcasting tower east of the campus. Height, bands and taper from two solved drone photographs of February 2026: tip at 222 to 225 m, four legs, big frames with an inverted V."""
    K.group = "around_mast_radio"; cx, cz = 234.0, 121.5; g = float(relief.relief(cx, cz)) - 2.5; w = lambda y: 9.6 + (1.25 - 9.6) * min(1.0, (y - 17) / 190); at = lambda s, t, y: np.array([cx + s * w(y), y, cz + t * w(y)]); c4 = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for y0, y1, n, m in ((17, 53, 2, "ar_mast_red"), (53, 87, 2, "ar_mast_white"), (87, 123, 3, "ar_mast_red"), (123, 146, 2, "ar_mast_white"), (146, 164, 2, "ar_mast_red"), (164, 181, 3, "ar_mast_white"), (181, 207, 5, "ar_mast_red")):
        for i in range(n):
            a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n; r = 0.42 - 0.30 * (a - 17) / 190; a_ = g if a == 17 else a
            for p, q in zip(c4, c4[1:] + c4[:1]):
                A, B, P_, Q = at(*p, a), at(*p, b), at(*q, a), at(*q, b); top = (B + Q) / 2; K.tube(m, at(*p, a) * [1, 0, 1] + [0, a_, 0], B, r, 4); K.tube(m, B, Q, r * 0.6, 3); K.tube(m, A, top, r * 0.6, 3); K.tube(m, P_, top, r * 0.6, 3)
                if a < 146: K.tube(m, (A + B) / 2, (A + top) / 2, r * 0.4, 3); K.tube(m, (P_ + Q) / 2, (P_ + top) / 2, r * 0.4, 3); K.tube(m, (A + B) / 2, A * 0.25 + top * 0.75, r * 0.35, 3)
    for y, o in ((184, 0), (190, 1), (196, 2), (202, 3)): s, t = c4[o]; p = at(s, t, y); K.box("ar_mast_red", p[0] - 0.5, p[0] + 0.5, y, y + 3.2, p[2] - 0.5, p[2] + 0.5)       # aerials
    K.cyl("ar_mast_white", (cx, cz), 0.62, 207, 214, 8, caps=False); K.cyl("ar_mast_red", (cx, cz), 0.5, 214, 222, 8, 0.25)


def _masts(K, lattice):
    def mast(x, z, base, h, w0, w1, n, colours, r, name, big=False):
        K.group = "around_" + name; ys = np.linspace(0, h, n + 1)
        for i in range(n):
            y = [ys[i], ys[i + 1]]; w = lambda q: (w0 + (w1 - w0) * min(1, (q / h) ** 0.7)) / 2; lattice(K, colours[i * 7 // n % len(colours)] if len(colours) > 1 else colours[0], lambda q: [(x + s * w(q), base + q, z + t * w(q)) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))], y, r * (1 - 0.6 * i / n), r * 0.45, 3, big)
    mast(-874, -639, -4, 230, 26, 2.6, 21, ("ar_mast_red", "ar_mast_white"), 0.45, "mast", True); radio_mast(K)
    for x, z, b, h, c in ((-255, -478, -5, 48, ("ar_mast_red", "ar_mast_white")), (205, -330, 6, 42, ("ar_steel",)), (-418, 120, -2, 38, ("ar_steel",)), (60, 330, 7, 40, ("ar_mast_red", "ar_mast_white"))): mast(x, z, b, h, 3.0, 1.0, 7, c, 0.08, "mast_phone")


for _n, _f, _c, _o in (("ar_pole", "castcrete", "#8f8b84", {}), ("ar_far_rust", "plain", "#7d5746", {}), ("ar_far_grey", "plain", "#86827a", {}), ("ar_far_red", "plain", "#8c5148", {}), ("ar_mountain", "plain", "#8497ab", {}), ("ar_wire", "plain", "#1c1c1e", {}), ("ar_yard", "slab", "#8f8a80", dict(dirt=1.0, m=4.0)), ("ar_earth", "soil", "#85796a", {}), ("ar_lane", "roadconc", "#948f86", dict(joint=4.5, joint2=3.5, dirt=0.9)), ("ar_canopy", "lawn", "#363f21", dict(m=9.0, relief=300.0)), ("ar_canopy_b", "lawn", "#414a27", dict(m=9.0, relief=300.0)), ("ar_canopy_c", "lawn", "#2c351c", dict(m=9.0, relief=300.0)), ("ar_canopy_dark", "plain", "#1d2614", {}), ("ar_wall_pale", "castcrete", "#c3c4c2", dict(dirt=0.7, streak=0.8)), ("ar_far_cream", "smooth", "#ddd5bf", {}), ("ar_navy_paint", "metal", "#27417f", {}), ("ar_red_paint", "metal", "#b03a33", {}), ("ar_far_wall", "smooth", "#e7e5df", {}), ("ar_far_roof", "bitumen", "#8b8a86", {}), ("ar_mast_red", "metal", "#a8402f", {}), ("ar_mast_white", "metal", "#dcd9d2", {})): look.define(_n, _f, _c, **_o)


def build(K, D):
    from kit import TEX
    p = _facade(os.path.join(TEX, "ar_facade.png")); q = _stripes(os.path.join(TEX, "ar_tower.png"))
    for n, c in (("ar_tower_pale", "#d8d5cd"), ("ar_tower_grey", "#a7a9aa"), ("ar_tower_blue", "#8c9fb2")): look.define(n, "image", c, image=q, roughness=0.5)
    for n, c in (("ar_far_white", "#d3cdc1"), ("ar_far_beige", "#c6b594"), ("ar_far_sand", "#bfb09a"), ("ar_far_cement", "#a29d94"), ("ar_far_rose", "#c09c8a"), ("ar_far_dark", "#77808a"), ("ar_far_mint", "#cad5cb"), ("ar_far_blue", "#8fa3b5")): look.define(n, "image", c, image=p, roughness=0.6)
    look.define("ar_flats", "image", "#ece6d6", image=_bands(os.path.join(TEX, "ar_flats.png")), roughness=0.8); look.define("ar_office", "image", "#6f8380", image=q, roughness=0.35)
    look.define("ar_land", "image", "#ffffff", image=_land(os.path.join(TEX, "ar_land.png")), roughness=0.9)
    try: from b_ground import outlines; walkable = outlines()["walkable"].simplify(1.0)
    except ImportError: walkable = box(-320, -110, 130, 186)
    T = Town(K); poly, tree, lane, d = houses(T, walkable); mosque(T); T.settle(); lanes(K, poly, tree, d, walkable); trees(T, K, D, poly, tree, walkable, d); station(K); long_shed(K); wires(K, d, poly, tree, walkable); pale_wall(K); skyline(K); masts(K)
