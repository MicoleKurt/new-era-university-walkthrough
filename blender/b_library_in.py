"""Inside of the NEU Library: the white hall behind the canopy, two storeys high, with its book walls, galleries and split stair.

Measured in the university's picture of 2025 (webp_abtph3), whose camera was solved inside the outline of b_library.py (24 points, 1.9 px). Without
being forced the gallery edge meets the blue ledge outside, the book walls fill one bay between the columns, and the blinds cover the upper
window of the east side. Air conditioners, tables, chairs, sofas and pots follow a news report on the opening of 2019, the rooms behind glass a
picture of 2023. Where the furniture stands is an estimate, like everything west of x 108 and the galleries beyond their edge.

Heights count as in b_library.py, from the pavement at the north-west corner. STOPS, SEATS and INSIDE give places in campus metres.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import look
from b_professional import bar
from b_unlad_in import UVS, sheet, shot_of
from kit import Face
from parts import col, turned, wall_with_openings

for n, f, c, o in (
    ("libin_wall", "plastic", "#f3f3f1", dict(dirt=0.02, rough=(0.55, 0.70))), ("libin_white", "plastic", "#eeece6", dict(dirt=0.06)), ("libin_ceiling", "plastic", "#f3f4f4", dict(dirt=0.02, rough=(0.70, 0.85))), ("libin_cream", "plastic", "#ebe2cf", dict(dirt=0.02, rough=(0.70, 0.85))),
    ("libin_floor", "plastic", "#eeeeed", dict(dirt=0.05, rough=(0.06, 0.14))), ("libin_joint", "plastic", "#b9b8b3", {}), ("libin_floor2", "plastic", "#cfcabf", dict(dirt=0.15)), ("libin_step", "plastic", "#e4e2dc", dict(dirt=0.12)), ("libin_skirt", "plastic", "#4a4640", dict(dirt=0.1)),
    ("libin_frost", "plastic", "#bccbc9", dict(dirt=0.05, rough=(0.15, 0.25))), ("libin_edge", "plastic", "#5f8580", {}), ("libin_steel", "steel", "#c3c6c7", {}), ("libin_glass", "clear", "#dfeae8", {}), ("libin_frame", "metal", "#c9cccd", {}), ("libin_back", "plastic", "#cfc6b4", dict(dirt=0.1)),
    ("libin_olive", "smooth", "#8a7a34", dict(dirt=0.1, streak=0.0)), ("libin_dark", "metal", "#26272a", {}), ("libin_leather", "plastic", "#1b1c1f", dict(dirt=0.1)), ("libin_sofa", "fabric", "#8d8b86", dict(dirt=0.1, streak=0.0)),
    ("libin_blue", "plastic", "#1f3f7c", dict(rough=(0.1, 0.25))), ("libin_terra", "plastic", "#a5492c", dict(rough=(0.1, 0.25))), ("libin_soil", "soil", "#5a4636", {}), ("libin_leaf", "plastic", "#4b7a34", {}), ("libin_flower", "plastic", "#e3b92c", {}), ("libin_screen", "glass", "#0b0d10", {}),
    ("library_glow", "light", "#ffe0a2", dict(power=1.9)), ("library_spot", "light", "#f3f7ff", dict(power=85.0)), ("library_panel", "light", "#f3f7ff", dict(power=26.0)),
): look.define(n, f, c, **o)

F0, SLAB, UP, TOP = 1.42, 5.05, 5.50, 8.95                      # ground floor, underside and top of the galleries, ceiling
XA, XB, ZA, ZB, ZC = 84.96, 123.66, 37.86, 68.44, 53.15          # inner faces of the outer walls, axis of the hall
EDGE, FRONT = 4.87, 6.35                                         # edge of the galleries and glass fronts of the rooms, both from the axis
COLUMNS = (92.4, 100.3, 108.1)                                   # on the lines of the columns outside
BOOKS, PITCH, LOW = (108.56, 109.70, 112.41, 115.12, 116.27), 0.395, 3.65      # uprights of the book walls, shelf spacing, lowest book shelf
LAND, X_LAND, HALF = 3.55, 121.85, 1.85                          # landing of the stair: height, front edge, half width
DOOR = (54.89, 56.78)                                            # the open pair of the entrance doors, see b_library.entrance


# ------------------------------------------------------------------ pictures
def spines(w, h, seed):
    """One shelf board of equal volumes: long runs of one colour, as in both pictures, now and then a gap."""
    r = np.random.default_rng(seed); im = Image.new("RGB", (w, h), "#b9ad98"); d = ImageDraw.Draw(im); tone = ("#3a2523", "#452a24", "#33211f", "#4f3329", "#5b3a2c", "#232c52", "#2b3867", "#1e2747", "#33518f", "#3f1c24", "#5a2329", "#2a282c", "#39305c", "#5f8fae", "#8fb0c4", "#c9c4b6", "#2f4a48"); x = 0
    for y in range(h): k = 0.45 + 0.55 * min(1, y / (h * 0.42)); d.line([(0, y), (w, y)], fill=tuple(int(v * k) for v in (190, 178, 154)))      # shade under the board above
    while x < w:
        run = int(r.uniform(0.10, 0.42) * w); c = np.array(Image.new("RGB", (1, 1), tone[r.integers(len(tone))]).getpixel((0, 0)), float); t = int(r.uniform(5, 13)); top = int(h * r.uniform(0.10, 0.34)); label = r.random(); e = min(w, x + run)
        if r.random() < 0.10: x += run // 3 + 1; continue
        while x < e:
            q = c * r.uniform(0.86, 1.10); d.rectangle([x, top + int(r.integers(0, 3)), min(x + t, w) - 1, h], fill=tuple(int(min(255, v)) for v in q)); d.line([(x, top + 2), (x, h)], fill=tuple(int(v * 0.55) for v in c))
            if label < 0.45: a = int(h * (0.50 if label < 0.2 else 0.66)); d.rectangle([x + 1, a, x + t - 2, a + int(h * (0.16 if label < 0.2 else 0.05))], fill="#e6dfca" if label < 0.2 else "#caa858")
            x += t
    return im.filter(ImageFilter.GaussianBlur(0.5))


def blind():
    """Roller blind of alternating open and closed bands."""
    im = Image.new("RGB", (64, 512)); d = ImageDraw.Draw(im); n = 14
    for i in range(n): a, b = 512 * i / n, 512 * (i + 1) / n; d.rectangle([0, a, 64, a + (b - a) * 0.55], fill="#b9b1a3"); d.rectangle([0, a + (b - a) * 0.55, 64, b], fill="#e3dccd")
    return im.filter(ImageFilter.GaussianBlur(2))


def journals(seed):
    """Magazines on a sloping board. No title can be read in the picture, so none is written."""
    r = np.random.default_rng(seed); im = Image.new("RGB", (512, 80), "#e4e1d9"); d = ImageDraw.Draw(im); x = 8
    while x < 470:
        w = int(r.integers(34, 50)); c = ("#2f62a5", "#b23440", "#e6e3da", "#3a4a63", "#7a4f91", "#c9d6e0", "#d0803c", "#2c6f72")[r.integers(8)]; d.rectangle([x, 8, x + w, 78], fill=c); d.rectangle([x + 4, 34, x + w - 4, 66], fill=("#c9c3b4", "#6f87a0", "#d8cdb0")[r.integers(3)]); d.rectangle([x + 4, 14, x + w - 8, 22], fill="#efece4"); x += w + int(r.integers(5, 26))
    return im.filter(ImageFilter.GaussianBlur(0.8))


def pictures(): sheet("libin_sheet", {**{f"wide{i}": spines(560, 78, 100 + i) for i in range(20)}, **{f"slim{i}": spines(220, 78, 200 + i) for i in range(12)}, **{f"mag{i}": journals(300 + i) for i in range(4)}, "blind": blind()}, 2048, 0.55)


# ------------------------------------------------------------------ helpers
def level(K, mat, x0, x1, z0, z1, y, up=1): K.poly(mat, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], (0, up, 0))


def walk(K, pts):
    """Invisible surface to walk on."""
    g, K.group = K.group, "COL"; K.poly("none", pts, (0, 1, 0)); K.group = g


def lamp(K, x, z, y=TOP, r=0.085, mat="library_spot"): K.poly(mat, [(x + r * math.cos(t), y - 0.012, z + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 11)[:-1]], (0, -1, 0))


def rail_glass(K, a, b, posts=1.45):
    """Frosted glass between two points (x, y, z) at floor level, with a steel hand rail and slim posts."""
    a, b = np.array(a, float), np.array(b, float); g = K.group; K.group = "library_in_d"; d = b - a; L = math.hypot(d[0], d[2]); n = (d[2] / L, 0, -d[0] / L); q = lambda t, h, o=0.0: tuple(a + d * t + np.array([n[0] * o, h, n[2] * o]))
    for s in (1, -1): K.poly("libin_frost", [q(0, 0.09, 0.006 * s), q(1, 0.09, 0.006 * s), q(1, 0.90, 0.006 * s), q(0, 0.90, 0.006 * s)], tuple(s * v for v in n))
    K.poly("libin_edge", [q(0, 0.90, -0.006), q(1, 0.90, -0.006), q(1, 0.90, 0.006), q(0, 0.90, 0.006)], (0, 1, 0)); K.tube("libin_steel", q(0, 0.98), q(1, 0.98), 0.022, 8); m = max(1, round(L / posts))
    for i in range(m + 1): t = (0.06 / L) if i == 0 else 1 - 0.06 / L if i == m else i / m; K.tube("libin_steel", q(t, -0.02, 0.02), q(t, 0.98, 0.02), 0.014, 6)
    K.group = "COL"
    for s in (1, -1): K.poly("none", [q(0, -0.1), q(1, -0.1), q(1, 1.1), q(0, 1.1)], tuple(s * v for v in n))
    K.group = g


# ------------------------------------------------------------------ shell
def shell(K):
    """Outer walls from inside with the windows of b_library.py, floors, ceiling, blinds."""
    K.group = "library_in"; level(K, "libin_floor", XA, XB, ZA, ZB, F0 + 0.002); level(K, "libin_ceiling", XA, XB, ZA, ZB, TOP, -1); walk(K, [(XA - 0.2, F0, ZA), (XB, F0, ZA), (XB, F0, ZB), (XA - 0.2, F0, ZB)])
    up = (5.75, 7.62); W, E, N, S = Face(K, (XA, 0, ZB), "X"), Face(K, (XB, 0, ZA), "x"), Face(K, (XA, 0, ZA), "Z"), Face(K, (XB, 0, ZB), "z"); L, M = ZB - ZA, XB - XA

    def cut(F, wall, holes): wall_with_openings(K, F, "libin_wall", 0, wall, F0, TOP, holes, 0.07, "libin_white"); window_bars(K, F, holes)
    cut(W, L, [(ZB - b, ZB - a, *v) for a, b, v in ((48.66, 57.64, (F0, 3.68)), (42.6, 47.3, up), (48.68, 57.62, up), (59.0, 63.7, up), (44.6, 47.3, (1.87, 3.68)), (59.0, 61.7, (1.87, 3.68)))])
    cut(E, L, [(a - ZA, b - ZA, *up) for a, b in ((38.3, 47.25), (48.68, 57.62), (59.05, 68.0))])
    bays = ((93.05, 99.65), (100.95, 107.45), (108.75, 115.25), (116.55, 123.25))
    cut(N, M, [(a - XA, b - XA, *up) for a, b in ((87.1, 91.75), *bays)] + [(a - XA, b - XA, 1.87, 3.68) for a, b in ((89.2, 91.75), *bays)])
    cut(S, M, [(XB - b, XB - a, *up) for a, b in ((87.1, 91.75), *bays[:3])] + [(XB - b, XB - a, 2.37, 3.58) for a, b in ((89.2, 91.75), *bays[:3])])
    # end wall of the hall: two piers, a drip edge, a sunk field with five blinds
    for a, b in ((47.61, 48.30), (58.00, 58.69)): K.box("libin_wall", XB - 0.18, XB, UP, TOP, a, b, "yYX")
    K.box("libin_wall", XB - 0.10, XB, 8.38, TOP, 48.30, 58.00, "YXzZ"); K.group = "library_in_d"
    for i in range(5): a = 48.68 + 1.788 * i; shot_of(E, "blind", a - ZA, a - ZA + 1.788, 5.75, 7.62, -0.015); E.box("libin_white", a - ZA + 0.02, a - ZA + 1.768, 7.55, 7.62, -0.03, 0.02, "Y")
    for x in np.arange(XA + 0.8, XB, 0.8): level(K, "libin_joint", x - 0.0015, x + 0.0015, ZC - FRONT, ZC + FRONT, F0 + 0.004)       # joints of the glossy tiles
    for i in range(-7, 8): z = ZC + 0.8 * i; level(K, "libin_joint", XA, 118.5, z - 0.0015, z + 0.0015, F0 + 0.0045)
    K.group = "COL"
    for b in ((XB, XB + 0.4, 0, 10, ZA, ZB), (XA, XB, 0, 10, ZA - 0.4, ZA), (XA, XB, 0, 10, ZB, ZB + 0.4), (XA - 0.4, XA, 0, 10, ZA, DOOR[0]), (XA - 0.4, XA, 0, 10, DOOR[1], ZB), (XA - 0.4, XA, 3.6, 10, *DOOR)): K.box("none", *b)
    K.group = "library_in"


def window_bars(K, F, holes):
    """Pale bars in the windows as seen from the room; the glass itself belongs to the outside."""
    g, K.group = K.group, "library_in_d"
    for a, b, c, d in holes:
        if c < 1.5: continue
        n = max(2, round((b - a) / 1.12))
        for u in np.linspace(a, b, n + 1)[1:-1]: bar(K, F, "libin_frame", u - 0.02, u + 0.02, c, d, -0.066, -0.03, "flr")
        if d > 5: bar(K, F, "libin_frame", a, b, (c + d) / 2 - 0.02, (c + d) / 2 + 0.02, -0.066, -0.032, "fud")
    K.group = g


def ceiling(K):
    """White field with one lamp to a cell between glowing beams: three run along the hall, the cross beams zigzag between them."""
    y, e = TOP - 0.10, 5.10; K.group = "library_in"
    for s in (-1, 1):
        z0, z1 = sorted((ZC + s * e, ZC + s * 7.0)); level(K, "libin_cream", XA, XB, z0, z1, TOP - 0.06, -1)
        for q, n in ((ZC + s * e, -s), (ZC + s * 7.0, s)): K.poly("libin_cream", [(XA, TOP - 0.06, q), (XB, TOP - 0.06, q), (XB, TOP, q), (XA, TOP, q)], (0, 0, n))
    K.group = "library_in_d"

    def beam(p, q, w):
        """Flat beam that shines below; its sides stay pale."""
        d = np.array(q, float) - np.array(p, float); n = np.array([-d[1], d[0]]) / np.linalg.norm(d) * w / 2; c = [np.array(p) - n, np.array(q) - n, np.array(q) + n, np.array(p) + n]
        K.poly("library_glow", [(a, y, b) for a, b in c], (0, -1, 0))
        for i, s in ((0, -1), (2, 1)): a, b = c[i], c[(i + 1) % 4]; K.poly("libin_cream", [(a[0], y, a[1]), (b[0], y, b[1]), (b[0], TOP, b[1]), (a[0], TOP, a[1])], (s * n[0], 0, s * n[1]))
    for o in (-2.75, 0.12, 2.75): beam((XA + 0.3, ZC + o), (122.2, ZC + o), 0.34)
    x, k = 120.75, 0
    while x > XA + 1:
        s = 0.36 if k % 2 == 0 else -0.42; at = [(x - s, -5.05), (x + s, -2.95), (x + s, -2.55), (x - s, -0.08), (x - s, 0.32), (x + s, 2.55), (x + s, 2.95), (x - s, 5.05)]
        for p, q in zip(at[::2], at[1::2]): beam((p[0], ZC + p[1]), (q[0], ZC + q[1]), 0.24)
        x -= 2.85; k += 1
    for i in range(13):
        x = 121.95 - 2.85 * i
        for o in (-4.07, -1.33, 1.44, 4.17): lamp(K, x, ZC + o, r=0.11)
        for o in (-5.6, 5.6): lamp(K, x - 1.0, ZC + o, TOP - 0.06, 0.07)
    for x in (88.6, 96.4, 104.2, 112.0, 119.8):          # plain light panels over the galleries and in the rooms below
        for z in (41.0, 45.0, 61.3, 65.3):
            for h in (TOP, SLAB): K.box("library_panel", x - 0.6, x + 0.6, h - 0.02, h - 0.001, z - 0.3, z + 0.3, "Y")
    for x in (87.5, 90.3, 94.5, 98.2, 102.4, 106.0, 118.2, 120.6):
        for s in (-1, 1): lamp(K, x, ZC + s * 5.6, SLAB, 0.075)


def galleries(K):
    """Upper floors on both long sides, their white edge and glass, the piers, and the glass fronts below them."""
    for s in (-1, 1):
        K.group = "library_in"; out = ZA if s < 0 else ZB; e, back, f = ZC + s * EDGE, ZC + s * 5.28, ZC + s * FRONT; n = (0, 0, -s)
        for a, b, z in ((XA, BOOKS[0], e), (BOOKS[0], BOOKS[-1], back), (BOOKS[-1], XB, e)):
            z0, z1 = sorted((z, out)); level(K, "libin_floor2", a, b, z0, z1, UP); level(K, "libin_ceiling", a, b, z0, z1, SLAB, -1); walk(K, [(a, UP, z0), (b, UP, z0), (b, UP, z1), (a, UP, z1)])
            if z == e: K.poly("libin_wall", [(a, SLAB, z), (b, SLAB, z), (b, UP, z), (a, UP, z)], n)
        for c in COLUMNS: q = (c - 0.52, min(c + 0.52, BOOKS[0]), F0, TOP, *sorted((ZC + s * 4.80, ZC + s * 5.72))); K.box("libin_wall", *q, "yY"); col(K, *q)
        ends = [XA] + [q for c in COLUMNS for q in (c - 0.52, c + 0.52)][:-1]
        for a, b in zip(ends[::2], ends[1::2]): rail_glass(K, (a + 0.02, UP, ZC + s * (EDGE + 0.06)), (b - 0.02, UP, ZC + s * (EDGE + 0.06)))
        rail_glass(K, (BOOKS[-1] + 0.02, UP, ZC + s * (EDGE + 0.06)), (X_LAND, UP, ZC + s * (EDGE + 0.06)))
        # rooms under the galleries: three wide panes to a bay between narrow white posts, frosted up to eye level
        R = Face(K, (XA, 0, f), "Z") if s < 0 else Face(K, (XB, 0, f), "z"); u = (lambda x: x - XA) if s < 0 else (lambda x: XB - x); L = XB - XA
        # the front of the northern rooms looks south, that of the southern rooms north
        holes = [(min(u(a), u(b)), max(u(a), u(b)), F0 + 0.04, 4.02) for a, b in ((86.6, 91.6), (93.3, 99.4), (101.2, 107.0))]; wall_with_openings(K, R, "libin_wall", 0, L, F0, SLAB, holes, 0.12, "libin_olive" if s < 0 else "libin_white"); wall_back(K, R, L, holes)
        K.group = "library_in_d"
        for a, b, c, d in holes:
            m = c + 1.55; R.quad("libin_frost", a, b, c, m, -0.06); K.poly("libin_frost", [R.p(a, c, -0.068), R.p(b, c, -0.068), R.p(b, m, -0.068), R.p(a, m, -0.068)], (-R.n[0], 0, -R.n[1])); R.quad("libin_glass", a, b, m, d, -0.06)
            for v in np.linspace(a, b, 4)[1:-1]: bar(K, R, "libin_white", v - 0.035, v + 0.035, c, d, -0.10, -0.02, "fblr"); [bar(K, R, "libin_steel", v + q - 0.04, v + q + 0.04, d - 0.10, d - 0.02, -0.07, -0.045, "fudlr") for q in (-0.12, 0.12)]
        bar(K, R, "libin_skirt", 0, L, F0, F0 + 0.10, 0, 0.012, "fu"); K.group = "COL"; K.box("none", XA, XB, F0 - 0.1, SLAB, *sorted((f, f + s * 0.2))); K.group = "library_in"


def wall_back(K, F, L, holes):
    """Room side of a wall that has openings."""
    us = sorted({0, L, *[q for h in holes for q in h[:2]]}); d = -0.12
    for a, b in zip(us, us[1:]):
        h = next((h for h in holes if h[0] <= a < h[1]), None)
        for c, e in ((F0, h[2]), (h[3], SLAB)) if h else ((F0, SLAB),): K.poly("libin_wall", [F.p(a, c, d), F.p(b, c, d), F.p(b, e, d), F.p(a, e, d)], (-F.n[0], 0, -F.n[1]))


# ------------------------------------------------------------------ book walls and stair
def books(K):
    """White frames as long as one bay: ten boards of books, an open board, two sloping boards with journals, cupboards; air conditioners at both ends."""
    x0, x1, top = BOOKS[0], BOOKS[-1], LOW + 10 * PITCH; rnd = np.random.default_rng(5); t = 0.045; D = 0.34
    for s in (-1, 1):
        F = Face(K, (x0, 0, ZC - 4.82), "Z") if s < 0 else Face(K, (x1, 0, ZC + 4.82), "z"); U = [b - x0 for b in BOOKS] if s < 0 else [x1 - b for b in BOOKS[::-1]]; L = x1 - x0; K.group = "library_in"
        F.quad("libin_back", 0, L, 3.22, top, -D); K.box("libin_wall", x0, x1, F0, top, *sorted((ZC + s * (4.82 + D), ZC + s * 5.28)), "yY" + ("Z" if s < 0 else "z")); K.box("libin_white", x0, x1, top, top + t, *sorted((ZC + s * 4.82, ZC + s * 5.28)), "")
        for i, u in enumerate(U): a, b = (u, u + t) if i == 0 else (u - t, u) if i == len(U) - 1 else (u - t / 2, u + t / 2); bar(K, F, "libin_white", a, b, F0, top, -D, 0, "flr")
        for v in [3.22] + [LOW + PITCH * j for j in range(10)]: bar(K, F, "libin_white", 0, L, v - t, v, -D, -0.002, "fud")
        K.group = "library_in_d"
        for a, b in zip(U, U[1:]):
            wide = b - a > 2
            for j in range(10): shot_of(F, f"wide{rnd.integers(20)}" if wide else f"slim{rnd.integers(12)}", a + t, b - t, LOW + PITCH * j + 0.002, LOW + PITCH * j + PITCH - t - 0.004, -0.07)
            if not wide: aircon(K, F, (a + b) / 2); continue
            for lo, hi in ((2.80, 3.16), (2.36, 2.72)):
                m, uv = UVS[f"mag{rnd.integers(4)}"]; K.poly(m, [F.p(p, lo + (hi - lo) * h, 0.04 - 0.20 * h) for p, h in ((a + t, 0), (b - t, 0), (b - t, 1), (a + t, 1))], (F.n[0], 0.5, F.n[1]), uv); bar(K, F, "libin_white", a, b, lo - 0.04, lo + 0.03, -D, 0.07, "fudlr")
            F.quad("libin_back", a, b, 2.30, 3.18, -0.20); F.box("libin_white", a, b, F0 + 0.10, 2.30, -D, 0.07, ""); bar(K, F, "libin_skirt", a, b, F0, F0 + 0.10, -D, 0.03, "f"); [F.quad("libin_joint", a + (b - a) * q / 4 - 0.002, a + (b - a) * q / 4 + 0.002, F0 + 0.10, 2.30, 0.072) for q in (1, 2, 3)]
        col(K, x0, x1, F0 - 0.1, top, *sorted((ZC + s * 4.72, ZC + s * 5.28))); col(K, x0, x1, top, top + 1.4, *sorted((ZC + s * 5.10, ZC + s * 5.28)))


def aircon(K, F, u):
    """White floor-standing air conditioner in its niche, louvres above and below."""
    w = 0.29; F.box("libin_white", u - w, u + w, F0, F0 + 1.76, -0.30, 0.05, ""); F.quad("libin_back", u - 0.55, u + 0.55, F0, 3.22, -0.33)
    for lo, hi, n in ((F0 + 1.16, F0 + 1.62, 9), (F0 + 0.18, F0 + 0.70, 8)): F.quad("libin_dark", u - w + 0.06, u + w - 0.06, lo, hi, 0.053); [bar(K, F, "libin_white", u - w + 0.05, u + w - 0.05, lo + (hi - lo) * i / n, lo + (hi - lo) * (i + 0.55) / n, 0.053, 0.072, "fud") for i in range(n)]


def stair(K):
    """A middle flight to the landing, then one along the end wall to either gallery, solid below and glass above."""
    K.group = "library_in"; n = 12; r = (LAND - F0) / n; g = 0.30; x = X_LAND; a, b = ZC - HALF, ZC + HALF; foot = x - (n - 1) * g
    for i in range(n):
        y = LAND - i * r; K.poly("libin_step", [(x - i * g, y - r, a), (x - i * g, y - r, b), (x - i * g, y, b), (x - i * g, y, a)], (-1, 0, 0))
        if i: level(K, "libin_step", x - i * g, x - (i - 1) * g, a, b, y); [K.poly("libin_wall", [(x - i * g, F0, q), (x - (i - 1) * g, F0, q), (x - (i - 1) * g, y, q), (x - i * g, y, q)], (0, 0, s)) for q, s in ((a, -1), (b, 1))]
    level(K, "libin_step", x, XB, a, b, LAND); walk(K, [(x, LAND, a), (XB, LAND, a), (XB, LAND, b), (x, LAND, b)]); walk(K, [(foot - g, F0, a), (x, LAND, a), (x, LAND, b), (foot - g, F0, b)]); m = 11; R = (UP - LAND) / m
    for s in (-1, 1):
        z0, z1 = ZC + s * HALF, ZC + s * EDGE; T = abs(z1 - z0) / (m - 1); K.group = "library_in"
        for i in range(m):
            z, y = z0 + s * T * i, LAND + R * i; K.poly("libin_step", [(x, y, z), (XB, y, z), (XB, y + R, z), (x, y + R, z)], (0, 0, -s))
            if i < m - 1: w = z + s * T; level(K, "libin_step", x, XB, *sorted((z, w)), y + R); K.poly("libin_wall", [(x, F0, z), (x, F0, w), (x, y + R, w), (x, y + R, z)], (-1, 0, 0))
        K.poly("libin_wall", [(x, F0, z1), (XB, F0, z1), (XB, SLAB, z1), (x, SLAB, z1)], (0, 0, s)); walk(K, [(x, LAND, z0), (XB, LAND, z0), (XB, UP, z1), (x, UP, z1)])
        rail_glass(K, (x + 0.05, LAND + R, z0), (x + 0.05, UP, z1), 1.2); rail_glass(K, (foot, F0 + r, z0 - s * 0.05), (x, LAND, z0 - s * 0.05), 1.3)
        K.group = "COL"; K.box("none", x, XB, F0 - 0.1, SLAB, *sorted((z1 - s * 0.05, z1))); K.poly("none", [(x, F0 - 0.1, z0), (x, F0 - 0.1, z1), (x, UP, z1), (x, LAND, z0)], (-1, 0, 0)); K.poly("none", [(foot - g, F0 - 0.1, z0), (x, F0 - 0.1, z0), (x, LAND, z0), (foot - g, F0, z0)], (0, 0, s)); K.group = "library_in"


# ------------------------------------------------------------------ furniture
def chair(K, x, z, deg):
    """Black chair on a bent steel tube, front towards +z before it is turned."""
    q = lambda u, h, w: (u, F0 + h, w)
    with K.transform(turned(x, z, deg)):
        K.box("libin_leather", -0.23, 0.23, F0 + 0.42, F0 + 0.48, -0.22, 0.24, ""); K.box("libin_leather", -0.22, 0.22, F0 + 0.52, F0 + 0.98, -0.27, -0.22, "")
        for s in (-1, 1):
            for a, b in (((0.02, -0.24), (0.02, 0.24)), ((0.02, 0.24), (0.44, 0.24)), ((0.44, 0.24), (0.44, -0.24)), ((0.44, -0.24), (0.95, -0.28))): K.tube("libin_steel", q(s * 0.25, *a), q(s * 0.25, *b), 0.012, 5)
        K.tube("libin_steel", q(-0.25, 0.02, -0.24), q(0.25, 0.02, -0.24), 0.012, 5); col(K, -0.24, 0.24, F0, F0 + 0.9, -0.27, 0.24)


def table(K, x, z, deg):
    """White triangular top with round corners on three dark legs."""
    p = [(0.62 * math.cos(a) + 0.30 * math.cos(b), 0.62 * math.sin(a) + 0.30 * math.sin(b)) for a in np.radians((90, 210, 330)) for b in a + np.radians((-58, -30, 0, 30, 58))]; y = F0 + 0.73
    with K.transform(turned(x, z, deg)):
        K.poly("libin_white", [(a, y, b) for a, b in p], (0, 1, 0)); K.poly("libin_dark", [(a, y - 0.035, b) for a, b in p], (0, -1, 0))
        for a, b in zip(p, p[1:] + p[:1]): K.poly("libin_white", [(a[0], y - 0.035, a[1]), (b[0], y - 0.035, b[1]), (b[0], y, b[1]), (a[0], y, a[1])], (a[0] + b[0], 0, a[1] + b[1]))
        for a in np.radians((90, 210, 330)): c, s = 0.66 * math.cos(a), 0.66 * math.sin(a); K.box("libin_dark", c - 0.03, c + 0.03, F0, y - 0.035, s - 0.03, s + 0.03, "yY")
        col(K, -0.6, 0.6, F0, F0 + 0.75, -0.6, 0.6)


def sofa(K, x, z, deg):
    """Grey two-seat sofa with loose cushions."""
    with K.transform(turned(x, z, deg)):
        for b in ((-0.85, 0.85, 0.10, 0.42, -0.40, 0.42), (-0.85, 0.85, 0.42, 0.78, -0.42, -0.20), (-0.99, -0.85, 0.10, 0.62, -0.42, 0.42), (0.85, 0.99, 0.10, 0.62, -0.42, 0.42), (-0.62, -0.18, 0.44, 0.80, -0.20, -0.06), (0.12, 0.56, 0.44, 0.78, -0.20, -0.05)): K.box("libin_sofa", b[0], b[1], F0 + b[2], F0 + b[3], b[4], b[5], "")
        for u in (-0.9, 0.9): [K.box("libin_steel", u - 0.02, u + 0.02, F0, F0 + 0.10, w - 0.02, w + 0.02, "yY") for w in (-0.36, 0.36)]
        col(K, -1.0, 1.0, F0, F0 + 0.8, -0.42, 0.42)


def pot(K, x, z, mat, seed, tall=False):
    """Large glazed pot with long leaves and yellow flowers, or with a taller leafy plant."""
    r = np.random.default_rng(seed); K.cyl(mat, (x, z), 0.25, F0, F0 + 0.52, 18, r1=0.36, caps=False); K.cyl(mat, (x, z), 0.38, F0 + 0.52, F0 + 0.58, 18, caps=False); K.poly("libin_soil", [(x + 0.38 * math.cos(t), F0 + 0.575, z + 0.38 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 19)[:-1]], (0, 1, 0)); col(K, x - 0.32, x + 0.32, F0, F0 + 1.1, z - 0.32, z + 0.32)
    for i in range(26 if tall else 34):
        a, l = r.uniform(0, 6.283), r.uniform(0.35, 0.75) * (1.5 if tall else 1); c, s = math.cos(a), math.sin(a); b = np.array([x + 0.12 * c, F0 + 0.57, z + 0.12 * s]); m = b + np.array([0.18 * l * c, 0.62 * l, 0.18 * l * s]); e = b + np.array([0.62 * l * c, 0.80 * l, 0.62 * l * s]); w = np.array([-s, 0, c]) * (0.075 if tall else 0.022)
        for n in (1, -1): K.poly("libin_leaf", [b - w * 0.6, b + w * 0.6, m + w, m - w], (n * c, 0.3 * n, n * s)); K.poly("libin_leaf", [m - w, m + w, e], (n * c * 0.4, n, n * s * 0.4))
        if tall or i % 3: continue
        f = b + np.array([0.30 * l * c, l, 0.30 * l * s]); K.tube("libin_leaf", b, f, 0.004, 3)
        for _ in range(7): g = f + r.normal(0, 0.035, 3); K.box("libin_flower", g[0] - 0.012, g[0] + 0.012, g[1] - 0.007, g[1] + 0.007, g[2] - 0.012, g[2] + 0.012, "")


TABLES = ((97.6, 50.2, 15), (103.6, 50.4, 200), (97.6, 56.1, 160), (103.6, 55.9, 330))
_AROUND = [(x + 1.12 * math.cos(math.radians(a + d)), z + 1.12 * math.sin(math.radians(a + d)), a + d + 90) for x, z, d in TABLES for a in (30, 150, 270)]       # a chair at each side of a table


def furniture(K):
    K.group = "library_in_d"
    for t in TABLES: table(K, *t)
    for c in _AROUND: chair(K, *c)
    for x, z, d in ((90.6, 49.0, 0), (95.0, 48.9, 0), (90.6, 57.3, 180)): sofa(K, x, z, d)
    for x, z, m, tall in ((100.6, 50.0, "libin_blue", False), (100.6, 56.3, "libin_terra", False), (117.4, 49.0, "libin_dark", True), (117.4, 57.3, "libin_dark", True)): pot(K, x, z, m, int(x * 7 + z), tall)
    x, z = 121.3, 49.55; K.box("libin_dark", x - 0.05, x, F0 + 0.95, F0 + 2.05, z - 0.95, z + 0.95, ""); K.poly("libin_screen", [(x - 0.053, F0 + 0.98, z - 0.92), (x - 0.053, F0 + 0.98, z + 0.92), (x - 0.053, F0 + 2.02, z + 0.92), (x - 0.053, F0 + 2.02, z - 0.92)], (-1, 0, 0))
    for q in (z - 0.45, z + 0.45): K.box("libin_dark", x - 0.04, x - 0.01, F0 + 0.05, F0 + 0.95, q - 0.03, q + 0.03, "yY"); K.box("libin_dark", x - 0.35, x + 0.25, F0, F0 + 0.05, q - 0.03, q + 0.03, "y")
    col(K, x - 0.1, x + 0.05, F0, F0 + 2.0, z - 0.95, z + 0.95); K.group = "library_in"


# heights here count from the pavement of b_library.py; add P.LOW and the building's own lift
STOPS = dict(library_in=dict(at=(103.0, 53.15, F0), camera=(99.38, 52.87, F0 + 1.635), target=(112.0, 53.0, F0 + 1.0)), gallery=dict(at=(119.0, 46.6, UP), camera=(120.4, 46.9, UP + 1.6), target=(108.0, 53.6, UP - 0.6)))      # (x, z, height)
SEATS = [(x, z, math.radians(-d), F0) for x, z, d in _AROUND]
INSIDE = [(106.9, 49.6, 2.4, F0), (111.2, 49.4, math.pi, F0), (113.6, 56.9, 0.0, F0), (113.0, 53.4, -math.pi / 2, F0), (119.3, 46.4, 0.6, UP), (96.0, 61.0, math.pi, UP)]
ROOM = dict(min=(XA, F0, ZA), max=(XB, TOP, ZB))


def rooms(K, base):
    """Everything inside; called by b_library.build. `base` lifts it from the pavement to the campus."""
    pictures(); owner = K.group
    with K.transform(lambda x, y, z: (x, y + base, z)): shell(K); ceiling(K); galleries(K); books(K); stair(K); furniture(K)
    K.group = owner
