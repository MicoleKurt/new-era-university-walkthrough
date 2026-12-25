"""Professional Schools Building (College of Medicine, College of Law), inaugurated in 2014.

Drawn with its front facing -z, then turned onto its outline. All positions were measured in a photograph of the front and north-west
side whose camera was solved against the satellite plan (fit 0.5 px) and checked in a second one taken from the field. Two blue end
blocks, 34 m wide, hold a white middle of five storeys; each block has a tower at its north-west corner and plant on its deck. The long
sides differ on the ground: cars stand under the building in the north-west, boards and a pale blue wall close the south-east (pictures of May 2023 and February 2026).
The helpers at the top are shared with b_management.py and b_library.py.
"""
import math
import random

import look
import site_plan as P
from kit import Face
from parts import UV, col, gable, picture, rail, slope, turned, wall_with_openings
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import Polygon

R = random.Random(2014)


# ------------------------------------------------------------------ shared helpers
def bar(K, F, mat, u0, u1, v0, v1, d0, d1, sides="fudlr"):
    """Box on a wall with only the faces that can be seen: f(ront) b(ack) u(p) d(own) l(eft) r(ight)."""
    if "f" in sides: F.quad(mat, u0, u1, v0, v1, d1)
    if "b" in sides: K.poly(mat, [F.p(u0, v0, d0), F.p(u1, v0, d0), F.p(u1, v1, d0), F.p(u0, v1, d0)], (-F.n[0], 0, -F.n[1]))
    up, side = (0, 1, 0), (F.u[0], 0, F.u[1])
    if "u" in sides: K.poly(mat, [F.p(u0, v1, d0), F.p(u1, v1, d0), F.p(u1, v1, d1), F.p(u0, v1, d1)], up)
    if "d" in sides: K.poly(mat, [F.p(u0, v0, d0), F.p(u1, v0, d0), F.p(u1, v0, d1), F.p(u0, v0, d1)], (0, -1, 0))
    if "l" in sides: K.poly(mat, [F.p(u0, v0, d0), F.p(u0, v1, d0), F.p(u0, v1, d1), F.p(u0, v0, d1)], (-side[0], 0, -side[2]))
    if "r" in sides: K.poly(mat, [F.p(u1, v0, d0), F.p(u1, v1, d0), F.p(u1, v1, d1), F.p(u1, v0, d1)], side)


def panes(K, F, us, vs, d, glass, frame, w=0.05, t=0.05, edge=None, tilt=0.0, skip=(), rnd=R):
    """Glazing in a grid of lines `us`, `vs`: single panes, each a hair out of line so that reflections break from pane to pane, and the bars.

    `glass` is a surface, a list to draw from, or a function (column, row) -> surface. `skip` lists cells left open."""
    pick = glass if callable(glass) else (lambda i, j: rnd.choice(glass)) if isinstance(glass, (list, tuple)) else (lambda i, j: glass)
    for i, (a, b) in enumerate(zip(us, us[1:])):
        for j, (c, e) in enumerate(zip(vs, vs[1:])):
            if (i, j) in skip: continue
            p, q = rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt); m = pick(i, j); uv = UV if look.SPEC[m]["family"] == "image" else None
            K.poly(m, [F.p(a, c, d + p + q), F.p(b, c, d - p + q), F.p(b, e, d - p - q), F.p(a, e, d + p - q)], (F.n[0], 0, F.n[1]), uv)
    e = edge or w; n, k = len(us) - 1, len(vs) - 1
    for i, u in enumerate(us):
        a, b = (u, u + e) if i == 0 else (u - e, u) if i == n else (u - w / 2, u + w / 2); bar(K, F, frame, a, b, vs[0], vs[-1], d, d + t, "fr" if i == 0 else "fl" if i == n else "flr")
    for j, v in enumerate(vs):
        a, b = (v, v + e) if j == 0 else (v - e, v) if j == k else (v - w / 2, v + w / 2); bar(K, F, frame, us[0] + e, us[-1] - e, a, b, d, d + t - 0.004, "fu" if j == 0 else "fd" if j == k else "fud")


def sash(K, F, u0, u1, v0, v1, d, deg, glass, frame, w=0.045):
    """Top-hung window leaf standing open."""
    a = math.radians(deg); h = v1 - v0; q = lambda u, s, o=0.0: F.p(u, v1 - s * math.cos(a) + o * math.sin(a), d + s * math.sin(a) + o * math.cos(a))
    n = tuple(math.cos(a) * c for c in (F.n[0], 0, F.n[1])); n = (n[0], math.sin(a), n[2]); m = tuple(-c for c in n)
    K.poly(glass, [q(u0, h), q(u1, h), q(u1, 0), q(u0, 0)], n); K.poly(glass, [q(u0, h, -0.012), q(u1, h, -0.012), q(u1, 0, -0.012), q(u0, 0, -0.012)], m)
    for x0, x1, s0, s1 in ((u0, u0 + w, 0, h), (u1 - w, u1, 0, h), (u0 + w, u1 - w, h - w, h), (u0 + w, u1 - w, 0, w)):
        for o, k in ((0.012, n), (-0.024, m)): K.poly(frame, [q(x0, s1, o), q(x1, s1, o), q(x1, s0, o), q(x0, s0, o)], k)
    K.poly(frame, [q(u0, h, 0.012), q(u1, h, 0.012), q(u1, h, -0.024), q(u0, h, -0.024)], (0, -1, 0))


def band(K, mat, path, y0, y1, out, ends=True):
    """Moulding that follows wall corners. `path` lists the corners in plan so that the outside lies on the right-hand side of the walk."""
    n = len(path); dirs = []
    for (ax, az), (bx, bz) in zip(path, path[1:]): L = math.hypot(bx - ax, bz - az); dirs.append(((bx - ax) / L, (bz - az) / L))
    off = []
    for i, (x, z) in enumerate(path):
        ns = [(-d[1], d[0]) for d in dirs[max(0, i - 1) : i + 1]]; s = (sum(a[0] for a in ns), sum(a[1] for a in ns)); k = out * (2 / (s[0] ** 2 + s[1] ** 2) if len(ns) == 2 else 1); off.append((x + s[0] * k, z + s[1] * k))
    for i, d in enumerate(dirs):
        a, b, p, q = path[i], path[i + 1], off[i], off[i + 1]; o = (-d[1], 0, d[0])
        K.poly(mat, [(p[0], y0, p[1]), (q[0], y0, q[1]), (q[0], y1, q[1]), (p[0], y1, p[1])], o)
        for y, u in ((y0, -1), (y1, 1)): K.poly(mat, [(a[0], y, a[1]), (b[0], y, b[1]), (q[0], y, q[1]), (p[0], y, p[1])], (0, u, 0))
    if ends:
        for i, d, s in ((0, dirs[0], -1), (n - 1, dirs[-1], 1)): a, p = path[i], off[i]; K.poly(mat, [(a[0], y0, a[1]), (p[0], y0, p[1]), (p[0], y1, p[1]), (a[0], y1, a[1])], (s * d[0], 0, s * d[1]))


def fan_unit(K, x, z, y, body, dark, w=0.99, d=0.76, h=1.65, along="x", fans=1, front="z"):
    """Outdoor unit of a multi-split air conditioner that blows upwards: plain service panel in front, coil grilles on the other sides."""
    a, b = (w, d) if along == "x" else (d, w); K.box(body, x - a / 2, x + a / 2, y, y + h, z - b / 2, z + b / 2, "y"); r = min(d, w / fans) * 0.43; ring = [2 * math.pi * k / 12 for k in range(12)]
    for i in range(fans):
        o = (i - (fans - 1) / 2) * w / fans; c = (x + o, z) if along == "x" else (x, z + o); K.cyl(body, c, r, y + h, y + h + 0.13, 12, caps=False); K.poly(dark, [(c[0] + r * 0.97 * math.cos(t), y + h + 0.10, c[1] + r * 0.97 * math.sin(t)) for t in ring], (0, 1, 0)); K.cyl(body, c, r * 0.3, y + h + 0.10, y + h + 0.115, 6)
    for f, org, L in (("Z", (x - a / 2, y, z + b / 2), a), ("z", (x + a / 2, y, z - b / 2), a), ("X", (x + a / 2, y, z + b / 2), b), ("x", (x - a / 2, y, z - b / 2), b)):
        F = Face(K, org, f)
        if f == front: F.quad(dark, 0.02, L - 0.02, h * 0.40, h * 0.40 + 0.012, 0.004); F.quad(dark, L * 0.62, L * 0.86, h - 0.17, h - 0.14, 0.004)
        else: F.quad(dark, 0.07, L - 0.07, 0.42, h - 0.12, 0.004); [bar(K, F, body, 0.07, L - 0.07, 0.50 + 0.17 * i, 0.53 + 0.17 * i, 0.004, 0.018, "fu") for i in range(int((h - 0.62) / 0.17))]


