"""School of Management, inaugurated in 2019, with its two annexes, the fence, the name wall and the gate on Central Avenue.

Positions and heights were measured in the drone photo of 2019, whose camera was solved against the satellite plan (fit 0.9 px), and in the
front photo; the name wall from two photos of the gate, scaled by its own lettering. Heights in here count from the road (site_plan.ground).
"""
import math
import random

import look
import numpy as np
import site_plan as P
from b_professional import bar, band, fan_unit, panes, room, sash
from kit import Face
from parts import UV, col, hip, picture, rail, text, turned, wall_with_openings
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import Polygon

R = random.Random(2019)
for _n, _f, _c, _o in (
    ("som_wall", "smooth", "#e4e1da", dict(dirt=0.35, streak=0.45)), ("som_green", "smooth", "#0a6a47", dict(dirt=0.25, streak=0.3)), ("som_eave", "smooth", "#0f9a6d", dict(dirt=0.3, streak=0.25)), ("som_soffit", "smooth", "#0c5c42", dict(dirt=0.2, streak=0.0)),
    ("som_roof", "seam", "#5d9da3", dict(pitch=0.26, dirt=0.35)), ("som_ridge", "metal", "#78aeb4", dict(dirt=0.4)), ("som_groove", "smooth", "#aeaba4", dict(dirt=0.3)), ("som_mirror", "mirror", "#8fb6bd", {}), ("som_mull", "metal", "#23474a", dict(dirt=0.1)),
    ("som_frame", "metal", "#eceae4", dict(dirt=0.25)), ("som_glass", "glass", "#0b1114", {}), ("som_glass2", "glass", "#141f24", {}), ("som_blind", "glass", "#8a9092", {}), ("som_slab", "concrete", "#a58f6f", dict(dirt=0.9)), ("som_cream", "smooth", "#d9cda9", dict(dirt=0.4, streak=0.35)),
    ("som_floor", "tile", "#b5ada0", dict(dirt=0.4)), ("som_step", "slab", "#c3b9a8", dict(dirt=0.5)), ("som_rail", "steel", "#b4b8ba", {}), ("som_dark", "metal", "#1f2322", {}), ("som_door", "metal", "#1c4a39", {}), ("som_unit", "metal", "#d3cec3", dict(dirt=0.5)), ("som_cage", "metal", "#cbb594", dict(dirt=0.5)),
    ("som_post", "smooth", "#e2dbcb", dict(dirt=0.6, streak=0.6)), ("som_bars", "metal", "#b7a68a", dict(dirt=0.4)), ("som_lantern", "light", "#efe9da", dict(power=0.30)), ("som_letter", "plastic", "#ecebf0", {}), ("som_stone", "granite", "#d8d0c6", dict(dirt=0.4)),
    ("som_curtain", "glass", "#4a5468", {}), ("som_roof2", "concrete", "#cdc6bd", dict(dirt=0.8)), ("som_tent", "fabric", "#f1efe8", dict(dirt=0.2)), ("som_soil", "soil", "#6b5842", {}), ("som_gravel", "slab", "#d8d2c8", {}),
): look.define(_n, _f, _c, **_o)

X0, X1, Z0, Z1 = -203.9, -129.4, 127.1, 148.83          # walls
SOFFIT, LIP, EAVE, RIDGE, OUT = 17.58, 17.74, 18.33, 21.1, 1.2
SILL, HEAD = (1.80, 5.15, 8.61, 12.06, 15.54), (3.06, 6.39, 9.84, 13.30, 16.75)
GLASS = ["som_glass", "som_glass", "som_glass2", "som_glass2"]
WALL_AT, WALL_TURN = (-171.1, 184.05), -17.5            # left end of the name wall, turned to splay towards the gate


