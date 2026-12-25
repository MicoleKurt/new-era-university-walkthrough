"""The lie of the land. Every module works on site_plan.ground; at the end everything is lifted by the values given here.

relief(x, z)  smooth ground relief in metres, for ground, plants, cars, people, fences, covered walks
hold(x, z)    constant lift of the building that stands there, nan where there is none
lift(x, z)    hold where there is a building, relief elsewhere: for the vertices of building modules
All three take numbers or numpy arrays of any size.

relief.json holds a 4 m grid. It combines two public surface models (Copernicus GLO-30, SRTM) less the height of buildings and
trees with levels measured in photographs of the campus. The road in front of the Main Building is the zero level.
"""
import json
import os

import numpy as np

import site_plan as P

_G = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "relief.json")))
_A = (np.array(_G["cm"], np.float32) / 100).reshape(_G["nz"], _G["nx"])


def relief(x, z):
    u = np.clip((np.asarray(x, np.float64) - _G["x0"]) / _G["step"], 0, _G["nx"] - 1.001); w = np.clip((np.asarray(z, np.float64) - _G["z0"]) / _G["step"], 0, _G["nz"] - 1.001)
    i, j = u.astype(np.int64), w.astype(np.int64); a, b = u - i, w - j
    v = (_A[j, i] * (1 - a) + _A[j, i + 1] * a) * (1 - b) + (_A[j + 1, i] * (1 - a) + _A[j + 1, i + 1] * a) * b
    return float(v) if np.ndim(v) == 0 else v


def _rect(r, m=1.5):
    return [(r[0] - m, r[1] - m), (r[2] + m, r[1] - m), (r[2] + m, r[3] + m), (r[0] - m, r[3] + m)]


def _turned(c, length, width, deg, m=1.5):
    """Rectangle whose long side points `deg` degrees east of north."""
    a = np.radians(deg); ux, uz, vx, vz = np.sin(a), -np.cos(a), np.cos(a), np.sin(a); L, W = length / 2 + m, width / 2 + m
    return [(float(c[0] + ux * s * L + vx * t * W), float(c[1] + uz * s * L + vz * t * W)) for s, t in ((1, 1), (1, -1), (-1, -1), (-1, 1))]


def _holds():
    """(name, outline, lift). The first outline that contains a point counts. A pair instead of a number is the door whose ground level counts."""
    B = P.BUILDINGS; b = B.__getitem__; m, u, g, r = b("ministry"), b("unlad"), b("gate"), b("recreation")
    H = [("walk_bridge", _rect(b("walk_bridge")["roof"], 0.4), 0.0), ("walk_school", _rect(b("walk_school")["roof"], 0.4), (-103.5, 4.0)),
         ("main", _rect((-93.0, -46.0, 88.6, 11.5), 1.0), 0.0), ("covered_court", _rect(b("covered_court")["roof"]), 0.0), ("library_guard", _rect((72.3, 35.5, 75.8, 41.5), 0.3), (75.4, 39.2)), ("library", _rect((82.6, 36.0, 126.0, 70.5), 1.0), 2.0),
         ("integrated_court", _rect(b("integrated_court")["roof"], 0.6), 1.35), ("walk_lane", _rect((-111.1, -79.6, -100.8, -71.9), 0.3), 1.2), ("integrated", _rect((-230.0, -95.0, -111.0, -2.4), 0.5), 1.35), ("kiosks", _rect((-161.3, 2.8, -111.8, 10.7), 0.8), 1.3),
         ("professional", _turned((-271.3, -163.2), 104, 42, b("professional")["heading"], 2.5), -0.4), ("stage", _rect(b("stage")["roof"]), (-185.0, -112.0)),
         ("management", _rect(b("management")["roof"], 3.0), 6.9), ("management_annex", _rect(b("management_annex")["roof"], 2.0), 6.3), ("management_flat", _rect(b("management_flat")["walls"], 1.5), 6.3),
         ("lokal", [(float(x), float(z)) for x, z in b("lokal")["lot"]], 5.0), ("hall_lokal", _rect((-165.0, 38.0, -112.1, 81.5), 0.8), 4.6),
         ("recreation", _rect((r["roof"][0], 30.0, -225.0, 78.4), 0.4), 4.9), ("long_shed", _rect(m["long_shed"], 0.6), 4.85),
         ("gate", _rect((-14.0, 150.0, g["east"][2], 183.0)), 3.35),
         ("unlad_front", _rect(u["front"], 1.0), 6.2), ("unlad", _rect((-140.0, 111.5, -88.7, 167.8), 1.0), 6.2), ("unlad_yard", [(-140.7, 166.0), (-108.5, 167.0), (-112.0, 176.0), (-140.7, 176.0)], 6.2),
         ("ministry_parking", _rect(m["parking"], 1.0), (-229.0, 123.0)), ("ministry_gate_e", _rect((-263.0, 172.5, -244.0, 188.0), 0.8), (-248.0, 180.0)), ("ministry_gate_w", _rect((-321.0, 172.5, -308.0, 184.0), 1.0), (-317.0, 179.0)),
         ("ministry", _rect((-325.0, 90.0, -236.0, 158.5), 0.5), 4.75),
         ("brown", _rect((-326.5, -35.0, -285.0, 15.0), 1.0), 4.9), ("warehouse", _rect(b("warehouse")["roof"], 2.0), 2.5), ("warehouse_annex", _rect((-335.5, -89.0, -327.0, -58.0), 0.5), (-331.0, -73.0)), ("water_tower", _turned(b("water_tower")["at"], 9, 9, 0), 5.0),
         ("dzem", _rect(b("dzem")["roof"], 0.6), 4.2), ("barn", _rect((135.7, 27.8, 155.2, 54.0), 0.6), 2.4), ("dzem_office", _rect((146.2, 71.0, 168.0, 92.4), 0.6), 5.0), ("dorm_4", _turned((-121.0, -205.0), 58, 27, b("dorm_4")["heading"]), -1.3),
         ("dorm_yellow", _rect((105.4, 112.0, 122.2, 141.4), 0.9), 5.8), ("dorm_13", _rect((124.0, 112.0, 143.8, 137.4), 0.8), 6.6), ("dorm_12", _rect((148.2, 111.6, 171.6, 144.0), 0.9), 7.5), ("condominium", _rect((104.7, 152.8, 124.6, 178.8), 0.8), 6.5),
         ("dorm_b", _rect((126.2, 142.2, 145.8, 167.6), 0.8), 6.9), ("dorm_11", _rect((152.4, 148.6, 172.0, 174.2), 0.8), 7.9), ("grey_house", _rect((61.6, 143.8, 98.8, 179.8), 0.5), 4.8),
         # neighbours without an entry in the site plan
         ("house_north", _rect((73.2, 107.6, 98.0, 140.2), 0.9), 4.6), ("house_long", _turned((71.5, 118.8), 27.0, 10.6, 53, 0.9), 4.1), ("house_rose", _turned((52.4, 133.2), 21.6, 7.0, 47, 0.3), (52.0, 133.0)), ("house_tall", _rect((-57.2, 144.6, -48.8, 157.4), 0.5), (-53.0, 158.0)),
         ("shed_north", _rect((-99.6, -103.6, -63.4, -75.8), 0.4), (-98.0, -90.0)), ("shed_depot", _rect((-113.6, -130.6, -82.0, -107.6), 0.4), (-104.0, -118.0)), ("office_south", _rect((2.0, 227.0, 68.0, 268.6), 1.0), (35.0, 226.0))]
    H += [(f"dorm_blue_{i}", _turned((x, z), 2 * l, 2 * w, 90 + t, 0.9), (x, z)) for i, (x, z, l, w, t) in enumerate(((-84.5, -221.5, 21.0, 10.8, -49), (-52.5, -237.5, 20.5, 10.8, -47), (-110.5, -233.0, 18.0, 10.6, -44), (-74.5, -256.5, 18.0, 10.6, -44), (-30.0, -268.0, 30.0, 6.6, 42), (-113.0, -262.0, 16.0, 10.0, -44), (-140.0, -245.0, 16.0, 9.5, -44)))]
    return [(n, q, round(relief(*v), 2) if isinstance(v, tuple) else v) for n, q, v in H]


