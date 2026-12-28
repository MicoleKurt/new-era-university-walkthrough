"""Shoes, socks and school bags for the students, and skin that stays below the clothes. Everything is made here from numbers; nothing is copied from a product.

    python photo_wear.py DUMPS HEADS OUT [file ...]     # DUMPS: folders written by pdump.mjs from the files of photo_hands.mjs, HEADS: heads.json of photo_heads.py

photo_wear.mjs puts what this writes into the files."""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)
ease = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
table = lambda x, rows, i=1: np.interp(x, [r[0] for r in rows], [r[i] for r in rows])

# colours are linear light; the last number says how much the surface shines, from cloth (0) to polished leather (1)
BLACK, SOLE, LINING = (.013, .012, .012, 1), (.010, .010, .010, .35), (.030, .024, .020, .05)
BROWN = (.050, .022, .011, .9)
LOOKS = {
    "f2": dict(shoe="flat", strap=True), "f3": dict(shoe="flat"), "f4": dict(shoe="flat", strap=True), "f5": dict(shoe="flat"), "f6": dict(shoe="flat", strap=True), "f9": dict(shoe="loafer"),
    "f7": dict(shoe="trainer", main=(.52, .51, .48, .2), panel=(.44, .43, .41, .3), accent=(.42, .13, .16, .3)), "f8": dict(shoe="trainer", main=(.030, .032, .036, .15), panel=(.012, .013, .015, .4), accent=(.70, .69, .66, .3), sock=(.62, .62, .60, 0)),
    "f10": dict(shoe="trainer", main=(.27, .29, .31, .1), panel=(.42, .43, .44, .3), accent=(.75, .74, .71, .3)), "f11": dict(shoe="trainer", main=(.48, .47, .44, .2), panel=(.54, .53, .50, .4), accent=(.04, .10, .20, .3)), "f12": dict(shoe="trainer", main=(.022, .023, .026, .15), panel=(.035, .036, .040, .4), accent=(.10, .10, .10, .3)),
    "m2": dict(shoe="derby"), "m3": dict(shoe="loafer"), "m4": dict(shoe="derby"), "m5": dict(shoe="derby"), "m6": dict(shoe="loafer"), "m11": dict(shoe="derby", main=BROWN), "m12": dict(shoe="loafer"),
    "m7": dict(shoe="trainer", main=(.30, .32, .34, .1), panel=(.17, .18, .20, .3), accent=(.72, .71, .68, .3)), "m8": dict(shoe="trainer", main=(.52, .51, .49, .2), panel=(.45, .45, .43, .4), accent=(.02, .16, .08, .3), sock=(.62, .62, .60, 0)),
    "m9": dict(shoe="trainer", main=(.026, .027, .030, .15), panel=(.012, .013, .015, .4), accent=(.68, .67, .64, .3), sock=(.62, .62, .60, 0)), "m10": dict(shoe="trainer", main=(.035, .055, .11, .15), panel=(.020, .032, .070, .4), accent=(.70, .69, .66, .3), sock=(.62, .62, .60, 0)),
}
BAGS = {"f2": dict(main=(.030, .055, .115), dark=(.012, .020, .042), trim=(.10, .14, .22)), "m2": dict(main=(.026, .026, .028), dark=(.010, .010, .011), trim=(.075, .075, .078)), "m5": dict(main=(.045, .052, .040), dark=(.014, .016, .013), trim=(.10, .085, .05))}


class Things:
    """Collects surfaces: points, colour, shine and weights."""

    def __init__(self): self.P, self.N, self.C, self.S, self.W, self.I, self.n = [], [], [], [], [], [], 0

    def add(self, X, tris, colour, weigh, soft=None):
        """`colour`: one for all, or one for each triangle. `soft`: numbers of points that count as one for the shading."""
        X = np.asarray(X, float).reshape(-1, 3); t = np.asarray(tris, int); c = np.broadcast_to(np.asarray(colour, float), (len(t), 4)); one = np.unique(np.round(X * 2e5).astype(int), axis=0, return_inverse=True)[1].ravel()
        e = np.cross(X[t[:, 1]] - X[t[:, 0]], X[t[:, 2]] - X[t[:, 0]]); keep = np.linalg.norm(e, axis=1) > 1e-10; t, c, e = t[keep], c[keep], e[keep]; N = np.zeros((one.max() + 1, 3))
        for i in range(3): np.add.at(N, one[t[:, i]], e)
        N = unit(N)[one]; cid = np.unique(c.round(4), axis=0, return_inverse=True)[1].ravel(); key = np.stack([t.ravel(), np.repeat(cid, 3)], 1); u, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); v = u[:, 0]; col = np.repeat(c, 3, 0)[first]
        self.P.append(X[v]); self.N.append(N[v]); self.C.append(col[:, :3]); self.S.append(col[:, 3]); self.W.append(weigh(X[v])); self.I.append(inv.reshape(-1, 3) + self.n); self.n += len(v)

    def grid(self, X, colour, weigh, round_=False, out=None):
        """A net of points, `round_` if its rows close. `colour` may be a net of its own, one for each field. `out`: a point inside, so that the net faces away from it."""
        X = np.asarray(X, float); n, m = X.shape[:2]; k = np.arange(m if round_ else m - 1); i = np.arange(n - 1)[:, None]; a, b = i * m + k, i * m + (k + 1) % m; T = np.stack([np.stack([a, b, a + m], -1), np.stack([b, b + m, a + m], -1)], 2).reshape(-1, 3); c = np.asarray(colour, float)
        if c.ndim > 1: c = np.repeat(c.reshape(-1, 4), 2, 0)
        if out is not None:
            p = X.reshape(-1, 3)[T]; e = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            if (e * (p.mean(1) - out)).sum() < 0: T = T[:, ::-1]
        self.add(X, T, c, weigh)

    def ribbon(self, path, wide, across, colour, weigh, up=None, thick=0.0):
        """A flat band along a path. With a thickness it bulges in the middle."""
        path = np.asarray(path, float); across = np.broadcast_to(np.asarray(across, float), path.shape); w = np.broadcast_to(np.asarray(wide, float), (len(path),))[:, None]
        rows = [path - across * w / 2, path + across * w / 2] if not thick else [path - across * w / 2 - up * thick * 0.6, path + up * thick * 0.6, path + across * w / 2 - up * thick * 0.6]
        X = np.stack(rows, 1); self.grid(X, colour, weigh, out=None if up is None else (path - np.broadcast_to(up, path.shape) * 0.05).mean(0))

    def done(self): return dict(P=np.vstack(self.P), N=np.vstack(self.N), C=np.vstack(self.C), S=np.concatenate(self.S), W=np.vstack(self.W), I=np.vstack(self.I))


# ------------------------------------------------------------------ shoes

