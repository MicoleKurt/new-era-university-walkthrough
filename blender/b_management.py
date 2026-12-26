"""School of Management, inaugurated in 2019, with its two annexes, the fence, the name wall and the gate on Central Avenue.

Positions and heights were measured in the drone photo of 2019 and two photos from the yard, all three solved together with the satellite plan
(fit 0.8 px at eye level). The gate comes from two photos solved together: the building behind gives the place, wall tiles of 60 cm and planter slabs of
60 cm give the scale. Heights in here count from the road (site_plan.ground).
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
    ("som_wall", "smooth", "#eae5da", dict(dirt=0.18, streak=0.15)), ("som_green", "smooth", "#0f6b4a", dict(dirt=0.2, streak=0.15)), ("som_eave", "smooth", "#079d6c", dict(dirt=0.25, streak=0.2)), ("som_soffit", "smooth", "#0c5c42", dict(dirt=0.2, streak=0.0)),
    ("som_roof", "seam", "#58705f", dict(pitch=0.26, dirt=0.35)), ("som_ridge", "metal", "#657d6e", dict(dirt=0.4)), ("som_groove", "smooth", "#aeaba4", dict(dirt=0.3)), ("som_mirror", "mirror", "#93b0b8", {}), ("som_mull", "metal", "#23474a", dict(dirt=0.1)),
    ("som_frame", "metal", "#eceae4", dict(dirt=0.25)), ("som_glass", "glass", "#0b1114", {}), ("som_glass2", "glass", "#141f24", {}), ("som_blind", "glass", "#8a9092", {}), ("som_slab", "concrete", "#8d7a57", dict(dirt=0.9)), ("som_cream", "smooth", "#d9cda9", dict(dirt=0.25, streak=0.20)),
    ("som_floor", "tile", "#b5ada0", dict(dirt=0.4)), ("som_step", "slab", "#c3b9a8", dict(dirt=0.5)), ("som_rail", "steel", "#b4b8ba", {}), ("som_dark", "metal", "#1f2322", {}), ("som_door", "metal", "#1c4a39", {}), ("som_unit", "metal", "#d3cec3", dict(dirt=0.5)), ("som_cage", "metal", "#cbb594", dict(dirt=0.5)),
    ("som_post", "smooth", "#e4dccb", dict(dirt=0.4, streak=0.35)), ("som_bars", "metal", "#b7a68a", dict(dirt=0.4)), ("som_lantern", "light", "#efe9da", dict(power=0.30)), ("som_letter", "plastic", "#ecebf0", {}), ("som_stone", "smooth", "#b9b1ab", dict(dirt=0.20, streak=0.18)),
    ("som_curtain", "glass", "#4a5468", {}), ("som_taupe", "smooth", "#a0958d", dict(dirt=0.4, streak=0.5)), ("som_shade", "smooth", "#cfc1a2", dict(dirt=0.35, streak=0.3)), ("som_roof2", "concrete", "#cdc6bd", dict(dirt=0.8)), ("som_tent", "fabric", "#f1efe8", dict(dirt=0.2)), ("som_soil", "soil", "#6b5842", {}), ("som_lamp", "metal", "#9b9d9b", dict(dirt=0.3)), ("som_gravel", "slab", "#d8d2c8", {}),
): look.define(_n, _f, _c, **_o)

X0, X1, Z0, Z1 = -203.9, -129.4, 127.1, 148.83          # walls
SOFFIT, LIP, EAVE, RIDGE, OUT = 17.58, 17.74, 18.33, 21.1, 1.2
SILL, HEAD = (1.70, 5.18, 8.58, 11.95, 15.38), (3.10, 6.50, 9.92, 13.33, 16.75)
PIERS, PIER_W, PIER_D = (-199.77, -193.01, -186.14, -179.20, -150.95, -143.75, -136.85), 0.86, 0.07      # flat piers of the south front
GLASS = ["som_glass", "som_glass", "som_glass2", "som_glass2"]
OPEN = True                                            # True lets visitors in: b_management_in.py brings lobby, corridor and hall
WALL_AT, WALL_TURN = (-177.4, 184.1), -17.5             # left end of the name wall, turned to splay towards the gate
WALL_L, WALL_TOP, POST2 = 5.9, 2.46, (8.8, 0.24)        # its size; second lantern post, along and in front of it


def _tiles():
    """Tiles of 60 x 60 cm set joint over joint, grey-beige with a fine horizontal grain and pale lime stains."""
    w, h = 2048, int(2048 * WALL_TOP / WALL_L); r = np.random.default_rng(7); n = np.repeat(r.normal(0, 1, (h, 24)), w // 24 + 1, 1)[:, :w]
    n = np.array(Image.fromarray((n * 40 + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur((60, 0.8))), np.float32) / 128 - 1
    low = np.array(Image.fromarray((r.random((6, 14)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255 - 0.5
    a = np.array([194, 186, 178], np.float32) * (1 + n * 0.16 + low * 0.08)[..., None]; c = 0.6 * w / WALL_L
    for j in range(5):
        for i in range(10): a[int(j * c) : int((j + 1) * c), int(i * c) : int((i + 1) * c)] *= r.uniform(0.96, 1.04)
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8)); m = Image.new("L", (w, h), 0); q = ImageDraw.Draw(m); rr = random.Random(3)
    for _ in range(26): x, y, l = rr.uniform(0, w), rr.uniform(h * 0.1, h * 0.8), rr.uniform(20, 170); q.ellipse([x, y, x + l, y + rr.uniform(8, 60)], fill=rr.randint(30, 90))
    im.paste(Image.new("RGB", (w, h), (219, 212, 205)), (0, 0), m.filter(ImageFilter.GaussianBlur(9))); d = ImageDraw.Draw(im)
    for j in range(5): d.line([0, j * c, w, j * c], fill=(139, 131, 123), width=2)
    for i in range(11): d.line([i * c, 0, i * c, h], fill=(142, 134, 126), width=2)
    return picture("som_tiles", im)


def surfaces():
    look.define("som_tiles", "image", image=_tiles(), roughness=0.42); look.define("som_lobby", "image", image=room("som_lobby", 1536, 384, 21, 0.0, 0.85), roughness=0.05)


# ------------------------------------------------------------------ main building
def window(K, F, u0, u1, v0, v1, n=4, m=3, open_=(), clear=False):
    """White window of small panes in three rows, as in every classroom. `clear` where a room is built behind it."""
    us = [u0 + (u1 - u0) * i / n for i in range(n + 1)]; vs = [v0 + (v1 - v0) * i / m for i in range(m + 1)]; b = R.random()
    pick = lambda i, j: "som_blind" if (b < 0.18 and j > 0) or R.random() > 0.94 else R.choice(GLASS)
    panes(K, F, us, vs, -0.15, (lambda i, j: "somin_clear" if pick(i, j) else "") if clear else pick, "som_frame", 0.085, 0.05, 0.07, 0.004, set(open_))
    for i, j in open_: F.quad("som_dark", us[i], us[i + 1], vs[j], vs[j + 1], -0.17); sash(K, F, us[i] + 0.04, us[i + 1] - 0.04, vs[j] + 0.03, vs[j + 1] - 0.03, -0.09, R.uniform(22, 36), "som_glass2", "som_frame")


def strip(K, F, u0, u1, v0, v1, n, opened):
    """Low washroom window: a row of small panes. `opened` tells which of them are tilted out (True for all)."""
    us = [u0 + (u1 - u0) * i / n for i in range(n + 1)]; out = range(n) if opened is True else opened or ()
    if len(out) < n: panes(K, F, us, [v0, v1], -0.10, GLASS, "som_frame", 0.05, 0.04, 0.05, skip={(i, 0) for i in out})
    for i in out: F.quad("som_dark", us[i], us[i + 1], v0, v1, -0.11); sash(K, F, us[i] + 0.02, us[i + 1] - 0.02, v0, v1, -0.03, 42, "som_blind", "som_frame", 0.05)


def facade(K, F, L, bays, stairs, strips, singles, gap=None, aside=(), tilted=None):
    """One long side. `bays` are left edges of the classroom windows (a tuple marks a half window on the ground floor), then stair windows
    between the floors, washroom strips and single openings (u0, u1, v0, v1, columns, rows). `gap` is the glazed entrance, `aside` a bay whose
    window on the fourth floor stands a little to the left, `tilted` the open panes of the strips by floor."""
    W, hole, todo = 3.80, [], []
    def add(u0, u1, v0, v1, f): hole.append((u0, u1, v0, v1)); todo.append(f)
    for u in bays:
        for f in range(5):
            a = u[0] if isinstance(u, tuple) else u
            a = a - 0.25 if (a, f) == aside else a; half = isinstance(u, tuple) and f == 0; b = a + (1.88 if half else W); o = [(R.randrange(4), 1)] if R.random() < 0.12 and not half else (); see = OPEN and f == 4 and F.p(a, 0, 0)[0] > -143.6; o = () if see else o
            add(a, b, SILL[f], HEAD[f], lambda a=a, b=b, f=f, n=2 if half else 4, o=o, see=see: window(K, F, a, b, SILL[f], HEAD[f], n, 3, o, see))
    for u in stairs:
        add(u, u + 1.90, 14.53, 16.77, lambda u=u: window(K, F, u, u + 1.90, 14.53, 16.77, 2, 3))
        for y in (12.90, 11.18, 9.47, 7.76, 6.04, 4.34, 2.62): add(u, u + 1.90, y, y + 0.86, lambda u=u, y=y: window(K, F, u, u + 1.90, y, y + 0.86, 2, 2))
    for i, u in enumerate(strips):
        for f, v in enumerate((2.65, 6.07, 9.49, 12.94, 16.38)): add(u, u + 1.95, v, v + 0.42, lambda u=u, v=v, o=tilted[i][f] if tilted else R.random() < 0.38: strip(K, F, u, u + 1.95, v, v + 0.42, 4, o))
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
    if OPEN: import b_management_in
    K.group = "management"; S, N = Face(K, (X0, 0, Z1), "Z"), Face(K, (X1, 0, Z0), "z"); L = X1 - X0; u = lambda x: x - X0
    g0, g1 = -172.5, -157.65                                          # entrance: outer edges of the green frame
    facade(K, S, L, [(u(-198.14),), u(-191.54), u(-156.72), u(-149.71), u(-142.54), u(-135.82)], [u(-185.44)], [u(-182.02), u(-178.53)],
           [(u(-175.04), u(-173.12), 15.42, 16.81, 2, 3), (u(-175.12), u(-173.18), 5.14, 6.48, 2, 3), (u(-175.12), u(-173.18), 1.70, 3.10, 2, 3), (u(-175.30), u(-174.74), 12.96, 13.34, 1, 1), (u(-187.35), u(-186.8), 12.9, 13.28, 1, 1), (u(-194.58), u(-194.06), 2.70, 3.13, 1, 1)], (u(g0), u(g1)),
           (u(-191.54), 3), ((0, 0, True, 0, 0), (0, True, (0, 3), True, (0, 1, 2))))
    # entrance: mirror wall between two green fins, canopy, two wide openings into the lobby
    a, b = u(-171.2), u(-158.95); curtain(K, S, a, b, 4.30, 17.40, 12, 11, 0.12, ((7, 6), (10, 7)))
    for p, q in ((u(g0), a), (b, u(g1))): S.box("som_green", p, q, 4.0, SOFFIT, 0, 0.60, "yY")
    S.box("som_soffit", a, b, 17.40, SOFFIT, 0, 0.52, "yY"); ledge(K, g0 + 0.02, g1 - 0.02, Z1, 152.55, 3.85, 4.31, 0.16, "z"); doors = ((u(-171.42), u(-165.47)), (u(-164.55), u(-158.6)))
    wall_with_openings(K, S, "som_cream", u(g0), u(g1), -0.25, 3.90, [(p, q, 0.75, 3.15) for p, q in doors], 0.55, "som_cream"); S.box("som_cream", u(g0) + 0.02, u(g1) - 0.02, 3.17, 3.42, 0, 0.18)
    for k, (p, q) in enumerate(() if OPEN else doors):
        us = [p + (q - p) * i / 6 for i in range(7)]; t = lambda v: (v - u(g0)) / (g1 - g0)
        for i in range(6):
            for v0, v1 in ((0.78, 2.62), (2.62, 3.15)): K.poly("som_lobby", [S.p(us[i], v0, -0.55), S.p(us[i + 1], v0, -0.55), S.p(us[i + 1], v1, -0.55), S.p(us[i], v1, -0.55)], (0, 0, 1), [(t(us[i]), v0 / 3.2), (t(us[i + 1]), v0 / 3.2), (t(us[i + 1]), v1 / 3.2), (t(us[i]), v1 / 3.2)])
        for i, c in enumerate(us): bar(K, S, "som_door", max(p, c - 0.035), min(q, c + 0.035), 0.75, 3.15, -0.55, -0.47)
        for v in (0.78, 2.62, 3.12): bar(K, S, "som_door", p, q, v - 0.03, v + 0.03, -0.55, -0.474, "fud")
        for s in (-0.09, 0.09): K.tube("som_rail", S.p(us[3] + s, 1.35, -0.42), S.p(us[3] + s, 2.15, -0.42), 0.016)
    for x in (-171.95, -165.0, -158.1): S.box("som_dark", u(x) - 0.06, u(x) + 0.06, 2.72, 2.98, 0, 0.13); S.box("som_lantern", u(x) - 0.05, u(x) + 0.05, 2.74, 2.96, 0.13, 0.15)
    porch(K, S, u)
    # rear side: no photograph, the same bays with a stair, washrooms and a back door
    facade(K, N, L, [2.62, 9.34, 16.5, 31.6, 38.6, 45.6, 52.6, 59.6, 67.3], [24.4], [27.6], [])
    N.quad("som_door", 22.3, 23.3, 0.12, 2.25, 0.012); bar(K, N, "som_frame", 22.22, 23.38, 2.25, 2.33, 0, 0.05); ledge(K, X1 - 24.2, X1 - 21.4, Z0 - 1.4, Z0, 2.75, 3.0, 0.1, "Z")
    end(K, True); end(K, False)
    # eave: soffit, thin lip, bright ledge, gutter wall set back, hipped roof with caps
    x0, x1, z0, z1 = X0 - OUT, X1 + OUT, Z0 - OUT, Z1 + OUT; r0, r1, s0, s1 = x0 + 1, x1 - 1, z0 + 1, z1 - 1
    for q in ((x0, x1, z0, Z0), (x0, x1, Z1, z1), (x0, X0, Z0, Z1), (X1, x1, Z0, Z1)): K.poly("som_soffit", [(q[0], SOFFIT, q[2]), (q[1], SOFFIT, q[2]), (q[1], SOFFIT, q[3]), (q[0], SOFFIT, q[3])], (0, -1, 0))
    K.box("som_green", x0, x1, SOFFIT, LIP, z0, z1, "yY"); a, b, c, d = (x0, LIP, z0), (x1, LIP, z0), (x1, LIP, z1), (x0, LIP, z1); e, f, g, h = (r0, LIP + 0.05, s0), (r1, LIP + 0.05, s0), (r1, LIP + 0.05, s1), (r0, LIP + 0.05, s1)
    for q in ([a, b, f, e], [d, c, g, h], [a, e, h, d], [b, f, g, c]): K.poly("som_eave", q, (0, 1, 0))
    K.box("som_green", r0, r1, LIP + 0.05, EAVE, s0, s1, "yY"); hip(K, "som_roof", r0 - 0.05, r1 + 0.05, s0 - 0.05, s1 + 0.05, EAVE + 0.02, RIDGE - EAVE - 0.02, None, 0.06); caps(K, r0, r1, s0, s1, EAVE + 0.03, RIDGE + 0.01, 0.20)
    # lift housing on the rear slope
    a, b, c, d = -147.75, -143.6, 127.6, 133.5; K.box("som_eave", a, b, 18.3, 21.75, c, d, "yY"); K.box("som_eave", a - 0.12, b + 0.12, 21.75, 21.87, c - 0.12, d + 0.12); Face(K, (a, 0, c), "x").box("som_dark", 1.6, 2.7, 20.9, 21.7, 0, 0.03); Face(K, (b, 0, d), "X").box("som_door", 2.4, 3.3, 19.6, 21.6, 0, 0.03)
    # flat piers between the bays, narrower ones round the corners; the rear is an estimate
    w = PIER_W / 2
    for F, at in ((S, [u(x) for x in PIERS]), (N, (7.45, 14.35, 37.0, 44.0, 51.0, 58.0, 65.2))):
        for c in at: F.box("som_wall", c - w, c + w, -0.25, SOFFIT, 0, PIER_D, "yYZ" if F is N else "yYz")
    for x, sx in ((X0, 1), (X1, -1)):
        for z, sz in ((Z0, 1), (Z1, -1)): K.box("som_wall", x - sx * PIER_D, x + sx * 0.60, -0.25, SOFFIT, z - sz * PIER_D, z + sz * 0.02, "yY" + ("Z" if sz > 0 else "z")); K.box("som_wall", x - sx * PIER_D, x + sx * 0.02, -0.25, SOFFIT, z + sz * 0.02, z + sz * 0.60, "yY" + ("X" if sx > 0 else "x"))
    K.group = "management_d"
    for x in PIERS:                     # a lamp on every pier that shines up and down
        c = (x, Z1 + PIER_D + 0.09); K.cyl("som_lamp", c, 0.058, 2.84, 3.19, 10, caps=False); K.box("som_lamp", x - 0.035, x + 0.035, 2.95, 3.08, Z1 + PIER_D, Z1 + PIER_D + 0.05, "z"); [K.poly("lamp", [(c[0] + 0.057 * math.cos(t), v, c[1] + 0.057 * math.sin(t)) for t in [math.pi * k / 5 for k in range(10)]], (0, n, 0)) for v, n in ((3.17, 1), (2.86, -1))]
    for i in range(6): S.poly("som_dark", [(u(-185.40) + 0.215 * i + 0.036 * math.cos(t), 1.51 + 0.036 * math.sin(t)) for t in [math.pi * k / 4 for k in range(8)]], 0.004)      # air holes low in the wall
    # two condensers in a cage of angle steel beside the last window
    a, b, c, d, t, e = -138.62, -136.98, 1.95, 3.25, 0.02, Z1 + 0.52
    for x in (a, b):
        K.box("som_cage", x - t, x + t, c, d, e - t, e + t, ""); [K.box("som_cage", x - t, x + t, y - t, y + t, Z1, e - t, "zZ") for y in (c, (c + d) / 2, d)]
    for y in (c, (c + d) / 2, d): K.box("som_cage", a + t, b - t, y - t, y + t, e - t, e + t, "xX")
    for x in (a + 0.44, b - 0.44): K.box("som_unit", x - 0.37, x + 0.37, c + 0.03, c + 0.62, Z1 + 0.14, Z1 + 0.42, ""); K.poly("som_dark", [(x - 0.07 + 0.23 * math.cos(p), c + 0.32 + 0.23 * math.sin(p), Z1 + 0.424) for p in [math.pi * k / 8 for k in range(16)]], (0, 0, 1))
    for x in (X0 + 1.2, X0 + 44.0, X1 - 1.4): K.cyl("som_wall", (x, Z0 - 0.09), 0.055, 0.05, SOFFIT, 8, caps=False)
    if OPEN: b_management_in.rooms(K)          # brings its own walls for people
    else: col(K, X0, X1, 0, 6, Z0, Z1)
    K.group = "management"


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
    """Short sides: a strip of glass between two broad green fins over a small canopy. The west end has slots of washroom windows; the east
    end is blank beside the fins and has one door and a tall grille (drone picture of 22 February 2026)."""
    F = Face(K, (X0, 0, Z0), "x") if west else Face(K, (X1, 0, Z1), "X"); L = Z1 - Z0; f0, g0, g1, f1 = 7.15, 10.05, 11.95, 14.85
    slots = [(a, a + 1.8, v, v + 0.29) for a in (3.1, 17.05) for v in (16.46, 13.06, 9.58, 6.24)] if west else []; door = (g0 - 0.6, g1 + 0.6, 0.2, 2.75) if west else (10.25, 11.75, 0.2, 2.45)
    wall_with_openings(K, F, "som_wall", 0, L, -0.25, SOFFIT, slots + [door], 0.12, "som_wall")
    for q in slots: strip(K, F, *q, 2, R.random() < 0.45)
    for a, b in ((f0, g0), (g1, f1)): F.box("som_green", a, b, 3.9, SOFFIT, 0, 0.5, "yY")
    n = 4 if west else 2; panes(K, F, [door[0] + (door[1] - door[0]) * i / n for i in range(n + 1)], [0.2, 2.2, door[3]], -0.12, "somin_clear" if OPEN else GLASS, "som_door", 0.07, 0.05)
    if west: curtain(K, F, g0, g1, 4.0, 17.5, 2, 12, 0.10)
    else:                               # dark windows with pale sheets at the floors, fine pale joints across the green, a grille beside the corner
        vs = [4.0, *[q for f in range(1, 5) for q in (1.75 + 3.42 * f - 0.50, 1.75 + 3.42 * f + 0.10, 1.75 + 3.42 * f + 1.45)], 17.5]
        panes(K, F, [g0, (g0 + g1) / 2, g1], vs, 0.10, lambda i, j: "som_frame" if j % 3 == 1 else GLASS[(i + j) % 4], "som_frame", 0.05, 0.03, 0.05)
        for f in range(1, 5): F.quad("som_groove", f0, g0, 3.42 * f + 1.30, 3.42 * f + 1.325, 0.504); F.quad("som_groove", g1, f1, 3.42 * f + 1.30, 3.42 * f + 1.325, 0.504)
        F.quad("som_dark", 1.0, 2.0, 1.1, 3.05, 0.004); [bar(K, F, "som_unit", 1.0, 2.0, 1.12 + 0.15 * i, 1.17 + 0.15 * i, 0.004, 0.03, "fu") for i in range(13)]
    p, q = F.p(f0 - (0.7 if west else 1.35), 0, 0), F.p(f1 + (0.4 if west else 1.35), 0, 1.9); x0, x1 = sorted((p[0], q[0])); z0, z1 = sorted((p[2], q[2])); inner = "X" if west else "x"; ledge(K, x0, x1, z0, z1, 3.55, 4.0, 0.14, inner); K.box("som_step", x0 + 0.1, x1, -0.1, 0.20, z0 + 1.0, z1 - 1.0, "y" + inner)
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


def low_edge(K, mat, pts, w, y0, y1):
    """Low wall along a line, its top inside of the outline (left of the walk is the bed)."""
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        l = math.hypot(bx - ax, bz - az); n = ((bz - az) / l, -(bx - ax) / l); p, q = ((x - n[0] * w, z - n[1] * w) for x, z in ((ax, az), (bx, bz)))
        K.poly(mat, [(ax, -0.25, az), (bx, -0.25, bz), (bx, y1, bz), (ax, y1, az)], (n[0], 0, n[1])); K.poly(mat, [(ax, y1, az), (bx, y1, bz), (q[0], y1, q[1]), (p[0], y1, p[1])], (0, 1, 0)); K.poly(mat, [(p[0], y0, p[1]), (q[0], y0, q[1]), (q[0], y1, q[1]), (p[0], y1, p[1])], (-n[0], 0, -n[1]))


def groove(K, x, z, w=0.155, y0=0.12, y1=2.12):
    """Sunk frame on the street face of a post."""
    a, t = w - 0.055, 0.012
    for q in ((x - a, x - a + t, y0, y1), (x + a - t, x + a, y0, y1), (x - a + t, x + a - t, y0, y0 + t), (x - a + t, x + a - t, y1 - t, y1)): K.poly("som_groove", [(q[0], q[2], z), (q[1], q[2], z), (q[1], q[3], z), (q[0], q[3], z)], (0, 0, 1))


def barrier(K, x0, x1, z, h=1.25):
    """White steel barrier that stands beside the porch in the photograph."""
    for y in (0.14, h): K.tube("som_frame", (x0, y, z), (x1, y, z), 0.021, 8)
    for x in (x0, x1): K.tube("som_frame", (x, 0.14, z), (x, h, z), 0.021, 8); K.box("som_frame", x - 0.03, x + 0.03, 0.0, 0.03, z - 0.28, z + 0.28, "y"); K.tube("som_frame", (x, 0.02, z), (x, 0.14, z), 0.016, 6)
    n = round((x1 - x0) / 0.13); [K.tube("som_frame", (x0 + (x1 - x0) * i / n, 0.14, z), (x0 + (x1 - x0) * i / n, h, z), 0.009, 5) for i in range(1, n)]; col(K, x0, x1, 0, h, z - 0.05, z + 0.05)


def name_wall(K, D):
    """NEW ERA UNIVERSITY / SCHOOL OF MANAGEMENT. Drawn along x with the street on +z."""
    T = turned(*WALL_AT, WALL_TURN); L, top = WALL_L, WALL_TOP; K.group = "management"; gx, gz = POST2
    with K.transform(T):
        K.box("som_post", 0, L, -0.25, top, -0.22, 0.0, "yZ"); K.poly("som_tiles", [(0, 0, 0), (L, 0, 0), (L, top, 0), (0, top, 0)], (0, 0, 1), UV)
        for x, z in ((-0.20, -0.09), (L + 0.08, -0.09), (gx, gz)): post(K, x, z, 2.45, 0.31, True)
        K.group = "management_d"; [groove(K, x, z + 0.157) for x, z in ((-0.20, -0.09), (L + 0.08, -0.09), (gx, gz))]
        fitted(K, "SCHOOL OF MANAGEMENT", "som_letter", 0.93, 5.00, 1.575, 1.815, 0.002, 0.045, "sans"); fitted(K, "NEW ERA UNIVERSITY", "som_letter", 1.32, 4.63, 1.94, 2.155, 0.002, 0.045, "serif"); K.group = "management"
        panel(K, L + 0.24, -0.07, gx - 0.17, gz - 0.02, 0.45, 2.11, 1.49, 0.20, 0.021); K.box("som_post", L + 0.22, gx - 0.14, -0.25, 0.40, -0.02, 0.14, "xXy"); col(K, -0.4, gx + 0.15, -0.3, 2.4, -0.25, 0.02)
        # stone-clad planter in front of it, its near end swinging out to the street
        e = [(7.6, 0.30), (7.6, 1.72), (5.5, 1.07), (2.6, 1.24), (0.95, 1.20), (0.50, 1.42), (0.20, 1.92), (0.02, 2.45), (-0.17, 2.80), (-0.95, 2.80), (-0.95, 1.30)]; low_edge(K, "som_stone", e, 0.15, 0.30, 0.47)
        bed = Polygon([(-0.40, 1.25), (-0.40, 0.0), (L, 0.0)] + e); K.flat("som_soil", bed, 0.36); K.flat("som_gravel", Polygon([(0.55, 0.40), (2.0, 0.35), (2.0, 1.08), (0.98, 1.05), (0.62, 1.22), (0.35, 1.6)]), 0.365); g, K.group = K.group, "COL"; K.prism("none", bed, -0.3, 1.0); K.group = "management_d"
        for a, b in zip(e[1:], e[2:4]):                             # open joints of its slabs
            l = math.hypot(b[0] - a[0], b[1] - a[1]); n = ((b[1] - a[1]) / l, -(b[0] - a[0]) / l)
            for i in range(1, int(l / 0.6) + 1): x, z = a[0] + (b[0] - a[0]) * i * 0.6 / l + n[0] * 0.002, a[1] + (b[1] - a[1]) * i * 0.6 / l + n[1] * 0.002; K.poly("som_groove", [(x - 0.003, -0.02, z), (x + 0.003, -0.02, z), (x + 0.003, 0.47, z), (x - 0.003, 0.47, z)], (n[0], 0, n[1]))
        for x, z, t in ((2.21, 1.15, -38), (3.02, 1.14, -14), (3.82, 1.11, 4)): flood(K, x, 0.47, z, t)
        r = random.Random(5)
        for i in range(120): x, z, s = r.uniform(0.6, 1.95), r.uniform(0.42, 1.03), r.uniform(0.018, 0.045); K.cyl("som_gravel", (x, z), s, 0.36, 0.36 + s * 0.9, 5, r1=s * 0.55)
        K.group = g
    # planting as photographed: yellow-green bushes at both ends, a dark hedge on bare stems, a low bright carpet in the middle, a second hedge
    y = P.ground(*WALL_AT) + 0.36
    for k, x, z, s in (("bush_gold", -0.45, 1.65, 0.86), ("bush_gold", -0.50, 2.35, 0.92), ("bush_gold", 0.05, 0.85, 0.80), ("bush_gold", -0.10, 2.15, 0.80), ("bush_gold", -0.2, 1.2, 0.84), ("bush_gold", 0.15, 1.45, 0.72), ("bush_gold", -0.7, 2.0, 0.84), *(("bush_green", 0.55 + 0.32 * i, 0.60 - 0.08 * (i % 2), 0.60 - 0.015 * i) for i in range(6)), *(("cover_green" if i % 2 else "cover_gold", 2.35 + 0.27 * i, 0.34 + 0.30 * (i % 2), 0.82) for i in range(9)),
                       *(("bush_green", 4.60 + 0.30 * i, 0.42 + 0.08 * (i % 2), 0.56) for i in range(4)), *(("bush_gold", 5.55 + 0.36 * i, 0.55 + 0.10 * i, 0.78) for i in range(5)), ("bush_gold", 7.15, 1.2, 0.62), ("bush_gold", 6.6, 0.95, 0.62)):
        a, _, b = T(x, 0, z); D.put(k, a, b, R.uniform(0, 6.28), s, y)


def flood(K, x, y, z, turn=0.0):
    """Small black LED floodlight aimed up at the letters."""
    a = math.radians(38); q = lambda u, v, w: (u, 0.12 + v * math.cos(a) + w * math.sin(a), v * math.sin(a) - w * math.cos(a)); c, s_ = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    with K.transform(lambda a, b, d: (x + a * c - d * s_, y + b, z + a * s_ + d * c)):
        for s in (-0.10, 0.10): K.box("som_dark", s - 0.006, s + 0.006, 0.0, 0.10, -0.012, 0.012, "y")
        K.box("som_dark", -0.10, 0.10, 0.0, 0.008, -0.02, 0.02, "y"); P8 = [q(u, v, w) for u in (-0.115, 0.115) for v in (-0.085, 0.085) for w in (-0.025, 0.025)]; m = np.mean(P8, 0)
        for f in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)): K.poly("som_blind" if f == (1, 3, 7, 5) else "som_dark", [P8[i] for i in f], tuple(np.mean([P8[i] for i in f], 0) - m))
        for i in range(9):      # cooling fins
            for s in (1, -1): u = -0.10 + i * 0.025; K.poly("som_dark", [q(u, -0.08, -0.025), q(u, 0.08, -0.025), q(u, 0.08, -0.040), q(u, -0.08, -0.040)], (s, 0, 0))


def gate(K):
    """Guard house under a flat roof on the right of the opening, with the open leaves. Seen in one photo from the street; its rear is an
    estimate. The drone photo is older and still shows bare ground here."""
    K.group = "management"; x0, x1, z0, z1 = -163.95, -157.35, 177.9, 183.5; K.box("som_cream", x0, x1, 2.40, 2.70, z0, z1)
    for a, b, c, d, skip in ((x0 + 0.24, x0 + 0.48, z0 + 0.24, z1 - 0.24, "Y"), (x0 + 0.48, -161.9, z1 - 0.48, z1 - 0.24, "Yx"), (x0 + 0.48, -161.9, z0 + 0.24, z0 + 0.48, "Yx")): K.box("som_cream", a, b, 2.07, 2.40, c, d, skip)
    for z in (z1 - 0.40, z0 + 0.62): x = x0 + 0.27; K.box("som_post", x - 0.165, x + 0.165, -0.25, 2.07, z - 0.165, z + 0.165, "yY"); col(K, x - .165, x + .165, 0, 2.2, z - .165, z + .165)
    a, b, c, d = -161.9, -157.75, 178.7, 183.0                         # the guards' room
    for org, f, L, hh in (((a, 0, d), "Z", b - a, [(1.4, 3.5, 1.5, 2.33)]), ((a, 0, c), "x", d - c, [(1.05, 1.60, 0.20, 1.40), (1.70, 2.45, 0.16, 2.03)]), ((b, 0, d), "X", d - c, []), ((b, 0, c), "z", b - a, [(1.2, 2.9, 1.0, 2.0)])):
        F = Face(K, org, f); wall_with_openings(K, F, "som_shade" if f == "x" else "som_cream", 0, L, -0.25, 2.40, hh, 0.08, "som_cream")
        for p, q, e, h in hh:
            if (p, q) == (1.05, 1.60): panes(K, F, [p, q], [e, 0.8, h], -0.05, "som_blind", "som_frame", 0.05, 0.04)
            elif (p, q) == (1.70, 2.45): F.quad("som_dark", p, q, e, h, -0.08)
            else: panes(K, F, [p, (p + q) / 2, q], [e, h], -0.07, ["som_glass", "som_glass2"], "som_dark", 0.05, 0.04)
    col(K, a, b, 0, 2.2, c, d); K.box("som_step", -163.40, a, -0.2, 0.15, z0 + 0.25, z1 - 0.75, "yX"); K.box("som_dark", x0 + 0.30, x0 + 0.38, 1.70, 1.98, z1 - 0.235, z1 - 0.15, "z")
    low_edge(K, "som_wall", [(-165.35, 186.3), (-164.25, 184.4), (-163.50, 183.35)], 0.12, 0.0, 0.13)            # white kerb from the corner pillar to the street
    # leaves: one hinged on the second lantern post, a folding pair on the corner pillar. The photo shows them half closed with 1.8 m between them;
    # here they are swung open, 4.2 m, so that cars can use the drive
    T = turned(*WALL_AT, WALL_TURN); p, _, q = T(POST2[0] + 0.18, 0, POST2[1])
    for u, v, w, h, top in ((p, q, p - 0.05, q - 1.35, 1.87), (x0 - 0.05, 183.12, x0 - 0.05, 181.14, 1.90), (x0 - 0.17, 181.14, x0 - 0.17, 182.94, 1.90)): panel(K, u, v, w, h, 0.10, top, 1.36, 0.12); col(K, min(u, w) - 0.04, max(u, w) + 0.04, 0, 1.8, min(v, h) - 0.04, max(v, h) + 0.04)


def lane_wall(K):
    """Boundary towards the trade centre: low taupe panels between cream posts along the lane (front photo), a taller splayed piece at the
    avenue (drone photo). The parts behind the trade centre are an estimate."""
    K.group = "management"; pts = [(-154.6, 180.25), (-154.6, 159.6), (-111.4, 159.6), (-111.4, 115.4)]; k = 1
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, bz - az); n = max(1, round(L / 2.95)); ux, uz = (bx - ax) / L, (bz - az) / L; w = L / n; a = math.atan2(uz, ux)
        for i in range(n):
            with K.transform(lambda e, y, f, x=ax + ux * w * i, z=az + uz * w * i: (x + e * ux - f * uz, y, z + e * uz + f * ux)): K.box("som_taupe", 0.16, w - 0.16, -0.25, 1.37, -0.08, 0.08, "xXy")
            post(K, ax + ux * w * i, az + uz * w * i, 1.46, 0.34, k % 2 == 0 and ax == bx == -154.6, a); k += 1
        col(K, min(ax, bx) - 0.15, max(ax, bx) + 0.15, 0, 1.6, min(az, bz) - 0.15, max(az, bz) + 0.15)
    p, q = (-154.95, 180.45), (-154.08, 184.75); l = math.dist(p, q)
    with K.transform(turned(*p, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))): K.box("som_shade", 0, l, -0.25, 2.12, -0.10, 0.10, "yX"); K.box("som_post", 0, l, 2.12, 2.17, -0.13, 0.13, "")
    post(K, *q, 2.25, 0.36, False, math.radians(79)); col(K, -155.0, -153.9, 0, 2, 180.3, 184.9)


def build(K, D):
    surfaces(); base = P.ground((X0 + X1) / 2, (Z0 + Z1) / 2); T = turned(*WALL_AT, WALL_TURN)(-0.32, 0, 0.12)
    with K.transform(lambda x, y, z: (x, y + base, z)):
        main_building(K); annexes(K); tents(K); K.group = "management_d"; barrier(K, -174.1, -171.9, 153.0); name_wall(K, D); gate(K); lane_wall(K)
        fence(K, [(-214.0, 185.0), (-214.0, 94.9)], 0); fence(K, [(-210.6, 94.7), (-181.9, 94.7)], 0, step=3.6); fence(K, [(-210.6, 185.0), (-177.95, 185.0)], 1); panel(K, -177.86, 184.80, T[0], T[2], 0.48, 2.12, 1.49, 0.20, 0.021)
        for (ax, az), (bx, bz) in (((-213.8, 94.7), (-210.8, 94.7)), ((-213.8, 185.0), (-210.8, 185.0))): panel(K, ax, az, bx, bz, 0.1, 2.15, 1.69)
        fence(K, [(-182.4, 115.4), (-137.0, 115.4)], 1, step=3.65); fence(K, [(-131.4, 115.4), (-111.6, 115.4)], 0, step=3.6)