HOLD = _holds()


def _inside(q, x, z):
    c = np.zeros(x.shape, bool); n = len(q)
    for k in range(n):
        (ax, az), (bx, bz) = q[k], q[(k + 1) % n]
        if az != bz: c ^= ((az > z) != (bz > z)) & (x < (bx - ax) * (z - az) / (bz - az) + ax)
    return c


def hold(x, z):
    X, Z = np.broadcast_arrays(np.asarray(x, np.float64), np.asarray(z, np.float64)); s = X.shape; X, Z = X.ravel(), Z.ravel(); out = np.full(X.shape, np.nan)
    for _, q, h in reversed(HOLD):
        q = np.asarray(q); k = np.nonzero((X >= q[:, 0].min()) & (X <= q[:, 0].max()) & (Z >= q[:, 1].min()) & (Z <= q[:, 1].max()))[0]
        if len(k): out[k[_inside(q, X[k], Z[k])]] = h
    return float(out[0]) if s == () else out.reshape(s)


def lift(x, z):
    h = hold(x, z); return np.where(np.isnan(h), relief(x, z), h) if np.ndim(h) else (relief(x, z) if h != h else h)


def _clip(p, axis, v, side):
    """Keeps the part of a polygon [(x, y, z, u, v)] on one side of a plane x = v or z = v."""
    out, n = [], len(p)
    for i in range(n):
        a, b = p[i], p[(i + 1) % n]; da, db = (a[axis] - v) * side, (b[axis] - v) * side
        if da >= 0: out.append(a)
        if (da > 1e-6 and db < -1e-6) or (da < -1e-6 and db > 1e-6): t = da / (da - db); out.append(tuple(s + (e - s) * t for s, e in zip(a, b)))
    return out


def cut(K, wanted, step=8.0):
    """Splits faces that are wider than `step` in plan along a grid, so that large ground surfaces can follow the land once their
    vertices are lifted. `wanted` is a test on the group name. Texture coordinates are carried along."""
    for (group, mat), (V, F, U, S) in list(K.parts.items()):
        if not wanted(group): continue
        nv, nf, nu, ns, at = [], [], [], [], 0
        for f, sm in zip(F, S):
            p = [(*V[i], *U[at + k]) for k, i in enumerate(f)]; at += len(f); todo = [p]
            for ax in (0, 2):
                lo, hi = min(q[ax] for q in p), max(q[ax] for q in p)
                if hi - lo <= step: continue
                for k in range(int(np.floor(lo / step)) + 1, int(np.ceil(hi / step))):
                    more = []
                    for q in todo:
                        if min(c[ax] for c in q) < k * step - 1e-6 and max(c[ax] for c in q) > k * step + 1e-6: more += [h for h in (_clip(q, ax, k * step, -1), _clip(q, ax, k * step, 1)) if len(h) > 2]
                        else: more.append(q)
                    todo = more
            for q in todo: i = len(nv); nv += [c[:3] for c in q]; nu += [c[3:] for c in q]; nf.append(tuple(range(i, i + len(q)))); ns.append(sm)
        K.parts[(group, mat)] = (nv, nf, nu, ns)