LAST = dict(                  # outline of a left foot: where, its middle and half its width; heel and tip
    m=dict(heel=-.054, tip=.217, mid=((-.05, .112), (-.02, .1155), (.03, .1235), (.07, .131), (.105, .1345), (.15, .1335), (.217, .136)), half=((-.05, .0365), (-.02, .0372), (.03, .0385), (.07, .0440), (.105, .0495), (.13, .0495), (.217, .043))),
    f=dict(heel=-.039, tip=.215, mid=((-.03, .1085), (-.015, .112), (.025, .1155), (.065, .1195), (.105, .1210), (.145, .1210), (.215, .117)), half=((-.03, .0325), (-.015, .0335), (.025, .0385), (.065, .0440), (.105, .0490), (.14, .0490), (.215, .042))))


def last(sex, kind):
    L = LAST[sex]; toe, round_ = dict(derby=(.128, 2.0), loafer=(.130, 2.05), flat=(.130, 2.1), trainer=(.132, 2.35))[kind]; tip = L["tip"] - (.004 if kind == "trainer" else 0)
    def half(z): z = np.asarray(z, float); h = table(z, L["half"]); a = np.clip((L["heel"] + .036 - z) / .036, 0, 1); b = np.clip((z - toe) / (tip - toe), 0, 1); return h * (1 - a ** 2.3) ** (1 / 2.3) * (1 - b ** round_) ** (1 / round_)
    return L["heel"], tip, (lambda z: table(z, L["mid"])), half


def loop(heel, tip, mid, half, n, less=0.0):
    """Points around the outline from the heel along the outer side to the tip and back. `less`: how far inside."""
    k = np.arange(n) / n * 2 * np.pi; z = (heel + tip) / 2 - (tip - heel) / 2 * np.cos(k); side = np.sign(np.sin(k)) * (np.abs(np.sin(k)) > 1e-6); p = np.stack([mid(z) + side * half(z), z], 1)
    if less: d = np.roll(p, -1, 0) - np.roll(p, 1, 0); d = unit(d); p = p + np.stack([-d[:, 1], d[:, 0]], 1) * less * np.sign(((np.stack([-d[:, 1], d[:, 0]], 1)) * (p.mean(0) - p)).sum())
    return p, z


