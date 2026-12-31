"""Inside of the School of Management: the lobby behind the entrance, the corridor with its lift recess, and the hall on the fifth floor.

Three pictures were solved for their cameras. Lobby (10 August 2019): the panes of the entrance are the six panes outside, 0.99 m each, which gives a
ceiling of 2.80 m, the beige door, the strips of light and the tiles laid at 45 degrees. Corridor (about 2024): tiles of 60 cm and lamps every 2.40 m
give 2.98 m of width and 2.70 m of height; looking east its recess falls exactly on the lift housing of the roof. Hall (December and November 2026):
the ceiling tiles and lamps give 14.3 m between two walls without windows, which is two bays of the front, so the hall fills the east end of the fifth floor.

Estimates: doors west of the lobby, the lifts themselves (a picture of 2024, probably from here), the corridor on the fifth floor west of the lifts,
the places of chairs and tables. Not built because no picture shows it: stairs, class rooms, offices. Heights count from the road, as in b_management.py.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from shapely.geometry import Polygon, box

import look
from b_professional import bar
from b_unlad_in import UVS, sheet, shot_of
from kit import Face
from parts import col, turned, wall_with_openings

for n, f, c, o in (
    ("somin_wall", "plastic", "#f3f4f3", dict(dirt=0.0, rough=(0.33, 0.36))), ("somin_ceiling", "plastic", "#f3f3f2", dict(dirt=0.0, rough=(0.75, 0.80))), ("somin_white", "plastic", "#ecebe7", dict(dirt=0.05)), ("somin_hall", "plastic", "#e3e4e7", dict(dirt=0.04, rough=(0.60, 0.75))),
    ("somin_floor", "plastic", "#e4e0d6", dict(dirt=0.08, rough=(0.05, 0.12))), ("somin_joint", "plastic", "#bdb8ad", {}), ("somin_grid", "plastic", "#a9adb0", {}), ("somin_tile", "plastic", "#dfe1e2", dict(dirt=0.03, rough=(0.75, 0.90))), ("somin_skirt", "plastic", "#33383a", dict(dirt=0.1)), ("somin_brown", "plastic", "#3b2c26", dict(dirt=0.1)),
    ("somin_door", "metal", "#aab0b0", dict(dirt=0.02)), ("somin_frame", "metal", "#8c9292", dict(dirt=0.02)), ("somin_steel", "steel", "#c9cccd", dict(dirt=0.0)), ("somin_lift", "metal", "#99958a", dict(dirt=0.0)), ("somin_slit", "glass", "#1b2022", {}), ("somin_beige", "plastic", "#b5a48c", dict(dirt=0.08)), ("somin_taupe", "metal", "#85796b", {}),
    ("somin_glass", "clear", "#c6e2d6", {}), ("somin_clear", "clear", "#e4eeee", {}), ("somin_line", "metal", "#1c2b26", {}), ("somin_carpet", "fabric", "#707d81", dict(dirt=0.15, streak=0.0)), ("somin_black", "plastic", "#17181b", dict(rough=(0.25, 0.45))), ("somin_screen", "glass", "#0b0d12", {}),
    ("somin_chair", "plastic", "#e9e7df", dict(rough=(0.3, 0.45))), ("somin_wood", "plastic", "#6d4a35", dict(rough=(0.3, 0.45))), ("somin_red", "plastic", "#a5262b", {}), ("somin_sign", "plastic", "#2c3d63", {}), ("somin_leaf", "plastic", "#466d34", {}), ("somin_leaf2", "plastic", "#6c7a3c", {}), ("somin_soil", "soil", "#5a4636", {}),
    ("management_strip", "light", "#fff0d6", dict(power=5.0)), ("management_panel", "light", "#ffffff", dict(power=18.0)), ("management_spot", "light", "#fdfcfa", dict(power=80.0)),
): look.define(n, f, c, **o)

F1, LOBBY, C1 = 0.75, 3.55, 3.45                                 # ground floor, ceilings of lobby and corridor
F5, C5, H5 = 14.43, 17.13, 17.18                                 # fifth floor, ceilings of its corridor and of the hall
XW, XE, ZS = -203.70, -129.58, 148.05                            # inner faces of the outer walls (south: at the entrance)
CN, CS = 136.48, 139.46                                          # the corridor, its northern and southern wall
LW, LE = -171.72, -157.65                                        # end walls of the lobby
LIFT = (-147.71, -143.66, 133.55)                                # recess of the lifts: west, east, front of the shafts
EYE = -157.25                                                    # from here the picture of the corridor was taken, looking east
DOOR = (-168.45, -166.47)                                        # the open pair of the entrance: panes four and five from the west
HW, HE, HC, HZ = -143.62, -129.58, -136.85, 137.97               # the hall: its long walls, its row of columns, its middle
HS, HN = 148.64, 127.29                                          # window walls of the hall
BAYS = ((-142.54, -138.74), (-135.82, -132.02))                  # windows, the same on both fronts


# ------------------------------------------------------------------ pictures
def planks(seed):
    """Stone tile with a soft grain, grey-beige as in the lobby."""
    r = np.random.default_rng(seed); w, h = 256, 128; n = np.repeat(r.normal(0, 1, (h, 8)), 32, 1); im = Image.fromarray((n * 34 + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur((34, 1.4)))
    a = np.asarray(im, np.float32) / 128 - 1; c = np.array((148, 142, 135), np.float32) * r.uniform(0.94, 1.06); return Image.fromarray((c * (1 + a * 0.55)[..., None]).clip(0, 255).astype(np.uint8))


def loiter():
    """The sign beside the first door."""
    im = Image.new("RGB", (160, 200), "#eef0f2"); d = ImageDraw.Draw(im); d.rectangle([0, 0, 160, 104], fill="#26345c")
    try: f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
    except OSError: f = ImageFont.load_default(30)
    d.text((80, 54), "DO NOT", "#f2f3f5", f, "mm"); d.text((80, 150), "LOITER", "#4a5063", f, "mm"); return im


def pictures(): sheet("somin_sheet", {**{f"plank{i}": planks(40 + i) for i in range(12)}, "loiter": loiter()}, 1024, 0.38)


# ------------------------------------------------------------------ helpers
def level(K, mat, x0, x1, z0, z1, y, up=1): K.poly(mat, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], (0, up, 0))


def walk(K, x0, x1, z0, z1, y): g, K.group = K.group, "COL"; level(K, "none", x0, x1, z0, z1, y); K.group = g


def lamp(K, x, z, y, r=0.075): K.poly("management_spot", [(x + r * math.cos(t), y - 0.012, z + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)[:-1]], (0, -1, 0))


def panel(K, x, z, y, s=0.28):
    """Square lamp flush with the ceiling in a thin white frame."""
    level(K, "management_panel", x - s, x + s, z - s, z + s, y - 0.012, -1); t = s + 0.025
    for a, b, c, d in ((-t, t, -t, -s), (-t, t, s, t), (-t, -s, -s, s), (s, t, -s, s)): level(K, "somin_white", x + a, x + b, z + c, z + d, y - 0.014, -1)


def skirt(K, F, spans, y, h=0.20, mat="somin_skirt"): [bar(K, F, mat, a, b, y, y + h, 0, 0.012, "fulr") for a, b in spans if b - a > 0.02]


def door(K, F, a, b, y, hinge=1, mat="somin_door", h=2.10):
    """Steel door in a grey frame: narrow glass on the lock side, a sunk field below, lever, plate above without its number."""
    for p, q in ((a, a + 0.06), (b - 0.06, b)): bar(K, F, "somin_frame", p, q, y, y + h, 0, 0.035, "flr")
    bar(K, F, "somin_frame", a, b, y + h - 0.06, y + h, 0, 0.036, "fud"); a, b = a + 0.06, b - 0.06; F.quad(mat, a, b, y, y + h - 0.06, 0.012); s = b - 0.24 if hinge > 0 else a + 0.12; F.quad("somin_slit", s, s + 0.12, y + 1.05, y + 1.90, 0.016)
    for p, q in ((s - 0.02, s), (s + 0.12, s + 0.14)): bar(K, F, "somin_frame", p, q, y + 1.03, y + 1.92, 0.012, 0.022, "flr")
    bar(K, F, mat, a + 0.12, b - 0.12, y + 0.18, y + 0.86, 0.012, 0.020, "fudlr"); l = b - 0.07 if hinge > 0 else a + 0.07; m = (a + b) / 2
    bar(K, F, "somin_steel", min(l, l - 0.11 * hinge), max(l, l - 0.11 * hinge), y + 0.98, y + 1.0, 0.012, 0.06, "fudlr"); bar(K, F, "somin_steel", m - 0.05, m + 0.05, y + h + 0.06, y + h + 0.17, 0, 0.012, "fudlr")


def cassette(K, x, z, y):
    """Air conditioner in the ceiling: white frame, grille in the middle, a dark slot at each side."""
    K.box("somin_white", x - 0.48, x + 0.48, y - 0.035, y, z - 0.48, z + 0.48, "Y"); level(K, "somin_grid", x - 0.27, x + 0.27, z - 0.27, z + 0.27, y - 0.037, -1); [level(K, "somin_white", x - 0.27, x + 0.27, z - 0.25 + 0.06 * i, z - 0.225 + 0.06 * i, y - 0.040, -1) for i in range(9)]
    for s in (-1, 1): level(K, "somin_black", x - 0.28, x + 0.28, *sorted((z + s * 0.36, z + s * 0.41)), y - 0.037, -1); level(K, "somin_black", *sorted((x + s * 0.36, x + s * 0.41)), z - 0.28, z + 0.28, y - 0.037, -1)


def split(K, F, u, y):
    """Long white air conditioner below the ceiling."""
    p = [(0, y), (0.24, y), (0.24, y - 0.10), (0.10, y - 0.24), (0, y - 0.24)]
    for (d0, v0), (d1, v1) in zip(p[1:], p[2:]): K.poly("somin_white", [F.p(u - 0.62, v0, d0), F.p(u + 0.62, v0, d0), F.p(u + 0.62, v1, d1), F.p(u - 0.62, v1, d1)], (F.n[0] * (v0 - v1 + 0.01), -abs(d1 - d0), F.n[1] * (v0 - v1 + 0.01)))
    for s in (-1, 1): K.poly("somin_white", [F.p(u + s * 0.62, v, d) for d, v in p], (F.u[0] * s, 0, F.u[1] * s))
    K.poly("somin_black", [F.p(u - 0.42, y - 0.125, 0.222), F.p(u + 0.42, y - 0.125, 0.222), F.p(u + 0.42, y - 0.205, 0.142), F.p(u - 0.42, y - 0.205, 0.142)], (F.n[0], -1, F.n[1]))


def plant(K, x, z, y, seed):
    """Leafy shrub in a black pot; such shrubs stood beside the corridor in 2019."""
    r = np.random.default_rng(seed); K.cyl("somin_black", (x, z), 0.17, y, y + 0.34, 14, r1=0.23, caps=False); K.poly("somin_soil", [(x + 0.22 * math.cos(t), y + 0.32, z + 0.22 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 15)[:-1]], (0, 1, 0)); col(K, x - 0.25, x + 0.25, y, y + 1.2, z - 0.25, z + 0.25)
    for i in range(9):
        a, h = r.uniform(0, 6.283), r.uniform(0.7, 1.45); t = np.array([x + 0.30 * h * math.cos(a), y + 0.32 + h, z + 0.30 * h * math.sin(a)]); b = np.array([x, y + 0.32, z]); K.tube("somin_soil", b, t, 0.008, 4)
        for k in range(18):
            c = b + (t - b) * r.uniform(0.35, 1.05); q = r.uniform(0, 6.283); l = r.uniform(0.14, 0.24); e = np.array([math.cos(q), r.uniform(-0.5, 0.5), math.sin(q)]); s = np.array([-math.sin(q), 0, math.cos(q)]) * 0.05; m = "somin_leaf2" if r.random() < 0.3 else "somin_leaf"
            for up in (1, -1): o = np.array([0, 0.002 * up, 0]); K.poly(m, [c + o, c + e * l * 0.5 + s + o, c + e * l + o, c + e * l * 0.5 - s + o], (-e[1] * e[0] * up, up, -e[1] * e[2] * up))


# ------------------------------------------------------------------ ground floor
def lobby(K):
    y = F1; K.group = "management_in"; W, E, S = Face(K, (LW, 0, ZS), "X"), Face(K, (LE, 0, CS), "x"), Face(K, (LE, 0, ZS), "z"); D, L = ZS - CS, LE - LW
    level(K, "somin_ceiling", LW, LE, CS, ZS, LOBBY, -1); K.poly("somin_ceiling", [(LW, C1, CS), (LE, C1, CS), (LE, LOBBY, CS), (LW, LOBBY, CS)], (0, 0, 1)); E.quad("somin_wall", 0, D, y, LOBBY)
    wall_with_openings(K, W, "somin_wall", 0, D, y - 0.03, LOBBY, [(ZS - 147.08, ZS - 146.00, y - 0.03, y + 2.12)], 0.17, "somin_taupe"); wall_with_openings(K, S, "somin_wall", 0, L, y - 0.03, LOBBY, [(LE - b, LE - a, y - 0.03, 3.15) for a, b in ((-171.42, -165.47), (-164.55, -158.60))], 0.23, "somin_wall")
    tiles(K); K.group = "management_in_d"          # openings down to the floor start 3 cm below it, so that their sill does not lie in the floor
    # beige door in the west wall, strips of light over the ceiling and down that wall
    a, b = ZS - 147.08, ZS - 146.00; W.quad("somin_beige", a + 0.16, b, y, y + 2.03, -0.165); W.quad("somin_taupe", a, a + 0.16, y, y + 2.12, -0.166); W.quad("somin_taupe", a + 0.16, b, y + 2.03, y + 2.12, -0.166); bar(K, W, "somin_steel", b - 0.18, b - 0.07, y + 0.98, y + 1.0, -0.165, -0.11, "fudlr")
    for v0, v1 in ((0.15, 0.95), (1.10, 1.90)): bar(K, W, "somin_beige", a + 0.32, b - 0.14, y + v0, y + v1, -0.165, -0.158, "fudlr")
    for z, t, down in ((147.42, 0.12, True), (144.85, 0.15, False), (143.42, 0.13, True)):
        level(K, "management_strip", LW, -160.2, z - t / 2, z + t / 2, LOBBY - 0.004, -1); [level(K, "somin_white", LW, -160.2, *sorted((z + s * t / 2, z + s * (t / 2 + 0.02))), LOBBY - 0.006, -1) for s in (-1, 1)]
        if down: W.quad("management_strip", ZS - z - t / 2, ZS - z + t / 2, y + 0.10, LOBBY, 0.004)
    for x in (-171.0, -168.6, -166.2, -163.8, -161.4, -159.0): [lamp(K, x, z, LOBBY) for z in (146.96, 145.37, 144.13, 141.2)]
    for x, z in ((-170.2, 146.5), (-162.2, 142.4)): cassette(K, x, z, LOBBY); K.box("somin_white", x - 0.95, x - 0.60, LOBBY - 0.008, LOBBY, z - 0.55, z - 0.10, "Y")
    skirt(K, W, ((0, a), (b, D)), y); skirt(K, E, ((0, D),), y); skirt(K, S, ((0, LE + 158.60), (LE + 164.55, LE + 165.47), (LE + 171.42, L)), y)
    entrance(K, S); plant(K, LW + 0.45, CS + 0.55, y, 3); plant(K, LW + 0.50, CS + 1.35, y, 8); plant(K, LE - 0.45, CS + 0.6, y, 5); walk(K, LW, LE, CS, ZS + 0.75, y); K.group = "COL"
    for q in ((LW - 0.3, LW, y - 0.5, 4, CS, ZS + 0.8), (LE, LE + 0.3, y - 0.5, 4, CS, ZS + 0.8), (LW, DOOR[0], y - 0.5, 4, ZS + 0.05, ZS + 0.78), (DOOR[1], LE, y - 0.5, 4, ZS + 0.05, ZS + 0.78), (*DOOR, 3.0, 4, ZS + 0.05, ZS + 0.78)): K.box("none", *q)
    K.group = "management_in"


def entrance(K, S):
    """Frameless green glass, six panes to an opening; one pair stands open. b_management.py leaves the openings free for it."""
    y, d = F1, -0.23; u = lambda x: LE - x
    for x0, x1 in ((-171.42, -165.47), (-164.55, -158.60)):
        xs = np.linspace(x0, x1, 7)
        for a, b in zip(xs, xs[1:]):
            if DOOR[0] - 0.05 < a and b < DOOR[1] + 0.05: continue
            S.quad("somin_glass", u(b), u(a), y, 3.15, d); K.poly("somin_glass", [S.p(u(a), y, d - 0.012), S.p(u(b), y, d - 0.012), S.p(u(b), 3.15, d - 0.012), S.p(u(a), 3.15, d - 0.012)], (0, 0, 1))
        for i, x in enumerate(xs): t = 0.012 if i in (0, 6) else 0.006; bar(K, S, "somin_line", u(x) - t, u(x) + t, y, 3.15, d - 0.016, d + 0.004, "fb")
        bar(K, S, "somin_line", u(x1), u(x0), 3.13, 3.15, d - 0.02, d + 0.006, "fbd")
    for x, s in ((DOOR[0], 1), (DOOR[1], -1)):           # the open leaves, turned inwards
        for n in (1, -1): K.poly("somin_glass", [(x + 0.006 * n, y + 0.02, ZS - 0.72), (x + 0.006 * n, y + 0.02, ZS + 0.23), (x + 0.006 * n, 3.12, ZS + 0.23), (x + 0.006 * n, 3.12, ZS - 0.72)], (n, 0, 0))
        K.tube("somin_steel", (x + 0.05 * s, y + 0.8, ZS - 0.62), (x + 0.05 * s, y + 1.6, ZS - 0.62), 0.014, 8); col(K, x - 0.03, x + 0.03, y, y + 2.2, ZS - 0.72, ZS + 0.23)


def tiles(K):
    """Rows of 60 cm tiles between rows of 30 cm planks, laid at 45 degrees, the grain of the one against the other. Measured in the picture."""
    room = box(LW, CS, LE, ZS + 0.23); c = math.sqrt(0.5); o = np.array([-168.60, 145.50]); a, b = np.array([-c, -c]), np.array([-c, c]); r = np.random.default_rng(4); level(K, "somin_joint", LW, LE, CS, ZS + 0.23, F1); g = 0.0015
    for j in range(-16, 17):
        for i in range(-24, 25):
            for v0, v1, turn in ((0.9 * j, 0.9 * j + 0.3, False), (0.9 * j + 0.3, 0.9 * j + 0.9, True)):
                p = Polygon([tuple(o + a * s + b * t) for s, t in ((0.6 * i + g, v0 + g), (0.6 * i + 0.6 - g, v0 + g), (0.6 * i + 0.6 - g, v1 - g), (0.6 * i + g, v1 - g))]).intersection(room)
                if p.is_empty or p.area < 1e-4: continue
                m, uv = UVS[f"plank{r.integers(12)}"]; (u0, w0), (u1, w1) = uv[0], uv[2]; pts, co = [], []
                for x, z in list(p.exterior.coords)[:-1]:
                    d = np.array([x, z]) - o; s, t = (d @ a) / 0.6 - i, (d @ b - v0) / (v1 - v0); s, t = (t, s) if turn else (s, t); pts.append((x, F1 + 0.003, z)); co.append((u0 + (u1 - u0) * min(1, max(0, s)), w0 + (w1 - w0) * min(1, max(0, t))))
                K.poly(m, pts, (0, 1, 0), co)


# doors as metres east of EYE, with the side of the hinge; those east of the lobby are in the picture, those west of it an estimate in the same rhythm
NORTH = ((5.32, 6.20, 1), (13.70, 14.49, 1), (19.15, 20.15, -1), (20.51, 21.46, 1)); SOUTH = ((5.25, 6.08, 1), (6.60, 7.44, -1), (11.87, 12.72, 1), (13.12, 13.95, -1), (18.40, 19.32, 1), (19.81, 20.70, -1))
NORTH_W = ((-44.0, -43.1, 1), (-42.6, -41.7, -1), (-37.0, -36.1, 1), (-35.6, -34.7, -1), (-30.0, -29.1, 1), (-28.6, -27.7, -1), (-17.6, -16.7, 1)); SOUTH_W = ((-44.0, -43.1, -1), (-37.0, -36.1, 1), (-35.6, -34.7, -1), (-24.6, -23.7, 1), (-20.9, -20.0, -1))


def corridor(K, x0, x1, y, top, north, south, open_=()):
    """White corridor between x0 and x1 with the recess of the lifts. `open_` is a stretch of the southern side without a wall (the lobby)."""
    K.group = "management_in"; N, S = Face(K, (x0, 0, CN), "Z"), Face(K, (x1, 0, CS), "z"); a, b, zl = LIFT; d = CN - zl; u, w = (lambda x: x - x0), (lambda x: x1 - x)
    for q in ((x0, x1, CN, CS), (a, b, zl, CN)): level(K, "somin_floor", *q, y + 0.002); level(K, "somin_ceiling", *q, top, -1); walk(K, *q, y)
    solid = [(0, w(open_[1])), (w(open_[0]), x1 - x0)] if open_ else [(0, x1 - x0)]; N.quad("somin_wall", 0, u(a), y, top); N.quad("somin_wall", u(b), u(x1), y, top); [S.quad("somin_wall", p, q, y, top) for p, q in solid]
    W, E, B = Face(K, (a, 0, CN), "X"), Face(K, (b, 0, zl), "x"), Face(K, (a, 0, zl), "Z"); W.quad("somin_wall", 0, d, y, top); E.quad("somin_wall", 0, d, y, top); B.quad("somin_wall", 0, b - a, y, top)
    p = u(EYE + 6.76); N.box("somin_wall", p, u(a), y, top, 0, 0.125, "yYz"); K.group = "management_in_d"          # shallow pier beside the recess
    dn, ds = [(u(EYE + s), u(EYE + e), h) for s, e, h in north], [(w(EYE + e), w(EYE + s), h) for s, e, h in south]

    def gaps(spans, doors):
        for s, e, _ in doors: spans = [q for m, n in spans for q in (((m, s), (e, n)) if m <= s and e <= n else ((m, n),))]
        return spans
    for F, doors, spans in ((N, dn, [(0, p), (u(b), u(x1))]), (S, ds, solid)): [door(K, F, s, e, y, h) for s, e, h in doors]; skirt(K, F, gaps(spans, doors), y)
    skirt(K, Face(K, (x0, 0, CN + 0.125), "Z"), ((p, u(a)),), y); skirt(K, W, ((0, d),), y); skirt(K, E, ((0, d),), y); lifts(K, B, b - a, y)
    for i in range(5): z = CN + 0.29 + 0.6 * i; level(K, "somin_joint", x0, x1, z - 0.0015, z + 0.0015, y + 0.004)
    for x in np.arange(EYE + 0.6 * math.ceil((x0 - EYE) / 0.6), x1, 0.6): level(K, "somin_joint", x - 0.0015, x + 0.0015, CN, CS, y + 0.0045)
    x = EYE + 3.69 - 2.4 * math.floor((EYE + 3.69 - x0 - 0.5) / 2.4)
    while x < x1 - 0.4:
        if open_ and open_[0] < x < open_[1]: lamp(K, x, HZ, top); lamp(K, x + 1.2, HZ, top)
        else: panel(K, x, HZ, top); K.cyl("somin_steel", (x + 1.0, HZ), 0.025, top - 0.05, top, 8)
        x += 2.4
    cassette(K, (a + b) / 2, (zl + CN) / 2 + 0.3, top); shot_of(N, "loiter", u(EYE + 3.85), u(EYE + 4.11), y + 1.40, y + 1.73, 0.006)
    E.box("somin_sign", d - 0.62, d - 0.30, y + 1.42, y + 1.88, 0, 0.012, ""); bar(K, S, "somin_red", w(EYE + 9.0), w(EYE + 9.0) + 0.13, y + 1.45, y + 1.62, 0, 0.05, "fudlr")
    if x1 > EYE + 16: bar(K, N, "somin_black", u(EYE + 14.95), u(EYE + 15.77), y + 1.15, y + 1.75, 0, 0.04, "fudlr")
    K.group = "COL"
    for q in ((x0, a, CN - 0.3, CN), (EYE + 6.76, a, CN, CN + 0.125), (b, x1, CN - 0.3, CN), (a - 0.3, a, zl, CN), (b, b + 0.3, zl, CN), (a, b, zl - 0.3, zl), (x0 - 0.3, x0, CN, CS), *([(x1, x1 + 0.3, CN, CS)] if y < F5 else []), *([(x0, open_[0], CS, CS + 0.3), (open_[1], x1, CS, CS + 0.3)] if open_ else [(x0, x1, CS, CS + 0.3)])): K.box("none", q[0], q[1], y - 0.5, y + 3, q[2], q[3])
    K.group = "management_in"


def lifts(K, F, L, y):
    """Two lifts in steel frames, call buttons between them; the floor display stays dark."""
    for m in (L / 2 - 1.14, L / 2 + 1.14):
        for a, b in ((m - 0.56, m - 0.42), (m + 0.42, m + 0.56)): bar(K, F, "somin_steel", a, b, y, y + 2.42, 0, 0.03, "flr")
        bar(K, F, "somin_steel", m - 0.42, m + 0.42, y + 2.10, y + 2.42, 0, 0.03, "fud"); F.quad("somin_lift", m - 0.42, m - 0.002, y, y + 2.10, 0.004); F.quad("somin_lift", m + 0.002, m + 0.42, y, y + 2.10, 0.004); F.quad("somin_black", m - 0.002, m + 0.002, y, y + 2.10, 0.005); bar(K, F, "somin_black", m - 0.17, m + 0.17, y + 2.20, y + 2.29, 0.03, 0.036, "fudlr")
        s = 0.72 if m < L / 2 else -0.72; bar(K, F, "somin_grid", m + s - 0.05, m + s + 0.05, y + 1.85, y + 2.08, 0, 0.02, "fudlr")
    bar(K, F, "somin_door", L / 2 - 0.05, L / 2 + 0.05, y + 0.95, y + 1.18, 0, 0.012, "fudlr"); [F.quad("somin_steel", L / 2 - 0.02, L / 2 + 0.02, y + v, y + v + 0.04, 0.014) for v in (1.01, 1.08)]; skirt(K, F, ((0, L / 2 - 1.70), (L / 2 - 0.58, L / 2 + 0.58), (L / 2 + 1.70, L)), y)


def ends(K):
    """Both ends of the ground floor: the glass doors outside, seen from the corridor; in the west the pale leaves stand open."""
    K.group = "management_in"; y, m, r = F1, 137.83, EYE + 25.7
    for z0, z1, n in ((CN, m - 0.98, 1), (m + 0.98, CS, -1)):          # the last two metres in the east are narrower, 1.96 m
        q = z1 if n > 0 else z0; K.poly("somin_wall", [(r, y, z0), (r, y, z1), (r, C1, z1), (r, C1, z0)], (-1, 0, 0)); K.poly("somin_wall", [(r, y, q), (XE, y, q), (XE, C1, q), (r, C1, q)], (0, 0, n)); col(K, r, XE, y - 0.2, y + 3, z0, z1)
    E, W = Face(K, (XE, 0, CN), "x"), Face(K, (XW, 0, CS), "X"); L = CS - CN; doors = ((E, 137.08 - CN, 138.58 - CN, 2.45, 2), (W, 0.30, 2.68, 2.75, 4))
    for F, a, b, t, _ in doors: wall_with_openings(K, F, "somin_wall", 0, L, y - 0.03, C1, [(a, b, y - 0.03, t)], 0.09, "somin_white")
    K.group = "management_in_d"; [K.box("somin_beige", XW + 0.02, XW + 1.12, y + 0.01, 2.72, z, z + 0.04, "y") for z in (CN + 0.26, CS - 0.30)]
    for F, a, b, t, n in doors:
        for i in range(n + 1): c = a + (b - a) * i / n; bar(K, F, "somin_white", c - 0.03, c + 0.03, y, t, -0.09, -0.04, "flr")
        bar(K, F, "somin_white", a, b, 2.17, 2.23, -0.09, -0.045, "fud")


# ------------------------------------------------------------------ hall on the fifth floor
def hall(K):
    y, t = F5, H5; K.group = "management_in"; W, E, S, N = Face(K, (HW, 0, HS), "X"), Face(K, (HE, 0, HN), "x"), Face(K, (HE, 0, HS), "z"), Face(K, (HW, 0, HN), "Z"); D, L, m = HS - HN, HE - HW, HS - HZ; fronts = ((S, lambda x: HE - x), (N, lambda x: x - HW))
    level(K, "somin_carpet", HW, HE, HN, HS, y); level(K, "somin_tile", HW, HE, HN, HS, t, -1); walk(K, HW - 0.2, HE, HN, HS, y); wall_with_openings(K, W, "somin_hall", 0, D, y - 0.03, t, [(m - 0.86, m + 0.86, y - 0.03, y + 2.04)], 0.09, "somin_frame"); E.quad("somin_hall", 0, D, y, t)
    for F, u in fronts: wall_with_openings(K, F, "somin_hall", 0, L, y, t, [(*sorted((u(a), u(b))), 15.38, 16.75) for a, b in BAYS], 0.05, "somin_white"); c = u(HC); F.box("somin_hall", c - 0.32, c + 0.32, y, t, 0, 0.16, "yYZ" if F is S else "yYz")
    r = 0.305
    for z in (HZ - 3.36, HZ + 3.36):                    # the row of columns, and flat piers in line with it on the long walls
        K.box("somin_hall", HC - r, HC + r, y, t, z - r, z + r, "yY"); K.box("somin_brown", HC - r - 0.012, HC + r + 0.012, y, y + 0.20, z - r - 0.012, z + r + 0.012, "y"); col(K, HC - r, HC + r, y, t, z - r, z + r)
        K.box("somin_hall", HW, HW + 0.16, y, t, z - 0.36, z + 0.36, "yYx"); K.box("somin_hall", HE - 0.16, HE, y, t, z - 0.36, z + 0.36, "yYX")
    for x, sx in ((HW, 1), (HE, -1)):
        for z, sz in ((HN, 1), (HS, -1)): K.box("somin_hall", *sorted((x, x + sx * 0.42)), y, t, *sorted((z, z + sz * 0.30)), "yY")
    K.group = "management_in_d"
    for F, u in fronts:                    # white windows, four panes by three
        for a, b in BAYS:
            a, b = sorted((u(a), u(b))); bar(K, F, "somin_white", a - 0.05, b + 0.05, 15.34, 15.38, 0, 0.05, "fudlr")
            for i in range(5): c = a + (b - a) * i / 4; bar(K, F, "somin_white", c - 0.035, c + 0.035, 15.38, 16.75, -0.10, -0.02, "flr")
            for i in range(4): c = 15.38 + 1.37 * i / 3; bar(K, F, "somin_white", a, b, c - 0.03, c + 0.03, -0.10, -0.025, "fud")
    for x in np.arange(HC + 0.3 - 0.6 * 11, HE, 0.6): level(K, "somin_grid", x - 0.012, x + 0.012, HN, HS, t - 0.004, -1)
    for z in np.arange(HZ + 0.3 - 0.6 * 18, HS, 0.6): level(K, "somin_grid", HW, HE, z - 0.012, z + 0.012, t - 0.005, -1)
    for i in range(-3, 4): [panel(K, HC + 1.8 * i, HZ + z, t) for z in (-8.4, -6.6, -4.8, -1.8, 0, 1.8, 4.8, 6.6, 8.4)]
    for i in (-2.5, -0.5, 1.5, 3.2): [K.cyl("somin_steel", (HC + 1.8 * i, HZ + z), 0.03, t - 0.06, t, 8) for z in (-7.5, -3.6, 0.9, 5.7)]
    for z in (-8.6, -5.2, -1.9, 1.9, 5.2, 8.6): split(K, W, m - z, t - 0.05); split(K, E, D - m + z, t - 0.05)
    for s in (-1, 1):          # grey double door to the corridor; both leaves stand open against the wall, so that one can walk through
        a, b = sorted((m + s * 0.86, m + s * 1.68)); bar(K, W, "somin_door", a, b, y + 0.01, y + 2.03, 0.03, 0.07, "fudlr"); c = b - 0.24 if s > 0 else a + 0.12; W.quad("somin_slit", c, c + 0.12, y + 1.05, y + 1.90, 0.072); c = b - 0.09 if s > 0 else a + 0.09
        bar(K, W, "somin_steel", c - 0.05, c + 0.05, y + 0.98, y + 1.0, 0.07, 0.12, "fudlr"); bar(K, W, "somin_frame", *sorted((m + s * 0.86, m + s * 0.92)), y, y + 2.10, 0, 0.035, "flr")
    bar(K, W, "somin_frame", m - 0.92, m + 0.92, y + 2.04, y + 2.10, 0, 0.036, "fud")
    for F, spans in ((W, ((0, m - 0.86), (m + 0.86, D))), (E, ((0, D),)), (S, ((0, L),)), (N, ((0, L),))): skirt(K, F, spans, y, 0.20, "somin_brown")
    # the low black stage before the east wall, in the pictures of November and December 2026, with its screen, lectern and loudspeakers
    a, b, c, d, h = -132.46, HE - 0.55, HZ - 3.5, HZ + 3.5, y + 0.30; K.box("somin_black", a, b, y, h, c, d, "y"); walk(K, a, b, c, d, h); K.group = "COL"; K.poly("none", [(a - 0.55, y, c), (a, h, c), (a, h, d), (a - 0.55, y, d)], (0, 1, 0)); K.group = "management_in_d"
    x = HE - 1.15; K.box("somin_black", x, x + 0.10, h, h + 2.05, HZ - 1.72, HZ + 1.72, "y"); K.poly("somin_screen", [(x - 0.004, h + 0.03, HZ - 1.70), (x - 0.004, h + 0.03, HZ + 1.70), (x - 0.004, h + 2.02, HZ + 1.70), (x - 0.004, h + 2.02, HZ - 1.70)], (-1, 0, 0)); col(K, x, x + 0.1, h, h + 2, HZ - 1.72, HZ + 1.72)
    lectern(K, -131.7, HZ + 2.75, h); [speaker(K, -132.3, z, y) for z in (HZ - 4.4, HZ + 4.4)]; [table(K, *q, y) for q in TABLES]; [chair(K, *q, y) for q in CHAIRS]; K.group = "COL"
    for q in ((HW - 0.3, HW, HN, HZ - 0.86), (HW - 0.3, HW, HZ + 0.86, HS), (HE, HE + 0.3, HN, HS), (HW, HE, HN - 0.3, HN), (HW, HE, HS, HS + 0.3)): K.box("none", q[0], q[1], y - 0.3, t, q[2], q[3])
    K.group = "management_in"


TABLES = ((-140.6, 129.4), (-138.4, 129.4))
CHAIRS = [(x, HZ + s * (0.62 + 0.62 * i), 90.0) for x in (-134.3, -135.35, -137.95, -139.0, -140.05) for s in (-1, 1) for i in range(9) if i != 4]          # rows that look at the stage, a gap in line with the columns
CHAIRS += [(x + o, z + s * 0.72, 0.0 if s < 0 else 180.0) for x, z in TABLES for o in (-0.5, 0.5) for s in (-1, 1)]


BACK = ((-0.235, 0.20, 0.60, 0.64), (-0.245, -0.02, 0.62, 0.665), (-0.20, -0.20, 0.68, 0.76), (-0.08, -0.275, 0.735, 0.835), (0.08, -0.275, 0.735, 0.835), (0.20, -0.20, 0.68, 0.76), (0.245, -0.02, 0.62, 0.665), (0.235, 0.20, 0.60, 0.64))          # arms and back in one curve: x, z, lower and upper edge


def chair(K, x, z, deg, y):
    """White stacking chair of plastic: the arms run round into the back, straps below it; front towards +z before it is turned."""
    m = "somin_chair"

    def both(p, n):          # the two sides lie 8 mm apart, otherwise they shade each other
        e = np.array(n, float); e /= np.linalg.norm(e); K.poly(m, [tuple(np.array(q) + e * 0.004) for q in p], tuple(e)); K.poly(m, [tuple(np.array(q) - e * 0.004) for q in p], tuple(-e))
    with K.transform(turned(x, z, deg)):
        K.box(m, -0.21, 0.21, y + 0.41, y + 0.44, -0.20, 0.22, "")
        for (a, c, l0, h0), (b, d, l1, h1) in zip(BACK, BACK[1:]): both([(a, y + l0, c), (b, y + l1, d), (b, y + h1, d), (a, y + h0, c)], (d - c, 0, a - b))
        for u in (-0.17, -0.085, 0.0, 0.085, 0.17): w = -0.275 + 1.9 * max(0, abs(u) - 0.08) * abs(u); both([(u - 0.022, y + 0.43, -0.195), (u + 0.022, y + 0.43, -0.195), (u + 0.022, y + 0.74 - 0.4 * abs(u) * abs(u) / 0.17, w), (u - 0.022, y + 0.74 - 0.4 * abs(u) * abs(u) / 0.17, w)], (0, 0, 1))
        for s in (-1, 1):
            for c, e, h in ((0.21, 0.19, 0.62), (-0.26, -0.17, 0.66)): both([(s * 0.25, y, c - 0.03), (s * 0.25, y, c + 0.03), (s * 0.235, y + h, e + 0.035), (s * 0.235, y + h, e - 0.035)], (1, 0, 0)); both([(s * 0.25, y, c), (s * 0.20, y, c), (s * 0.18, y + h - 0.2, e), (s * 0.235, y + h - 0.2, e)], (0, 0, 1))
        col(K, -0.23, 0.23, y, y + 0.8, -0.27, 0.22)


def table(K, x, z, y):
    """White folding table of 1.80 m on dark legs."""
    K.box("somin_chair", x - 0.90, x + 0.90, y + 0.70, y + 0.745, z - 0.37, z + 0.37, ""); col(K, x - 0.9, x + 0.9, y, y + 0.75, z - 0.37, z + 0.37)
    for s in (x - 0.7, x + 0.7): [K.box("somin_black", s - 0.015, s + 0.015, y + 0.03, y + 0.70, z + o - 0.015, z + o + 0.015, "yY") for o in (-0.265, 0.265)]; K.box("somin_black", s - 0.018, s + 0.018, y, y + 0.03, z - 0.32, z + 0.32, "y")


def lectern(K, x, z, y): K.box("somin_wood", x - 0.20, x + 0.20, y, y + 1.02, z - 0.27, z + 0.27, "y"); K.box("somin_wood", x - 0.26, x + 0.26, y + 1.02, y + 1.06, z - 0.33, z + 0.33, ""); col(K, x - 0.25, x + 0.25, y, y + 1.1, z - 0.3, z + 0.3)


def speaker(K, x, z, y):
    """Black loudspeaker on a tripod."""
    K.box("somin_black", x - 0.17, x + 0.17, y + 1.55, y + 2.20, z - 0.19, z + 0.19, ""); K.tube("somin_black", (x, y + 0.35, z), (x, y + 1.55, z), 0.018, 6); [K.tube("somin_black", (x, y + 0.62, z), (x + 0.45 * math.cos(a), y + 0.02, z + 0.45 * math.sin(a)), 0.012, 5) for a in (0.5, 2.6, 4.7)]; col(K, x - 0.3, x + 0.3, y, y + 2.2, z - 0.3, z + 0.3)


# places in campus metres, heights from the road: add site_plan.ground and the building's own lift
STOPS = dict(
    management_in=dict(at=(-163.4, 143.6, F1), camera=(-165.25, 144.87, F1 + 1.55), target=(-171.7, 143.5, F1 + 1.0)),
    management_corridor=dict(at=(-155.6, HZ, F1), camera=(EYE, HZ, F1 + 1.45), target=(-140.0, HZ, F1 + 1.2)),
    management_hall=dict(at=(-140.9, 146.6, F5), camera=(-134.2, 146.9, F5 + 1.6), target=(-139.0, 137.0, F5 + 1.2)))
SEATS = [(x, z, math.radians(q), F5) for x, z, q in CHAIRS]
INSIDE = [(-160.2, 145.6, 2.6, F1), (-169.6, 141.3, 0.5, F1), (-152.6, 138.6, -math.pi / 2, F1), (-145.7, 135.0, math.pi, F1), (-181.0, 137.4, math.pi / 2, F1), (-141.9, 130.9, 0.4, F5), (-130.6, HZ + 1.9, -math.pi / 2, F5 + 0.30)]
ROOMS = (dict(min=(XW, F1, LIFT[2]), max=(XE, LOBBY, ZS)), dict(min=(EYE, F5, HN), max=(HE, H5, HS)))


def shut(K):
    """What visitors cannot enter on the ground floor: everything beside lobby, corridor and recess."""
    g, K.group = K.group, "COL"; a, b, zl = LIFT; X0, X1, Z0, Z1 = -203.9, -129.4, 127.1, 148.83
    for q in ((X0, a - 0.3, Z0, CN - 0.3), (b + 0.3, X1, Z0, CN - 0.3), (a - 0.3, b + 0.3, Z0, zl - 0.3), (X0, LW - 0.3, CS + 0.3, Z1), (LE + 0.3, X1, CS + 0.3, Z1), (X0, XW - 0.18, CN - 0.3, CS + 0.3), (XE, X1, CN - 0.3, CS + 0.3)): K.box("none", q[0], q[1], 0, 6, q[2], q[3])
    K.group = g


def rooms(K):
    """Everything inside; called by b_management.build within its own lift to the campus."""
    pictures(); owner = K.group; lobby(K); corridor(K, XW, XE, F1, C1, NORTH_W + NORTH, SOUTH_W + SOUTH, (LW, LE)); ends(K)
    x1, m = HW - 0.17, (CS - CN) / 2; corridor(K, EYE, x1, F5, C5, NORTH[:1], SOUTH[:3])
    F, R = Face(K, (EYE, 0, CS), "X"), Face(K, (x1, 0, CN), "x"); K.group = "management_in"; F.quad("somin_wall", 0, 2 * m, F5, C5); o = HZ - CN; wall_with_openings(K, R, "somin_wall", 0, 2 * m, F5 - 0.03, C5, [(o - 0.86, o + 0.86, F5 - 0.03, F5 + 2.04)], 0.09, "somin_frame"); level(K, "somin_floor", x1, HW, HZ - 0.86, HZ + 0.86, F5 + 0.002)
    K.group = "management_in_d"; [door(K, F, *sorted((m, m + s * 0.86)), F5, -s) for s in (-1, 1)]; [skirt(K, G, ((0, c - 0.86), (c + 0.86, 2 * m)), F5) for G, c in ((F, m), (R, o))]; [bar(K, R, "somin_frame", *q, 0, 0.035, "flrud") for q in ((o - 0.92, o - 0.86, F5, F5 + 2.10), (o + 0.86, o + 0.92, F5, F5 + 2.10), (o - 0.86, o + 0.86, F5 + 2.04, F5 + 2.10))]
    hall(K); shut(K); K.group = owner