def _tiles():
    """Long grey-beige tiles with a fine horizontal grain, some paler patches, narrow joints."""
    w, h = 2048, 768; r = np.random.default_rng(7); n = np.repeat(r.normal(0, 1, (h, 24)), w // 24 + 1, 1)[:, :w]
    n = np.array(Image.fromarray((n * 40 + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur((60, 0.8))), np.float32) / 128 - 1
    low = np.array(Image.fromarray((r.random((6, 14)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255 - 0.5
    a = np.array([194, 186, 178], np.float32) * (1 + n * 0.16 + low * 0.10)[..., None]; cw, ch = w * 0.6 / 4.67, h * 0.3 / 1.72
    for j in range(7):
        for i in range(9): x, y = int((i - (j % 2) * 0.5) * cw), int(j * ch); a[y : int(y + ch), max(0, x) : max(0, int(x + cw))] *= r.uniform(0.95, 1.05)
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for j in range(7):
        d.line([0, j * ch, w, j * ch], fill=(146, 139, 131), width=2)
        for i in range(10): x = (i - (j % 2) * 0.5) * cw; d.line([x, j * ch, x, (j + 1) * ch], fill=(150, 143, 135), width=2)
    m = Image.new("L", (w, h), 0); q = ImageDraw.Draw(m); rr = random.Random(3)
    for _ in range(34): x, y, l = rr.uniform(0, w), rr.uniform(h * 0.1, h * 0.85), rr.uniform(20, 170); q.ellipse([x, y, x + l, y + rr.uniform(8, 60)], fill=rr.randint(30, 90))
    im.paste(Image.new("RGB", (w, h), (219, 212, 205)), (0, 0), m.filter(ImageFilter.GaussianBlur(9))); return picture("som_tiles", im)


def surfaces():
    look.define("som_tiles", "image", image=_tiles(), roughness=0.42); look.define("som_lobby", "image", image=room("som_lobby", 1536, 384, 21, 0.0, 0.85), roughness=0.05)


# ------------------------------------------------------------------ main building
def window(K, F, u0, u1, v0, v1, n=4, m=3, open_=()):
    """White window of small panes in three rows, as in every classroom."""
    us = [u0 + (u1 - u0) * i / n for i in range(n + 1)]; vs = [v0 + (v1 - v0) * i / m for i in range(m + 1)]; b = R.random()
    pick = lambda i, j: "som_blind" if (b < 0.18 and j > 0) or R.random() > 0.94 else R.choice(GLASS)
    panes(K, F, us, vs, -0.15, pick, "som_frame", 0.085, 0.05, 0.07, 0.004, set(open_))
    for i, j in open_: F.quad("som_dark", us[i], us[i + 1], vs[j], vs[j + 1], -0.17); sash(K, F, us[i] + 0.04, us[i + 1] - 0.04, vs[j] + 0.03, vs[j + 1] - 0.03, -0.09, R.uniform(22, 36), "som_glass2", "som_frame")


def strip(K, F, u0, u1, v0, v1, n, opened):
    """Low washroom window: a row of small panes, tilted open or shut."""
    us = [u0 + (u1 - u0) * i / n for i in range(n + 1)]
    if opened: F.quad("som_dark", u0, u1, v0, v1, -0.10); [sash(K, F, a + 0.02, b - 0.02, v0, v1, -0.03, 42, "som_blind", "som_frame", 0.035) for a, b in zip(us, us[1:])]
    else: panes(K, F, us, [v0, v1], -0.10, GLASS, "som_frame", 0.05, 0.04, 0.05)


def facade(K, F, L, bays, stairs, strips, singles, gap=None):
    """One long side. `bays` are left edges of the classroom windows (a tuple marks a half window on the ground floor), then stair windows
    between the floors, washroom strips and single openings (u0, u1, v0, v1, columns, rows). `gap` is the glazed entrance."""
    W, hole, todo = 3.65, [], []
    def add(u0, u1, v0, v1, f): hole.append((u0, u1, v0, v1)); todo.append(f)
    for u in bays:
        a = u[0] if isinstance(u, tuple) else u
        for f in range(5):
            half = isinstance(u, tuple) and f == 0; b = a + (1.85 if half else W); o = [(R.randrange(4), 0)] if R.random() < 0.12 and not half else ()
            add(a, b, SILL[f], HEAD[f], lambda a=a, b=b, f=f, n=2 if half else 4, o=o: window(K, F, a, b, SILL[f], HEAD[f], n, 3, o))
    for u in stairs:
        add(u, u + 1.83, 14.65, 16.77, lambda u=u: window(K, F, u, u + 1.83, 14.65, 16.77, 2, 3))
        for y in (13.00, 11.27, 9.52, 7.80, 6.08, 4.40, 2.68): add(u, u + 1.83, y, y + 0.76, lambda u=u, y=y: window(K, F, u, u + 1.83, y, y + 0.76, 2, 2))
    for u in strips:
        for f in range(5): v = HEAD[f] - 0.31 if f else 2.66; add(u, u + 1.75, v, v + 0.34, lambda u=u, v=v: strip(K, F, u, u + 1.75, v, v + 0.34, 4, R.random() < 0.38))
    for s in singles: add(*s[:4], lambda s=s: window(K, F, *s) if s[3] - s[2] > 0.6 else strip(K, F, *s[:5], R.random() < 0.5))
    a, b = gap or (L, L); wall_with_openings(K, F, "som_wall", 0, a, -0.25, SOFFIT, [h for h in hole if h[1] <= a], 0.17, "som_wall")
    if gap: wall_with_openings(K, F, "som_wall", b, L, -0.25, SOFFIT, [h for h in hole if h[0] >= b], 0.17, "som_wall")
    for f in todo: f()


def curtain(K, F, u0, u1, v0, v1, n, m, d, vents=()):
    """Mirror glass in flush joints; every pane leans a hair differently, so clouds break at the joints."""
    us = [u0 + (u1 - u0) * i / n for i in range(n + 1)]; vs = [v0 + (v1 - v0) * j / m for j in range(m + 1)]
    panes(K, F, us, vs, d, "som_mirror", "som_mull", 0.035, 0.012, 0.03, 0.0035)
    for i, j in vents: a, b, c, e = us[i] + 0.04, us[i + 1] - 0.04, vs[j] + 0.04, vs[j] + 0.62; F.quad("som_dark", a, b, c, e, d + 0.016); sash(K, F, a, b, c, e, d + 0.03, 28, "som_mirror", "som_mull")


def ledge(K, x0, x1, z0, z1, y0, y1, rim, inner):
    """Canopy slab: green edge with an upstand round a weathered top. `inner` is the side against the wall."""
    K.box("som_green", x0, x1, y0, y1, z0, z1, "yY" + inner); K.poly("som_cream", [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)); t = 0.20
    a, b, c, d = x0 + (0 if inner == "x" else t), x1 - (0 if inner == "X" else t), z0 + (0 if inner == "z" else t), z1 - (0 if inner == "Z" else t); K.poly("som_slab", [(a, y1 - rim, c), (b, y1 - rim, c), (b, y1 - rim, d), (a, y1 - rim, d)], (0, 1, 0))
    for q, k, n in ((((x0, z0), (a, c), (a, d), (x0, z1)), "x", (1, 0)), (((x1, z0), (b, c), (b, d), (x1, z1)), "X", (-1, 0)), (((x0, z0), (a, c), (b, c), (x1, z0)), "z", (0, 1)), (((x0, z1), (a, d), (b, d), (x1, z1)), "Z", (0, -1))):
        if k == inner: continue
        K.poly("som_eave", [(p[0], y1, p[1]) for p in q], (0, 1, 0)); K.poly("som_green", [(q[1][0], y1 - rim, q[1][1]), (q[2][0], y1 - rim, q[2][1]), (q[2][0], y1, q[2][1]), (q[1][0], y1, q[1][1])], (n[0], 0, n[1]))


def main_building(K):
    K.group = "management"; S, N = Face(K, (X0, 0, Z1), "Z"), Face(K, (X1, 0, Z0), "z"); L = X1 - X0; u = lambda x: x - X0
    g0, g1 = -172.5, -157.65                                          # entrance: outer edges of the green frame
    facade(K, S, L, [(u(-198.23),), u(-191.58), u(-156.46), u(-149.46), u(-142.42), u(-135.62)], [u(-185.34)], [u(-181.85), u(-178.3)],
           [(u(-174.92), u(-173.07), 15.5, 16.87, 2, 3), (u(-174.92), u(-173.07), 5.17, 6.42, 2, 3), (u(-174.9), u(-174.35), 13.02, 13.36, 1, 1), (u(-174.9), u(-174.35), 9.55, 9.9, 1, 1), (u(-187.4), u(-186.9), 12.9, 13.24, 1, 1), (u(-174.9), u(-173.9), 2.66, 3.0, 2, 1), (u(-194.42), u(-194.12), 2.5, 2.9, 1, 1)], (u(g0), u(g1)))
    # entrance: mirror wall between two green fins, canopy, two wide openings into the lobby
    a, b = u(-171.2), u(-158.95); curtain(K, S, a, b, 4.30, 17.40, 12, 11, 0.12, ((7, 6), (10, 7)))
    for p, q in ((u(g0), a), (b, u(g1))): S.box("som_green", p, q, 4.0, SOFFIT, 0, 0.60, "yY")
    S.box("som_soffit", a, b, 17.40, SOFFIT, 0, 0.52, "yY"); ledge(K, g0 + 0.02, g1 - 0.02, Z1, 152.55, 3.85, 4.31, 0.16, "z"); doors = ((u(-171.42), u(-165.47)), (u(-164.55), u(-158.6)))
    wall_with_openings(K, S, "som_cream", u(g0), u(g1), -0.25, 3.90, [(p, q, 0.75, 3.15) for p, q in doors], 0.55, "som_cream"); S.box("som_cream", u(g0) + 0.02, u(g1) - 0.02, 3.17, 3.42, 0, 0.18)
    for k, (p, q) in enumerate(doors):
        us = [p + (q - p) * i / 6 for i in range(7)]; t = lambda v: (v - u(g0)) / (g1 - g0)
        for i in range(6):
            for v0, v1 in ((0.78, 2.62), (2.62, 3.15)): K.poly("som_lobby", [S.p(us[i], v0, -0.55), S.p(us[i + 1], v0, -0.55), S.p(us[i + 1], v1, -0.55), S.p(us[i], v1, -0.55)], (0, 0, 1), [(t(us[i]), v0 / 3.2), (t(us[i + 1]), v0 / 3.2), (t(us[i + 1]), v1 / 3.2), (t(us[i]), v1 / 3.2)])
        for i, c in enumerate(us): bar(K, S, "som_door", max(p, c - 0.035), min(q, c + 0.035), 0.75, 3.15, -0.55, -0.47)
        for v in (0.78, 2.62, 3.12): bar(K, S, "som_door", p, q, v - 0.03, v + 0.03, -0.55, -0.474, "fud")
        for s in (-0.09, 0.09): K.tube("som_rail", S.p(us[3] + s, 1.35, -0.42), S.p(us[3] + s, 2.15, -0.42), 0.016)
    for x in (-171.95, -165.0, -158.1): S.box("som_dark", u(x) - 0.06, u(x) + 0.06, 2.72, 2.98, 0, 0.13); S.box("som_lantern", u(x) - 0.05, u(x) + 0.05, 2.74, 2.96, 0.13, 0.15)
    porch(K, S, u)
    # rear side: no photograph, the same bays with a stair, washrooms and a back door
    facade(K, N, L, [3.0, 10.0, 17.0, 31.6, 38.6, 45.6, 52.6, 59.6, 67.3], [24.4], [27.6], [])
    N.quad("som_door", 22.3, 23.3, 0.12, 2.25, 0.012); bar(K, N, "som_frame", 22.22, 23.38, 2.25, 2.33, 0, 0.05); ledge(K, X1 - 24.2, X1 - 21.4, Z0 - 1.4, Z0, 2.75, 3.0, 0.1, "Z")
    end(K, True); end(K, False)
    # eave: soffit, thin lip, bright ledge, gutter wall set back, hipped roof with caps
    x0, x1, z0, z1 = X0 - OUT, X1 + OUT, Z0 - OUT, Z1 + OUT; r0, r1, s0, s1 = x0 + 1, x1 - 1, z0 + 1, z1 - 1
    for q in ((x0, x1, z0, Z0), (x0, x1, Z1, z1), (x0, X0, Z0, Z1), (X1, x1, Z0, Z1)): K.poly("som_soffit", [(q[0], SOFFIT, q[2]), (q[1], SOFFIT, q[2]), (q[1], SOFFIT, q[3]), (q[0], SOFFIT, q[3])], (0, -1, 0))
    K.box("som_green", x0, x1, SOFFIT, LIP, z0, z1, "yY"); a, b, c, d = (x0, LIP, z0), (x1, LIP, z0), (x1, LIP, z1), (x0, LIP, z1); e, f, g, h = (r0, LIP + 0.05, s0), (r1, LIP + 0.05, s0), (r1, LIP + 0.05, s1), (r0, LIP + 0.05, s1)
    for q in ([a, b, f, e], [d, c, g, h], [a, e, h, d], [b, f, g, c]): K.poly("som_eave", q, (0, 1, 0))
    K.box("som_green", r0, r1, LIP + 0.05, EAVE, s0, s1, "yY"); hip(K, "som_roof", r0 - 0.05, r1 + 0.05, s0 - 0.05, s1 + 0.05, EAVE + 0.02, RIDGE - EAVE - 0.02, None, 0.06); caps(K, r0, r1, s0, s1, EAVE + 0.03, RIDGE + 0.01, 0.20)
    # lift housing on the rear slope
    a, b, c, d = -147.75, -143.6, 127.6, 133.5; K.box("som_green", a, b, 18.3, 22.1, c, d, "yY"); K.box("som_roof2", a - 0.35, b + 0.35, 22.1, 22.32, c - 0.35, d + 0.35); Face(K, (a, 0, c), "x").box("som_dark", 1.6, 2.7, 20.9, 21.7, 0, 0.03); Face(K, (b, 0, d), "X").box("som_door", 2.4, 3.3, 19.6, 21.6, 0, 0.03)
    K.group = "management_d"
    for x in (-193.2, -186.25, -178.95, -151.5, -144.5, -137.45): S.quad("som_groove", u(x) - 0.018, u(x) + 0.018, 0.0, SOFFIT, 0.004)
    for x in (8.4, 15.4, 37.0, 44.0, 51.0, 58.0, 65.2): N.quad("som_groove", x - 0.018, x + 0.018, 0.0, SOFFIT, 0.004)
    for x in (X0 + 0.25, X1 - 0.25, -172.85, -157.3): K.cyl("som_wall", (x, Z1 + 0.09), 0.055, 0.05, SOFFIT, 8, caps=False)
    for x in (X0 + 1.2, X0 + 44.0, X1 - 1.4): K.cyl("som_wall", (x, Z0 - 0.09), 0.055, 0.05, SOFFIT, 8, caps=False)
    col(K, X0, X1, 0, 6, Z0, Z1); K.group = "management"


def caps(K, x0, x1, z0, z1, y, top, w):
    """Flat metal caps along ridge and hips."""
    h = (z1 - z0) / 2; zc = (z0 + z1) / 2; A, B = (x0 + h, top, zc), (x1 - h, top, zc); k, e = w * math.sqrt(0.5), 0.03; K.box("som_ridge", A[0], B[0], top - 0.02, top + 0.035, zc - w, zc + w, "y")
    for (cx, cz), T, sx, sz in (((x0, z0), A, 1, 1), ((x0, z1), A, 1, -1), ((x1, z0), B, -1, 1), ((x1, z1), B, -1, -1)):
        for s in (1, -1): p, q = k * sx * s, -k * sz * s; K.poly("som_ridge", [(cx + p, y + e, cz + q), (T[0] + p, T[1] + e, T[2] + q), (T[0], T[1] + e + 0.02, T[2]), (cx, y + e + 0.02, cz)], (0, 1, 0))


def porch(K, S, u):
    """Platform, steps and ramp under the front canopy."""
    a, b, y, d1, w = u(-171.45), u(-162.4), 0.75, 1.80, 1.35; z = Z1 + d1
    K.poly("som_floor", [S.p(u(-172.4), y, 0), S.p(u(-157.75), y, 0), S.p(u(-157.75), y, d1), S.p(u(-172.4), y, d1)], (0, 1, 0)); K.poly("som_floor", [S.p(q, y + 0.004, d) for q, d in ((u(-171.42), -0.55), (u(-158.6), -0.55), (u(-158.6), 0), (u(-171.42), 0))], (0, 1, 0))
    for i in range(4):
        v, e = y - (i + 1) * 0.152, d1 + i * 0.30; S.quad("som_step", a, b, v if i < 3 else -0.1, v + 0.152, e); bar(K, S, "som_floor", a, b, v + 0.12, v + 0.156, e - 0.04, e + 0.018, "fud")
        if i < 3: K.poly("som_step", [S.p(a, v, e), S.p(b, v, e), S.p(b, v, e + 0.30), S.p(a, v, e + 0.30)], (0, 1, 0))
    for p, q in ((u(-172.4), a), (b, u(-157.75))): S.quad("som_step", p, q, -0.1, y, d1)
    K.poly("som_step", [(-162.4, y, z), (-157.9, 0.15, z), (-157.9, 0.15, z + w), (-162.4, y, z + w)], (0, 1, 0)); K.poly("som_step", [(-162.4, y, z + w), (-157.9, 0.15, z + w), (-157.9, -0.1, z + w), (-162.4, -0.1, z + w)], (0, 0, 1)); K.poly("som_step", [(-162.4, -0.1, z), (-162.4, y, z), (-162.4, y, z + w), (-162.4, -0.1, z + w)], (-1, 0, 0))
    K.box("som_wall", -157.85, -156.95, -0.1, 0.88, 149.9, 152.0, "y"); K.box("som_wall", -172.95, -172.42, -0.1, 0.88, 149.0, 151.9, "y")
    g, K.group = K.group, "COL"; K.poly("none", [(-172.4, y, Z1), (-157.75, y, Z1), (-157.75, y, z), (-172.4, y, z)], (0, 1, 0)); K.poly("none", [(-171.45, y, z), (-162.4, y, z), (-162.4, 0.14, z + 1.25), (-171.45, 0.14, z + 1.25)], (0, 1, 0)); K.poly("none", [(-162.4, y, z), (-157.9, 0.15, z), (-157.9, 0.15, z + w), (-162.4, y, z + w)], (0, 1, 0)); K.group = g
    K.group = "management_d"; rail(K, "som_rail", [(-162.3, y, z + w - 0.06), (-157.95, 0.17, z + w - 0.06)], 0.90, 0.022, 2, 1.1); rail(K, "som_rail", [(-162.3, y, z + 0.06), (-157.95, 0.17, z + 0.06)], 0.90, 0.022, 2, 1.1); rail(K, "som_rail", [(-171.35, y, z - 0.05), (-171.35, 0.15, z + 1.15)], 0.90, 0.022, 1, 1.2)
    for i in range(5): c = S.p(u(-170.2 + i * 2.6), 3.845, 2.2); K.poly("lamp", [(c[0] + 0.08 * math.cos(t), c[1], c[2] + 0.08 * math.sin(t)) for t in [math.pi * k / 6 for k in range(12)]], (0, -1, 0))
    K.group = "management"


def end(K, west):
    """Short sides: a strip of mirror glass between two broad green fins over a small canopy, slots of washroom windows. The east end is not
    photographed and repeats the west one."""
    F = Face(K, (X0, 0, Z0), "x") if west else Face(K, (X1, 0, Z1), "X"); L = Z1 - Z0; f0, g0, g1, f1 = 7.15, 10.05, 11.95, 14.85
    slots = [(a, a + 1.8, v, v + 0.29) for a in (3.1, 17.05) for v in (16.46, 13.06, 9.58, 6.24)]; wall_with_openings(K, F, "som_wall", 0, L, -0.25, SOFFIT, slots + [(g0 - 0.6, g1 + 0.6, 0.2, 2.75)], 0.12, "som_wall")
    for q in slots: strip(K, F, *q, 2, R.random() < 0.45)
    for a, b in ((f0, g0), (g1, f1)): F.box("som_green", a, b, 3.9, SOFFIT, 0, 0.5, "yY")
    curtain(K, F, g0, g1, 4.0, 17.5, 2, 12, 0.10); panes(K, F, [g0 - 0.6 + (g1 - g0 + 1.2) * i / 4 for i in range(5)], [0.2, 2.2, 2.75], -0.12, GLASS, "som_door", 0.07, 0.05)
    p, q = F.p(f0 - 0.7, 0, 0), F.p(f1 + 0.4, 0, 1.9); x0, x1 = sorted((p[0], q[0])); z0, z1 = sorted((p[2], q[2])); inner = "X" if west else "x"; ledge(K, x0, x1, z0, z1, 3.55, 4.0, 0.14, inner); K.box("som_step", x0 + 0.1, x1, -0.1, 0.20, z0 + 1.0, z1 - 1.0, "y" + inner)
    if west: cooling(K)


def cage(K, x0, x1, z0, z1, h=1.92):
    """Beige steel frame that guards condensers."""
    c = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; t = 0.035
    for (ax, az), (bx, bz) in zip(c, c[1:] + c[:1]):
        n = max(1, round(math.hypot(bx - ax, bz - az) / 1.75))
        for i in range(n): x, z = ax + (bx - ax) * i / n, az + (bz - az) * i / n; K.box("som_cage", x - t, x + t, 0, h, z - t, z + t, "y")
        for y0, y1 in ((h - 0.08, h - 0.01), (0.30, 0.46)): e, f = (t, 0.022) if az == bz else (0.022, t); K.box("som_cage", min(ax, bx) + (t if az == bz else -f), max(ax, bx) - (t if az == bz else -f), y0, y1, min(az, bz) + (t if ax == bx else -f), max(az, bz) - (t if ax == bx else -f), "xX" if az == bz else "zZ")
    col(K, x0, x1, 0, h, z0, z1)


def cooling(K):
    """Condensers round the south-west corner: three caged rows on the ground and one on a ledge with a white rail."""
    K.group = "management_d"; cage(K, -205.2, -204.0, 142.35, 147.3); cage(K, -202.85, -198.15, 148.95, 150.35); cage(K, -205.0, -204.0, 126.4, 131.9)
    for i in range(3): fan_unit(K, -204.62, 143.35 + i * 1.62, 0.34, "som_unit", "som_dark", 1.42, 0.78, 1.42, "z", 2, "x"); fan_unit(K, -201.95 + i * 1.5, 149.62, 0.34, "som_unit", "som_dark", 1.36, 0.80, 1.42, "x", 2, "Z"); fan_unit(K, -204.5, 127.35 + i * 1.72, 0.34, "som_unit", "som_dark", 1.42, 0.74, 1.42, "z", 2, "x")
    K.box("som_wall", -205.05, X0, 3.18, 3.42, 142.6, 148.5, "X"); W = Face(K, (X0, 0, 142.6), "x")
    for i in range(4): c = 1.0 + i * 1.35; W.box("som_unit", c - 0.45, c + 0.45, 3.46, 4.22, 0.18, 0.54); q = W.p(c - 0.1, 3.84, 0.545); K.poly("som_dark", [(q[0], q[1] + 0.29 * math.sin(t), q[2] + 0.29 * math.cos(t)) for t in [math.pi * k / 8 for k in range(16)]], (-1, 0, 0))
    rail(K, "som_wall", [(X0, 3.42, 142.66), (-205.0, 3.42, 142.66), (-205.0, 3.42, 148.44), (X0, 3.42, 148.44)], 0.95, 0.03, 1, 1.5)
    for s in (0, 0.42): K.box("som_unit", -205.32, -205.28, 0, 3.4, 147.75 + s, 147.79 + s)
    for i in range(11): K.box("som_unit", -205.32, -205.28, 0.25 + i * 0.29, 0.29 + i * 0.29, 147.79, 148.17, "zZ")
    K.group = "management"


# ------------------------------------------------------------------ annexes
def annexes(K):
    """White hipped annex behind, seen only from above, and the flat-roofed one by the west fence, seen in the drone photo."""
    K.group = "management"; x0, z0, x1, z1 = P.BUILDINGS["management_annex"]["walls"]; H, o = 5.7, 1.2
    for org, f, L, n in (((x0, 0, z1), "Z", x1 - x0, 7), ((x1, 0, z0), "z", x1 - x0, 7), ((x1, 0, z1), "X", z1 - z0, 2), ((x0, 0, z0), "x", z1 - z0, 2)):
        F = Face(K, org, f); w = L / n; hh = [(w * (i + 0.5) - 1.3, w * (i + 0.5) + 1.3, a, b) for a, b in ((1.05, 2.45), (3.75, 4.95)) for i in range(n)]; wall_with_openings(K, F, "som_wall", 0, L, -0.25, H, hh, 0.12, "som_wall")
        for q in hh: window(K, F, *q, 3, 2)
    a, b, c, d = x0 - o, x1 + o, z0 - o, z1 + o; K.box("som_green", a, b, H - 0.02, H + 0.42, c, d, "yY"); K.poly("som_soffit", [(a, H - 0.02, c), (b, H - 0.02, c), (b, H - 0.02, d), (a, H - 0.02, d)], (0, -1, 0)); hip(K, "som_roof", a - 0.03, b + 0.03, c - 0.03, d + 0.03, H + 0.43, 2.3, None, 0.05); caps(K, a, b, c, d, H + 0.44, H + 2.74, 0.17); col(K, x0, x1, 0, 5, z0, z1)
    # flat annex: taller western part with a notch, a lower part behind it
    a, b, c, d, m, t = -205.95, -188.6, 98.3, 114.62, 4.6, 6.3; nx, nz = -197.6, 100.7; e, f, zt = -191.4, -182.6, 97.2
    W, S = Face(K, (a, 0, c), "x"), Face(K, (a, 0, d), "Z"); doors = [(1.35, 4.45, 0.10, 2.36), (7.3, 10.8, 0.10, 2.36), (13.0, 15.2, 0.10, 2.36)]
    wall_with_openings(K, W, "som_wall", 0, d - c, -0.25, t, doors, 0.16, "som_wall"); wall_with_openings(K, S, "som_wall", 0, b - a, -0.25, t, [(2.55, 9.6, 0.12, 2.8)], 0.35, "som_wall")
    for p, q, y, h in doors: panes(K, W, [p + (q - p) * i / 3 for i in range(4)], [y, 0.55, h], -0.14, ["som_curtain", "som_curtain", "som_glass2"], "som_dark", 0.05, 0.05)
    panes(K, S, [2.55 + 7.05 * i / 6 for i in range(7)], [0.12, 2.1, 2.8], -0.32, GLASS, "som_dark", 0.06, 0.05); S.box("som_dark", 1.25, 1.62, 2.12, 2.52, 0, 0.05)
    K.poly("som_wall", [(b, m - 0.3, nz), (b, m - 0.3, d), (b, t, d), (b, t, nz)], (1, 0, 0)); K.poly("som_wall", [(b, -0.25, nz), (nx, -0.25, nz), (nx, t, nz), (b, t, nz)], (0, 0, -1)); K.poly("som_wall", [(nx, -0.25, nz), (nx, -0.25, c), (nx, t, c), (nx, t, nz)], (1, 0, 0)); K.poly("som_wall", [(nx, -0.25, c), (a, -0.25, c), (a, t, c), (nx, t, c)], (0, 0, -1))
    g = Polygon([(a, d), (b, d), (b, nz), (nx, nz), (nx, c), (a, c)]); i = g.buffer(-0.16, join_style=2); K.flat("som_wall", g.difference(i), t); K.flat("som_roof2", i, t - 0.35); v = list(i.exterior.coords); s = 1 if i.exterior.is_ccw else -1
    for (p, q), (r, w) in zip(v, v[1:]): K.poly("som_wall", [(p, t - 0.35, q), (r, t - 0.35, w), (r, t, w), (p, t, q)], (-(w - q) * s, 0, (r - p) * s))
    S.box("som_wall", 1.75, 10.6, 2.86, 3.12, 0, 0.5, "z"); W.box("som_wall", 0.2, d - c - 1.2, 2.45, 2.98, 0, 0.5, "X")            # thin concrete canopies
    B = Face(K, (b, 0, d), "Z"); wall_with_openings(K, B, "som_wall", 0, f - b, -0.25, m, [(1.2, 3.8, 1.0, 2.4)], 0.12, "som_wall"); window(K, B, 1.2, 3.8, 1.0, 2.4, 3, 2)
    Face(K, (f, 0, d), "X").quad("som_wall", 0, d - zt, -0.25, m); Face(K, (f, 0, zt), "z").quad("som_wall", 0, f - e, -0.25, m); Face(K, (e, 0, zt), "x").quad("som_wall", 0, nz - zt, -0.25, m)
    K.poly("som_roof2", [(b, m, nz), (f, m, nz), (f, m, d), (b, m, d)], (0, 1, 0)); K.poly("som_roof2", [(e, m, zt), (f, m, zt), (f, m, nz), (e, m, nz)], (0, 1, 0)); col(K, a, b, 0, 4, c, d); col(K, e, f, 0, 4, zt, d); K.flat("som_step", Polygon([(-205.5, zt), (e, zt), (e, nz), (nx, nz), (nx, c), (-205.5, c)]), 0.138)


def tents(K):
    """Four white frame tents along the front, open underneath."""
    W, x0, z0, z1, e, p = 6.12, -157.05, 152.35, 155.35, 2.35, 3.25; zc = (z0 + z1) / 2
    for i in range(4):
        a, b = x0 + i * W + 0.03, x0 + (i + 1) * W - 0.03; K.group = "management"; r0, r1 = a + 1.7, b - 1.7
        for q, n in (([(a, e, z1), (b, e, z1), (r1, p, zc), (r0, p, zc)], (0, 1, 1)), ([(a, e, z0), (b, e, z0), (r1, p, zc), (r0, p, zc)], (0, 1, -1)), ([(a, e, z0), (a, e, z1), (r0, p, zc)], (-1, 1, 0)), ([(b, e, z0), (b, e, z1), (r1, p, zc)], (1, 1, 0))):
            K.poly("som_tent", q, n); K.poly("som_tent", [(x, y - 0.015, z) for x, y, z in q], tuple(-v for v in n))
        for org, f, L in (((a, 0, z1), "Z", b - a), ((b, 0, z0), "z", b - a), ((b, 0, z1), "X", z1 - z0), ((a, 0, z0), "x", z1 - z0)):      # scalloped valance
            F = Face(K, org, f); n = round(L / 0.51)
            for j in range(n): s, t = L * j / n, L * (j + 1) / n; q = [(s, e), (t, e), (t, e - 0.20), (s * 0.3 + t * 0.7, e - 0.27), (s * 0.7 + t * 0.3, e - 0.27), (s, e - 0.20)]; F.poly("som_tent", q, 0); K.poly("som_tent", [F.p(c, v, -0.008) for c, v in q], (-F.n[0], 0, -F.n[1]))
        K.group = "management_d"
        for x in (a + 0.05, (a + b) / 2, b - 0.05):
            for z in (z0 + 0.05, z1 - 0.05): K.box("som_rail", x - 0.02, x + 0.02, 0, e, z - 0.02, z + 0.02, "yY"); K.box("som_dark", x - 0.05, x + 0.05, 0, 0.012, z - 0.05, z + 0.05, "y"); col(K, x - .05, x + .05, 0, 2, z - .05, z + .05)
        for z in (z0 + 0.05, z1 - 0.05): K.tube("som_rail", (a + 0.05, e - 0.06, z), (b - 0.05, e - 0.06, z), 0.016, 5)
        for x in (a + 0.05, b - 0.05): K.tube("som_rail", (x, e - 0.06, z0 + 0.05), (x, e - 0.06, z1 - 0.05), 0.016, 5)
    K.group = "management"


# ------------------------------------------------------------------ fence, name wall, gate
def lantern(K, x, y, z, s=1.0, a=0.0):
    """Square post lantern: black frame, frosted panes, flat cap with a small pyramid."""
    c, n = math.cos(a), math.sin(a); q = lambda u, v, h: (x + (u * c - v * n) * s, y + h * s, z + (u * n + v * c) * s); r = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    def ringed(m, w0, w1, h0, h1):
        for (a0, b0), (a1, b1) in zip(r, r[1:] + r[:1]): K.poly(m, [q(a0 * w0, b0 * w0, h0), q(a1 * w0, b1 * w0, h0), q(a1 * w1, b1 * w1, h1), q(a0 * w1, b0 * w1, h1)], ((a0 + a1) * c - (b0 + b1) * n, 0.01 + (w0 - w1) * 6, (a0 + a1) * n + (b0 + b1) * c))
    flat = lambda m, w, h, up: K.poly(m, [q(i * w, j * w, h) for i, j in r], (0, up, 0))
    ringed("som_dark", 0.13, 0.13, 0, 0.035); flat("som_dark", 0.13, 0.035, 1); ringed("som_lantern", 0.100, 0.112, 0.035, 0.215); ringed("som_dark", 0.155, 0.155, 0.215, 0.245); flat("som_dark", 0.155, 0.215, -1); ringed("som_dark", 0.155, 0.03, 0.245, 0.30)
    for i, j in r: K.tube("som_dark", q(i * 0.102, j * 0.102, 0.035), q(i * 0.114, j * 0.114, 0.215), 0.008 * s, 4)


def post(K, x, z, h, w=0.36, lamp=False, a=0.0):
    """Plastered post with a stepped head."""
    c, s = math.cos(a), math.sin(a); q = lambda u, v: (x + u * c - v * s, z + u * s + v * c)
    for w2, y0, y1 in ((w / 2, -0.25, h - 0.26), (w / 2 + 0.035, h - 0.26, h - 0.20), (w / 2, h - 0.20, h - 0.12), (w / 2 + 0.045, h - 0.12, h)):
        r = [q(-w2, -w2), q(w2, -w2), q(w2, w2), q(-w2, w2)]
        for p, t in zip(r, r[1:] + r[:1]): K.poly("som_post", [(p[0], y0, p[1]), (t[0], y0, t[1]), (t[0], y1, t[1]), (p[0], y1, p[1])], (p[0] + t[0] - 2 * x, 0, p[1] + t[1] - 2 * z))
        if w2 > w / 2: K.poly("som_post", [(p[0], y1, p[1]) for p in r], (0, 1, 0)); K.poly("som_post", [(p[0], y0, p[1]) for p in r], (0, -1, 0))
    if lamp: lantern(K, x, h, z, 1.25 if w > 0.3 else 1.0, a)


def panel(K, x0, z0, x1, z1, y0, y1, mid=None, pitch=0.135, flat=0.016):
    """Steel fence panel between two points: frame, a middle rail and upright bars."""
    L = math.hypot(x1 - x0, z1 - z0); dx, dz = (x1 - x0) / L, (z1 - z0) / L; g = K.group
    with K.transform(lambda x, y, z: (x0 + x * dx - z * dz, y, z0 + x * dz + z * dx)):
        for v0, v1 in ((y0, y0 + 0.05), (y1 - 0.06, y1)) + (((mid - 0.025, mid + 0.025),) if mid else ()): K.box("som_bars", 0, L, v0, v1, -0.025, 0.025, "xX")
        for x in (0, L - 0.05): K.box("som_bars", x, x + 0.05, y0 + 0.05, y1 - 0.06, -0.024, 0.024, "yY")
        n = max(2, round(L / pitch)); K.group = "management_d"
        for i in range(1, n): c = L * i / n; K.box("som_bars", c - flat, c + flat, y0 + 0.05, y1 - 0.06, -0.009, 0.009, "yY")
        K.group = g


def fence(K, pts, first=0, h=2.35, step=3.375):
    """Low wall, posts with a lantern on every other one, steel panels."""
    K.group = "management"; k = first
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, bz - az); n = max(1, round(L / step)); ux, uz = (bx - ax) / L, (bz - az) / L; a = math.atan2(uz, ux); w = L / n
        for i in range(n + 1):
            x, z = ax + ux * w * i, az + uz * w * i
            if i < n or (bx, bz) == pts[-1]: post(K, x, z, h, 0.36, k % 2 == 0, a); k += 1
            if i == n: break
            with K.transform(lambda e, y, f, x=x + ux * 0.18, z=z + uz * 0.18: (x + e * ux - f * uz, y, z + e * uz + f * ux)): K.box("som_post", 0, w - 0.36, -0.25, 0.54, -0.10, 0.10, "xXyY"); K.box("som_post", 0, w - 0.36, 0.54, 0.61, -0.14, 0.14, "xX")
            panel(K, x + ux * 0.18, z + uz * 0.18, x + ux * (w - 0.18), z + uz * (w - 0.18), 0.70, h - 0.21, h - 0.66)
        g, K.group = K.group, "COL"
        for s in (1, -1): nx, nz = -uz * 0.12 * s, ux * 0.12 * s; K.poly("none", [(ax + nx, -0.5, az + nz), (bx + nx, -0.5, bz + nz), (bx + nx, 2.4, bz + nz), (ax + nx, 2.4, az + nz)], (nx, 0, nz))
        K.group = g


def fitted(K, s, mat, x0, x1, y0, y1, z, depth, font):
    """Raised capitals that fill a given box exactly, facing +z."""
    key = (K.group, mat); a = len(K.parts[key][0]) if key in K.parts else 0; text(K, s, 0, 0, 0, 1.0, mat, 1.0, depth, "Z", font); V = K.parts[key][0]; q = np.array(V[a:]); lo, hi = q.min(0), q.max(0)
    V[a:] = [(x0 + (p[0] - lo[0]) / (hi[0] - lo[0]) * (x1 - x0), y0 + (p[1] - lo[1]) / (hi[1] - lo[1]) * (y1 - y0), z + p[2] - lo[2]) for p in q]


def name_wall(K, D):
    """NEW ERA UNIVERSITY / SCHOOL OF MANAGEMENT. Drawn along x with the street on +z. `c` is the height of the large letters: both photos
    give wall and lettering in multiples of it."""
    T = turned(*WALL_AT, WALL_TURN); c = 0.19; L, top = 24.57 * c, 1.72; base, t0 = top - 3.53 * c, 3.89 * c; K.group = "management"; gx = 7.36
    with K.transform(T):
        K.box("som_post", 0, L, -0.25, top, -0.22, 0.0, "yZ"); K.poly("som_tiles", [(0, 0, 0), (L, 0, 0), (L, top, 0), (0, top, 0)], (0, 0, 1), UV)
        for x in (-0.13, L + 0.13, gx): post(K, x, -0.10, 1.76, 0.25, True)
        fitted(K, "SCHOOL OF MANAGEMENT", "som_letter", t0, t0 + 18.08 * c, base, base + 1.03 * c, 0.002, 0.035, "sans"); fitted(K, "NEW ERA UNIVERSITY", "som_letter", t0 + 1.67 * c, t0 + 16.0 * c, base + 1.53 * c, base + 2.42 * c, 0.002, 0.035, "serif")
        K.box("som_post", L + 0.26, gx - 0.13, -0.25, 0.42, -0.20, 0.0, "xXy"); panel(K, L + 0.27, -0.10, gx - 0.14, -0.10, 0.48, 1.58, 1.06, 0.11); col(K, -0.3, gx + 0.15, -0.3, 1.8, -0.25, 0.02)
        # stone-clad planter in front, its edge swinging out to the street
        e = [(7.3, 0.0), (7.3, 1.0), (3.6, 1.25), (1.7, 1.30), (0.75, 1.62), (0.15, 2.2), (-0.12, 2.9), (-2.3, 2.9)]; bed = Polygon([(-1.7, 1.35), (-0.13, 0.0)] + e)
        for (ax, az), (bx, bz) in zip(e, e[1:]):
            l = math.hypot(bx - ax, bz - az); n = ((bz - az) / l, -(bx - ax) / l); p, q = ((x - n[0] * 0.16, z - n[1] * 0.16) for x, z in ((ax, az), (bx, bz)))
            K.poly("som_stone", [(ax, -0.25, az), (bx, -0.25, bz), (bx, 0.42, bz), (ax, 0.42, az)], (n[0], 0, n[1])); K.poly("som_stone", [(ax, 0.42, az), (bx, 0.42, bz), (q[0], 0.42, q[1]), (p[0], 0.42, p[1])], (0, 1, 0)); K.poly("som_stone", [(p[0], 0.25, p[1]), (q[0], 0.25, q[1]), (q[0], 0.42, q[1]), (p[0], 0.42, p[1])], (-n[0], 0, -n[1]))
        K.flat("som_step", Polygon([(7.3, 0.0), (8.1, 2.4), (8.6, 4.4), (-2.3, 4.4), (-2.3, 2.9)][::1] + e[::-1][1:]).buffer(0), 0.142); K.flat("som_soil", bed, 0.33); g, K.group = K.group, "COL"; K.prism("none", bed, -0.3, 1.0); K.group = "management_d"
        for x, z in ((1.35, 1.18), (2.65, 1.12), (4.05, 1.02)): flood(K, x, 0.42, z)
        r = random.Random(5)
        for i in range(60): x, z, s = r.uniform(0.6, 6.9), r.uniform(0.55, 0.95), r.uniform(0.02, 0.05); K.cyl("som_gravel", (x, z), s, 0.33, 0.33 + s * 0.8, 6, r1=s * 0.55)
        K.group = g
    # planting as photographed: tall yellow-green bushes at both ends, a dark hedge, a low bright carpet in the middle
    y = P.ground(*WALL_AT) + 0.33
    for k, x, z, s in (("bush_gold", -0.75, 1.55, 1.2), ("bush_gold", -0.75, 2.35, 1.3), ("bush_gold", -1.55, 2.2, 1.25), ("bush_gold", -0.25, 0.75, 1.0), ("bush_green", 0.75, 0.55, 0.62), ("bush_green", 1.45, 0.45, 0.60), ("bush_green", 2.0, 0.42, 0.55), ("cover_green", 2.75, 0.62, 0.75), ("cover_green", 3.35, 0.66, 0.75), ("cover_green", 3.95, 0.60, 0.72), ("hedge_green", 4.75, 0.42, 0.62), ("bush_gold", 5.5, 0.55, 0.85), ("bush_gold", 6.2, 0.5, 0.9), ("bush_gold", 6.85, 0.45, 0.8)):
        a, _, b = T(x, 0, z); D.put(k, a, b, math.radians(-WALL_TURN) if k == "hedge_green" else R.uniform(0, 6.28), s, y)


def flood(K, x, y, z):
    """Small black LED floodlight aimed up at the letters."""
    a = math.radians(38); q = lambda u, v, w: (u, 0.12 + v * math.cos(a) + w * math.sin(a), v * math.sin(a) - w * math.cos(a))
    with K.transform(lambda a, b, c: (x + a, y + b, z + c)):
        for s in (-0.10, 0.10): K.box("som_dark", s - 0.006, s + 0.006, 0.0, 0.10, -0.012, 0.012, "y")
        K.box("som_dark", -0.10, 0.10, 0.0, 0.008, -0.02, 0.02, "y"); P8 = [q(u, v, w) for u in (-0.09, 0.09) for v in (-0.065, 0.065) for w in (-0.022, 0.022)]; m = np.mean(P8, 0)
        for f in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)): K.poly("som_blind" if f == (1, 3, 7, 5) else "som_dark", [P8[i] for i in f], tuple(np.mean([P8[i] for i in f], 0) - m))
        for i in range(9):      # cooling fins
            for s in (1, -1): u = -0.08 + i * 0.02; K.poly("som_dark", [q(u, -0.06, -0.022), q(u, 0.06, -0.022), q(u, 0.06, -0.036), q(u, -0.06, -0.036)], (s, 0, 0))


def gate(K):
    """Guard house with a flat roof beside the lane and open leaves. Its plan follows from the lines of sight in the photo of the gate."""
    K.group = "management"; x0, x1, z0, z1 = -159.75, -153.4, 178.0, 183.55; K.box("som_cream", x0, x1, 2.45, 2.72, z0, z1); K.box("som_cream", x0 + 0.35, x1 - 0.35, 2.2, 2.45, z0 + 0.35, z1 - 0.35, "Y")
    for x, z in ((-159.25, 183.05), (-159.25, 180.55), (-159.25, 178.5), (-156.45, 183.05)): K.box("som_post", x - 0.15, x + 0.15, -0.25, 2.2, z - 0.15, z + 0.15, "yY"); col(K, x - .15, x + .15, 0, 2.2, z - .15, z + .15)
    a, b, c, d = -156.3, -153.75, 178.45, 182.95                       # the guards' room
    for org, f, L, hh in (((a, 0, d), "Z", b - a, [(0.75, 2.2, 0.95, 1.95)]), ((a, 0, c), "x", d - c, [(1.1, 2.6, 0.95, 1.95), (3.2, 4.05, 0.02, 2.08)]), ((b, 0, d), "X", d - c, []), ((b, 0, c), "z", b - a, [(0.6, 2.0, 0.95, 1.95)])):
        F = Face(K, org, f); wall_with_openings(K, F, "som_cream", 0, L, -0.25, 2.2, hh, 0.08, "som_cream")
        for p, q, e, h in hh: panes(K, F, [p, (p + q) / 2, q] if h - e < 1.5 else [p, q], [e, h], -0.07, ["som_glass", "som_glass2"], "som_dark", 0.05, 0.04)
    col(K, a, b, 0, 2.2, c, d); K.box("som_post", -159.05, a, -0.2, 0.15, z0 + 0.2, z1 - 0.2, "yX"); K.box("som_dark", -159.28, -159.22, 1.75, 1.98, 183.2, 183.27)
    # leaves: one hinged on the end post of the name wall, one on the middle pillar, a small one beside the room
    x, _, z = turned(*WALL_AT, WALL_TURN)(7.36, 0, -0.10); x, z = x + 0.10, z + 0.16; panel(K, x, z, x + 0.35, z + 2.05, 0.10, 1.68, 0.92, 0.11); panel(K, -159.44, 180.38, -159.70, 178.2, 0.10, 1.86, 1.0, 0.11); panel(K, -159.07, 180.5, -158.2, 179.4, 0.18, 1.86, 1.0, 0.11); col(K, x - 0.05, x + 0.4, 0, 1.7, z, z + 2.05)


def lane_wall(K):
    """Plain wall with posts towards the trade centre next door. Estimated from above."""
    K.group = "management"; pts = [(-154.45, 178.3), (-154.45, 159.75), (-111.4, 159.75), (-111.4, 115.4)]
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, bz - az); n = max(1, round(L / 3.6)); ux, uz = (bx - ax) / L, (bz - az) / L; w = L / n
        for i in range(n):
            with K.transform(lambda e, y, f, x=ax + ux * w * i, z=az + uz * w * i: (x + e * ux - f * uz, y, z + e * uz + f * ux)): K.box("som_post", 0.14, w - 0.14, -0.25, 1.95, -0.075, 0.075, "xXyY"); K.box("som_post", 0.14, w - 0.14, 1.95, 2.03, -0.11, 0.11, "xX")
            post(K, ax + ux * w * i, az + uz * w * i, 2.2, 0.28, False, math.atan2(uz, ux))
        col(K, min(ax, bx) - 0.12, max(ax, bx) + 0.12, 0, 2, min(az, bz) - 0.12, max(az, bz) + 0.12)


def build(K, D):
    surfaces(); base = P.ground((X0 + X1) / 2, (Z0 + Z1) / 2); T = turned(*WALL_AT, WALL_TURN)(-0.40, 0, 0.0)
    with K.transform(lambda x, y, z: (x, y + base, z)):
        main_building(K); annexes(K); tents(K); name_wall(K, D); gate(K); lane_wall(K)
        fence(K, [(-214.0, 185.0), (-214.0, 94.9)], 0); fence(K, [(-210.6, 94.7), (-181.9, 94.7)], 0, step=3.6); fence(K, [(-210.6, 185.0), (-172.95, 185.0)], 1); panel(K, -172.8, 184.93, T[0], T[2], 0.48, 1.62, 1.06, 0.11)
        for (ax, az), (bx, bz) in (((-213.8, 94.7), (-210.8, 94.7)), ((-213.8, 185.0), (-210.8, 185.0))): panel(K, ax, az, bx, bz, 0.1, 2.15, 1.69)
        fence(K, [(-182.4, 115.4), (-137.0, 115.4)], 1, step=3.65); fence(K, [(-131.4, 115.4), (-111.6, 115.4)], 0, step=3.6)