def shoe(T, sex, look, y0, dx, dz, skin, bones, J, mirror):
    kind = look["shoe"]; heel, tip, mid, half = last(sex, kind); n = 28; main = look.get("main", BLACK); panel = look.get("panel", main); accent = look.get("accent", main); lift = 1.0 if sex == "m" else 0.94; hidden = "sock" not in look          # trousers hang over the laces
    toe = J["toe_L"][2]
    def weigh(X):
        w = np.zeros((len(X), len(bones))); t = ease(toe - .035, toe + .030, X[:, 2]); s = "R" if mirror else "L"; w[:, bones.index("toe_" + s)] = t; w[:, bones.index("foot_" + s)] = 1 - t; return w
    def put(X): X = np.asarray(X, float) + (dx, y0, dz); return X * (-1, 1, 1) if mirror else X
    def turned(up): up = np.asarray(up, float); return up * (-1, 1, 1) if mirror else up
    spring = lambda z: .007 * ease(.135, tip, z) ** 1.5 * (1.3 if kind == "trainer" else 1)
    if kind == "trainer": top = lambda z: np.interp(z, (-.05, .02, .07, .11, .16, .21), (.031, .028, .024, .022, .022, .025)) * lift + spring(z); bottom = lambda z: spring(z) + .0022 * ease(.02, .035, z) * (1 - ease(.055, .07, z)); rim = .0045
    elif kind == "flat": top = lambda z: np.interp(z, (-.04, .0, .05, .11, .21), (.0135, .0125, .0100, .0085, .0090)) + spring(z); bottom = lambda z: spring(z) + .0055 * ease(.012, .022, z) * (1 - ease(.045, .075, z)); rim = .0016
    else: top = lambda z: np.interp(z, (-.05, .015, .05, .09, .13, .21), (.0265, .0245, .0200, .0130, .0125, .0130)) + spring(z); bottom = lambda z: spring(z) + .0135 * ease(.012, .024, z) * (1 - ease(.050, .082, z)); rim = .0040
    out, z = loop(heel, tip, mid, half, n); low, _ = loop(heel, tip, mid, half, n, .0025); edge, ze = loop(heel, tip, mid, half, n, rim); X = lambda p, y: np.stack([p[:, 0], np.broadcast_to(y, len(p)), p[:, 1]], 1)
    sole = (.50, .49, .46, .25) if kind == "trainer" else SOLE; tread = (.30, .29, .27, .1) if kind == "trainer" else SOLE; middle = np.array((mid(.05), .02, .05)); at = put(middle[None])[0]
    if kind == "trainer": g = .5 * (top(z) + bottom(z)); gl, _ = loop(heel, tip, mid, half, n, .0012); rings = [X(low, bottom(z)), X(out, bottom(z) + .0035), X(out, g - .0006), X(gl, g + .0004), X(out, g + .0014), X(out, top(z) - .0015), X(edge, top(z))]; tint = [tread, sole, sole, sole, sole, sole]
    else: rings = [X(low, bottom(z)), X(out, bottom(z) + .0016), X(out, top(z) - .0012), X(edge, top(z))]; tint = [sole] * 3
    T.grid(put(np.array(rings)), np.array([[c] * n for c in tint]), weigh, True, at)
    c = put(np.array([[mid(q), float(bottom(q)), q] for q in (heel + tip) / 2 - (tip - heel) / 2 * np.cos(np.arange(n // 2 + 1) / (n // 2) * np.pi)])); B = put(X(low, bottom(z))); bt = np.array([[c[k if k <= n // 2 else n - k], B[k], B[(k + 1) % n]] for k in range(n)]); bb = np.stack([bt[:, 0], bt[:, 1], bt[:, 2], np.array([c[(k + 1) if k < n // 2 else n - k - 1] for k in range(n)])], 1)
    q = np.array([[0, 1, 2], [0, 2, 3]]); bt = (np.arange(n)[:, None, None] * 4 + q).reshape(-1, 3); e = np.cross(bb.reshape(-1, 3)[bt[:, 1]] - bb.reshape(-1, 3)[bt[:, 0]], bb.reshape(-1, 3)[bt[:, 2]] - bb.reshape(-1, 3)[bt[:, 0]]); bt[e[:, 1] > 0] = bt[e[:, 1] > 0][:, ::-1]; T.add(bb, bt, tread, weigh)

    # the upper: a field of heights over the outline, open where the foot goes in
    H = dict(derby=((-.05, .080), (.03, .100), (.062, .097), (.085, .083), (.11, .068), (.14, .0575), (.17, .0535), (.215, .050)), loafer=((-.05, .076), (.03, .090), (.075, .080), (.10, .068), (.14, .056), (.17, .052), (.215, .048)), trainer=((-.05, .088), (.03, .104), (.060, .101), (.085, .089), (.11, .076), (.14, .066), (.17, .062), (.215, .058)), flat=((-.05, .060), (.06, .058), (.10, .0535), (.14, .0545), (.17, .0510), (.215, .046)))[kind]
    toe0 = .150; crown = lambda z: 1 - .999 * np.clip((np.asarray(z, float) - toe0) / (tip - rim * .5 - toe0), 0, 1) ** 2.7; flat_ = 2.5 if kind != "trainer" else 2.8
    def field(x, z): u = np.clip(np.abs(x - mid(z)) / np.maximum(half(z) - rim * .6, 1e-4), 0, 1); b = top(z); return b + (table(z, H) * lift - b) * np.maximum(crown(z), 0) ** (1 / 2.7) * (1 - u ** flat_) ** (1 / flat_)
    hole = dict(derby=(-.046, .064, .0335, ((-.046, .079), (-.02, .070), (.015, .071), (.04, .082), (.064, .092))), loafer=(-.046, .082, .0335, ((-.046, .074), (-.02, .064), (.02, .061), (.05, .067), (.082, .0755))), trainer=(-.047, .060, .0355, ((-.047, .092), (-.02, .080), (.015, .080), (.04, .091), (.060, .099))), flat=(-.0335, .100, 0, ((-.0335, .056), (-.015, .046), (.02, .036), (.06, .035), (.085, .044), (.100, .0515))))[kind]
    hh = (lambda q: np.minimum(half(q) - .0045, .0425)) if kind == "flat" else (lambda q: np.full_like(q, hole[2] * lift)); k = np.arange(n) / n * 2 * np.pi; zt = (hole[0] + hole[1]) / 2 - (hole[1] - hole[0]) / 2 * np.cos(k); s = np.sign(np.sin(k)) * np.abs(np.sin(k)) ** .8
    if kind == "flat": tx = mid(zt) + np.sin(k) / np.maximum(np.abs(np.sin(k)), 1e-6) * hh(zt) * np.minimum(1, (1 - np.clip((zt - .055) / .046, 0, 1) ** 2.2) ** (1 / 2.2)) * np.minimum(1, (1 - np.clip((-.008 - zt) / .0256, 0, 1) ** 2.2) ** (1 / 2.2)) * (np.abs(np.sin(k)) > 1e-6)
    else: tx = mid(zt) + s * hh(zt)
    ty = table(zt, hole[3]) * lift - (.012 * ease(.05, .0, zt) if hidden and kind == "trainer" else 0); rows = 8; v = np.linspace(0, 1, rows); front = ease(.035, .10, edge[:, 1])[None]; g = np.sin(v * np.pi / 2)[:, None] * (1 - front) + (1 - np.cos(v * np.pi / 2))[:, None] * 0 + (v ** 1.15)[:, None] * front
    # a wall that starts upright, and turns to the opening
    wall = 1 - np.cos(v * np.pi / 2)[:, None]; g = wall * (1 - front) + (v ** .92)[:, None] * front; px = edge[:, 0] + (tx - edge[:, 0]) * g; pz = edge[:, 1] + (zt - edge[:, 1]) * g; y1 = top(ze) + (ty - top(ze)) * np.sin(v * np.pi / 2)[:, None] ** .95; y2 = field(px, pz); y2 = y2 + (ty - y2) * ease(.72, 1, v)[:, None]; y2[0] = top(ze); py = y1 * (1 - front) + y2 * front
    if kind in ("derby", "loafer"):          # leather that has been walked in
        w = np.exp(-((pz - .108) / .020) ** 2) * ease(.030, .055, py) * front; py = py + w * .0011 * np.sin((pz + .25 * np.abs(px - mid(pz))) * 640)
    if kind == "trainer": pad = np.exp(-((v[:, None] - .86) / .10) ** 2) * (1 - front) * .0028; c0 = mid(pz); r = np.hypot(px - c0, 1e-6); px = px + (px - c0) / r * pad; py = py
    U = np.stack([px, py, pz], 2); tint = np.empty((rows - 1, n, 4)); tint[:] = main; zz = .5 * (edge[:, 1] + np.roll(edge[:, 1], -1))
    if kind == "trainer": tint[:2, zz > .150] = panel; tint[:4, zz < -.022] = accent; tint[4:6, zz < -.022] = panel; tint[:1, (zz > -.02) & (zz < .15)] = panel
    T.grid(put(U), tint, weigh, True, put(np.array([[mid(.05), .03, .05]]))[0])
    inner = np.stack([mid(zt) + (tx - mid(zt)) * .93, ty - .003, zt * .97 + .0015], 1); deep = np.stack([mid(zt) + (tx - mid(zt)) * .84, np.minimum(ty - .020, ty * .62), (zt - .02) * .92 + .02], 1); lining = accent if kind == "trainer" and accent[0] > .3 else LINING
    ring = np.array([U[-1], inner, deep]); T.grid(put(ring), np.array([[main] * n, [lining] * n]), weigh, True, None if kind == "x" else put(np.array([[mid(.02), -1, .02]]))[0] * (1, 1, 1))
    over = lambda x, q, by: np.stack([x, field(x, q) + by, q], 1); up = turned((0, 1, 0)); sidew = turned((1, 0, 0))
    def seam(x, q, by=.0005, wide=.0016, colour=None, across=None):        # a stitched edge
        path = over(np.asarray(x, float), np.asarray(q, float), by); d = unit(np.gradient(path, axis=0)); a = unit(np.cross(d, (0, 1, 0))) if across is None else across; T.ribbon(put(path), wide, turned(a), colour or tuple(np.array(main[:3]) * 2.2 + .004) + (.5,), weigh, turned(np.array((0, 1.0, 0))), .0007)
    def laces(rows_, gap, reach, colour, thick):
        for i, q in enumerate(rows_):
            for s in (1, -1):
                w = np.linspace(-1, 1, 5); x = mid(q) + w * reach; path = over(x, q + s * w * gap, .0022 + .0012 * (s > 0)); T.ribbon(put(path), thick, turned((0, 0, 1)), colour, weigh, up, .0012)
        if hidden: return
        q = rows_[0] - .003; c = mid(q); y = float(field(c, q)) + .005
        for s in (1, -1):
            a = np.linspace(0, np.pi * 2, 8); path = np.stack([c + s * (.011 - .011 * np.cos(a)), y + .002 - .006 * (1 - np.cos(a)) / 2, q + .0065 * np.sin(a) + .003 * (1 - np.cos(a))], 1); d = unit(np.gradient(path, axis=0)); T.ribbon(put(path), thick * .8, turned(unit(np.cross(d, (0, 1, 0)))), colour, weigh, up, .0014)
            w = np.linspace(0, 1, 4); path = np.stack([c + s * (.002 + .012 * w), y - .001 - .010 * w ** 1.5, q + .003 + .016 * w], 1); T.ribbon(put(path), thick * .7, turned(sidew), colour, weigh, up, .0010)
        T.ribbon(put(np.stack([c + np.linspace(-.0035, .0035, 3), np.full(3, y + .0025), np.full(3, q)], 1)), .006, turned((0, 0, 1)), colour, weigh, up, .0020)
    if kind == "derby":
        for s in (1, -1): q = np.linspace(.056, .097, 5); a = np.array((.0070, .0072, .0080, .0095, .0120)); b = np.array((.026, .027, .027, .025, .0185)); N_ = [over(mid(q) + s * (a + (b - a) * t), q, .0018 if 0 < t < 1 else .0002 + .0014 * (t == 0)) for t in (0, .12, .55, .93, 1)]; T.grid(put(np.array(N_)), main, weigh, out=put(np.array([[mid(.07), 0, .07]]))[0])
        laces((.074, .083, .092), .0042, .0125, tuple(np.array(main[:3]) * .8 + .006) + (.2,), .0036); x = np.linspace(-1, 1, 11); q = .150 + .006 * x ** 2; seam(mid(q) + x * (half(q) - rim) * .93, q)
        for s in (1, -1): t = np.linspace(0, 1, 6); q = .095 - .045 * t; seam(mid(q) + s * (.018 + (half(q) - rim - .019) * t ** .8), q)
    if kind == "loafer":
        x = np.linspace(-1, 1, 13); q = .170 - .072 * np.abs(x) ** 3.2; seam(mid(q) + np.sign(x) * np.abs(x) ** .6 * (.0275), q, .0009, .0030, tuple(np.array(main[:3]) * 1.5 + .002) + (.8,))
        x = np.linspace(-1, 1, 11); q = np.full(11, .100); path = over(mid(q) + x * (half(q) - rim) * .96, q, .0019); wide = .017 + .007 * x ** 2; T.ribbon(put(path), wide, turned((0, 0, 1)), main, weigh, up, .0016); path = over(mid(q[:5]) + np.linspace(-.012, .012, 5), q[:5], .0036); T.ribbon(put(path), .0035, turned((0, 0, 1)), (.004, .004, .004, .2), weigh, up)
    if kind == "trainer":
        for s in (1, -1): q = np.linspace(.050, .118, 6); a = np.array((.0085, .0085, .0088, .0095, .0105, .0110)); b = np.array((.028, .027, .0255, .0235, .021, .0165)); N_ = [over(mid(q) + s * (a + (b - a) * t), q, .0020 if 0 < t < 1 else .0003) for t in (0, .15, .55, .9, 1)]; T.grid(put(np.array(N_)), panel, weigh, out=put(np.array([[mid(.07), 0, .07]]))[0])
        w = np.linspace(-1, 1, 7); q = np.linspace(.070, .050 if hidden else .026, 5); tongue = np.array([np.stack([mid(z_) + w * (.0165 + .006 * i / 4), np.full(7, (.099 + (-.012 if hidden else .0135) * i / 4 * (1 + .3 * i / 4)) * lift) - .0075 * w ** 2, np.full(7, z_) - .004 * w ** 2], 1) for i, z_ in enumerate(q)]); back = tongue[::-1] - np.array((0, .0055, .002)); T.grid(put(np.concatenate([tongue, back])), main, weigh, out=put(np.array([[mid(.05), .06, .06]]))[0])
        laces((.080, .091, .102) if hidden else (.058, .069, .080, .091, .102), .0046, .0150, (.70, .69, .66, .05) if main[0] < .3 or sex == "f" else (.60, .60, .58, .05), .0052)
        for s in (1, -1):                    # two slanted bands on each side
            for q0 in (.012, .034):
                t = np.linspace(0, 1, 5); q = q0 + .030 * t; h0 = .034 + .036 * t; hw = half(q) - rim; wall = np.sqrt(np.maximum(0, 1 - ((h0 - .024) / .085) ** 2)); path = np.stack([mid(q) + s * (hw * wall + .0016), h0 * lift, q], 1); T.ribbon(put(path), .0065, turned((0, 0, 1)), accent, weigh, turned((s, 0, 0)), .0008)
    if kind == "flat":
        x = np.linspace(-1, 1, 5); q = np.full(5, .108); path = over(mid(q) + x * .010, q, .0006 + .0025 * (1 - np.abs(x)))
        if not look.get("strap"): T.ribbon(put(path), .004 + .007 * np.abs(x), turned((0, 0, 1)), main, weigh, up, .0022); T.ribbon(put(path[1:4] * (1, 1, 1) + (0, .0015, 0)), (.005, .007, .005), turned((0, 0, 1)), main, weigh, up, .0016)
        elif skin is not None:
            q = .052; x = np.linspace(-1, 1, 9); hx = float(half(q)) - .002; px = mid(q) + x * hx; tree = cKDTree(skin[:, [0, 2]]); own = np.array([(lambda i: skin[i, 1].max() if len(i) else 0)(tree.query_ball_point((a + dx, q + dz), .006)) for a in px]) - y0; y = np.maximum(own + .0022, .036 - .012 * np.abs(x) ** 6); y[0] = y[-1] = .026; y[1:-1] = np.maximum(y[1:-1], (y[:-2] + y[2:]) / 2); path = np.stack([px, y, np.full(9, q)], 1); T.ribbon(put(path), .0130, turned((0, 0, 1)), main, weigh, up, .0014)
            i = 7; b = path[i] + (.0015, .0012, 0); T.ribbon(put(np.stack([b + (-.004, .002, 0), b, b + (.003, -.004, 0)])), .012, turned((0, 0, 1)), (.45, .43, .38, 1), weigh, up, .0012)


def sock(T, colour, high, rings, bones, side, J, ribs):
    """A tube around the ankle. `rings`: height, middle and radii towards 16 sides."""
    def weigh(X): w = np.zeros((len(X), len(bones))); t = ease(J["foot_L"][1] - .035, J["foot_L"][1] + .055, X[:, 1]); w[:, bones.index("shin_" + side)] = t; w[:, bones.index("foot_" + side)] = 1 - t; return w
    X = []; a = np.arange(16) / 16 * 2 * np.pi
    for y, c, r in rings: X.append(np.stack([c[0] + np.cos(a) * r, np.full(16, y), c[1] + np.sin(a) * r], 1))
    X = np.array(X); T.grid(X, colour, weigh, True, X.mean((0, 1)))


# ------------------------------------------------------------------ school bag

def bag(T, look, box, bones):
    """box: middle (x), bottom, top, plane of the back, depth and half the width."""
    x0, y0, y1, zb, deep, wide = box; main, dark, trim = (tuple(look[k]) for k in ("main", "dark", "trim")); chest = bones.index("chest"); high = y1 - y0
    def weigh(X): w = np.zeros((len(X), len(bones))); w[:, chest] = 1; return w
    m = 32; a = np.arange(m) / m * 2 * np.pi + np.pi / m; rng = np.random.default_rng(3); lump = rng.normal(size=(6, 4))
    def outline(s, lower=0.0, upper=0.0, inset=0.0):
        """A rounded box, rounder at its top."""
        c, q = np.cos(a), np.sin(a); e = np.where(q > 0, 2 / 2.7, 2 / 4.2); x = np.sign(c) * np.abs(c) ** e; y = np.sign(q) * np.abs(q) ** e; w = (wide - inset) * s * (1 - .05 * np.clip(y, 0, 1)); return np.stack([x0 + x * w, y0 + lower + (high - lower - upper) * (.5 + .5 * y * s) + inset * -np.sign(y) * np.abs(y) * 0], 1)
    def ring(s, d, puff=0.0):
        p = outline(s); t = (p[:, 1] - y0) / high; low = 1 + .20 * ease(.75, .10, t) * d - .16 * ease(.55, 1.0, t) * d; w = sum(l[0] * np.sin(l[1] * 1.5 + p[:, 0] * 28 * l[2] + p[:, 1] * 22 * l[3]) for l in lump) * .0009 * min(1, d * 2); return np.stack([p[:, 0], p[:, 1] - .010 * d * ease(.5, 0, t), zb - deep * d * low - puff - w], 1)
    # from the back over the side, with piping, the zip and piping again, to the front
    rows = [(.86, .0, main), (.96, .015, dark), (1.0, .07, main), (1.012, .22, main), (1.016, .40, main), (1.010, .50, trim), (1.022, .515, trim), (1.010, .53, dark), (1.000, .545, dark), (1.006, .56, dark), (1.018, .575, trim), (1.004, .59, main), (.985, .72, main), (.93, .86, main), (.82, .965, main), (.62, 1.01, main), (.34, 1.035, main), (.02, 1.045, main)]
    X = np.array([ring(s, d) for s, d, _ in rows]); shine = lambda c, g=.10: (*c, g); c = np.array([[shine(r[2])] * m for r in rows[1:]]); at = (x0, (y0 + y1) / 2, zb - deep * .5); T.grid(X, c, weigh, True, at)
    b = outline(.86); T.add(np.vstack([np.stack([b[:, 0], b[:, 1], np.full(m, zb)], 1), [(x0, (y0 + y1) / 2, zb + .004)]]), [(k, (k + 1) % m, m) for k in range(m)], shine(dark), weigh)
    face = lambda x, y: float(np.interp(np.hypot((x - x0) / wide, (y - (y0 + y1) / 2) / (high / 2)), (0, .34, .62, .82, .93), (1.045, 1.035, 1.01, .965, .86))); front = lambda x, y: zb - deep * face(x, y) * (1 + .20 * ease(.75, .10, (y - y0) / high) - .16 * ease(.55, 1.0, (y - y0) / high))
    # the pocket on the front, with a zip of its own
    pw, p0, p1, pd = wide * .76, y0 + high * .075, y0 + high * .52, .026
    def pocket(s, d):
        c, q = np.cos(a), np.sin(a); e = 2 / 4.0; x = np.sign(c) * np.abs(c) ** e * pw * s; y = np.sign(q) * np.abs(q) ** e * s; y = (p0 + p1) / 2 + (p1 - p0) / 2 * y; low = 1 + .25 * ease(1, 0, (y - p0) / (p1 - p0)); return np.stack([x0 + x, y - .004 * d, np.array([front(x0 + i, j) for i, j in zip(x, y)]) * (1 - .25 * min(1, d)) + (zb - deep * 1.03) * .25 * min(1, d) - pd * d * low + .004 * (d == 0)], 1)
    rows = [(1.0, 0, dark), (1.005, .30, main), (1.0, .62, trim), (.985, .72, trim), (.93, .90, main), (.78, 1.02, main), (.45, 1.10, main), (.02, 1.12, main)]; X = np.array([pocket(s, d) for s, d, _ in rows]); T.grid(X, np.array([[shine(r[2])] * m for r in rows[1:]]), weigh, True, (x0, (p0 + p1) / 2, zb - deep * .6))
    def strip(path, w, across, colour, g=.1, up=(0, 0, -1.0), thick=.0012): T.ribbon(np.asarray(path, float), w, across, (*colour, g), weigh, np.asarray(up, float), thick)
    metal = (.42, .41, .40); y = p1 - .020; xs = x0 + np.linspace(-1, 1, 7) * pw * .72; fine = np.concatenate([X[i] + (X[i + 1] - X[i]) * t for i in range(len(X) - 1) for t in (0, .33, .66)]); zz = np.array([fine[np.argsort(np.hypot(fine[:, 0] - q, fine[:, 1] - y))[:4], 2].min() for q in xs]) - .0012; strip(np.stack([xs, np.full(7, y), zz], 1), .0085, (0, 1, 0), dark, .1); strip(np.stack([xs, np.full(7, y), zz - .0014], 1), .0026, (0, 1, 0), metal, .7)
    strip([(xs[5], y, zz[5] - .003), (xs[5] + .001, y - .014, zz[5] - .0045), (xs[5] + .001, y - .030, zz[5] - .003)], .0055, (1, 0, 0), dark, .3, thick=.002)
    r = ring(1.024, .545); i = np.argsort(np.abs(a - np.pi * .5 - .42))[0]; p = r[i]; strip([p + (0, .003, 0), p + (.004, .001, -.012), p + (.007, -.012, -.022), p + (.008, -.028, -.024)], .0055, (1, 0, 0), dark, .3, thick=.002)
    q = y1 - high * .17; strip([(x0 - .022, q, front(x0, q) - .001), (x0, q, front(x0, q) - .002), (x0 + .022, q, front(x0, q) - .001)], .016, (0, 1, 0), trim, .2)          # a plain woven label
    strip([(x0 + t * .032, y1 - .006 + .036 * (1 - abs(t) ** 2.6), zb - .012 - .004 * (1 - t * t)) for t in np.linspace(-1, 1, 9)], .015, (0, 0, 1), dark, .1, up=(0, 1, 0), thick=.004)             # handle
    for s in (1, -1):                                                                            # pockets of net at the sides, with an elastic band
        d = np.linspace(.10, .47, 6); hi = y0 + high * .36; lo = y0 + high * .06; N_ = []
        for t in np.linspace(0, 1, 4): yy = lo + (hi - lo) * t; N_.append(np.stack([np.full(6, x0 + s * (wide * 1.022 + .0035 + .004 * np.sin(np.pi * t))) - s * .006 * (np.abs(np.linspace(-1, 1, 6)) > .9), yy - .012 * np.sin(np.linspace(0, np.pi, 6)) * t, zb - deep * d * 1.12], 1))
        T.grid(np.array(N_), shine(dark, .05), weigh, out=at); strip(N_[-1], .009, (0, 1, 0), trim, .1, up=(s, 0, 0), thick=.002)


# ------------------------------------------------------------------ all together

def shells(P, I):
    """Which connected piece each triangle belongs to."""
    w = np.unique(np.round(P * 1e4).astype(int), axis=0, return_inverse=True)[1].ravel(); t = w[I]; n = w.max() + 1
    return connected_components(coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), (n, n)), False)[1][t[:, 0]]


def load(o, part):
    f = lambda s, z, tp=np.float32: np.fromfile(f"{o}/{part['id']}_{s}", tp).reshape(-1, z); P = f("POSITION.f32", 3).astype(float)
    return P, f("NORMAL.f32", 3).astype(float), f("TEXCOORD_0.f32", 2).astype(float), f("JOINTS_0.f32", 4).astype(int), f("WEIGHTS_0.f32", 4).astype(float), f("I.u32", 3, np.uint32).astype(int)


def samples(P, I, count, rng):
    a, b, c = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]; n = np.cross(b - a, c - a); area = np.linalg.norm(n, axis=1); k = rng.choice(len(I), count, p=area / area.sum()); r = np.sort(rng.random((count, 2)), 1); return a[k] * r[:, :1] + b[k] * (r[:, 1:] - r[:, :1]) + c[k] * (1 - r[:, 1:]), unit(n[k]), k


def rim(P, I):
    """Points at the open edges of a surface."""
    one = np.unique(np.round(P * 1e4).astype(int), axis=0, return_inverse=True)[1].ravel(); e = I[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2); s = np.sort(one[e], 1); _, i, n = np.unique(s, axis=0, return_index=True, return_counts=True); return np.unique(e[i[n == 1]])


def below(X, S, N, by, reach):
    """Moves points that stand out of a cloth, or nearly, to below it. S, N: points of the cloth and which way it faces."""
    d, i = cKDTree(S).query(X, k=8); w = 1 / (d + .001); w /= w.sum(1, keepdims=True); c, n = (S[i] * w[..., None]).sum(1), unit((N[i] * w[..., None]).sum(1)); out = ((X - c) * n).sum(1); hit = (d[:, 0] < reach) & (out > -by); return X - n * np.where(hit, out + by, 0)[:, None], hit


def person(o, name, sex, part, head, J, bones, skin):
    P, N, U, Q, W, I = load(o, part); rng = np.random.default_rng(2); player = not part["mat"].startswith("BODY"); k = shells(P, I); plain = np.ones(len(P), bool) if player else (np.abs(U[:, 0] - .76) < .012) & (U[:, 1] < .11); T = Things(); drop = np.zeros(len(I), bool); moved = {}; look = LOOKS[name]
    old = []; bag_ = []
    for s in np.unique(k):
        t = k == s; p = P[I[t]].reshape(-1, 3); lo, hi = p.min(0), p.max(0)
        if not plain[I[t]].all(): continue
        if hi[1] < .27 and (lo[0] > .04 or hi[0] < -.04): old.append(s); drop |= t
        elif not player and hi[2] < -.10 and lo[1] > .7: bag_.append(s); drop |= t
    left = P[I[drop]].reshape(-1, 3); left = left[(left[:, 0] > 0) & (left[:, 1] < .27)]; y0 = left[:, 1].min(); feet = left[left[:, 1] < y0 + .035]; ref = dict(m=(.135, .0745), f=(.1215, .0850))[sex]; dx, dz = (feet[:, 0].min() + feet[:, 0].max()) / 2 - ref[0], (feet[:, 2].min() + feet[:, 2].max()) / 2 - ref[1]
    flesh = ~plain & ((U[:, 0] > .4375) & (U[:, 0] < .722) & (U[:, 1] < .2815) if not player else False); legs = None
    if look["shoe"] == "flat": legs = skin if player else samples(P, I[flesh[I].all(1) & (P[I][:, :, 1].max(1) < .5) & (P[I][:, :, 0].min(1) > 0)], 20000, rng)[0]; legs = legs[(legs[:, 1] < y0 + .09) & (legs[:, 0] > 0)]
    print(f"  {name:4} {look['shoe']:8} ground {y0:.3f} moved {dx:.3f} {dz:.3f}", end="")
    for mirror in (False, True): shoe(T, sex, look, y0, dx, dz, legs, bones, J, mirror)
    # trousers reach down to the shoe
    low = ~plain & ~flesh & (P[:, 1] < y0 + .30) & (np.abs(P[:, 0]) > .03); hem = P[low][:, 1].min() if low.any() else 1; print(f" hem {hem:.3f}", end="")
    ankle = lambda y: (.1235 + dx + (0 if sex == "m" else -.008), J["foot_L"][2] - .001 + .15 * (y - J["foot_L"][1]))
    if look["shoe"] != "flat" and hem < y0 + .2:
        want = y0 + (.078 if look["shoe"] != "trainer" else .070); fall = max(0, hem - want); i = np.nonzero(low & (P[:, 1] < hem + .075))[0]; t = 1 - ease(hem + .012, hem + .075, P[i, 1])
        for s in (1, -1):
            j = i[P[i, 0] * s > 0]; tt = t[P[i, 0] * s > 0]; c = P[j].mean(0); X = P[j] + 0; r = (X - c) * (1, 0, 1); X += r * (.07 * tt)[:, None]; X[:, 1] -= fall * tt; X[:, 2] += .004 * tt * (fall > 0)
            for a, b in zip(j, X): moved[int(a)] = b
        for side in "LR":
            f = 1 if side == "L" else -1; ys = np.array((y0 + .045, y0 + .075, y0 + .105)); r = np.array((.026, .028, .029)) * (1 if sex == "m" else .92); sock(T, look.get("sock", (.020, .021, .026, 0) if look["shoe"] != "trainer" else (.55, .55, .53, 0)), 0, [(y, (ankle(y)[0] * f, ankle(y)[1]), np.full(16, q)) for y, q in zip(ys, r)], bones, side, J, False)
    elif "sock" in look:                     # sports socks follow the leg below which they start
        S = samples(P, I[flesh[I].all(1) & (P[I][:, :, 1].max(1) < .45)], 60000, rng)[0]; a = np.arange(16) / 16 * 2 * np.pi; edge = S[:, 1].min() + .012
        for side in "LR":
            f = 1 if side == "L" else -1; leg = S[S[:, 0] * f > 0]; rows = []; cut = edge + .055
            def at(y): q = leg[np.abs(leg[:, 1] - y) < .006]; c = q.mean(0)[[0, 2]]; v = q[:, [0, 2]] - c; an = np.arctan2(v[:, 1], v[:, 0]); r = np.hypot(*v.T); r = [r[m].max() if m.any() else np.nan for m in (np.abs((an - x + np.pi) % (2 * np.pi) - np.pi) < .3 for x in a)]; return c, np.where(np.isnan(r), np.nanmean(r), r)
            for y, more in ((cut, .0012), (cut - .001, .0040), (cut - .018, .0042), (cut - .020, .0030), (edge + .008, .0030)): c, r = at(max(y, edge + .007)); rows.append((y, c, r + more + (.0005 * (np.arange(16) % 2) if more > .0035 else 0)))
            c, r = at(edge + .007)
            for y, q in ((y0 + .14, .93), (y0 + .115, .88), (y0 + .09, .82), (y0 + .05, .78)):
                if y < edge: b = np.array((ankle(y)[0] * f, ankle(y)[1])); t = float(ease(edge, y0 + .07, y)); rows.append((y, c + (b - c) * t, (r + .003) * (1 - t) + .034 * (1 if sex == "m" else .92) * q * t))
            sock(T, look["sock"], 0, rows, bones, side, J, True)
    if bag_:
        b = P[I[np.isin(k, bag_)]].reshape(-1, 3); main = b[b[:, 1] < b[:, 1].max() - .035]; bag(T, BAGS[name], (0.0, main[:, 1].min(), main[:, 1].max(), b[:, 2].max() - .004, .150, .148), bones); print(" bag", main.min(0).round(3), main.max(0).round(3), end="")
    # skin stays below the shirt
    gone = 0; new_head = None
    if not player:
        cloth = ~plain & ~flesh & ((U[:, 1] > .4375) | ((U[:, 0] > .43) & (U[:, 0] < .73) & (U[:, 1] > .36))); ct = cloth[I].all(1) & (P[I][:, :, 1].min(1) > J["hips"][1]); S, SN, _ = samples(P, I[ct], 90000, rng); mid = np.array((0, 0, J["chest"][2])); e = rim(P, I[ct]); e = e[P[e][:, 1] > J["neck"][1] - .2]; edges = cKDTree(P[e]); tree = cKDTree(S); neck = J["neck"][1]
        ft = np.nonzero(flesh[I].all(1) & (P[I][:, :, 1].min(1) > J["hips"][1]) & (np.abs(P[I][:, :, 0]).max(1) < J["upperArm_L"][0] + .02) & (P[I][:, :, 1].mean(1) > neck - .25))[0]
        c = P[I[ft]]; probe = np.concatenate([c, c.mean(1, keepdims=True), (c + np.roll(c, 1, 1)) / 2], 1); d, _ = tree.query(probe); far, _ = edges.query(probe); hide = (d < .030).all(1) & (far > .020).all(1); drop[ft[hide]] = True; gone = hide.sum()
        # what is left of the shoulders goes a little deeper
        i = np.unique(I[ft[~hide]]); near = edges.query(P[i])[0]; X, hit = below(P[i], S, SN, .005, .015); hit &= near > .006
        for a, b in zip(i[hit], X[hit]): moved[int(a)] = b
        # a neck stands upright, whatever slope the shoulders below it have
        def upright(X, N_, more=0): q = (X - J["neck"]) * (1, 0, 1); t = .9 * np.maximum(ease(neck - .045, neck - .005, X[:, 1]), more) * ease(.13, .10, np.hypot(q[:, 0], q[:, 2])) * (X[:, 2] < J["neck"][2] + .03); return unit(N_ * (1 - t[:, None]) + unit(q + (0, .02, 0)) * t[:, None]), t > .02
        i = np.unique(I[ft]); X, hit = upright(P[i], N[i]); normals = {int(a): b.tolist() for a, b in zip(i[hit], X[hit])}
        # the neck that goes on below the shirt
        hP, hN, hU, _, _, hI = head; i = np.nonzero(hP[:, 1] < neck + .10)[0]; q = hU[hI]; real = hI[np.abs((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 2, 0] - q[:, 0, 0]) * (q[:, 1, 1] - q[:, 0, 1])) > 1e-8]; e_ = rim(hP, real); e_ = e_[hP[e_][:, 1] < neck + .10]; X, hit = upright(hP[i], hN[i], ease(.022, .006, cKDTree(hP[e_]).query(hP[i])[0])); headn = {int(a): b.tolist() for a, b in zip(i[hit], X[hit])}
        low = np.nonzero((hP[:, 1] < neck + .035))[0]; near, _ = edges.query(hP[low]); X, hit = below(hP[low], S, SN, .006, .022); hit &= (near > .010); new_head = {int(a): b for a, b in zip(low[hit], X[hit])}
        cu = np.unique(k[(U[I][:, :, 0] > .744).all(1) & (U[I][:, :, 1] < .115).all(1) & (P[I][:, :, 1] > neck - .2).all(1) & ~drop])
        C = [s for s in cu if s not in old and np.abs(P[I[k == s]][:, :, 0]).max() > .05 and P[I[k == s]][:, :, 1].max() > neck + .01]
        if C:
            c = P[I[np.isin(k, C)]].reshape(-1, 3); S2, N2, _ = samples(P, I[np.isin(k, C)], 30000, rng); centre = np.array((0, 0, J["neck"][2])); outward = (S2 - centre) * (1, 0, 1); N2 = N2 * np.sign((N2 * outward).sum(1, keepdims=True)); back = S2[:, 2] < J["neck"][2] + .01; S2, N2 = S2[back], N2[back]
            def tuck(X): d, i = cKDTree(S2).query(X, k=12); inner = ((X[:, None] - S2[i]) * N2[i]).sum(2).min(1); r = unit((X - centre) * (1, 0, 1)); hit = (d[:, 0] < .016) & (X[:, 2] < J["neck"][2]) & (np.hypot(X[:, 0], X[:, 2] - centre[2]) < .11); return X - r * np.where(hit, .009, 0)[:, None], hit
            i = np.unique(I[ct | (flesh[I].all(1) & ~drop)]); i = i[P[i][:, 1] > neck - .03]; i = i[~np.isin(i, np.unique(I[np.isin(k, C)]))]; X, hit = tuck(np.array([moved.get(int(a), P[a]) for a in i]))
            for a, b in zip(i[hit], X[hit]): moved[int(a)] = b
            i = np.nonzero(hP[:, 1] < neck + .05)[0]; X, hit2 = tuck(np.array([new_head.get(int(a), hP[a]) for a in i])); hit2 &= hP[i][:, 1] < c[:, 1].max() - .008
            for a, b in zip(i[hit2], X[hit2]): new_head[int(a)] = b
            print(" collar over", hit.sum(), hit2.sum(), end="")
        # short sleeves turn with the arm, all around it
        weights = {}
        if sex == "f":
            for side in "LR":
                f = 1 if side == "L" else -1; A, B = J["upperArm_" + side], J["foreArm_" + side]; l = np.linalg.norm(B - A); d = (B - A) / l; i = np.unique(I[cloth[I].all(1)]); i = i[P[i][:, 0] * f > .10]; u = (P[i] - A) @ d / l; r = np.linalg.norm(P[i] - A - np.outer(u * l, d), axis=1); arm = np.array([b.endswith("_" + side) and b[:-2] in ("upperArm", "armBend", "elbowBend", "foreArm") for b in bones]); share = (arm[Q[i]] * W[i]).sum(1); on = (r < .10) & (share > .3) & (u > .1); hem = np.percentile(u[on], 99)
                if hem > .75: continue
                for a, uu in zip(i[on], u[on]):
                    t = float(ease(.16, .42, uu)); w = np.zeros(len(bones)); np.add.at(w, Q[a], W[a] * (1 - t)); w[bones.index("upperArm_" + side)] += t; q = np.argsort(-w)[:4]; weights[int(a)] = (q.tolist(), (w[q] / w[q].sum()).tolist())
        print(f" skin gone {gone} tucked {len(new_head)} sleeves {len(weights)}")
    else: weights = {}; normals = headn = {}; print()
    return T.done(), drop, moved, weights, new_head, normals, headn


def paint(o, part, want, out):
    """The photographed skin ends at the neck. Towards that edge its tone runs into that of the body below, and keeps its own detail."""
    P, _, U, _, _, I = load(o, part); q = U[I]; area = np.abs((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 2, 0] - q[:, 0, 0]) * (q[:, 1, 1] - q[:, 0, 1])); T = I[area > 1e-8]; e = rim(P, T); foot = part["neck"]; e = e[(P[e][:, 1] < foot[1] + .09) & (np.hypot(P[e][:, 0], P[e][:, 2] - foot[2]) < .16)]
    a, b = P[e], None; d = cKDTree(np.vstack([a, (a[:, None] + a[None])[np.linalg.norm(a[:, None] - a[None], axis=2) < .025] / 2])).query(P)[0]; S = 512; V, hit = raster(U % 1, T, np.stack([d, P[:, 1]], 1), S); near = distance_transform_edt(~hit, return_distances=False, return_indices=True); d = V[near[0], near[1], 0]
    im = Image.open(f"{o}/t{part['tex']}.webp").convert("RGB"); full = np.asarray(im, np.float32) / 255; lin = np.where(full < .04045, full / 12.92, ((full + .055) / 1.055) ** 2.4); lg = np.log(np.maximum(lin, .003)); small = np.stack([np.asarray(Image.fromarray(lg[..., i]).resize((S, S), Image.BOX)) for i in range(3)], -1); w = gaussian_filter(hit.astype(float), 9) + 1e-4; soft = np.stack([gaussian_filter(small[..., i] * hit, 9) / w for i in range(3)], -1)
    share = 1 - ease(.004, .050, d); shift = (np.log(np.asarray(want)) - soft) * share[..., None] * hit[near[0], near[1]][..., None]; dark = (soft - np.log(np.asarray(want))).mean(-1, keepdims=True); shift = np.clip(shift * ease(-1.5, -.75, dark), -1, .8); shift = np.stack([np.asarray(Image.fromarray(shift[..., i].astype(np.float32)).resize(im.size, Image.BILINEAR)) for i in range(3)], -1); c = np.exp(lg + shift); c = np.where(c < .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
    Image.fromarray((np.clip(c, 0, 1) * 255).round().astype(np.uint8)).save(out, quality=90, method=5)


def raster(uv, tri, vals, size):
    """Values at the corners of a mesh, drawn into its picture."""
    out = np.zeros((size, size, vals.shape[1])); hit = np.zeros((size, size), bool); q = uv * size - 0.5
    for t in tri:
        a, b, c = q[t]; x0, y0 = np.maximum(np.floor(np.min((a, b, c), 0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(np.max((a, b, c), 0)).astype(int) + 1, size); det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(det) < 1e-9 or x1 <= x0 or y1 <= y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1)); u = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / det; w = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / det; m = (u > -.05) & (w > -.05) & (u + w < 1.05); s = np.stack([1 - u - w, u, w], -1)[m]; out[Y[m], X[m]] = s @ vals[t]; hit[Y[m], X[m]] = True
    return out, hit


if __name__ == "__main__":
    dumps, heads, out = sys.argv[1:4]; info = json.load(open(heads + "/heads.json")); os.makedirs(out, exist_ok=True); plan = {}
    for file in sys.argv[4:]:
        o = f"{dumps}/{file}"; j = json.load(open(o + "/parts.json")); sex = file.split("_")[1]; bones = [b["n"] for b in j["bones"]]; J = {b["n"]: np.linalg.inv(np.array(b["ib"]).reshape(4, 4).T)[:3, 3] for b in j["bones"]}; print(file)
        player = file.startswith("student")
        for part in j["parts"]:
            if not (part["mat"] == "TRIM" if player else part["node"].startswith("Crowd_") and part["mat"].startswith("BODY")): continue
            name = part["node"][6:] if not player else {"f": "f3", "m": "m2"}[sex]; get = lambda mat: next((load(o, p) for p in j["parts"] if p["node"] == part["node"] and p["mat"] == mat), None); skin = None
            if player and sex == "f": q = get("SKIN_BODY"); skin = samples(q[0], q[5][(q[0][q[5]][:, :, 1].max(1) < .5) & (q[0][q[5]][:, :, 0].min(1) > 0)], 20000, np.random.default_rng(1))[0]
            new, drop, moved, weights, head, normals, headn = person(o, name, sex, part, None if player else get("SKIN_" + name), J, bones, skin); key = file if player else name
            if not player: face = next(p for p in j["parts"] if p["node"] == part["node"] and p["mat"] == "SKIN_" + name); paint(o, dict(face, neck=J["neck"]), info[name]["skin"], f"{out}/{name}_head.webp")
            four = np.argsort(-new["W"], 1)[:, :4]; w = np.take_along_axis(new["W"], four, 1); w /= w.sum(1, keepdims=True)
            for k, a, tp in (("P", new["P"], np.float32), ("N", new["N"], np.float32), ("C", new["C"], np.float32), ("S", new["S"], np.float32), ("Q", four, np.uint32), ("W", w, np.float32), ("I", new["I"], np.uint32)): np.ascontiguousarray(a).astype(tp).tofile(f"{out}/{key}_{k}")
            plan[key] = dict(joints=bones, count=len(new["P"]), triangles=len(new["I"]), drop=np.nonzero(drop)[0].tolist(), moved={k: v.tolist() for k, v in moved.items()}, weights=weights, normals=normals, headn=headn, head={k: v.tolist() for k, v in (head or {}).items()}); print("     triangles", int(drop.sum()), "->", len(new["I"]))
    json.dump(plan, open(out + "/wear.json", "w"))