def room(name, w, h, seed, blind=0.0, tone=1.0, tint=(255, 250, 240)):
    """Picture of a dim room behind glass: ceiling lights, a wall, furniture, a half-drawn blind. Used as a glossy pane."""
    r = random.Random(seed); im = Image.new("RGB", (w, h), (12, 15, 18)); d = ImageDraw.Draw(im); m = lambda c: tuple(int(v * tone) for v in c)
    d.rectangle([0, 0, w, int(h * 0.30)], fill=m((20, 24, 27))); d.rectangle([0, int(h * 0.30), w, int(h * 0.78)], fill=m((27, 31, 33))); d.rectangle([0, int(h * 0.78), w, h], fill=m((15, 16, 17)))
    for i in range(r.randint(2, 4)): x = r.uniform(0, w); y = h * r.uniform(0.05, 0.24); L = w * r.uniform(0.05, 0.12); d.polygon([(x, y), (x + L, y - h * 0.01), (x + L * 1.1, y + h * 0.025), (x + L * 0.05, y + h * 0.035)], fill=m((150, 152, 146)))
    for i in range(r.randint(4, 8)): x = r.uniform(0, w); L = w * r.uniform(0.04, 0.16); y = h * r.uniform(0.45, 0.8); g = r.randint(16, 52); d.rectangle([x, y, x + L, h * 0.95], fill=m((g, g, int(g * 1.05))))
    if blind:
        b = int(h * blind); d.rectangle([0, 0, w, b], fill=tuple(int(c * 0.62 * tone) for c in tint))
        for y in range(0, b, max(3, h // 60)): d.line([0, y, w, y], fill=tuple(int(c * 0.47 * tone) for c in tint))
    return picture(name, im.filter(ImageFilter.GaussianBlur(max(1, h / 170))))


# ------------------------------------------------------------------ surfaces
for _n, _f, _c, _o in (
    ("psb_blue", "smooth", "#2f4b79", dict(dirt=0.85, streak=0.9)), ("psb_faded", "smooth", "#3d5a83", dict(dirt=0.7, streak=0.7)), ("psb_patch", "smooth", "#294573", dict(dirt=0.5, streak=0.4)), ("psb_white", "smooth", "#dfe0de", dict(dirt=0.8, streak=1.0)), ("psb_wall", "smooth", "#d5d2c9", dict(dirt=0.7, streak=1.0)),
    ("psb_roof", "seam", "#345a97", dict(pitch=0.30, dirt=0.35)), ("psb_shed", "seam", "#4d5363", dict(pitch=0.25, dirt=0.8)), ("psb_eave", "smooth", "#78726f", dict(dirt=0.7, streak=0.7)),
    ("psb_acp", "metal", "#b3b5b8", dict(dirt=0.8, streak=0.9)), ("psb_joint", "metal", "#55575b", dict(dirt=0.2)), ("psb_soffit", "smooth", "#c9cbcc", dict(dirt=0.3, streak=0.0)),
    ("psb_frame", "metal", "#d5d9dc", dict(dirt=0.25)), ("psb_glass", "glass", "#0c151c", {}), ("psb_glass2", "glass", "#0f1b28", {}), ("psb_glass3", "glass", "#142536", {}), 
    ("psb_unit", "metal", "#b3a99c", dict(dirt=0.6)), ("psb_dark", "metal", "#2b2d2f", dict(dirt=0.3)), ("psb_tank", "steel", "#d3d6d8", dict(rough=(0.16, 0.34), dirt=0.3)), ("psb_rail", "steel", "#a9adaf", dict(dirt=0.3)),
    ("psb_deck", "slab", "#a7a49b", dict(dirt=0.8)), ("psb_floor", "tile", "#a8a29b", dict(dirt=0.4)), ("psb_step", "slab", "#c4b9a6", dict(dirt=0.5)), ("psb_pipe", "plastic", "#8fb0d6", dict(dirt=0.4)),
    ("psb_pot", "castcrete", "#8a4a38", dict(dirt=0.7)), ("psb_soil", "soil", "#6c5a45", {}), ("psb_door", "metal", "#d9dad4", dict(dirt=0.5)), ("psb_mat", "fabric", "#1d2220", {}),
    ("psb_board", "smooth", "#a9a8a2", dict(dirt=0.6, streak=0.7)), ("psb_pale", "smooth", "#6f8b9c", dict(dirt=0.5, streak=0.5)), ("psb_seam", "smooth", "#3d5768", dict(dirt=0.3)), ("psb_red", "metal", "#9c2320", dict(dirt=0.4)), ("psb_void", "plain", "#0b0c0d", {}), ("psb_duct", "metal", "#c6bca9", dict(dirt=0.6, streak=0.6)), ("psb_park", "slab", "#8f8b82", dict(dirt=0.9)), ("psb_tube", "light", "#dcdcd6", dict(power=0.3)),
): look.define(_n, _f, _c, **_o)


def _hazard():
    im = Image.new("RGB", (512, 128), "#d2a21c"); d = ImageDraw.Draw(im)
    for x in range(-128, 640, 128): d.polygon([(x, 128), (x + 64, 128), (x + 192, 0), (x + 128, 0)], fill="#1c1c1b")
    return picture("psb_hazard", im)


def _vblind():
    """Drawn vertical blinds behind glass."""
    r = random.Random(4); im = Image.new("RGB", (256, 256)); d = ImageDraw.Draw(im); n = 9
    for i in range(n): g = r.uniform(0.86, 1.08); d.rectangle([256 * i / n, 0, 256 * (i + 1) / n, 256], fill=tuple(int(c * g) for c in (64, 82, 108))); d.line([256 * i / n, 0, 256 * i / n, 256], fill=(34, 44, 58), width=3)
    d.rectangle([0, 0, 256, 16], fill=(40, 48, 60)); return picture("psb_vblind", im.filter(ImageFilter.GaussianBlur(1.2)))


def _notice():
    """Poster on the stand: two small pictures and lines of writing, which cannot be read in the photograph and stay a blur here."""
    im = Image.new("RGB", (896, 464), "#e9ebea"); d = ImageDraw.Draw(im); r = random.Random(9); d.rectangle([54, 40, 236, 200], fill="#6d6a66"); d.rectangle([54, 226, 236, 420], fill="#7f97b8"); d.polygon([(80, 400), (120, 262), (180, 250), (214, 400)], fill="#27468f")
    for x, y, a, c in ((96, 70, 26, "#3d3a3c"), (150, 74, 30, "#c9b7a2"), (196, 84, 24, "#2f3e5a"), (120, 150, 40, "#9a8f84"), (190, 160, 36, "#544c4a")): d.ellipse([x - a, y - a, x + a, y + a], fill=c)      # the upper picture shows people
    im = im.filter(ImageFilter.GaussianBlur(4)); d = ImageDraw.Draw(im)
    for i in range(13):
        x, e = 580 - r.randint(110, 260) * (0.8 if i < 2 else 1), 0; e = 1160 - x
        while x < e: w = r.randint(9, 40); d.rectangle([x, 62 + 28 * i, min(e, x + w), 68 + 28 * i + (5 if i < 2 else 0)], fill="#59648a" if i < 2 else "#7d828c"); x += w + r.randint(6, 11)
    return picture("psb_notice", im.filter(ImageFilter.GaussianBlur(2.2)))


def surfaces():
    """Pictures are drawn when the building is, not at import."""
    look.define("psb_notice", "image", image=_notice(), roughness=0.4)
    look.define("psb_hazard", "image", image=_hazard(), roughness=0.6)
    look.define("psb_vblind", "image", image=_vblind(), roughness=0.06)
    look.define("psb_lobby", "image", image=room("psb_lobby", 1536, 512, 7, 0.0, 1.05), roughness=0.05)


# ------------------------------------------------------------------ the building, front towards -z
XW, XE, ZF, ZR, ZB, ZE = -18.1, 16.0, -42.53, -34.05, 37.1, 45.8        # end blocks: sides, front, inner faces, back
MW, ME = -14.0, 12.1                                                    # walls of the middle
TX = -4.9                                                               # inner side of the towers
BANDS, PARAPET, DECK, TOWER = (5.51, 9.10, 12.68), (16.16, 17.34), 16.45, 24.67
SILL, HEAD = (6.36, 9.97, 13.54, 17.38), (8.20, 11.83, 15.39, 19.28)     # window rows of storeys 2 to 5
EAVE, RIDGE, XR = 21.31, 24.95, -0.95
BAY = (ZB - ZR) / 9
GLASS = ["psb_glass", "psb_glass", "psb_glass2", "psb_glass2", "psb_glass3"]


def window(K, F, u0, u1, v0, v1, n, d=-0.10, split=0.36, open_=(), blind=0.0):
    """Aluminium window: a row of tall fixed panes over a row of low awning panes, some of them open. `blind` is the chance of drawn blinds."""
    us = [u0 + (u1 - u0) * i / n for i in range(n + 1)]; m = v0 + (v1 - v0) * split; k = {(i, 0) for i in open_}; base, s, a = R.choice(GLASS), R.random(), R.randrange(n)
    drawn = lambda i: s < blind * 0.8 or (s < blind and a <= i < a + 2); pick = lambda i, j: "psb_vblind" if drawn(i) else base if R.random() < 0.8 else R.choice(GLASS)
    panes(K, F, us, [v0, m, v1], d, pick, "psb_frame", 0.05, 0.05, 0.075, 0.004, k)
    for i in open_: F.quad("psb_dark", us[i], us[i + 1], v0, m, d - 0.02); sash(K, F, us[i] + 0.03, us[i + 1] - 0.03, v0 + 0.03, m - 0.02, d + 0.03, R.uniform(24, 34), "psb_glass3", "psb_frame")


def vent(K, F, u0, u1, v0, v1, n=3, open_=None):
    """Low strip window of a stair or washroom."""
    us = [u0 + (u1 - u0) * i / n for i in range(n + 1)]; panes(K, F, us, [v0, v1], -0.05, ["psb_glass", "psb_glass2"], "psb_frame", 0.04, 0.04, 0.05)
    if open_ is not None: sash(K, F, us[open_] + 0.02, us[open_ + 1] - 0.02, v0, v1, 0.02, 48, "psb_glass3", "psb_frame", 0.035)


def grille(K, F, a, b, c, e, slats, cols=1):
    """Air inlet: pale frame, dark behind, level slats."""
    F.quad("psb_void", a, b, c, e, -0.055); w = 0.03; us = [a + (b - a) * i / cols for i in range(cols + 1)]
    for i in range(1, slats): v = c + (e - c) * i / slats; bar(K, F, "psb_frame", a, b, v - 0.008, v + 0.008, -0.05, -0.012, "fud")
    for u in us: bar(K, F, "psb_frame", u - w / 2, u + w / 2, c, e, -0.055, 0.015, "flr")
    for v in (c, e): bar(K, F, "psb_frame", a - w / 2, b + w / 2, v - w / 2, v + w / 2, -0.055, 0.016, "fud")


def end_block(K, back):
    """Tower, office floors and plant deck. The block is drawn as the north-east one; `back` builds the other as its mirror image."""
    zf = ZF; F = Face(K, (XE, 0, zf), "z"); u = lambda x: XE - x             # u runs from the south-east to the north-west corner
    W3 = ((3.65, 7.34, 4), (-4.87, 2.86, 7), (-9.46, -5.65, 4))
    holes = [(u(b), u(a), s, h) for s, h in zip(SILL[:3], HEAD[:3]) for a, b, _ in W3] + [(u(-5.65), u(-9.46), 17.12, 19.0)]
    holes += [(u(7.33), u(3.64), 0.95, 3.19), (u(2.86), u(-4.87), 0.36, 3.15), (u(-5.65), u(-9.5), 0.93, 3.18), (u(-6.3), u(-8.58), 23.12, 23.36)]
    top = lambda a, b, y0, y1, hh: wall_with_openings(K, F, "psb_blue", u(a), u(b), y0, y1, hh, 0.14, "psb_blue")
    top(XE, TX, -0.25, PARAPET[0], [h for h in holes if h[1] <= u(TX) + 0.01 and h[3] < 16]); top(TX, XW, -0.25, TOWER - 0.95, [h for h in holes if h[0] >= u(TX)])
    opens = {(1, 0): (0, 2), (1, 1): (0, 2, 4, 6), (1, 2): (1, 3)} if not back else {(0, 1): (1, 5), (2, 0): (3,), (1, 2): (0, 2)}
    for f in range(3):
        for i, (a, b, n) in enumerate(W3): window(K, F, u(b), u(a), SILL[f], HEAD[f], n, open_=opens.get((f, i), ()))
        F.quad("psb_glass3", u(7.27), u(6.93), SILL[f] + 0.08, HEAD[f] - 0.08, -0.086)
    window(K, F, u(-5.65), u(-9.46), 17.12, 19.0, 4, open_=() if back else (1,)); vent(K, F, u(-6.3), u(-8.58), 23.12, 23.36)
    window(K, F, u(7.33), u(3.64), 0.95, 3.19, 4, split=0.28); window(K, F, u(-5.65), u(-9.5), 0.93, 3.18, 4, split=0.28)
    # sides: the tower's flank with its small stair windows, the flank towards the field, the returns to the middle
    S = Face(K, (XW, 0, zf), "x"); D = ZR - ZF; vs = ((2.16, 2.46, 1), (7.50, 7.90, None), (11.20, 11.56, None), (14.78, 15.14, 0), (18.34, 18.68, 0), (23.16, 23.48, None)); a, b = 4.95, 7.11
    wall_with_openings(K, S, "psb_blue", 0, D, -0.25, TOWER - 0.95, [(a, b, c, e) for c, e, _ in vs], 0.10, "psb_blue")
    for c, e, o in vs: vent(K, S, a, b, c, e, 3, o)
    E = Face(K, (XE, 0, ZR), "X"); G = ((2.55, 2.92, 4.27, 4.59, 8, 1), (1.36, 3.10, 1.64, 2.03, 4, 2)) if back else ((1.45, 2.25, 7.62, 7.96, 1, 1),); wall_with_openings(K, E, "psb_blue", 0, D, -0.25, PARAPET[0], [g[:4] for g in G], 0.055, "psb_blue"); [grille(K, E, *g) for g in G]
    B = Face(K, (XW, 0, ZR), "Z"); w = MW - XW; door = [(1.10, 1.98, -0.12, 2.09)] if back else []; wall_with_openings(K, B, "psb_blue", 0, w, -0.25, TOWER - 0.95, door, 0.05, "psb_blue")
    for a, b, c, e in door:             # white steel door under the shed, with a narrow pane
        B.quad("psb_door", a, b, c, e, -0.03); [bar(K, B, "psb_frame", p, q, r, t, -0.03, 0.02) for p, q, r, t in ((a, a + 0.05, c, e), (b - 0.05, b, c, e), (a + 0.05, b - 0.05, e - 0.05, e))]; B.quad("psb_void", b - 0.36, b - 0.27, c + 1.05, c + 1.85, -0.027); bar(K, B, "psb_dark", a + 0.13, a + 0.23, c + 1.0, c + 1.04, -0.03, 0.03, "fudlr")
    B.quad("psb_blue", w, TX - XW, EAVE - 0.9, TOWER - 0.95, 0); B.quad("psb_blue", ME - XW, XE - XW, -0.25, PARAPET[0], 0)
    Face(K, (TX, 0, ZR), "X").quad("psb_blue", 0, D, DECK, TOWER - 0.95, 0)
    # white bands and parapets
    ring = [(MW, ZR), (XW, ZR), (XW, zf), (XE, zf), (XE, ZR), (ME, ZR)]; ring = ring[::-1]
    for y in BANDS: band(K, "psb_white", ring, y - 0.11, y + 0.11, 0.06)
    y0, y1 = PARAPET; band(K, "psb_white", ring, y0, y0 + 0.22, 0.09)
    low = [(ME, ZR), (XE, ZR), (XE, zf), (TX, zf)]; band(K, "psb_white", low, y0 + 0.22, y1, 0.05)
    for p in ([(TX, zf), (-5.57, zf)], [(-9.54, zf), (XW, zf), (XW, ZR), (MW, ZR)]): band(K, "psb_white", p, y0 + 0.22, y1, 0.05)
    band(K, "psb_white", [(-5.57, zf), (-9.54, zf)], y0 + 0.22, 17.04, 0.05, False)
    inner = [(TX, zf + 0.2), (XE - 0.2, zf + 0.2), (XE - 0.2, ZR), (ME, ZR)]
    for (ax, az), (bx, bz) in zip(inner, inner[1:]): K.poly("psb_white", [(ax, DECK, az), (bx, DECK, bz), (bx, y1, bz), (ax, y1, az)], (-(bz - az), 0, bx - ax))
    for q in ([(TX, zf), (XE, zf), (XE - 0.2, zf + 0.2), (TX, zf + 0.2)], [(XE, zf), (XE, ZR), (XE - 0.2, ZR), (XE - 0.2, zf + 0.2)]): K.poly("psb_white", [(x, y1, z) for x, z in q], (0, 1, 0))
    K.poly("psb_deck", [(TX, DECK, zf + 0.2), (XE - 0.2, DECK, zf + 0.2), (XE - 0.2, DECK, ZR), (TX, DECK, ZR)], (0, 1, 0))
    crown = [(TX, ZR), (TX, zf), (XW, zf), (XW, ZR), (-13.28, ZR)]; band(K, "psb_white", crown, 23.72, 23.95, 0.09); band(K, "psb_white", crown, 23.95, TOWER, 0.05)
    band(K, "psb_white", crown[:4] + [(MW, ZR)], 19.74, 19.96, 0.06)
    B.quad("psb_blue", -13.28 - XW, TX - XW, TOWER - 0.95, TOWER, 0)
    K.poly("psb_deck", [(XW, TOWER - 0.01, zf), (TX, TOWER - 0.01, zf), (TX, TOWER - 0.01, ZR), (XW, TOWER - 0.01, ZR)], (0, 1, 0))


def plant_floor(K, back):
    """Low storey set back on the deck; its roof carries condensers behind a railing."""
    z0, z1, x1, y1 = -39.2, ZR, 8.6, 20.95; F = Face(K, (x1, 0, z0), "z"); L = x1 - TX
    holes = [(x1 - 2.3, L, 17.75, 19.35), (x1 - 6.2, x1 - 4.95, 19.42, 20.08)]
    wall_with_openings(K, F, "psb_blue", 0, L, DECK, y1, holes, 0.08, "psb_blue")
    window(K, F, *holes[0], 5, d=-0.06); F.quad("psb_dark", *holes[1], -0.07); [bar(K, F, "psb_acp", holes[1][0], holes[1][1], 19.44 + 0.08 * i, 19.48 + 0.08 * i, -0.07, -0.02, "fu") for i in range(8)]
    Face(K, (x1, 0, z1), "X").quad("psb_blue", 0, z1 - z0, DECK, y1, 0)
    K.box("psb_white", TX, x1 + 0.75, y1, y1 + 0.14, z0 - 0.45, z1, "xZ", top="psb_deck")
    K.poly("psb_wall", [(x1, DECK, z1), (ME, DECK, z1), (ME, 20.9, z1), (x1, 20.9, z1)], (0, 0, -1))
    K.group = "professional_d"
    for i in range(3): F.box("psb_white", x1 - 5.6 + i * 3.6, x1 - 5.35 + i * 3.6, y1 - 0.26, y1, 0.05, 0.30)
    q = [(TX, y1 + 0.14, z0 - 0.33), (x1 - 0.55, y1 + 0.14, z0 - 0.33), (x1 - 0.55, y1 + 0.14, z1 - 0.2)]; rail(K, "psb_rail", q, 1.05, 0.022, 4, 1.5)
    if not back:
        for i in range(8): fan_unit(K, 5.05 - i * 1.22, z0 + 1.65, y1 + 0.24, "psb_unit", "psb_dark")
        K.box("metal", -4.6, 5.8, y1 + 0.14, y1 + 0.24, z0 + 1.35, z0 + 1.45); K.box("metal", -4.6, 5.8, y1 + 0.14, y1 + 0.24, z0 + 1.85, z0 + 1.95)
        for i in range(12): fan_unit(K, 7.95 - i * 1.09, -41.05, DECK + 0.28, "psb_unit", "psb_dark")
        tanks(K)
    else:
        for i in range(10): fan_unit(K, 7.6 - i * 1.06, -41.3, DECK + 0.28, "psb_unit", "psb_dark")
        for i in range(4):
            for j in range(4 if i == 0 else 5 if i == 1 else 6): fan_unit(K, 10.2 + i * 1.5, -35.6 - j * 1.17 - (0.9 if i == 0 else 0), DECK + 0.24, "psb_unit", "psb_dark", along="z", front="x")
    K.group = "professional"


def tanks(K):
    """Two polished steel water tanks lying on saddles at the east corner."""
    for z in (-40.25, -36.75):
        x0, x1, r, y = 10.45, 14.95, 1.10, 18.70; n = 28; rings = [(x0 - 0.20, 0.0), (x0 - 0.16, r * 0.55), (x0 - 0.07, r * 0.88), (x0, r), (x1, r), (x1 + 0.07, r * 0.88), (x1 + 0.16, r * 0.55), (x1 + 0.20, 0.0)]
        for (a, p), (b, q) in zip(rings, rings[1:]):
            for i in range(n):
                s, t = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; v = [(a, y + p * math.sin(s), z + p * math.cos(s)), (a, y + p * math.sin(t), z + p * math.cos(t)), (b, y + q * math.sin(t), z + q * math.cos(t)), (b, y + q * math.sin(s), z + q * math.cos(s))]
                m = (s + t) / 2; v = [v[0], v[2], v[3]] if p == 0 else [v[0], v[1], v[2]] if q == 0 else v; K.poly("psb_tank", v, ((p - q) * 3, math.sin(m), math.cos(m)), smooth=abs(b - a) > 0.5 or p * q > 0)
        for x in (x0 + 0.6, x1 - 0.6): K.box("psb_deck", x - 0.18, x + 0.18, DECK, y - r * 0.72, z - 0.85, z + 0.85, "y")
        K.cyl("psb_tank", (x0 + 2.2, z), 0.27, y + r - 0.03, y + r + 0.14, 14); a = (x0 + 0.5, y + r, z); K.tube("psb_rail", a, (a[0], y + r + 0.62, z), 0.035); K.tube("psb_rail", (a[0], y + r + 0.62, z), (x0 - 0.75, y + r + 0.62, z), 0.035); K.tube("psb_rail", (x0 - 0.75, y + r + 0.62, z), (x0 - 0.75, DECK, z), 0.035)
    K.tube("psb_rail", (9.65, DECK + 0.45, -40.25), (9.65, DECK + 0.45, -36.0), 0.05); K.box("psb_white", 8.75, 9.25, 20.0, 20.8, -39.0, -38.5)


def canopy(K, back):
    """Entrance porch: panel-clad fascia, shed roof falling away from the wall, piers, glass doors, low steps, ramp."""
    zw, zf, xa, xb = ZF, -46.99, 8.55, -10.45; F = Face(K, (xa, 0, zw), "z"); L = xa - xb; d = zw - zf
    slope(K, "psb_shed", [(xb + 0.1, 5.50, zf + 0.1), (xa - 0.1, 5.50, zf + 0.1), (xa - 0.1, 5.90, zw), (xb + 0.1, 5.90, zw)])
    F.box("psb_acp", 0, L, 4.52, 5.56, d - 0.10, d); F.box("psb_acp", 0, 0.10, 4.52, 5.56, 0, d - 0.10, ""); F.box("psb_acp", L - 0.10, L, 4.52, 5.56, 0, d - 0.10, "")
    for a, b in ((0, 0.1), (L - 0.1, L)): F.profile("psb_acp", [(0, 5.56), (d - 0.1, 5.56), (0, 5.95)], a, b)
    K.poly("psb_soffit", [F.p(0.1, 4.60, 0), F.p(L - 0.1, 4.60, 0), F.p(L - 0.1, 4.60, d - 0.1), F.p(0.1, 4.60, d - 0.1)], (0, -1, 0))
    F.box("psb_blue", 0.02, L - 0.02, 5.86, 6.14, 0, 0.13)
    u = lambda x: xa - x
    for x in (3.33, -5.26): F.box("psb_acp", u(x + 0.30), u(x - 0.30), 0.3, 4.60, 0, 0.22)
    # doors: dark glass with white frames, two pairs with a thick post between, blue panels under the side lights
    g = [2.86, 1.06, -0.79, -1.27, -3.05, -4.87]; mats = lambda i, j: "psb_lobby"
    for a, b, foot in ((g[0], g[1], 0.66), (g[1], g[2], 0.38), (g[3], g[4], 0.38), (g[4], g[5], 0.66)):
        n = 2; us = [u(a) + (a - b) * i / n for i in range(n + 1)]; vs = [foot, 2.74, 3.13]; e = 0.06
        for i in range(n):
            for v0, v1 in zip(vs, vs[1:]):
                t = lambda q: (q - u(g[0])) / (u(g[5]) - u(g[0])); K.poly("psb_lobby", [F.p(us[i], v0, -0.10), F.p(us[i + 1], v0, -0.10), F.p(us[i + 1], v1, -0.10), F.p(us[i], v1, -0.10)], (F.n[0], 0, F.n[1]), [(t(us[i]), v0 / 3.2), (t(us[i + 1]), v0 / 3.2), (t(us[i + 1]), v1 / 3.2), (t(us[i]), v1 / 3.2)])
        for i, q in enumerate(us):
            w = e if i in (0, n) else 0.03
            if not (i == 0 and a == g[1]) and not (i == 0 and a == g[4]): bar(K, F, "psb_frame", q - w / 2, q + w / 2, 0.36, 3.15, -0.10, -0.03)
        for v in (vs[0] + 0.03, vs[1], vs[2]): bar(K, F, "psb_frame", us[0], us[-1], v - 0.03, v + 0.03, -0.10, -0.034, "fud")
        if foot > 0.5: F.quad("psb_blue", us[0], us[-1], 0.2, foot, -0.06)
        else:
            for s in (-0.10, 0.10): p, q = F.p(us[1] + s, 1.05, 0.02), F.p(us[1] + s, 2.15, 0.02); K.tube("psb_rail", p, q, 0.018); [K.tube("psb_rail", F.p(us[1] + s, h, -0.09), F.p(us[1] + s, h, 0.02), 0.012, 5) for h in (1.15, 2.05)]
    F.box("psb_frame", u(g[2]), u(g[3]), 0.3, 3.15, -0.10, 0.0)
    # platform and three low steps
    x0, x1 = (-7.45, 5.05) if not back else (-6.2, 3.6); h = 0.12; G = Face(K, (x1, 0, zw), "z"); W = x1 - x0
    for i in range(3):
        y, a, b = 0.36 - i * h, (0 if i == 0 else 4.75 + (i - 1) * 0.32), 4.75 + i * 0.32
        K.poly("psb_floor" if i == 0 else "psb_step", [G.p(0, y, a), G.p(W, y, a), G.p(W, y, b), G.p(0, y, b)], (0, 1, 0)); G.quad("psb_step", 0, W, y - h - (0.25 if i == 2 else 0), y, b); bar(K, G, "psb_step", 0, W, y - 0.045, y + 0.004, b - 0.05, b + 0.02, "fud")
        for q, s in ((0, "l"), (W, "r")): bar(K, G, "psb_step", q, q, y - h - (0.25 if i == 2 else 0), y, 0 if i == 0 else a, b, s)
    g_, K.group = K.group, "COL"; K.poly("none", [(x0 - 0.9, 0.0, zw - 5.75), (x1 + 0.9, 0.0, zw - 5.75), (x1 + 0.9, 0.36, zw - 4.75), (x0 - 0.9, 0.36, zw - 4.75)], (0, 1, 0)); K.poly("none", [(x0 - 0.9, 0.36, zw - 4.75), (x1 + 0.9, 0.36, zw - 4.75), (x1 + 0.9, 0.36, zw), (x0 - 0.9, 0.36, zw)], (0, 1, 0)); K.group = g_
    for a, b, h1 in (((5.07, 5.95, 0.95), (-8.40, -7.47, 1.32)) if not back else ((3.62, 4.4, 0.95), (-7.0, -6.22, 0.95))):      # planters beside the steps
        z0, z1 = zw - 5.45, zw - 0.02 if a > 0 or back else zw - 1.55; K.box("psb_blue", a, b, -0.2, h1 - 0.08, z0, z1, "yY"); K.poly("psb_soil", [(a + .1, h1 - 0.07, z0 + .1), (b - .1, h1 - 0.07, z0 + .1), (b - .1, h1 - 0.07, z1), (a + .1, h1 - 0.07, z1)], (0, 1, 0)); col(K, a, b, 0, h1 + 0.4, z0, z1)
        for q in ((a, a + .1, z0, z1), (b - .1, b, z0, z1), (a + .1, b - .1, z0, z0 + .1)): K.box("psb_blue", q[0], q[1], h1 - 0.08, h1, q[2], q[3], "y")
    K.group = "professional_d"
    for i, x in enumerate((6.93, 5.58, 4.14, 2.99, 1.99, 0.89, -0.66, -2.05, -3.45, -4.92, -5.97, -6.85, -8.07, -9.2)): F.quad("psb_joint", u(x) - 0.006, u(x) + 0.006, 4.52, 5.56, d + 0.004)
    for x in (3.33, -5.26): F.quad("psb_joint", u(x + 0.30), u(x - 0.30), 2.44, 2.452, 0.224)
    for x in (6.6, 3.0, -1.0, -5.0, -8.6):
        c = F.p(u(x), 4.59, 2.4); K.poly("psb_tube", [(c[0] + 0.09 * math.cos(t), c[1], c[2] + 0.09 * math.sin(t)) for t in [math.pi * k / 6 for k in range(12)]], (0, -1, 0))
    if not back:
        K.poly("psb_floor", [(-8.4, 0.36, zw), (x0, 0.36, zw), (x0, 0.36, zw - 1.45), (-8.4, 0.36, zw - 1.45)], (0, 1, 0))
        K.box("psb_mat", -1.7, 0.1, 0.361, 0.372, -46.6, -44.4, "y"); furniture(K)
        # ramp along the wall towards the north corner, with its railings
        K.poly("psb_step", [(-8.4, 0.36, zw), (-13.2, 0.02, zw), (-13.2, 0.02, zw - 1.45), (-8.4, 0.36, zw - 1.45)], (0, 1, 0)); K.poly("psb_step", [(-8.4, 0.36, zw - 1.45), (-13.2, 0.02, zw - 1.45), (-13.2, -0.2, zw - 1.45), (-8.4, -0.2, zw - 1.45)], (0, 0, -1))
        g_, K.group = K.group, "COL"; K.poly("none", [(-8.4, 0.36, zw), (-13.2, 0.02, zw), (-13.2, 0.02, zw - 1.45), (-8.4, 0.36, zw - 1.45)], (0, 1, 0)); K.group = g_
        rail(K, "psb_rail", [(-8.5, 0.35, zw - 1.40), (-13.15, 0.02, zw - 1.40)], 0.92, 0.024, 2, 1.2); rail(K, "psb_rail", [(-13.15, 0.0, zw - 1.40), (-13.25, 0.0, zw - 5.1)], 0.92, 0.024, 2, 1.2); rail(K, "psb_rail", [(-14.48, 0.0, zw - 0.5), (-14.55, 0.0, zw - 5.1)], 0.92, 0.024, 2, 1.2)
    # water pipes along the foot of the walls
    for y, r in ((0.17, 0.035), (0.30, 0.028)):
        for a, b in (((-13.4, y, zw - 0.09), (XW - 0.09, y, zw - 0.09)), ((XW - 0.09, y, zw - 0.09), (XW - 0.09, y, ZR + 1.2))) if not back else (): K.tube("psb_pipe", a, b, r)
    K.group = "professional"


def furniture(K):
    """What stands on the platform in the photograph: a notice board on a white pipe stand and a bench along the planter."""
    z = -44.4; N = Face(K, (3.62, 0.36, z - 0.03), "z")
    for x in (1.32, 3.68): K.tube("psb_frame", (x, 0.40, z), (x, 1.82, z), 0.024, 8); K.tube("psb_frame", (x, 0.39, z - 0.42), (x, 0.39, z + 0.42), 0.024, 8); col(K, x - 0.05, x + 0.05, 0, 1.8, z - 0.4, z + 0.4)
    K.tube("psb_frame", (1.32, 1.82, z), (3.68, 1.82, z), 0.024, 8); N.quad("psb_notice", 0, 2.24, 0.24, 1.40, 0, UV); K.poly("psb_frame", [(1.38, 0.60, z - 0.02), (3.62, 0.60, z - 0.02), (3.62, 1.76, z - 0.02), (1.38, 1.76, z - 0.02)], (0, 0, 1)); col(K, 1.3, 3.7, 0, 1.8, z - 0.05, z + 0.05)
    for i in range(4): K.box("psb_frame", 4.52 + 0.12 * i, 4.61 + 0.12 * i, 0.78, 0.81, -45.3, -42.75)
    for q in (-45.15, -44.03, -42.9): K.box("psb_frame", 4.54, 4.95, 0.74, 0.78, q - 0.02, q + 0.02); [K.box("psb_frame", x - 0.02, x + 0.02, 0.36, 0.74, q - 0.02, q + 0.02, "yY") for x in (4.57, 4.92)]
    col(K, 4.52, 4.98, 0, 0.8, -45.3, -42.75)


def side(K, west):
    """Long white side: four rows of ribbon windows over a shed roof that hangs from the wall without posts."""
    F = Face(K, (MW, 0, ZR), "x") if west else Face(K, (ME, 0, ZB), "X"); L = ZB - ZR; u = (lambda z: z - ZR) if west else (lambda z: ZB - z)
    H = [(min(u(a), u(b)), max(u(a), u(b)), c, d, k) for a, b, c, d, k in (_west_rows() if west else _east_rows())]
    wall_with_openings(K, F, "psb_wall", 0, L, 5.9, EAVE - 0.88, [h[:4] for h in H], 0.12, "psb_wall")
    for a, b, c, d, k in H:
        if b - a > 2.2:
            n = max(2, round((b - a) / 1.12)); top = c > 17
            window(K, F, a, b, c, d, n, d=-0.09, blind=0.85 if top else 0.22, open_=[i for i in range(n) if R.random() < (0.10 if c < 14 else 0.04)])
        elif d - c > 1.5: window(K, F, a, b, c, d, max(1, round((b - a) / 0.8)), d=-0.09)
        else: vent(K, F, a, b, c, d, 1, 0 if k else None)
    F.box("psb_eave", 0, L, EAVE - 0.88, EAVE, 0, 0.30, "")           # grey gutter fascia, the gap under it
    # shed roof with panel-clad fascia; the two sides hang at different heights
    out = (MW - XW) if west else 16.42 - ME; b0, b1 = (4.88, 5.82) if west else (4.53, 5.50); under = b0 + 0.07
    q = [F.p(0, b1 - 0.02, out - 0.12), F.p(L, b1 - 0.02, out - 0.12), F.p(L, 6.02, 0), F.p(0, 6.02, 0)]; slope(K, "psb_shed", q)
    bar(K, F, "psb_acp", 0, L, b0, b1, out - 0.12, out, "fudb"); bar(K, F, "psb_blue", 0, L, 6.0, 6.28, 0, 0.12, "fud")
    inner = 0 if west else out - 0.44; K.poly("psb_soffit", [F.p(0, under, inner), F.p(L, under, inner), F.p(L, under, out - 0.12), F.p(0, under, out - 0.12)], (0, -1, 0))
    if not west: bar(K, F, "psb_acp", L, L, b0, b1, XE - ME, out, "r"); bar(K, F, "psb_acp", 0, 0, b0, b1, XE - ME, out, "l")
    if west: r1 = u(-17.75); e = out - 0.32; F.quad("psb_blue", 0, r1, -0.25, under, e); bar(K, F, "psb_blue", r1, r1, -0.25, under, 0, e, "r"); parking(K, under)       # rooms next to the entrance block, then the parking bays
    else: closed(K, under)
    K.group = "professional_d"
    n = 61
    for i in range(1, n): F.quad("psb_joint", L * i / n - 0.006, L * i / n + 0.006, b0, b1, out + 0.004)
    if west:       # four big units on a frame beside the rooms
        for i in range(4, 9): c = F.p(u(ZR + BAY * (i - 0.5)), under - 0.02, out * 0.5); K.box("psb_tube", c[0] - 0.08, c[0] + 0.08, c[1] - 0.05, c[1], c[2] - 0.6, c[2] + 0.6, "Y")
        for i in range(4): z = -33.1 + i * 1.28; fan_unit(K, XW - 1.05, z, 0.42, "psb_unit", "psb_dark", 1.22, 0.78, 1.62, "z", 1, "x")
        for z in (-33.75, -31.2, -28.65): [K.box("metal", x - 0.03, x + 0.03, 0, 0.42, z - 0.03, z + 0.03, "yY") for x in (XW - 1.42, XW - 0.68)]
        for x in (XW - 1.42, XW - 0.68): K.box("metal", x - 0.03, x + 0.03, 0.34, 0.42, -33.8, -28.6)
        K.box("metal", XW - 0.02, XW + 0.28, 2.0, 2.22, -33.9, -28.4); col(K, XW - 1.5, XW - 0.5, 0, 2, -33.8, -28.6)
    else:          # sheet metal air duct beside the first window
        F.box("psb_duct", u(32.36), u(31.92), 5.85, 8.98, 0, 0.42, "yz"); F.box("psb_duct", u(31.92), u(31.22), 8.58, 8.98, 0, 0.42, "z")
    K.group = "professional"


INSIDE, ROAD = MW + 5.7, -0.14          # back wall of the parking bays; level of the lane, which runs in without a kerb


def parking(K, top):
    """Bays under the building in the north-west: white columns on the bay lines, blue walls between the bays, striped boards on two of them.
    The photograph sees them from above and only for a metre and a half; how deep they are is an estimate (a car and a little more)."""
    a, b = -17.75, ZB; wall = lambda p, q, n: K.poly("psb_blue", [(p[0], ROAD - 0.1, p[1]), (q[0], ROAD - 0.1, q[1]), (q[0], top, q[1]), (p[0], top, p[1])], n)
    wall((INSIDE, a), (INSIDE, b), (-1, 0, 0)); wall((MW, a), (INSIDE, a), (0, 0, 1)); wall((MW, b), (INSIDE, b), (0, 0, -1))
    K.poly("psb_park", [(-12.02, ROAD, a), (INSIDE, ROAD, a), (INSIDE, ROAD, b), (-12.02, ROAD, b)], (0, 1, 0)); K.poly("psb_soffit", [(MW, top, a), (INSIDE, top, a), (INSIDE, top, b), (MW, top, b)], (0, -1, 0))
    for i in range(3, 9):
        z = ZR + BAY * i; c, d, e, f = MW - 0.24, MW - 0.08, MW + 1.1, z - 0.35
        K.box("psb_white", c, d, ROAD - 0.1, top, f, z + 0.35, "yYX"); K.box("psb_blue", d, e, ROAD - 0.1, top, f, z + 0.35, "yYx"); K.box("psb_blue", e, INSIDE, ROAD - 0.1, top, f, f + 0.2, "yYxX"); col(K, c, e, -0.3, 3, f, z + 0.35); col(K, e, INSIDE, -0.3, 3, f, f + 0.2)
        if i > 6: W = Face(K, (e, ROAD, f), "z"); w = e - d; K.group = "professional_d"; W.quad("psb_hazard", 0.02, w, 0.02, 1.02, 0.006, [(0, 0), (w / 1.05, 0), (w / 1.05, 3.8), (0, 3.8)]); K.group = "professional"


def closed(K, top):
    """South-east ground floor as in 2023: boards over a blue wall under the edge of the shed, one bay and the rooms at the entrance block blue
    to the top. Openings are (from, to, foot, head, kind) along z."""
    F = Face(K, (15.98, 0, ZB), "X"); u = lambda z: ZB - z; m = 2.90; L = ZB - ZR
    holes = ((35.50, 37.02, ROAD, m, "gate"), (32.75, 33.65, ROAD, 1.95, "door"), (30.05, 30.40, 1.88, 2.23, "vent"), (26.10, 27.73, 1.05, 1.98, "bars"), (23.40, 23.77, 1.98, 2.33, "vent"), (12.30, 13.50, ROAD, m, "dark"), (-17.70, -16.30, ROAD, m, "dark"))
    w = u(-17.70); wall_with_openings(K, F, "psb_pale", 0, w, -0.25, m, [(u(b), u(a), c, d) for a, b, c, d, _ in holes], 0.12, "psb_pale"); wall_with_openings(K, F, "psb_blue", w, L, -0.25, m, [], 0.12)
    for a, b, mat in ((ZB, 21.29, "psb_board"), (21.29, 13.89, "psb_pale"), (13.89, -17.70, "psb_board"), (-17.70, ZR, "psb_blue")): F.quad(mat, u(a), u(b), m, top, 0)
    K.group = "professional_d"
    for a, b, c, d, kind in holes:
        p, q = u(b), u(a); F.quad("psb_pale" if kind == "door" else "psb_void", p, q, c, d, -0.12 if kind != "door" else -0.05)
        if kind == "gate":              # a red leaf stands inside, a pipe grille in front of the lower part
            F.quad("psb_red", p + 0.02, p + 0.78, c, d - 0.02, -0.11); [K.tube("psb_frame", F.p(p + 0.06 + (q - p - 0.12) * i / 11, c + 0.08, -0.05), F.p(p + 0.06 + (q - p - 0.12) * i / 11, 2.23, -0.05), 0.011, 5) for i in range(12)]; [K.tube("psb_frame", F.p(p + 0.04, v, -0.05), F.p(q - 0.04, v, -0.05), 0.018, 5) for v in (c + 0.08, 1.1, 2.23)]
        elif kind in ("door", "vent"): [bar(K, F, "psb_frame" if kind == "door" else "psb_dark", *r, -0.05, 0.02) for r in ((p, p + 0.05, c, d), (q - 0.05, q, c, d), (p + 0.05, q - 0.05, d - 0.05, d))]
        elif kind == "bars": panes(K, F, [p, (p + q) / 2, q], [c, d], -0.10, "psb_glass", "psb_frame", 0.04, 0.03, 0.05); [K.tube("psb_frame", F.p(p + (q - p) * i / 13, c, -0.02), F.p(p + (q - p) * i / 13, d, -0.02), 0.008, 4) for i in range(1, 13)]
    F.quad("psb_joint", u(ZB), u(21.29), m - 0.008, m + 0.008, 0.004); F.quad("psb_joint", u(13.89), u(-17.70), m - 0.008, m + 0.008, 0.004)
    for k in range(47):
        z = 36.83 - 1.19 * k
        if z > 21.4 or -17.6 < z < 13.8: F.quad("psb_joint", u(z) - 0.005, u(z) + 0.005, m, top, 0.004)
    for z in (35.06, 32.11, 28.68, 25.46, 22.09, 17.6, 10.4, 7.1, 3.8, 0.5, -2.8, -6.1, -9.4, -12.7, -21.0, -25.3, -29.6): v = top if 13.9 < z < 21.3 or z < -17.7 else m; F.quad("psb_seam", u(z) - 0.02, u(z) + 0.02, -0.2, v, 0.003)
    K.group = "professional"


def _bays(): return [(ZR + BAY * i, ZR + BAY * (i + 1)) for i in range(9)]


def _west_rows():
    """Openings of the north-west side as photographed: (z0, z1, sill, head, stands open)."""
    B, g, out = _bays(), 0.62, []
    full = lambda f, i: out.append((B[i][0] + g, B[i][1] - g, SILL[f], HEAD[f], 0)); small = lambda f, z, w=0.62, h=0.72, o=1: out.append((z, z + w, SILL[f] + 0.62, SILL[f] + 0.62 + h, o))
    for i in (0, 1, 4, 6, 7): full(0, i)
    out.append((-16.7, -15.35, SILL[0], HEAD[0], 0)); small(0, -14.7, 0.66, 0.6, 0); small(0, -12.6, 1.15, 0.8, 0); full(0, 3); out[-1] = (-9.65, -2.85, SILL[0], HEAD[0], 0)
    out.append((-1.75, 0.65, SILL[0], HEAD[0], 0)); small(0, 1.6, 0.6, 0.72, 0); small(0, 3.4, 0.8, 0.72, 0); out[:] = [o for o in out if not (abs(o[0] - (B[4][0] + g)) < 0.01 and o[2] == SILL[0])]
    full(0, 5); small(0, 31.4, 0.9, 0.7, 0); small(0, 33.7, 0.9, 0.75, 0); out.append((35.3, 36.75, SILL[0], HEAD[0], 0)); out[:] = [o for o in out if not (o[2] == SILL[0] and o[0] == B[8][0] + g)]
    for i in range(9): full(1, i)
    for i in (0, 1, 2, 5, 6, 7, 8): full(2, i)
    out.append((-9.7, -5.0, SILL[2], HEAD[2], 0)); small(2, -3.7, 0.62, 0.7); small(2, -0.7, 0.62, 0.7); small(2, 1.0, 0.62, 0.7); out.append((3.95, 4.95, SILL[2], HEAD[2], 0))
    for i in range(7): full(3, i)
    small(3, 23.4); small(3, 27.9); small(3, 32.0, 0.9)
    return out


def _east_rows():
    """Openings of the south-east side: full bays, and where a photograph shows it shorter windows with small ones beside them."""
    B, g, out = _bays(), 0.44, []; low = lambda z, w=0.5, h=0.62, y=6.95: out.append((z, z + w, y, y + h, 0))
    for f in range(4):
        for i in range(9):
            if f == 0 and i in (1, 2, 3, 4, 8): continue
            out.append((-0.30 if (f, i) == (2, 4) else B[i][0] + g, B[i][1] - g, SILL[f], HEAD[f], 0))
    for a, b in ((-23.9, -18.6), (-17.65, -12.5), (-8.25, -2.9), (-2.08, 0.50), (29.66, 31.65)): out.append((a, b, SILL[0], HEAD[0], 0))
    for z in (-25.1, -11.7, -9.5, 1.25, 3.95): low(z)
    low(32.42, 0.70, 0.62, 7.12); low(35.12, 0.80, 0.62, 7.12); low(33.52, 0.30, 0.30, 7.95); out.append((-1.50, -0.92, 13.95, 14.90, 0)); return out


def build(K, D):
    c = P.BUILDINGS["professional"]; cx, cz = -269.5, -164.0; base = P.ground(cx, cz) + 0.14          # stands on the kerbed walk
    surfaces(); T = turned(cx, cz, c["heading"]); K.group = "professional"
    with K.transform(lambda x, y, z: T(x, y + base, z)):
        for back in (False, True):
            m = (lambda x, y, z: (x, y, (ZB + ZR) - z)) if back else (lambda x, y, z: (x, y, z))        # the far block mirrors the near one
            before = {k: len(v[1]) for k, v in K.parts.items()}
            with K.transform(m): end_block(K, back); plant_floor(K, back); canopy(K, back)
            if back: _flip(K, before)
        side(K, True); side(K, False)
        # long roof between the blocks and its two gable ends
        gable(K, "psb_roof", MW - 0.32, ME + 0.32, ZR, ZB, EAVE + 0.01, RIDGE - EAVE, "z", None)
        for z, n in ((ZR - 0.02, -1), (ZB + 0.02, 1)): K.poly("psb_acp", [(TX, 20.9, z), (ME + 0.32, 20.9, z), (ME + 0.32, EAVE, z), (XR, RIDGE + 0.06, z), (TX, RIDGE - (XR - TX) * (RIDGE - EAVE) / (XR - MW + 0.32), z)], (0, 0, n))
        K.box("psb_eave", XR - 0.22, XR + 0.22, RIDGE - 0.04, RIDGE + 0.05, ZR, ZB, "y")
        for a, b, z0, z1 in ((XW, XE, ZF, ZR), (INSIDE, 15.98, ZR, ZB), (XW, XE, ZB, ZE), (XW + .3, INSIDE, ZR, -17.75)): col(K, a, b, -0.3, 6, z0, z1)
        weather(K); pots(K, D, T)


def weather(K):
    """Repaired spots and faded fields in the blue paint near eye level, a hair in front of the walls."""
    r = random.Random(23); g, K.group = K.group, "professional_d"; N, W, E, C = Face(K, (XE, 0, ZF), "z"), Face(K, (XW, 0, ZF), "x"), Face(K, (XE, 0, ZB), "X"), Face(K, (MW - (MW - XW) + 0.32, 0, ZR), "x")
    for F, u, v, w, h, m in ((N, 4.4, 1.3, 1.9, 1.1, "psb_faded"), (N, 27.7, 2.6, 2.4, 1.3, "psb_faded"), (N, 29.3, 0.8, 0.9, 0.7, "psb_patch"), (W, 1.2, 1.2, 1.7, 1.2, "psb_faded"), (W, 5.6, 0.7, 0.8, 0.6, "psb_patch"), (C, 7.5, 2.0, 2.4, 1.3, "psb_faded"), (C, 12.6, 0.9, 1.0, 0.8, "psb_patch"), (E, -7.4, 2.8, 1.2, 1.0, "psb_faded"), (E, -6.6, 0.8, 1.3, 0.7, "psb_patch")):
        F.poly(m, [(u + w / 2 * math.cos(t) * q, v + h / 2 * math.sin(t) * q) for t, q in ((2 * math.pi * i / 14, r.uniform(0.84, 1.0)) for i in range(14))], 0.004)
    K.group = g


def _flip(K, before):
    """Mirroring turns faces inside out: put them right again."""
    for k, (V, F, U, S) in K.parts.items():
        a = before.get(k, 0); at = sum(len(f) for f in F[:a])
        for i in range(a, len(F)): n = len(F[i]); F[i] = tuple(reversed(F[i])); U[at : at + n] = U[at : at + n][::-1]; at += n


def pots(K, D, T):
    """Lawns, clay pots and planting around both entrances: the north-east one after the photographs, the south-west one as seen from above."""
    base = P.ground(-269.5, -164.0) + 0.14; K.group = "professional"
    def put(kind, x, z, s, y=0.0): a, _, b = T(x, 0, z); D.put(kind, a, b, R.uniform(0, 6.28), s, base + y)
    for q in ([(-8.6, -44.3), (-13.0, -44.3), (-13.0, -47.9), (-8.6, -47.9)], [(-14.9, -42.7), (-18.0, -42.7), (-18.4, -44.4), (-18.2, -46.6), (-17.2, -47.7), (-14.9, -47.9)], [(-20.2, 46.1), (-11.3, 46.1), (-11.3, 51.4), (-17.2, 51.4), (-19.4, 50.6), (-20.3, 48.6)], [(9.2, 46.1), (17.0, 46.1), (17.2, 49.4), (16.2, 51.0), (14.2, 51.6), (9.2, 51.6)], [(-10.6, 50.6), (-7.3, 50.6), (-7.3, 51.6), (-10.6, 51.6)], [(4.7, 50.6), (8.6, 50.6), (8.6, 51.6), (4.7, 51.6)]):
        g = Polygon(q); K.flat("grass", g.buffer(-0.12, join_style=2), 0.07); K.prism("psb_step", g.difference(g.buffer(-0.12, join_style=2)), -0.05, 0.10)
    K.group = "professional_d"; n = 16
    for x, z, r, kind, s in ((12.0, -45.7, 0.52, "palm_clump", 0.62), (15.0, -45.5, 0.50, "bush_green", 1.5), (8.25, -46.15, 0.50, "bush_green", 1.9), (6.55, -46.75, 0.42, "bush_gold", 1.1), (-9.0, -46.9, 0.46, "bush_green", 1.8), (-20.0, -27.0, 0.5, "palm_clump", 0.62), (13.4, 47.6, 0.0, "ball_green", 2.4), (-16.0, 48.0, 0.0, "bush_green", 1.5), (-13.6, 49.0, 0.0, "bush_green", 1.3), (-18.4, 47.4, 0.0, "bush_green", 1.2)):
        put(kind, x, z, s, 0.66 if r else 0.05)
        if not r: continue
        ring = lambda q: [(x + q * math.cos(2 * math.pi * i / n), z + q * math.sin(2 * math.pi * i / n)) for i in range(n)]; e, f = ring(r * 1.06), ring(r * 0.94)
        K.cyl("psb_pot", (x, z), r * 0.68, 0, 0.62, n, r1=r, caps=False); K.cyl("psb_pot", (x, z), r * 1.06, 0.62, 0.72, n, caps=False); K.poly("psb_pot", [(a, 0.62, b) for a, b in e], (0, -1, 0)); K.poly("psb_soil", [(a, 0.68, b) for a, b in f], (0, 1, 0)); col(K, x - r * 0.8, x + r * 0.8, 0, 1.2, z - r * 0.8, z + r * 0.8)
        for i in range(n): j = (i + 1) % n; K.poly("psb_pot", [(e[i][0], 0.72, e[i][1]), (e[j][0], 0.72, e[j][1]), (f[j][0], 0.72, f[j][1]), (f[i][0], 0.72, f[i][1])], (0, 1, 0))
    for z in (-47.4, -46.4, -45.4, -44.4, -43.4): put("bush_pale", 5.5, z, 0.52, 0.85)
    # cars in the bays, front out, where the photograph shows some
    for k, x, z in (("sedan_red", -12.45, 33.1), ("hatch_red", -11.75, 25.9), ("sedan_red", -11.4, 18.4), ("suv_white", -12.3, 11.9), ("suv_red", -12.5, 8.3), ("sedan_brown", -12.15, 2.7)): a, _, b = T(x, 0, z); D.put(k, a, b, math.radians(236.5 + R.uniform(-1, 1)), 1.0, base + ROAD); L = 2.25; col(K, x - L, x + L, -0.3, 1.3, z - 0.85, z + 0.85)
    for z in (-47.4, -46.5, -45.6, -44.8): put("bush_pale", -7.93, z, 0.52, 1.2)
    for x, z, s in ((-10.7, -46.3, 0.62), (-16.3, -45.5, 0.60)): put("palm_triangle", x, z, s, 0.05); [put("bush_green", x + R.uniform(-0.6, 0.6), z + R.uniform(-0.5, 0.5), 0.5, 0.05) for _ in range(3)]
    K.group = "professional"
