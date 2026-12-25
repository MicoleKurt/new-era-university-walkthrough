"""Sports buildings: the HUNTERS gym in the top storey of the Main Building's west pavilion, the covered court behind it,
and the Central Recreation and Fitness Center with the two sheds in front of it.

Sizes come from photographs whose cameras were solved from the painted court lines (FIBA sizes) and from known roof corners.
"""
import math
import os
import random

import mapbox_earcut as earcut
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import look
import site_plan as sp
from kit import Face
from parts import UV, col, picture, rail, slope

B = sp.BUILDINGS


def lawn(x, z):
    """Finished level, grass included."""
    try: from b_ground import level
    except ImportError: level = sp.ground
    return level(x, z)

# ------------------------------------------------------------------ surfaces
for _n, _f, _c, _o in (
    # gym
    ("gym_wall", "smooth", "#9ea5a2", dict(dirt=0.18, streak=0.08, base=-99)), ("gym_frame", "smooth", "#c6ccc7", dict(dirt=0.18, streak=0.08, base=-99)), ("gym_dado", "smooth", "#8f9695", dict(dirt=0.3, streak=0.1, base=-99)),
    ("gym_conc", "smooth", "#9a9f9e", dict(dirt=0.45, streak=0.15, base=-99)), ("gym_tread", "slab", "#8d9190", dict(dirt=0.35, base=-99)), ("gym_apron", "smooth", "#b9c0c8", dict(dirt=0.35, base=-99)),
    ("gym_foil", "metal", "#e3e5e3", dict(dirt=0.25, streak=0.0)), ("gym_steel", "metal", "#1d2023", dict(dirt=0.2, streak=0.0)), ("gym_line", "metal", "#4b5051", dict(dirt=0, streak=0)),
    ("gym_pad", "plastic", "#1b2f9a", dict(dirt=0.15, streak=0)), ("gym_pad_green", "plastic", "#14614a", dict(dirt=0.1, streak=0)), ("gym_white", "metal", "#e4e6e6", dict(dirt=0.15, streak=0)),
    ("seat_red", "plastic", "#c02430", dict(dirt=0.12, streak=0)), ("seat_white", "plastic", "#e3e1d8", dict(dirt=0.12, streak=0)), ("seat_green", "plastic", "#12743f", dict(dirt=0.12, streak=0)), ("chair_teal", "plastic", "#3f9c92", dict(dirt=0.15, streak=0)),
    ("rim", "metal", "#d9501e", dict(dirt=0.1, streak=0)), ("net", "fabric", "#eceae2", dict(dirt=0.0, streak=0)), ("board_glass", "clear", "#eef4f2", {}), ("gym_black", "plastic", "#17181a", dict(dirt=0.1, streak=0)),
    ("gym_lamp", "light", "#f3f7ff", dict(power=290.0)), ("gym_tube", "light", "#eef4ff", dict(power=95.0)), ("gym_flood", "light", "#fff3df", dict(power=30.0)), ("gym_hall", "light", "#e9b78c", dict(power=0.9)), ("gym_door", "metal", "#4f5a5c", dict(dirt=0.2, streak=0)),
    ("gym_dim", "light", "#ffe6c4", dict(power=9.0)),
):
    look.define(_n, _f, _c, **_o)

EXT = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
R = random.Random(28)


class Wall(Face):
    """A wall frame whose box() names the sides to leave out in the wall's own terms: f front, b back, l left, r right, t top, u underside."""

    def __init__(s, K, o, facing):
        super().__init__(K, o, facing); s.side = dict(zip("fblr", {"Z": "ZzxX", "z": "zZXx", "X": "XxZz", "x": "xXzZ"}[facing]), t="Y", u="y")

    def box(s, mat, u0, u1, v0, v1, d0, d1, skip="", top=None): super().box(mat, u0, u1, v0, v1, d0, d1, "".join(s.side[c] for c in skip), top)

    def shape(s, mat, q, d):
        """Flat piece of any outline, given as a shapely shape in (u, v)."""
        for r in getattr(q, "geoms", [q]):
            if r.geom_type != "Polygon" or r.area < 0.002: continue
            p = list(r.exterior.coords)[:-1]
            if r.convex_hull.area - r.area < 1e-6: s.poly(mat, p, d); continue
            t = earcut.triangulate_float64(np.array(p, np.float64), np.array([len(p)], np.uint32))
            for i in range(0, len(t), 3): s.poly(mat, [p[k] for k in t[i : i + 3]], d)


# ------------------------------------------------------------------ drawing for floors and banners
def _font(size, path=EXT):
    return ImageFont.truetype(path, max(6, int(size)))


# wide block capitals as they are painted on the floor, on a grid of 1 x 1 with stems v and bars h
def glyph(c, v=0.29, h=0.20):
    m0, m1 = 0.5 - h * 0.45, 0.5 + h * 0.45; r = lambda a, b, d, e: [(a, b), (d, b), (d, e), (a, e)]
    return {
        "H": [r(0, 0, v, 1), r(1 - v, 0, 1, 1), r(0, m0, 1, m1)], "U": [r(0, 0, v, 1), r(1 - v, 0, 1, 1), r(0, 1 - h, 1, 1)], "I": [r(0, 0, 1, 1)], "T": [r(0, 0, 1, h), r(0.5 - v / 2, 0, 0.5 + v / 2, 1)],
        "N": [r(0, 0, v * 0.95, 1), r(1 - v * 0.95, 0, 1, 1), [(0, 0), (v * 1.15, 0), (1, 1), (1 - v * 1.15, 1)]], "E": [r(0, 0, v, 1), r(0, 0, 1, h), r(0, m0, 0.96, m1), r(0, 1 - h, 1, 1)],
        "R": [r(0, 0, v, 1), r(0, 0, 0.94, h), r(1 - v, h * 0.35, 1, 0.56), r(0, 0.46, 0.94, 0.46 + h * 0.9), [(0.42, 0.55), (0.42 + v * 1.1, 0.55), (1, 1), (1 - v * 1.15, 1)]],
        "S": [r(0.03, 0, 1, h), r(0, 0.02, v, 0.5), r(0, m0, 1, m1), r(1 - v, 0.5, 1, 0.98), r(0, 1 - h, 0.97, 1)], "W": [[(0, 0), (0.2, 0), (0.36, 1), (0.17, 1)], [(0.17, 1), (0.36, 1), (0.58, 0), (0.42, 0)], [(0.42, 0), (0.58, 0), (0.83, 1), (0.64, 1)], [(0.64, 1), (0.83, 1), (1, 0), (0.8, 0)]],
        "A": [[(0.36, 0), (0.64, 0), (0.28, 1), (0, 1)], [(0.36, 0), (0.64, 0), (1, 1), (0.72, 1)], r(0.2, 0.6, 0.8, 0.78)], "V": [[(0, 0), (0.29, 0), (0.62, 1), (0.36, 1)], [(1, 0), (0.71, 0), (0.38, 1), (0.64, 1)]], "Y": [[(0, 0), (0.32, 0), (0.64, 0.62), (0.36, 0.62)], [(1, 0), (0.68, 0), (0.36, 0.62), (0.64, 0.62)], r(0.5 - v / 2, 0.55, 0.5 + v / 2, 1)],
    }[c]


WINGS = dict(   # right half of the HUNTERS mark in metres on the floor, traced from the rectified photo; y grows towards the wing tips
    wing=[(0, -.045), (.30, -.035), (.65, .03), (.95, .11), (1.30, .215), (1.10, .24), (.87, .255), (1.20, .36), (1.505, .433), (1.72, .505), (1.862, .60), (1.945, .719), (1.814, .671), (1.60, .624), (1.386, .581), (1.16, .54),
          (1.505, .695), (1.72, .779), (1.933, .91), (2.076, 1.052), (2.171, 1.219), (2.207, 1.386), (2.10, 1.279), (1.886, 1.136), (1.648, 1.017), (1.457, .933), (1.28, .85), (1.743, 1.148), (2.029, 1.433), (2.219, 1.648), (2.314, 1.767), (2.386, 1.933), (2.398, 2.10), (2.338, 2.267),
          (2.267, 2.124), (2.148, 1.91), (1.933, 1.671), (1.72, 1.445), (1.517, 1.279), (1.743, 1.60), (1.933, 1.886), (2.052, 2.148), (2.105, 2.386), (2.10, 2.553), (2.029, 2.814), (1.89, 3.005), (1.91, 2.814), (1.891, 2.60), (1.826, 2.314), (1.72, 2.029), (1.552, 1.695), (1.386, 1.433),
          (1.243, 1.219), (.957, .91), (.743, .731), (.529, .588), (.338, .457), (.219, .386), (.16, .291), (.10, .172), (0, .02)],
    eye=[(.155, .365), (.125, .265), (.015, .225), (.06, .285)], tuft=[(0, -.04), (.155, -.04), (.17, -.30), (.125, -.43), (.075, -.38), (0, -.50)])


def curve(p, n=6):
    """Rounds a traced outline (Catmull-Rom), keeping sharp feather tips."""
    p = np.array(p, float); o = []
    for i in range(len(p)):
        a, b, c, d = p[i - 1], p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]
        sharp = lambda q, r, s: np.dot(q - r, s - r) > -0.2 * np.linalg.norm(q - r) * np.linalg.norm(s - r)
        m0 = (c - b) if sharp(a, b, c) else (c - a) / 2; m1 = (c - b) if sharp(b, c, d) else (d - b) / 2
        for k in range(n): t = k / n; o.append((2 * t**3 - 3 * t**2 + 1) * b + (t**3 - 2 * t**2 + t) * m0 + (-2 * t**3 + 3 * t**2) * c + (t**3 - t**2) * m1)
    return o


def mark(im, at, k, turn=1, word=True):
    """Paints the HUNTERS mark on a picture. `at`: pixel of the mark's centre, `k`: pixels per metre, `turn` 1 = wing tips up, -1 = wing tips down."""
    S = 3; w, h = int(5.8 * k), int(5.0 * k); cx, cy = w / 2, 3.3 * k; q = lambda x, y: ((cx + x * k) * S, (cy - y * k) * S)
    m = Image.new("L", (w * S, h * S)); d = ImageDraw.Draw(m); out = curve(WINGS["wing"])
    for s in (1, -1): d.polygon([q(s * x, y) for x, y in out], fill=255)
    m = m.resize((w, h), Image.LANCZOS); y = (cy - np.arange(h)) / k; t = np.clip((y + 0.05) / 0.75, 0, 1)[:, None]
    g = np.array([138, 104, 40]) * (1 - t) + np.array([24, 132, 66]) * t; dark = np.clip((y - 1.6) / 1.6, 0, 1)[:, None]; g = g * (1 - 0.25 * dark)
    ov = Image.fromarray(np.repeat(g[:, None, :], w, 1).astype(np.uint8)); lay = Image.new("RGB", (w, h)); lay.paste(ov); a = m
    def flat(polys, c, mirror=True):
        nonlocal a
        e = Image.new("L", (w * S, h * S)); f = ImageDraw.Draw(e)
        for p in polys:
            for s in ((1, -1) if mirror else (1,)): f.polygon([q(s * x, y) for x, y in p], fill=255)
        e = e.resize((w, h), Image.LANCZOS); lay.paste(Image.new("RGB", (w, h), c), (0, 0), e); a = Image.fromarray(np.maximum(np.asarray(a), np.asarray(e)))
    flat([WINGS["tuft"]], (178, 44, 46)); flat([WINGS["eye"]], (30, 30, 30))
    if word:
        P = []; x = -2.65
        for c in "HUNTERS": P += [[(x + u * 0.69, -0.632 - v * 0.546) for u, v in g_] for g_ in glyph(c, 0.27, 0.19)]; x += 0.768
        x = -2.74
        for c in "NEU": P += [[(x + u * 0.23, -0.30 - v * 0.245) for u, v in g_] for g_ in glyph(c, 0.30, 0.22)]; x += 0.268
        flat(P, (34, 34, 38), False)
    if turn < 0: lay, a = lay.rotate(180), a.rotate(180); cx, cy = w - cx, h - cy
    im.paste(lay, (int(at[0] - cx), int(at[1] - cy)), a)


def seal(size):
    """The university's round mark in simplified form."""
    S = 2; n = size * S; im = Image.new("RGBA", (n, n)); d = ImageDraw.Draw(im); c = n / 2; disc = lambda r, f: d.ellipse([c - r * c, c - r * c, c + r * c, c + r * c], fill=f)
    disc(1.0, (12, 104, 60, 255)); disc(0.955, (246, 246, 240, 255)); disc(0.70, (12, 104, 60, 255)); disc(0.675, (250, 250, 246, 255))
    def arc(s, r, a0, a1, h, flip):
        f = _font(h * c)
        for i, ch in enumerate(s):
            a = math.radians(a0 + (a1 - a0) * i / (len(s) - 1)); t = Image.new("L", (int(h * c * 1.6),) * 2); ImageDraw.Draw(t).text((t.width / 2, t.height / 2), ch, 255, f, anchor="mm")
            t = t.rotate(-math.degrees(a) + (180 if flip else 0), Image.BICUBIC); x, y = c + r * c * math.sin(a), c - r * c * math.cos(a); im.paste((26, 26, 26, 255), (int(x - t.width / 2), int(y - t.height / 2)), t)
    arc("NEW ERA UNIVERSITY", 0.825, -100, 100, 0.19, False); arc("PHILIPPINES", 0.825, 236, 124, 0.19, True)
    for s in (-1, 1): d.ellipse([c + s * 0.80 * c - 5, c + 0.24 * c - 5, c + s * 0.80 * c + 5, c + 0.24 * c + 5], fill=(26, 26, 26, 255))
    for i in range(9): a = math.radians(-80 + 20 * i); d.polygon([(c + 0.20 * c * math.sin(a - 0.12), c - 0.05 * c - 0.20 * c * math.cos(a - 0.12)), (c + 0.56 * c * math.sin(a), c - 0.05 * c - 0.52 * c * math.cos(a)), (c + 0.20 * c * math.sin(a + 0.12), c - 0.05 * c - 0.20 * c * math.cos(a + 0.12))], fill=(222, 164, 44, 255))
    d.pieslice([c - 0.26 * c, c - 0.31 * c, c + 0.26 * c, c + 0.21 * c], 180, 360, fill=(222, 164, 44, 255))
    d.polygon([(c - 0.46 * c, c + 0.02 * c), (c, c + 0.12 * c), (c + 0.46 * c, c + 0.02 * c), (c + 0.46 * c, c + 0.26 * c), (c, c + 0.36 * c), (c - 0.46 * c, c + 0.26 * c)], fill=(168, 40, 44, 255)); d.line([(c, c + 0.12 * c), (c, c + 0.36 * c)], fill=(250, 250, 246, 255), width=int(0.02 * c))
    d.text((c, c + 0.47 * c), "1975", (26, 26, 26, 255), _font(0.15 * c), anchor="mm")
    return im.resize((size, size), Image.LANCZOS)


def maple(w, h, k, seed=3):
    """Strip floor of short maple staves running along the picture's width; k pixels per metre."""
    r = np.random.default_rng(seed); rows = max(1, int(round(h / (0.0605 * k)))); a = np.empty((h, w, 3), np.float32)
    base = np.array([228, 209, 173], np.float32); grain = r.normal(0, 1, (h, w)).astype(np.float32); grain = np.asarray(Image.fromarray(grain).filter(ImageFilter.BoxBlur(0)).resize((max(1, w // 14), h), Image.BOX).resize((w, h), Image.BICUBIC)) * 3.2
    edge = np.zeros((h, w), np.float32); ys = np.linspace(0, h, rows + 1).astype(int)
    for y0, y1 in zip(ys, ys[1:]):
        x = -int(r.uniform(0, 1.0) * k)
        while x < w:
            L = int(r.uniform(0.35, 1.25) * k); t = r.normal(0, 1); q = base * (1 + 0.043 * np.clip(t, -2.4, 2.4)); q = q + np.array([1.2, 0, -2.6]) * r.normal(0, 1.3)
            if r.random() < 0.035: q = q * 0.88
            a[y0:y1, max(0, x) : x + L] = q
            if x > 0: edge[y0:y1, x] = 0.16
            x += L
        edge[y0] += 0.13
    a = a * (1 - edge[..., None]) + grain[..., None] * np.array([1.0, 1.0, 1.1])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def clouds(w, h, *sizes, seed=1):
    """Soft blotches, about -2..2, built from blurred noise at the given sizes in pixels."""
    r = np.random.default_rng(seed); o = np.zeros((h, w), np.float32)
    for s in sizes:
        q = max(2, int(s / 3)); a = r.normal(0, 1, (h // q + 8, w // q + 8)).astype(np.float32)
        for ax in (0, 1, 0, 1): a = sum(k * np.roll(a, i, ax) for i, k in zip((-2, -1, 0, 1, 2), (1, 4, 6, 4, 1))) / 16
        b = np.asarray(Image.fromarray(a).resize(((w // q + 8) * q, (h // q + 8) * q), Image.BICUBIC))[2 * q : 2 * q + h, 2 * q : 2 * q + w]; o += b / max(1e-6, b.std())
    return o / math.sqrt(len(sizes))


class Court:
    """Paints a full court on a picture. Metres: x along the court, y across, both from the centre spot; the picture is seen from above with -y at its top."""

    def __init__(s, im, k): s.im, s.k, s.d = im, k, ImageDraw.Draw(im); s.cx, s.cy = im.width / 2, im.height / 2
    def p(s, x, y): return s.cx + x * s.k, s.cy + y * s.k
    def rect(s, x0, y0, x1, y1, c): a, b = s.p(min(x0, x1), min(y0, y1)), s.p(max(x0, x1), max(y0, y1)); s.d.rectangle([*a, *b], fill=c)
    def line(s, pts, w, c):
        pts = [np.array(s.p(*q)) for q in pts]
        for a, b in zip(pts, pts[1:]):
            v = b - a; n = np.array([-v[1], v[0]]) / max(1e-6, np.linalg.norm(v)) * w * s.k / 2; s.d.polygon([tuple(a + n), tuple(b + n), tuple(b - n), tuple(a - n)], fill=c)
    def arc(s, x, y, r, a0, a1, w, c, n=72): s.line([(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], w, c)

    def marks(s, c, key, w=0.05, three=True, restricted=True):
        for e in (-1, 1):
            X = lambda d: e * (14 - d)                                             # d metres in from the end line
            s.rect(X(0), -1.8, X(5.8), 1.8, key)
            for y in (-2.45, 2.45): s.line([(X(0), y), (X(5.8), y)], w, c)
            for y in (-1.8, 1.8): s.line([(X(0), y), (X(5.8), y)], w, c)
            s.line([(X(5.8), -2.475), (X(5.8), 2.475)], w, c); q = 180 if e > 0 else 0
            s.arc(X(5.8), 0, 1.8, q - 90, q + 90, w, c)
            if restricted: s.arc(X(1.575), 0, 1.25, q - 90, q + 90, w, c)
            if three:
                t = math.degrees(math.asin(6.6 / 6.75)); s.arc(X(1.575), 0, 6.75, q - t, q + t, w, c)
                for y in (-6.6, 6.6): s.line([(X(0), y), (X(1.575 + 6.75 * math.cos(math.radians(t))), y)], w, c)
        s.line([(0, -7.5), (0, 7.5)], w, c); s.arc(0, 0, 1.8, 0, 360, w, c)
        s.line([(-14, -7.5), (14, -7.5), (14, 7.5), (-14, 7.5), (-14, -7.5)], w, c)

    def words(s, items, y0, y1, c, up=1):
        """Block capitals between y0 (foot) and y1 (top); items = (letter, x0, x1)."""
        for ch, x0, x1 in items:
            for g in glyph(ch, 0.27 if ch != "I" else 1, 0.21): s.d.polygon([s.p(up * (x0 + u * (x1 - x0)), y1 + v * (y0 - y1)) for u, v in g], fill=c)


BAND = [("N", -8.62, -7.62), ("E", -7.5, -6.6), ("W", -6.55, -5.27), ("E", -4.85, -3.77), ("R", -3.68, -2.6), ("A", -2.55, -1.5), ("U", -1.05, -0.02), ("N", 0.1, 1.15), ("I", 1.27, 1.53), ("V", 1.6, 2.68), ("E", 2.77, 3.82), ("R", 3.92, 5.0), ("S", 5.08, 6.15), ("I", 6.27, 6.53), ("T", 6.6, 7.65), ("Y", 7.72, 8.8)]


def jpg(name, im, q=90):
    """Like parts.picture but as JPEG: the floors are large."""
    import os
    from kit import TEX
    p = os.path.join(TEX, name + ".jpg"); im.convert("RGB").save(p, quality=q, subsampling=0); return p


def hunters_floor(k=142):
    """The maple court of 28.7 x 17.64 m, seats side at the top of the picture."""
    w, h = int(28.7 * k), int(17.64 * k); im = maple(w, h, k); c = Court(im, k); white, green = (240, 240, 234), (22, 112, 66)
    for r in ((-14.5, -9, 14.5, -7.5), (-14.5, 7.5, 14.5, 9), (-14.5, -9, -14, 9), (14, -9, 14.5, 9)): c.rect(*r, green)
    c.marks(white, (104, 186, 100)); c.words(BAND, -7.72, -8.68, white); c.words(BAND, 7.72, 8.68, white, -1)
    # the mark reads from the seats: its wings point away from them
    mark(im, c.p(0, 0), k, -1); c.d = ImageDraw.Draw(im); c.line([(0, 0.42), (0, 3.4)], 0.05, white)
    t = Image.new("L", (int(4.7 * k), int(1.25 * k))); f = _font(1.5 * k, "/usr/share/fonts/truetype/freefont/FreeSansBoldOblique.ttf"); ImageDraw.Draw(t).text((t.width / 2, t.height / 2), "NET25", 255, f, anchor="mm")
    im.paste((226, 196, 44), tuple(int(v) for v in c.p(2.2, -7.05)), t.rotate(180)); s = seal(int(2.04 * k)).rotate(180); im.paste(s, tuple(int(v) for v in c.p(-5.75 - 1.02, 5.85 - 1.02)), s)
    a = np.asarray(im, np.float32); r = np.random.default_rng(5); a = a * (1 + 0.012 * clouds(w, h, 2.5 * k, 0.7 * k)[..., None])
    sc = Image.new("L", (w, h)); d = ImageDraw.Draw(sc)                                 # scuffs of rubber soles
    for _ in range(420): x, y, L, t = r.uniform(0, w), r.uniform(0, h), r.uniform(0.04, 0.35) * k, r.uniform(0, 6.28); d.line([(x, y), (x + L * math.cos(t), y + L * math.sin(t))], fill=int(r.uniform(10, 60)), width=int(r.integers(1, 4)))
    a = a * (1 - np.asarray(sc.filter(ImageFilter.GaussianBlur(1.0)), np.float32)[..., None] / 255 * 0.55)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def banner(name, w, h, kind):
    """Champions banner without people: soft light on the team colour and the one word that can be read on the real ones."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); u, v = x / w - 0.5, y / h
    lo, hi, floor = {"green": ((26, 96, 62), (226, 238, 230), (30, 36, 52)), "blue": ((22, 38, 140), (206, 224, 240), (52, 158, 138)), "dark": ((24, 32, 118), (150, 184, 226), (70, 96, 160))}[kind]
    glow = np.clip((1.55 if kind == "green" else 1.15) - 2.3 * np.abs(u) - 0.55 * np.abs(v - 0.42) + 0.012 * clouds(w, h, h / 2, h / 5), 0, 1)[..., None]; a = np.array(lo, np.float32) * (1 - glow) + np.array(hi, np.float32) * glow
    k = np.clip((v - (0.74 if kind == "green" else 0.90) + 0.16 * (1 - 4 * u * u) - 0.10) * 14, 0, 1)[..., None] * (0.85 if kind != "green" else 1.0); a = a * (1 - k) + np.array(floor, np.float32) * k
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    if kind != "green":                                                                    # the cloth it is mounted on shows at the top and the sides
        c = (22, 34, 118) if kind == "blue" else (18, 26, 92)
        for q in ((0, 0, 0.035, 1), (0.93, 0, 1, 1), (0, 0, 1, 0.035)): d.rectangle([q[0] * w, q[1] * h, q[2] * w, q[3] * h], fill=c)
        for i in range(9): e = h * (0.08 + 0.1 * i); d.line([(w * 0.93, e + h * 0.10), (w, e)], fill=(40, 54, 150), width=max(2, h // 90))
    f = _font(h * 0.4); t = Image.new("L", (int(w * 1.6), int(h * 0.5))); ImageDraw.Draw(t).text((t.width / 2, t.height / 2), "CHAMPIONS", 255, f, anchor="mm"); t = t.crop(t.getbbox()); tw, th = (0.84, 0.37) if kind == "green" else (0.66, 0.20); t = t.resize((int(w * tw), int(h * th)), Image.LANCZOS)
    at = (int(w * (0.5 - tw / 2)), int(h * (0.045 if kind == "green" else 0.62)))
    for i in range(int(h * 0.030), 0, -2): im.paste((10, 48, 26) if kind == "green" else (26, 30, 84), (at[0] - i // 2, at[1] + i), t)
    g = np.linspace(0, 1, t.height)[:, None, None]; top, bot = ((206, 246, 96), (52, 196, 70)) if kind == "green" else ((255, 255, 255), (196, 208, 246)); im.paste(Image.fromarray(np.repeat(np.array(top) * (1 - g) + np.array(bot) * g, t.width, 1).astype(np.uint8)), at, t)
    return look.define(name, "image", image=jpg(name, im.filter(ImageFilter.GaussianBlur(0.6))), roughness=0.45)


def small_pictures():
    """Glazing with louvre blades, scoreboard, shot clock, notice banner and the sign on the south wall."""
    r = np.random.default_rng(2); n = 20; w, h = 96, 14 * n; a = np.zeros((h, w, 3), np.float32)                # glass blades of a jalousie window against daylight
    for i in range(n):
        t = np.linspace(0, 1, 14)[:, None, None]; g = 0.80 + 0.13 * r.random(); a[i * 14 : i * 14 + 14] = (np.array([206, 218, 220]) * g) * (0.86 + 0.2 * t); a[i * 14 : i * 14 + 2] = (70, 78, 78); a[i * 14 + 12 : i * 14 + 14] = (246, 250, 250)
    a *= (0.93 + 0.07 * np.sin(np.linspace(0, 3.1, w)))[None, :, None]; look.define("louvre", "image", image=picture("sp_louvre", Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))), power=0.95, roughness=0.3)
    for i in range(n):                                                                       # the same with the blades shut
        t = np.linspace(0, 1, 14)[:, None, None]; g = 0.94 + 0.10 * r.random(); a[i * 14 : i * 14 + 14] = np.array([128, 136, 133]) * g * (0.90 + 0.14 * t); a[i * 14 : i * 14 + 2] = (66, 72, 71) if r.random() < 0.86 else (205, 214, 214)
    look.define("louvre_shut", "image", image=picture("sp_louvre_shut", Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))), power=0.10, roughness=0.35)
    im = Image.new("RGB", (512, 336), (118, 22, 30)); d = ImageDraw.Draw(im); f = _font(60, "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"); red = (255, 92, 56)
    for t, x, y, s in (("00:00", 256, 48, 64), ("0", 74, 150, 72), ("5", 170, 150, 50), ("0", 438, 150, 72), ("55", 92, 268, 70), ("92", 420, 268, 70)): d.text((x, y), t, red, _font(s, f.path), anchor="mm")
    for x, y, q in ((74, 204, 34), (170, 190, 40), (438, 204, 34), (92, 316, 44), (256, 316, 50), (420, 316, 44)): d.rectangle([x - q, y - 5, x + q, y + 5], fill=(232, 226, 222))
    for x in (60, 452): d.ellipse([x - 34, 20, x + 34, 88], fill=(238, 238, 234)); d.ellipse([x - 24, 30, x + 24, 78], outline=(120, 40, 40), width=4)
    d.polygon([(216, 118), (300, 110), (286, 138), (318, 172), (262, 158), (246, 176), (240, 146), (204, 134)], fill=(240, 236, 230)); look.define("scoreboard", "image", image=picture("sp_score", im), power=0.55, roughness=0.3)
    im = Image.new("RGB", (160, 160), (26, 14, 14)); d = ImageDraw.Draw(im); d.text((80, 44), "00:00", (255, 176, 60), _font(44, f.path), anchor="mm"); d.text((80, 108), "24", (255, 70, 40), _font(84, f.path), anchor="mm"); look.define("shot_clock", "image", image=picture("sp_clock", im), power=1.4, roughness=0.3)
    im = Image.new("RGB", (200, 214), (20, 44, 126)); d = ImageDraw.Draw(im); d.rectangle([30, 20, 170, 66], outline=(230, 230, 230), width=4, fill=(24, 18, 16)); d.text((100, 43), "10:00", (255, 190, 80), _font(36, f.path), anchor="mm"); d.rectangle([30, 100, 170, 190], outline=(230, 230, 230), width=4, fill=(24, 18, 16)); d.text((100, 146), "24", (255, 80, 40), _font(82, f.path), anchor="mm")
    look.define("court_clock", "image", image=picture("sp_clock2", im), power=0.6, roughness=0.4)
    im = Image.new("RGB", (220, 880), (196, 208, 232)); d = ImageDraw.Draw(im); d.rectangle([0, 0, 219, 26], fill=(26, 38, 120)); d.rectangle([0, 0, 10, 879], fill=(40, 56, 150)); d.rectangle([0, 862, 219, 879], fill=(206, 92, 50)); d.rectangle([40, 42, 184, 56], fill=(44, 52, 86)); d.rectangle([60, 66, 164, 76], fill=(44, 52, 86))
    y = 100
    while y < 846:                                                                       # lines of print too small to read
        if r.random() < 0.13: y += 14; continue
        x, e = 26, 26 + int(r.uniform(110, 172))
        while x < e: q = int(r.uniform(6, 22)); d.rectangle([x, y, min(x + q, e), y + 5], fill=(92, 102, 138)); x += q + 4
        y += 13
    look.define("notice", "image", image=picture("sp_notice", im), roughness=0.5)
    k = 260; im = Image.new("RGB", (int(3.6 * k), int(2.3 * k)), (216, 224, 238)); mark(im, (1.80 * k, 1.80 * k), k * 0.5, 1, False); d = ImageDraw.Draw(im); x = 0.51
    for c in "HUNTERS":
        for g in glyph(c, 0.27, 0.20): d.polygon([((x + u * 0.335) * k, (1.925 + v * 0.27) * k) for u, v in g], fill=(24, 24, 30))
        x += 0.373
    d.rectangle([0.47 * k, 1.84 * k, 0.84 * k, 1.90 * k], fill=(24, 24, 30))
    for i in (0, 1):
        g = seal(int(0.50 * k)); z = Image.new("L", g.size); ImageDraw.Draw(z).ellipse([0, 0, *g.size], fill=255); im.paste(Image.blend(g.convert("RGB"), Image.new("RGB", g.size, ((214, 200, 170), (190, 186, 200))[i]), 0.42), (int((1.18 + 0.62 * i) * k), int(0.08 * k)), z)
    d.rectangle([0, 0, im.width - 1, im.height - 1], outline=(38, 44, 66), width=5); look.define("hunters_sign", "image", image=jpg("sp_sign", im), roughness=0.4)


# ------------------------------------------------------------------ the HUNTERS gym
PAV = dict(x=-74.65, z=-21.6, y=9.45)      # centre spot of the court inside the west pavilion, floor level given by b_main
HL, SEATS, BALC = 14.35, 16.3, 12.6        # half length of the hall; its walls behind the seats (east) and behind the balcony (west), from the court's axis
PIERS_B = (-9.41, -5.25, -1.15, 3.05, 7.15, 11.35); PIERS_D = (-12.0, -7.2, -2.4, 2.4, 7.2, 12.0)
ROWS = [(10.35 + 0.78 * i, 0.70 + 0.335 * i) for i in range(5)] + [(14.25, 2.42), (14.75, 2.80)]         # front edge and height of each step of the seating


def ceiling(d):
    """Height of the roof lining at distance d from the nearest wall."""
    return 7.85 + 0.20 * min(d, 9.0)


def truss(K, mat, top, bot, n, r=0.045, w=0.028, first=0):
    """Lattice between two polylines given as functions of t = 0..1: verticals and alternating diagonals."""
    P = [np.array(top(i / n), float) for i in range(n + 1)]; Q = [np.array(bot(i / n), float) for i in range(n + 1)]
    def chord(S):
        a = 0
        for i in range(1, len(S)):
            if i == len(S) - 1 or np.linalg.norm(np.cross(S[i] - S[a], S[i + 1] - S[i])) > 1e-3: K.tube(mat, S[a], S[i], r, 4); a = i
    chord(P); chord(Q)
    for i in range(n + 1):
        if np.linalg.norm(P[i] - Q[i]) > 0.08: K.tube(mat, P[i], Q[i], w, 4)
        if i < n: K.tube(mat, *((P[i], Q[i + 1]) if (i + first) % 2 else (Q[i], P[i + 1])), w, 4)


def panes(K, F, u0, u1, v0, v1, n, shut=0.0, depth=0.11, frame="gym_frame"):
    """Jalousie window seen from inside: n panes behind slim mullions; `shut` is the share of panes with closed blades."""
    for i in range(n):
        a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n; F.quad("louvre_shut" if R.random() < shut else "louvre", a, b, v0, v1, -depth, [(0, (v0 % 2) / 2), (1, (v0 % 2) / 2), (1, (v0 % 2) / 2 + (v1 - v0) / 2), (0, (v0 % 2) / 2 + (v1 - v0) / 2)])
    for i in range(n + 1): u = u0 + (u1 - u0) * i / n; F.box(frame, max(u0, u - 0.035), min(u1, u + 0.035), v0, v1, -depth, -depth + 0.06)
    for v in (v0, v1): F.box(frame, u0, u1, max(v0, v - 0.03), min(v1, v + 0.03), -depth, -depth + 0.05)


def opened(K, F, mat, u0, u1, v0, v1, holes, reveal=0.11):
    from parts import wall_with_openings
    wall_with_openings(K, F, mat, u0, u1, v0, v1, [h for h in holes if h[0] >= u0 - 1e-6 and h[1] <= u1 + 1e-6 and h[2] >= v0 - 1e-6 and h[3] <= v1 + 1e-6], reveal)


def gym(K):
    X, Y, Z = PAV["x"], PAV["y"], PAV["z"]
    with K.transform(lambda a, b, c: (X - c, Y + b, Z + a)):      # a runs south along the court, c west towards the balcony; the seats are at negative c
        gym_shell(K); gym_seats(K); gym_balcony(K); gym_roof(K)
        for s in (-1, 1): gym_loge(K, s); gym_hoop(K, s)
        gym_things(K); gym_litter(K)


def gym_shell(K):
    K.group = "gym"; F0 = K.poly
    w, h = 28.7, 17.64
    F0("hunters_floor", [(-w / 2, 0, h / 2), (w / 2, 0, h / 2), (w / 2, 0, -h / 2), (-w / 2, 0, -h / 2)], (0, 1, 0), [(0, 0), (1, 0), (1, 1), (0, 1)])
    F0("gym_apron", [(-HL, 0, -8.9), (HL, 0, -8.9), (HL, 0, -8.82), (-HL, 0, -8.82)], (0, 1, 0)); F0("gym_apron", [(-10.85, 0, -10.2), (10.85, 0, -10.2), (10.85, 0, -8.9), (-10.85, 0, -8.9)], (0, 1, 0)); F0("gym_apron", [(-HL, 0, 8.82), (HL, 0, 8.82), (HL, 0, BALC), (-HL, 0, BALC)], (0, 1, 0))
    TOP = 7.9
    for s in (1, -1):                                                    # end walls: the south one carries the sign
        F = Wall(K, (s * HL, 0, 0), "x" if s > 0 else "X"); u = lambda y: -y if s > 0 else y; span = lambda a, b: tuple(sorted((u(a), u(b))))
        bays = [(a + 0.33, b - 0.33) for a, b in zip(PIERS_B, PIERS_B[1:])]; H = []
        low = bays[:3]; high = [bays[0], bays[2]] if s > 0 else bays[:3]
        for a, b in low: H.append((*span(a, b), 1.90, 2.90))
        for a, b in high: H.append((*span(a, b), 3.41, 5.40))
        H.append((*span(bays[3][0], 6.55), 4.27, 5.40)); H.append((*span(bays[4][0] + 0.2, bays[4][1]), 4.27, 5.40)); door = (*span(6.93, 7.78), 0.0, 2.25); L = span(-BALC, 16.3)
        lo, hi = span(-BALC, 8.9)
        opened(K, F, "gym_wall", lo, hi, 0.0, 2.90, H + [door], 0.11); opened(K, F, "gym_wall", *L, 3.41, 6.60, H, 0.11); F.quad("gym_wall", *L, 7.15, TOP); F.quad("gym_wall", lo, hi, 2.90, 3.41)
        F.box("gym_frame", *L, 6.62, 7.15, 0, 0.09); F.box("gym_line", *L, 6.585, 6.62, 0, 0.03)
        F.quad("gym_hall", door[0], door[1], 0, 2.25, -0.11); F.box("gym_door", *((door[1] - 0.42, door[1]) if s > 0 else (door[0], door[0] + 0.42)), 0, 2.2, -0.105, -0.07)
        K.group = "gym_d"
        for a, b in low: panes(K, F, *span(a, b), 1.90, 2.90, 4, 1.0 if s > 0 else 0.6)
        for a, b in high: panes(K, F, *span(a, b), 3.41, 5.40, 4, 1.0 if s > 0 else 0.6)
        panes(K, F, *span(bays[3][0], 6.55), 4.27, 5.40, 4, 0.9); panes(K, F, *span(bays[4][0] + 0.2, bays[4][1]), 4.27, 5.40, 4, 0.9)
        K.group = "gym"
        cuts = sorted([u(p) for p in PIERS_B[:4]]); ends = [lo] + [q for c in cuts for q in (c - 0.24, c + 0.24)] + [hi]
        for a, b in zip(ends[::2], ends[1::2]): F.box("gym_frame", a, b, 2.92, 3.39, 0, 0.12)
        for c in cuts: F.box("gym_frame", c - 0.24, c + 0.24, 0, 6.6, 0, 0.27, "tub")
        # wall pads, wrapped round the piers
        e0, e1 = span(-BALC + 0.3, 6.87); stops = [e0] + [q for c in cuts for q in (c - 0.31, c + 0.31)] + [e1]
        for i, (a, b) in enumerate(zip(stops, stops[1:])):
            pier = i % 2 == 1; m = 1 if pier else max(1, round((b - a) / 1.75))
            for j in range(m): p, q = a + (b - a) * j / m, a + (b - a) * (j + 1) / m; F.box("gym_pad", p + 0.008, q - 0.008, 0.05, 1.92, 0.0, 0.33 if pier else 0.07, "ub")
        if s > 0: F.box("gym_frame", *span(-4.88, -1.24), 3.45, 5.79, 0.0, 0.05, "fb"); F.quad("hunters_sign", *span(-4.86, -1.26), 3.47, 5.77, 0.055, UV)
    # wall behind the seats
    F = Wall(K, (0, 0, -SEATS), "Z"); F.quad("gym_dado", -HL, HL, 2.80, 3.37); F.quad("gym_wall", -HL, HL, 3.37, 6.60); F.quad("gym_wall", -HL, HL, 7.15, TOP); F.box("gym_frame", -HL, HL, 6.62, 7.15, 0, 0.09); F.box("gym_line", -HL, HL, 6.585, 6.62, 0, 0.03); F.box("gym_line", -HL, HL, 3.36, 3.38, 0, 0.012)
    for c in (-2.3, 2.3): F.box("gym_frame", c - 0.31, c + 0.31, 2.8, 6.6, 0, 0.24, "tub")
    # wall behind the balcony
    F = Wall(K, (0, 0, BALC), "z"); up = [(a + 0.35, b - 0.35, 4.92, 5.78) for a, b in zip(PIERS_D, PIERS_D[1:])]; dn = [(a + 0.35, b - 0.35, 1.35, 2.75) for a, b in zip(PIERS_D, PIERS_D[1:])]
    opened(K, F, "gym_wall", -HL, HL, 0, 3.3, dn); opened(K, F, "gym_wall", -HL, HL, 3.3, 7.15, up); F.quad("gym_wall", -HL, HL, 7.22, TOP); F.box("gym_line", -HL, HL, 7.15, 7.22, 0, 0.05)
    for c in PIERS_D: F.box("gym_frame", c - 0.25, c + 0.25, 0, TOP, 0, 0.22, "tub")
    K.group = "gym_d"
    for a, b, c, d in up + dn: panes(K, F, a, b, c, d, 5, 0.35)
    K.group = "gym"
    col(K, -HL, HL, -0.3, 0.0, -SEATS, BALC)
    for s in (-1, 1): col(K, *sorted((s * (HL - 0.07), s * (HL + 0.3))), 0, 7.5, -SEATS, BALC)
    col(K, -HL, HL, 0, 7.5, BALC - 0.02, BALC + 0.3); col(K, -HL, HL, 2.8, 7.5, -SEATS - 0.3, -SEATS + 0.02)


def gym_seats(K):
    """Concrete steps with bucket seats in the three colours of the flag, a stair in the middle and one at each side."""
    K.group = "gym"; E = 9.7; edge = [y for y, _ in ROWS] + [SEATS]; hgt = [v for _, v in ROWS]
    for s in (-1, 1):
        a0, a1 = sorted((s * 0.69, s * E))
        K.box("gym_conc", a0, a1, 0, 1.45, -10.35, -10.2, "y")                                                          # parapet in front of the first row
        for i, f in enumerate(hgt):
            K.poly("gym_tread", [(a0, f, -edge[i]), (a1, f, -edge[i]), (a1, f, -edge[i + 1]), (a0, f, -edge[i + 1])], (0, 1, 0))
            if i: K.poly("gym_conc", [(a0, hgt[i - 1], -edge[i]), (a1, hgt[i - 1], -edge[i]), (a1, f, -edge[i]), (a0, f, -edge[i])], (0, 0, 1))
        # cheeks of the stairs, stepping up with the rows
        for x, n in ((s * E, s), (s * 0.69, -s)):
            for i, f in enumerate(hgt[:-1]): K.poly("gym_conc", [(x, 0 if n == s else max(0, f - 0.4), -edge[i]), (x, 0 if n == s else max(0, f - 0.4), -edge[i + 1]), (x, f, -edge[i + 1]), (x, f, -edge[i])], (n, 0, 0))
            K.poly("gym_conc", [(x, 0, -10.2), (x, 0, -10.35), (x, 1.45, -10.35), (x, 1.45, -10.2)], (n, 0, 0))
    def flight(x0, x1):
        y = 0.0; steps = [(9.98 + 0.28 * i, 0.175 * (i + 1)) for i in range(4)]
        for (e, f), (_, g) in zip(ROWS[1:], ROWS): steps += [(e - 0.28 if e < 14 else e - 0.2, (f + g) / 2), (e, f)]
        for i, (e, f) in enumerate(steps):
            nx = steps[i + 1][0] if i + 1 < len(steps) else SEATS; K.poly("gym_conc", [(x0, y, -e), (x1, y, -e), (x1, f, -e), (x0, f, -e)], (0, 0, 1)); K.poly("gym_tread", [(x0, f, -e), (x1, f, -e), (x1, f, -nx), (x0, f, -nx)], (0, 1, 0)); y = f
        g, K.group = K.group, "COL"; K.poly("none", [(x0, 0, -9.85), (x1, 0, -9.85), (x1, 2.8, -14.8), (x0, 2.8, -14.8)], (0, 1, 0)); K.group = g
    flight(-0.69, 0.69)
    for s in (-1, 1): flight(*sorted((s * E, s * 10.85)))
    for s in (-1, 1): K.poly("gym_conc", [(s * 0.69, 0, -9.98), (s * 0.69, 0, -10.2), (s * 0.69, 0.35, -10.2), (s * 0.69, 0.175, -9.98)], (s, 0, 0))
    for s in (-1, 1): K.box("gym_pad", *sorted((s * 0.60, s * 0.76)), 0.02, 1.47, -10.42, -10.08, "y")
    col(K, -E, -0.69, 0, 1.45, -10.35, -10.2); col(K, 0.69, E, 0, 1.45, -10.35, -10.2); col(K, -10.85, 10.85, 2.5, 2.8, -SEATS, -14.75)
    for a0, a1 in ((-E, -0.69), (0.69, E)):                                                                              # rows full of seats: solid, so that nobody drops through them to the floor below; the last step is free
        for i, f in enumerate(hgt[:6]): col(K, a0, a1, 0, f + (1.2 if i < 5 else 0), -edge[i + 1], -edge[i])
    K.group = "gym_d"
    for i in range(5):
        for s in (-1, 1):
            for j in range(18):
                x = s * (0.98 + 0.497 * j); seat(K, "seat_white" if abs(x) < 3.2 else "seat_red" if s > 0 else "seat_green", x, hgt[i], -(edge[i + 1] - 0.16))


def sheet(K, m, q, n, t=0.005):
    """Thin sheet seen from both sides; a twisted quad is cut along the same diagonal on both."""
    q = [np.array(p, float) for p in q]; o = np.array(n, float); o = o / np.linalg.norm(o)
    for tri in ([q[0], q[1], q[2]], [q[0], q[2], q[3]])[: len(q) - 2]: K.poly(m, tri, tuple(o)); K.poly(m, [p - o * t for p in tri], tuple(-o))


def seat(K, m, x, y, z):
    """Moulded bucket seat facing +z on a short bracket; z is the back edge."""
    w = 0.215; P = [(0.40, 0.385), (0.37, 0.415), (0.06, 0.375), (0.0, 0.43), (-0.045, 0.74)]            # (forward, height) along the middle of the shell
    for i, ((a, b), (c, d)) in enumerate(zip(P, P[1:])):
        f0, f1 = (0.86 if i == 0 else 1.0), (0.92 if i == 3 else 1.0)
        q = [(x - w * f0, y + b, z + a), (x + w * f0, y + b, z + a), (x + w * f1, y + d, z + c), (x - w * f1, y + d, z + c)]; up = (0, 0.6, 1); K.poly(m, q, up if i else (0, 0.3, 1))
        if i > 1: K.poly(m, [(p[0], p[1], p[2] - 0.004) for p in q], (0, -0.2, -1))
    K.poly(m, [(x + w * k, y + 0.3646 + 0.0459 * d, z + d) for k, d in ((-0.85, 0.39), (0.85, 0.39), (0.99, 0.365), (0.99, 0.03), (-0.99, 0.03), (-0.99, 0.365))], (0, -1, 0))
    for s in (-1, 1):
        q = [(x + s * w, y + 0.375, z + 0.06), (x + s * w, y + 0.43, z), (x + s * w, y + 0.47, z + 0.10), (x + s * w, y + 0.44, z + 0.30)]; K.poly(m, q, (s, 0, 0)); K.poly(m, [(a - s * 0.012, b, c) for a, b, c in q], (-s, 0, 0))
    K.box("gym_black", x - 0.03, x + 0.03, y, y + 0.38, z + 0.10, z + 0.16, "yY")


def gym_loge(K, s):
    """Box beside the seats: a room at court level, an open balcony over it, four steps down to the top landing of the seats."""
    K.group = "gym"; I, O = 10.85, HL; q = lambda a, b: tuple(sorted((s * a, s * b))); F = Wall(K, (0, 0, -8.9), "Z"); d0, d1 = q(11.66, 13.2)
    opened(K, F, "gym_wall", *q(I, O), 0, 3.5, [(d0, d1, 0, 2.2)], 0.2); G = Wall(K, (s * I, 0, 0), "x" if s > 0 else "X"); g = (lambda c: c) if s > 0 else (lambda c: -c)
    G.quad("gym_wall", *sorted((g(-SEATS), g(-8.9))), 0, 3.5); G.box("gym_line", *sorted((g(-SEATS), g(-8.9))), 2.80, 2.84, 0, 0.01); F.box("gym_line", *q(I, O), 3.46, 3.5, 0, 0.012)
    # lit passage behind the door
    r0, r1 = q(11.3, 13.8); K.poly("gym_apron", [(r0, 0, -9.1), (r1, 0, -9.1), (r1, 0, -12.6), (r0, 0, -12.6)], (0, 1, 0)); K.poly("gym_room", [(r0, 0, -12.6), (r1, 0, -12.6), (r1, 2.7, -12.6), (r0, 2.7, -12.6)], (0, 0, 1)); K.poly("gym_foil", [(r0, 2.7, -9.1), (r1, 2.7, -9.1), (r1, 2.7, -12.6), (r0, 2.7, -12.6)], (0, -1, 0))
    for x, n in ((r0, 1), (r1, -1)): K.poly("gym_room", [(x, 0, -9.1), (x, 0, -12.6), (x, 2.7, -12.6), (x, 2.7, -9.1)], (n, 0, 0))
    K.poly("gym_room", [(r0, 0, -9.1), (d0, 0, -9.1), (d0, 2.7, -9.1), (r0, 2.7, -9.1)], (0, 0, -1)); K.poly("gym_room", [(d1, 0, -9.1), (r1, 0, -9.1), (r1, 2.7, -9.1), (d1, 2.7, -9.1)], (0, 0, -1)); K.poly("gym_room", [(d0, 2.2, -9.1), (d1, 2.2, -9.1), (d1, 2.7, -9.1), (d0, 2.7, -9.1)], (0, 0, -1))
    K.box("gym_dim", s * 12.4 - 0.6, s * 12.4 + 0.6, 2.60, 2.64, -11.1, -10.95, "Y")
    if s > 0: K.box("gym_door", 12.10, 13.0, 0, 2.1, -12.6, -12.555, "z"); K.box("gym_frame", 12.02, 13.08, 2.1, 2.18, -12.6, -12.54, "z"); [K.box("gym_frame", *q_, 0, 2.1, -12.6, -12.54, "z") for q_ in ((12.02, 12.10), (13.0, 13.08))]          # to the corridor of the 4th floor, see the portals in places.py
    # balcony floor with its kerb, corner column, beams
    K.poly("gym_tread", [(s * I, 3.5, -8.9), (s * O, 3.5, -8.9), (s * O, 3.5, -SEATS), (s * I, 3.5, -SEATS)], (0, 1, 0)); K.box("gym_wall", *q(I + 0.3, O), 3.5, 3.6, -9.02, -8.9, "y"); K.box("gym_wall", *q(I, I + 0.12), 3.5, 3.6, -15.0, -9.3, "y")
    K.box("gym_frame", *q(I - 0.12, I + 0.38), 0, 7.9, -9.32, -8.86, "yY"); K.box("gym_frame", *q(I, I + 0.22), 6.62, 7.15, -SEATS, -9.32); K.box("gym_frame", *q(I + 0.38, O), 6.55, 7.15, -9.18, -8.92); K.box("gym_frame", *q(I, I + 0.14), 5.98, 6.05, -15.0, -9.32)
    K.group = "gym_d"; n = 40
    for i in range(n): c = -9.42 - (15.0 - 9.42) * (i + 0.5) / n; K.box("gym_frame", *q(I + 0.03, I + 0.09), 6.05, 6.62, c - 0.03, c + 0.03, "yY")
    K.box("gym_frame", *q(I, I + 0.14), 3.5, 6.62, -15.12, -15.0, "yY")
    rail3 = lambda pts: rail(K, "gym_white", pts, 0.92, 0.022, 2, 1.45)
    rail3([(s * (I + 0.45), 3.6, -8.96), (s * O, 3.6, -8.96)]); rail3([(s * (I + 0.06), 3.6, -9.35), (s * (I + 0.06), 3.6, -14.95)]); rail3([(s * (I + 0.02), 3.5, -15.06), (s * 9.85, 2.8, -15.06)])
    K.group = "gym"
    for i in range(4):
        x0, x1 = q(I - 0.28 * i, I - 0.28 * (i + 1)); f = 3.5 - 0.175 * (i + 1); K.box("gym_conc", x0, x1, 2.8, f, -SEATS, -15.1, "yz" + ("X" if s > 0 else "x"), "gym_tread") if f > 2.81 else None
        x = s * (I - 0.28 * i); K.poly("gym_conc", [(x, f, -SEATS), (x, f, -15.1), (x, f + 0.175, -15.1), (x, f + 0.175, -SEATS)], (-s, 0, 0))
    col(K, *q(I - 0.12, 11.62), 0, 3.5, -9.1, -8.86); col(K, *q(13.24, O), 0, 3.5, -9.1, -8.86); col(K, *q(11.0, 11.3), 0, 2.7, -12.6, -9.1); col(K, *q(13.8, O), 0, 2.7, -12.6, -9.1); col(K, *q(11.3, 13.8), 0, 2.7, -12.9, -12.6)
    col(K, *q(I, O), 3.2, 3.5, -SEATS, -8.9); col(K, *q(I, O), 3.5, 4.6, -9.05, -8.9); col(K, *q(I, I + 0.12), 3.5, 4.6, -15.0, -8.9); col(K, *q(I - 0.02, I), 0, 2.6, -SEATS, -10.2)
    gg, K.group = K.group, "COL"; K.poly("none", [(s * I, 3.5, -SEATS), (s * I, 3.5, -15.1), (s * 9.7, 2.8, -15.1), (s * 9.7, 2.8, -SEATS)], (0, 1, 0)); K.group = gg


def gym_balcony(K):
    """Concrete balcony along the west wall: its middle part steps back, small square openings run under the handrail."""
    K.group = "gym"; f, u, t = 3.45, 3.27, 4.43; C, S_ = 8.6, 8.15; xs = [-13.3, -6.7, -6.05, 6.05, 6.7, 13.3]; zs = [S_, S_, C, C, S_, S_]
    st = [((7.0, 10.6), (11.25, 12.5)), ((-12.65, -9.0), (11.25, 12.5))]                                                  # stair wells
    from shapely.geometry import Polygon, box
    deck = Polygon([*zip(xs, zs), (13.3, BALC), (-13.3, BALC)]); wells = [box(a, c, b, d) for (a, b), (c, d) in st]; open_ = deck
    for w in wells: open_ = open_.difference(w)
    K.flat("gym_tread", open_, f); K.flat("gym_wall", open_, u, -1)
    for w in wells:
        r = list(w.exterior.coords)
        cx, cz = w.centroid.x, w.centroid.y
        for (a, b), (c, d) in zip(r, r[1:]): K.poly("gym_wall", [(a, u, b), (c, u, d), (c, f, d), (a, f, b)], (cx - (a + c) / 2, 0, cz - (b + d) / 2))
    for i in range(5):                                                                                                     # parapet, outside and inside face with openings
        a, b = np.array([xs[i], zs[i]]), np.array([xs[i + 1], zs[i + 1]]); L = np.linalg.norm(b - a); e = (b - a) / L; n = np.array([e[1], -e[0]]); m = max(1, round(L / 0.565)); th = 0.12
        P = lambda s, v, d: (a[0] + e[0] * s + n[0] * d, v, a[1] + e[1] * s + n[1] * d)
        H = [(L * (j + 0.12), L * (j + 0.88)) for j in range(m)]; H = [(p / m, q / m) for p, q in H] if L > 1 else []; v0, v1 = 4.02, 4.26
        for d, s in ((0, 1), (-th, -1)):
            bot = u if s > 0 else f; N = (n[0] * s, 0, n[1] * s); Q = lambda s0, s1, y0, y1: K.poly("gym_frame", [P(s0, y0, d), P(s1, y0, d), P(s1, y1, d), P(s0, y1, d)], N)
            Q(0, L, bot, v0 if H else t)
            if H:
                Q(0, L, v1, t); c = 0
                for p, q in H + [(L, L)]: Q(c, p, v0, v1); c = q
        K.poly("gym_frame", [P(0, t, 0), P(L, t, 0), P(L, t, -th), P(0, t, -th)], (0, 1, 0))
        for p, q in H:
            K.poly("gym_frame", [P(p, v0, 0), P(q, v0, 0), P(q, v0, -th), P(p, v0, -th)], (0, 1, 0)); K.poly("gym_frame", [P(p, v1, 0), P(q, v1, 0), P(q, v1, -th), P(p, v1, -th)], (0, -1, 0))
            for w, s in ((p, 1), (q, -1)): K.poly("gym_frame", [P(w, v0, 0), P(w, v1, 0), P(w, v1, -th), P(w, v0, -th)], (e[0] * s, 0, e[1] * s))
        g, K.group = K.group, "COL"; K.poly("none", [P(0, u, 0), P(L, u, 0), P(L, t + 0.2, 0), P(0, t + 0.2, 0)], (n[0], 0, n[1])); K.poly("none", [P(0, f, -th), P(L, f, -th), P(L, t + 0.2, -th), P(0, t + 0.2, -th)], (-n[0], 0, -n[1])); K.group = g
    for x, s in ((-13.3, -1), (13.3, 1)): K.box("gym_frame", *sorted((x, x - s * 0.12)), u, t, S_, BALC, "yz"); col(K, *sorted((x, x - s * 0.12)), u, t + 0.2, S_, BALC)
    for c in PIERS_D[1:5]:                                                                                                  # cantilevers that taper towards the edge
        w = 0.15; k = C + 0.15 if abs(c) < 6 else S_ + 0.15; p = [(k, u), (BALC, u), (BALC, u - 0.55), (k, u - 0.16)]
        for s in (-1, 1): K.poly("gym_wall", [(c + s * w, y, z) for z, y in p], (s, 0, 0))
        K.poly("gym_wall", [(c - w, u - 0.16, k), (c + w, u - 0.16, k), (c + w, u - 0.55, BALC), (c - w, u - 0.55, BALC)], (0, -1, -0.1)); K.poly("gym_wall", [(c - w, u - 0.16, k), (c + w, u - 0.16, k), (c + w, u, k), (c - w, u, k)], (0, 0, -1))
    # room at the south end of the balcony
    F = Wall(K, (0, 0, 10.2), "z"); K.box("gym_frame", 11.45, HL, f + 0.004, 6.75, 10.2, BALC, "XZ"); F.quad("gym_door", -12.5, -11.7, f, 5.98, 0.004); F.box("gym_frame", -12.58, -11.62, 5.98, 6.05, 0, 0.03)
    col(K, 11.45, HL, f, 6.75, 10.2, BALC)
    g, K.group = K.group, "COL"; K.flat("none", open_, f); K.group = g
    # stairs against the west wall, both rising towards the north
    K.group = "gym_d"
    for a0, a1 in ((11.9, 7.0), (-7.75, -12.65)):
        n = 20; r, tr = f / n, (a0 - a1) / (n - 1)
        for i in range(n):
            x = a0 - tr * i; K.poly("gym_conc", [(x, r * i, 11.3), (x, r * i, 12.45), (x, r * (i + 1), 12.45), (x, r * (i + 1), 11.3)], (1, 0, 0))
            if i < n - 1: K.poly("gym_tread", [(x, r * (i + 1), 11.3), (x, r * (i + 1), 12.45), (x - tr, r * (i + 1), 12.45), (x - tr, r * (i + 1), 11.3)], (0, 1, 0))
        st_ = [(a0 + 0.03, 0), (a0 + 0.03, r + 0.05), (a1, f + 0.05), (a1, f - 0.32), (a0 - 0.45, 0)]; K.poly("gym_conc", [(a, b, 11.3) for a, b in st_], (0, 0, -1)); K.poly("gym_conc", [(a, b, 11.36) for a, b in st_], (0, 0, 1)); K.poly("gym_conc", [(a0 + 0.03, r + 0.05, 11.3), (a1, f + 0.05, 11.3), (a1, f + 0.05, 11.36), (a0 + 0.03, r + 0.05, 11.36)], (0, 1, 0)); K.poly("gym_conc", [(a0 + 0.03, 0, 11.3), (a0 + 0.03, 0, 11.36), (a0 + 0.03, r + 0.05, 11.36), (a0 + 0.03, r + 0.05, 11.3)], (1, 0, 0)); K.poly("gym_conc", [(a0 - 0.45, 0, 11.3), (a1, f - 0.32, 11.3), (a1, f - 0.32, 12.45), (a0 - 0.45, 0, 12.45)], (-0.6, -1, 0)); K.poly("gym_conc", [(a1, f - 0.32, 11.3), (a1, f - 0.32, 12.45), (a1, f, 12.45), (a1, f, 11.3)], (-1, 0, 0))
        m = 26
        for i in range(m + 1): t_ = i / m; x, y = a0 + (a1 - a0) * t_, f * t_; K.box("gym_steel", x - 0.008, x + 0.008, y + 0.02, y + 0.95, 11.255, 11.271, "y")
        K.tube("gym_steel", (a0, 0.95, 11.263), (a1, f + 0.95, 11.263), 0.025, 4); K.tube("gym_steel", (a0, 0.12, 11.263), (a1, f + 0.12, 11.263), 0.015, 4)
        g, K.group = K.group, "COL"; K.poly("none", [(a0 + 0.1, 0, 11.3), (a0 + 0.1, 0, 12.5), (a1, f, 12.5), (a1, f, 11.3)], (0, 1, 0)); K.poly("none", [(a0, 0, 11.27), (a1, f - 0.3, 11.27), (a1, f + 0.95, 11.27), (a0, 0.95, 11.27)], (0, 0, -1)); K.group = g
    for (a, b), (c, d) in st: rail(K, "gym_steel", [(b, f, c - 0.03), (a, f, c - 0.03)], 0.95, 0.022, 2, 1.2); rail(K, "gym_steel", [(b + 0.03, f, c), (b + 0.03, f, d)], 0.95, 0.022, 2, 1.2); col(K, a, b, f, f + 1, c - 0.06, c); col(K, b, b + 0.06, f, f + 1, c, d)
    K.group = "gym"


def gym_roof(K):
    """Hipped roof seen from below: silver lining, purlins, trusses across the hall, half trusses in the hips, a raised square in the middle."""
    K.group = "gym"; c0, c1 = -SEATS, BALC; D = 9.0; hi = ceiling(D); i = (-HL + D, HL - D, c0 + D, c1 - D); o = (-HL, HL, c0, c1); lo = ceiling(0)
    J = [(i[0], i[2]), (i[1], i[2]), (i[1], i[3]), (i[0], i[3])]; W = [(o[0], o[2]), (o[1], o[2]), (o[1], o[3]), (o[0], o[3])]; mid = ((i[0] + i[1]) / 2, (i[2] + i[3]) / 2)
    for a in range(4): b = (a + 1) % 4; K.poly("gym_foil", [(W[a][0], lo, W[a][1]), (W[b][0], lo, W[b][1]), (J[b][0], hi, J[b][1]), (J[a][0], hi, J[a][1])], (0, -1, 0))
    cap = 10.30
    for a in range(4): b = (a + 1) % 4; n = (mid[0] - (J[a][0] + J[b][0]) / 2, 0, mid[1] - (J[a][1] + J[b][1]) / 2); K.poly("gym_foil", [(J[a][0], hi, J[a][1]), (J[b][0], hi, J[b][1]), (J[b][0], cap, J[b][1]), (J[a][0], cap, J[a][1])], n); K.poly("gym_foil", [(J[a][0], cap, J[a][1]), (J[b][0], cap, J[b][1]), (mid[0], 11.6, mid[1])], (0, -1, 0))
    K.group = "gym_d"; m = "gym_steel"
    for k in range(12):                                                                                                    # purlins run round the four slopes
        d = 0.10 + 0.76 * k; y = ceiling(d) - 0.17
        for z in (c0 + d, c1 - d): K.box(m, -HL + d, HL - d, y, y + 0.15, z - 0.03, z + 0.03, "xXY")
        for x in (-HL + d, HL - d): K.box(m, x - 0.03, x + 0.03, y, y + 0.15, c0 + d, c1 - d, "zZY")
    for k in range(1, 7):
        t = k / 7
        for z in (i[2] + (mid[1] - i[2]) * t, i[3] + (mid[1] - i[3]) * t): K.box(m, i[0] + (mid[0] - i[0]) * t, i[1] + (mid[0] - i[1]) * t, cap + 1.3 * t - 0.16, cap + 1.3 * t - 0.02, z - 0.03, z + 0.03, "xXY")
    Tz = lambda z, x: ceiling(min(z - c0, c1 - z, HL - abs(x))) - 0.20; low = lambda z: 7.20 + 0.10 * min(z - c0, c1 - z, 6.25)
    span = c1 - c0
    for x in (-7.68, -3.84, 0.0, 3.84, 7.68): truss(K, m, lambda t: (x, Tz(c0 + 0.12 + (span - 0.24) * t, x), c0 + 0.12 + (span - 0.24) * t), lambda t: (x, low(c0 + 0.12 + (span - 0.24) * t), c0 + 0.12 + (span - 0.24) * t), 24)
    for sx in (-1, 1):
        for sz, e in ((c0, 1), (c1, -1)):                                                                                     # hips
            p = lambda t: (sx * (HL - 0.1 - (D + 0.1) * t), sz + e * (0.1 + (D + 0.1) * t)); truss(K, m, lambda t: (p(t)[0], ceiling(0.1 + D * t) - 0.2, p(t)[1]), lambda t: (p(t)[0], 7.20 + 0.62 * min(1, t * D / 6.25), p(t)[1]), 11, 0.05)
        for z in (-5.8, -1.98, 1.85, 5.68, 9.5):                                                                             # half trusses towards the end walls
            z = -z; truss(K, m, lambda t: (sx * (HL - 0.12 - 6.55 * t), ceiling(0.12 + 6.55 * t) - 0.2, z), lambda t: (sx * (HL - 0.12 - 6.55 * t), 7.20 + 0.62 * t, z), 6)
        for sz, e in ((c0, 1), (c1, -1)): x = sx * 11.52; q = HL - 11.52; truss(K, m, lambda t: (x, ceiling(0.12 + (q - 0.12) * t) - 0.2, sz + e * (0.12 + (q - 0.12) * t)), lambda t: (x, 7.20 + 0.1 * q * t, sz + e * (0.12 + (q - 0.12) * t)), 3)
    for z in (c0 + 0.45, c1 - 0.45):                                                                                        # bracing between the trusses, shaped like a row of tents
        K.tube(m, (-11.5, 7.22, z), (11.5, 7.22, z), 0.035, 4); xs = [-11.52, -7.68, -3.84, 0, 3.84, 7.68, 11.52]
        for a, b in zip(xs, xs[1:]): c = (a + b) / 2; K.tube(m, (a, 7.22, z), (c, 7.75, z), 0.03, 4); K.tube(m, (c, 7.75, z), (b, 7.22, z), 0.03, 4)
    for sx in (-1, 1):
        x = sx * (HL - 0.45); zs = [c0 + 2.9, -9.5, -5.68, -1.85, 1.98, 5.8, c1 - 2.9]; K.tube(m, (x, 7.22, zs[0]), (x, 7.22, zs[-1]), 0.035, 4)
        for a, b in zip(zs, zs[1:]): c = (a + b) / 2; K.tube(m, (x, 7.22, a), (x, 7.75, c), 0.03, 4); K.tube(m, (x, 7.75, c), (x, 7.22, b), 0.03, 4)
    mz = -1.85; K.tube(m, (-7.68, low(mz), mz), (7.68, low(mz), mz), 0.035, 4)
    for a, b in zip((-7.68, -3.84, 0, 3.84), (-3.84, 0, 3.84, 7.68)): c = (a + b) / 2; K.tube(m, (a, low(mz), mz), (c, Tz(mz, c), mz), 0.03, 4); K.tube(m, (c, Tz(mz, c), mz), (b, low(mz), mz), 0.03, 4)
    for a, b in (((-7.68, c0 + 0.4), (-3.84, c0 + 6)), ((7.68, c0 + 0.4), (3.84, c0 + 6)), ((-3.84, c1 - 6), (-7.68, c1 - 0.4)), ((3.84, c1 - 6), (7.68, c1 - 0.4)), ((0, c0 + 0.4), (3.84, c0 + 6)), ((0, c1 - 0.4), (-3.84, c1 - 6))): K.tube(m, (a[0], Tz(a[1], a[0]) - 0.05, a[1]), (b[0], Tz(b[1], b[0]) - 0.05, b[1]), 0.012, 3)
    # round high-bay lamps under the trusses, square panels near the balcony, ceiling fans between them
    for x in (-11.52, -7.68, -3.84, 0, 3.84, 7.68, 11.52):
        for y in (14.6, 12.5, 10.4, 6.15, 1.85, -2.45, -5.7):
            if abs(x) > 11 and y in (14.6, -5.7): continue
            z = -y; b = min(low(z) if abs(x) < 9 else 7.35, 7.75) - 0.42; lamp(K, x, b, z)
    for x in (-7.68, -3.84, 0, 3.84, 7.68): K.box("gym_white", x - 0.17, x + 0.17, 7.02, 7.08, 8.5, 9.6); K.poly("gym_tube", [(x - 0.15, 7.012, 8.52), (x + 0.15, 7.012, 8.52), (x + 0.15, 7.012, 9.58), (x - 0.15, 7.012, 9.58)], (0, -1, 0))
    for x in (-9.6, -5.76, -1.92, 1.92, 5.76, 9.6):
        for z in (-12.0, 8.0): fan(K, x, 6.42, z)


def lamp(K, x, y, z, r=0.20):
    n = 10; ring = lambda q, h: [(x + q * math.cos(2 * math.pi * i / n), h, z + q * math.sin(2 * math.pi * i / n)) for i in range(n)]
    K.poly("gym_white", ring(r, y), (0, -1, 0)); K.poly("gym_lamp", ring(r * 0.86, y - 0.006), (0, -1, 0)); K.cyl("gym_white", (x, z), r, y, y + 0.16, n, r * 0.62, True); K.box("gym_black", x - 0.06, x + 0.06, y + 0.16, y + 0.30, z - 0.06, z + 0.06, "y"); K.box("gym_steel", x - 0.008, x + 0.008, y + 0.30, y + 0.45, z - 0.008, z + 0.008, "yY")


def fan(K, x, y, z, r=0.70):
    K.tube("gym_white", (x, y + 0.05, z), (x, y + 1.35, z), 0.014, 4); K.cyl("gym_white", (x, z), 0.11, y - 0.05, y + 0.06, 8); K.poly("gym_white", [(x + 0.11 * math.cos(math.pi * i / 4), y - 0.05, z + 0.11 * math.sin(math.pi * i / 4)) for i in range(8)], (0, -1, 0)); t0 = R.uniform(0, 2)
    for k in range(3):
        t = t0 + k * 2.094; u, v = math.cos(t), math.sin(t); q = [(x + u * a - v * b, y + d, z + v * a + u * b) for a, b, d in ((0.1, -0.05, 0.012), (r, -0.075, 0.018), (r, 0.075, -0.018), (0.1, 0.05, -0.012))]; sheet(K, "gym_white", q, (0, 1, 0))


def ring_net(K, c, rim="rim", net="net"):
    """Ring of 45 cm with its net; c is the centre of the ring."""
    x, y, z = c; n = 14; P = lambda q, h, i: (x + q * math.cos(2 * math.pi * i / n), y + h, z + q * math.sin(2 * math.pi * i / n))
    for i in range(n): K.tube(rim, P(0.235, 0, i), P(0.235, 0, i + 1), 0.012, 4)
    for i in range(n):
        for (q0, h0, s0), (q1, h1, s1) in zip(((0.228, -0.01, 0), (0.185, -0.15, 0.5), (0.145, -0.30, 1), (0.12, -0.43, 1.5)), ((0.185, -0.15, 0.5), (0.145, -0.30, 1), (0.12, -0.43, 1.5))):
            for sg in (1, -1): K.tube(net, P(q0, h0, i + sg * s0), P(q1, h1, i + sg * s1), 0.0035, 3)


def gym_hoop(K, s):
    """Glass backboard hung from the roof on a white lattice mast, with a shot clock over it. Board face 1.2 m inside the end line."""
    K.group = "gym_d"; x = s * 12.8
    F = Wall(K, (x, 0, 0), "x" if s > 0 else "X"); w = "gym_white"
    F.quad("board_glass", -0.88, 0.88, 2.92, 3.93, 0.0); F.quad("board_glass", 0.88, -0.88, 2.92, 3.93, -0.012)
    for a, b, c, d in ((-0.9, 0.9, 3.91, 3.96), (-0.9, -0.85, 2.9, 3.96), (0.85, 0.9, 2.9, 3.96), (-0.9, 0.9, 2.9, 2.95)): F.box(w, a, b, c, d, -0.03, 0.006)
    for a, b, c, d in ((-0.295, 0.295, 3.46, 3.51), (-0.295, -0.245, 3.06, 3.46), (0.245, 0.295, 3.06, 3.46), (-0.295, 0.295, 3.06, 3.11)): F.box(w, a, b, c, d, 0.001, 0.005)
    F.box("gym_pad_green", -0.93, 0.93, 2.855, 2.93, -0.05, 0.03); F.box("gym_pad_green", -0.93, -0.88, 2.93, 3.28, -0.05, 0.03); F.box("gym_pad_green", 0.88, 0.93, 2.93, 3.28, -0.05, 0.03)
    F.box("rim", -0.10, 0.10, 2.96, 3.06, 0.006, 0.14); ring_net(K, (x - s * 0.375, 3.05, 0))
    m = x + s * 0.32; T = lambda a, b, r=0.045: K.tube(w, a, b, r, 6)
    for z in (-0.16, 0.16): T((m, 2.98, z), (m, 5.0, z), 0.04)
    for h in (3.1, 3.8): K.box(w, *sorted((x + s * 0.03, m)), h - 0.04, h + 0.04, -0.55, 0.55)
    top = 7.62
    for z in (-1, 1): T((m, 4.9, z * 0.13), (m, top, z * 0.98)); T((m, 6.0, z * 0.475), (m, 5.45, 0), 0.028); T((m, 7.0, z * 0.79), (m, 6.4, 0), 0.028)
    T((m, 4.9, 0), (m, top, 0), 0.035); T((m, 4.45, 0), (s * (HL - 0.35), 7.15, 0), 0.04)
    F.box("gym_black", -0.35, 0.35, 4.12, 4.82, -0.14, 0.02, "f"); F.quad("shot_clock", -0.35, 0.35, 4.12, 4.82, 0.02, UV)


def monobloc(K, m, x, y, z, t):
    """Stacking garden chair, seen from a distance."""
    c, s = math.cos(t), math.sin(t); P = lambda a, b, d: (x + a * c - d * s, y + b, z + a * s + d * c)
    def bx(x0, x1, y0, y1, z0, z1):
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5), (3, 2, 6, 7), (0, 1, 5, 4)): q = [P(*v[i]) for i in f]; ce = np.mean(q, 0) - np.array(P((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)); K.poly(m, q, tuple(ce))
    bx(-0.22, 0.22, 0.41, 0.44, -0.20, 0.22); bx(-0.22, 0.22, 0.46, 0.82, -0.24, -0.21)
    for a in (-0.215, 0.215): bx(a - 0.02, a + 0.02, 0, 0.64, 0.17, 0.21); bx(a - 0.02, a + 0.02, 0, 0.64, -0.24, -0.20); bx(a - 0.025, a + 0.025, 0.62, 0.645, -0.22, 0.21)


def hanging(K, F, m, u0, u1, v0, v1, k, n=14, r=4):
    """Printed cloth tied to the wall at its corners and along the top: soft waves that grow towards the foot, and short ropes to hooks."""
    d = lambda a, b: 0.075 + (1 - 0.75 * b) * (0.022 * math.sin(9.0 * a + k) + 0.012 * math.sin(23.0 * a + 2 * k + 2.0 * b)) - 0.03 * (1 - b) * abs(2 * a - 1) ** 6; P = lambda a, b: F.p(u0 + (u1 - u0) * a, v0 + (v1 - v0) * b - (0.035 * math.sin(math.pi * a * 5) ** 2 if b == 1 else 0), d(a, b))
    for i in range(n):
        for j in range(r):
            q = [(i / n, j / r), ((i + 1) / n, j / r), ((i + 1) / n, (j + 1) / r), (i / n, (j + 1) / r)]
            for t in ((0, 1, 2), (0, 2, 3)): K.poly(m, [P(*q[c]) for c in t], (F.n[0], 0, F.n[1]), [q[c] for c in t], smooth=True)
    g, K.group = K.group, "gym_d"
    for i in range(6): a = i / 5; p = P(a, 1.0); u = u0 + (u1 - u0) * a; K.tube("gym_white", p, F.p(u + (0.12 if i in (0, 5) else 0.0) * (1 if i else -1), v1 + 0.16, 0.01), 0.006, 4)
    for a, e in ((0, -1), (1, 1)): K.tube("gym_white", P(a, 0), F.p(u0 + (u1 - u0) * a + 0.14 * e, v0 - 0.12, 0.01), 0.006, 4)
    K.group = g


def gym_litter(K):
    """What lies about on a training day: ball rack, bottles, a bag, towels, mop bucket. Kind and place are free, the photographs show the hall during ceremonies only."""
    K.group = "gym_d"; rng = random.Random(7)
    def ball(x, y, z, r=0.12):
        R = lambda i, j: (x + r * math.sin(math.pi * i / 6) * math.cos(math.pi * j / 5), y + r * math.cos(math.pi * i / 6), z + r * math.sin(math.pi * i / 6) * math.sin(math.pi * j / 5))
        for i in range(6):
            for j in range(10): q = [R(i, j), R(i + 1, j), R(i + 1, j + 1), R(i, j + 1)]; q = q[1:] if i == 0 else [q[0], q[1], q[3]] if i == 5 else q; c = np.mean(q, 0) - (x, y, z); K.poly("gym_ball", q, tuple(c), None, True)
    x0, x1, z0, z1 = 5.3, 6.62, -10.10, -9.78
    for x in (x0, x1):
        for z in (z0, z1): K.tube("gym_steel", (x, 0.06, z), (x, 1.02, z), 0.014, 5); K.cyl("gym_black", (x, z), 0.028, 0, 0.06, 8)
    for v in (0.30, 0.66, 1.0):
        for z in (z0 + 0.06, z1 - 0.06): K.tube("gym_steel", (x0, v, z), (x1, v, z), 0.011, 5)
        for i in range(5):
            if rng.random() < 0.8: ball(x0 + 0.14 + 0.26 * i, v + 0.095, (z0 + z1) / 2)
    ball(4.6, 0.12, -9.7)
    for x, h, m in ((1.1, 0.23, "gym_pad"), (1.22, 0.21, "gym_white"), (-4.3, 0.23, "gym_white"), (-4.16, 0.20, "gym_pad"), (-7.0, 0.22, "gym_white"), (7.9, 0.23, "gym_pad")): K.cyl("gym_bottle", (x, -10.27), 0.032, 1.45, 1.45 + h * 0.8, 10, 0.030); K.cyl(m, (x, -10.27), 0.016, 1.45 + h * 0.8, 1.45 + h, 8)
    for x, m in ((-1.9, "gym_black"), (2.35, "gym_pad")):                                    # sports bags in front of the seats
        q = [(0.27 * math.cos(a) * 0.55, 0.13 + 0.13 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 11)[:-1]]
        for (a, b), (c, d) in zip(q, q[1:] + q[:1]): K.poly(m, [(x - 0.27, b, -10.02 + a), (x + 0.27, b, -10.02 + a), (x + 0.27, d, -10.02 + c), (x - 0.27, d, -10.02 + c)], (0, (b + d) / 2 - 0.13, (a + c) / 2))
        for e in (-1, 1): K.poly(m, [(x + 0.27 * e, b, -10.02 + a) for a, b in q], (e, 0, 0))
        for e in (-0.10, 0.10): pts = [(x + 0.13 * math.cos(t), 0.20 + 0.16 * math.sin(t), -10.02 + e) for t in np.linspace(0, math.pi, 6)]; [K.tube(m, p, r, 0.009, 4) for p, r in zip(pts, pts[1:])]
    for x, m in ((-3.6, "gym_white"), (4.05, "gym_towel")):                                  # towels over the parapet
        for a, b, n in (([(x, 1.458, -10.18), (x + 0.32, 1.458, -10.18), (x + 0.33, 1.458, -10.37), (x, 1.458, -10.37)], 0, (0, 1, 0)), ([(x, 1.06, -10.185), (x + 0.31, 1.03, -10.185), (x + 0.32, 1.458, -10.185), (x, 1.458, -10.185)], 0, (0, 0, 1))): K.poly(m, a, n)
    x, z = -8.45, -9.9; K.cyl("gym_mop", (x, z), 0.14, 0.03, 0.30, 14, 0.17); K.cyl("gym_black", (x, z), 0.155, 0.22, 0.225, 14); K.tube("gym_mopstick", (x + 0.05, 0.1, z), (x + 0.22, 1.42, z - 0.27), 0.012, 6)


def gym_things(K):
    F = Wall(K, (0, 0, -SEATS), "Z"); K.group = "gym"
    F.box("gym_black", -0.90, 0.90, 5.5, 6.68, 0.0, 0.14, "fb"); F.quad("scoreboard", -0.90, 0.90, 5.5, 6.68, 0.14, UV)
    for m, u0, u1, v1, k in (("banner_blue", -8.48, -2.62, 5.78, 0.0), ("banner_green", 2.98, 8.97, 5.74, 1.3)): hanging(K, F, m, u0, u1, 2.84, v1, k)
    Wall(K, (0, 0, BALC - 0.30), "z").quad("banner_dark", -2.5, 3.72, 4.96, 7.74, 0.0, UV)
    for s in (-1, 1): Wall(K, (0, 0, -8.84), "Z").quad("notice", *sorted((s * 10.30, s * 11.10)), 1.12, 4.36, 0.0, UV); Wall(K, (0, 0, -8.85), "z").quad("gym_white", *sorted((-s * 10.30, -s * 11.10)), 1.12, 4.36, 0.0)
    K.group = "gym_d"
    for x in (-6.8, -3.15, 3.2, 6.65):                                                                                      # square flood lamps over the banners
        F.box("gym_black", x - 0.25, x + 0.25, 5.98, 6.48, 0.0, 0.10, "fb"); F.quad("gym_white", x - 0.25, x + 0.25, 5.98, 6.48, 0.10); F.quad("gym_flood", x - 0.19, x + 0.19, 6.04, 6.42, 0.106)
    for x, z in ((6.25, 9.05), (-5.5, 9.3)):                                                                                # loudspeakers on stands
        K.tube("gym_black", (x, 3.45, z), (x, 5.2, z), 0.02, 5); K.box("gym_black", x - 0.19, x + 0.19, 5.16, 5.82, z - 0.17, z + 0.17)
        for t in (0.3, 2.4, 4.5): K.tube("gym_black", (x, 3.95, z), (x + 0.45 * math.cos(t), 3.47, z + 0.45 * math.sin(t)), 0.012, 3)
    for x in (-2.85, 3.23):                                                                                                 # pedestal fans in front of the seats
        z = -9.86; K.tube("gym_black", (x, 0.04, z), (x, 1.45, z), 0.018, 5); y = 1.62; n = 12
        for t in (0.8, 2.37, 3.94, 5.5): K.box("gym_black", *sorted((x, x + 0.27 * math.cos(t))), 0, 0.045, *sorted((z, z + 0.27 * math.sin(t))), "y")
        for r in (0.36, 0.24, 0.12):
            for d in (-0.09, 0.09):
                for i in range(n): a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; K.tube("gym_steel", (x + r * math.cos(a), y + r * math.sin(a), z + d * (1 - (r / 0.36) ** 2 * 0.7)), (x + r * math.cos(b), y + r * math.sin(b), z + d * (1 - (r / 0.36) ** 2 * 0.7)), 0.005, 3)
        for i in range(n): a = 2 * math.pi * i / n; K.tube("gym_steel", (x, y, z + 0.09), (x + 0.36 * math.cos(a), y + 0.36 * math.sin(a), z + 0.03), 0.003, 3)
        for k in range(3): a = 0.4 + 2.094 * k; sheet(K, "gym_black", [(x + 0.04 * math.cos(a), y + 0.04 * math.sin(a), z), (x + 0.31 * math.cos(a - 0.35), y + 0.31 * math.sin(a - 0.35), z + 0.03), (x + 0.33 * math.cos(a), y + 0.33 * math.sin(a), z), (x + 0.31 * math.cos(a + 0.35), y + 0.31 * math.sin(a + 0.35), z - 0.03)], (0, 0, 1))
        K.cyl("gym_black", (x, z - 0.03), 0.05, y - 0.05, y + 0.05, 8)
    K.box("gym_pad_green", -9.55, -9.05, 0, 0.92, -10.15, -9.65, "y"); K.box("gym_pad_green", -9.58, -9.02, 0.92, 1.06, -10.18, -9.62)                 # bin
    for i, (x, m) in enumerate(((-9.25, "chair_teal"), (-8.95, "chair_teal"), (1.35, "seat_white"), (2.05, "chair_teal"), (2.72, "seat_white"), (9.2, "seat_red"))):
        monobloc(K, m, x, 2.80, -15.75 + 0.1 * (i % 2), 0.2 * (i % 3) - 0.2)
        if i in (0, 4): [monobloc(K, m, x + 0.01 * q, 2.80 + 0.09 * q, -15.75 + 0.03 * q, 0.2 * (i % 3) - 0.2) for q in (1, 2, 3)]


# ------------------------------------------------------------------ the covered court
for _n, _f, _c, _o in (
    ("gym_ball", "plastic", "#b4582a", {}), ("gym_bottle", "plastic", "#b9cdd3", {}), ("gym_towel", "fabric", "#4f7fa8", {}), ("gym_mop", "plastic", "#e0b52a", {}), ("gym_mopstick", "metal", "#b9bcbc", {}),
    ("cc_roof", "seam", "#e8e6de", dict(pitch=0.28, dirt=0.30)), ("cc_edge", "metal", "#dddbd2", dict(dirt=0.4)), ("cc_steel", "metal", "#8d948d", dict(dirt=0.45, streak=0.2, rust=0.04)), ("cc_purlin", "metal", "#6a6960", dict(dirt=0.3, streak=0)),
    ("cc_column", "smooth", "#e6cf90", dict(dirt=0.35, streak=0.35, base=-1.38)), ("cc_tan", "seam", "#cbb088", dict(pitch=0.25, dirt=0.14, base=-99)), ("cc_back", "corrugated", "#93978f", dict(dirt=0.8)), ("cc_board", "wood", "#7a4f30", dict(dirt=0.6)), ("cc_slab", "concrete", "#a9a59b", {}), ("cc_kerb", "wood", "#b99a70", dict(dirt=0.5)),
    ("cc_green_post", "metal", "#123a22", dict(dirt=0.4)), ("cc_orange", "metal", "#cf4a20", dict(dirt=0.3)), ("haz_yellow", "metal", "#e0b41c", dict(dirt=0.3)), ("haz_black", "metal", "#1b1b1b", dict(dirt=0.3)), ("cc_trim", "metal", "#d9cba6", dict(dirt=0.3)), ("cc_line", "metal", "#6b5636", dict(dirt=0)),
    ("cc_pipe", "metal", "#8a8f8e", dict(dirt=0.4, streak=0.2, rust=0.06)), ("cc_wire", "metal", "#767a79", dict(dirt=0)), ("cc_shade", "metal", "#e4e4de", dict(dirt=0.3)), ("cc_lamp", "light", "#f6f8ff", dict(power=5.0)), ("cc_net", "fabric", "#1d4a3a", dict(dirt=0.3, streak=0)), ("cc_cooler", "metal", "#b9b4a6", dict(dirt=0.7, streak=0.5)),
    ("vb_pad", "plastic", "#0f3b36", dict(dirt=0.25, streak=0)), ("vb_mesh", "plastic", "#15171b", dict(dirt=0, streak=0)), ("vb_tape", "fabric", "#eceae3", dict(dirt=0.1, streak=0)), ("vb_hem", "fabric", "#1b1c2b", dict(dirt=0.1, streak=0)), ("vb_red", "plastic", "#c3252b", {}), ("vb_ladder", "metal", "#b57f1d", dict(dirt=0.4, rust=0.1)),
    ("vb_cloth", "fabric", "#5d3324", dict(dirt=0.2, streak=0)), ("vb_paper", "plain", "#e9e6da", {}), ("vb_water", "clear", "#dfeaf0", {}), ("vb_blue", "plastic", "#2456a4", {}),
):
    look.define(_n, _f, _c, **_o)

# One structure fits five photographs to about two pixels (November 2025: a, b; February 2024: c8, e; a staff picture: ps). Heights below count from the
# floor, a runs east and c south from the middle of the roof.
COURT_AT, COURT_FLOOR = (-79.25, -61.25), 0.12                          # middle of the roof on the campus, floor above the ground
SPOT = -0.75                                                            # the painted field lies this far west of it
FRAMES, POSTS = [6.0 * i for i in range(-3, 4)], 10.10                  # frames along the hall, column axes on both sides
LOWER, UPPER, SHEET = (16.01, -6.53), (19.19, -9.31), (19.37, -9.31)    # arcs of the lower chord, the upper chord and the roof: radius, height of the centre
EAVE, HALF = 11.52, 19.27                                               # half width and half length of the roof
EAST = 16.25                                                            # sheet wall behind the east hoop

# The game, campus metres: x, z of the feet and yaw as in docs/CONTRACT.md. Seats are 0.43 m high.
NET = ((-80.0, -66.55), (-80.0, -55.95))                                # its two posts
REFEREE = (-80.0, COURT_FLOOR + 1.21, -67.72)                           # stands on the ladder stand, looks south
TABLE = [(-84.0, -51.72, math.pi), (-83.1, -51.70, math.pi), (-82.15, -51.72, math.pi)]
_r = random.Random(9); _row = lambda x0, x1, z, w, skip=(): [(round(x0 + i * 0.62 + _r.uniform(-0.07, 0.07), 2), round(z + _r.uniform(-0.10, 0.10), 2), round(w + _r.uniform(-0.16, 0.16), 2)) for i in range(int((x1 - x0) / 0.62) + 1) if i not in skip]
CHAIRS = _row(-96.4, -85.9, -52.35, math.pi, (6, 12)) + _row(-78.4, -66.4, -52.35, math.pi, (4, 11, 17)) + _row(-78.2, -66.0, -70.25, 0.0, (5, 6, 13)) + _row(-88.6, -85.3, -70.25, 0.0, (3,))
STAND = [(x, z, math.pi) for x, z in ((-95.9, -49.35), (-95.2, -49.25), (-93.4, -49.4), (-92.0, -49.3), (-91.4, -49.35), (-88.8, -49.3), (-87.0, -49.4), (-86.3, -49.25), (-83.4, -49.35), (-79.0, -49.3), (-76.7, -49.4), (-76.0, -49.3), (-72.8, -49.35))] \
    + [(x, z, math.pi / 2) for x, z in ((-97.3, -56.4), (-97.5, -57.2), (-97.2, -60.1), (-97.4, -63.0), (-97.3, -63.8), (-97.2, -66.9))]                    # behind the south fence and at the west end
FREE = [(-97.9, -69.6, -96.4, -54.4), (-95.5, -53.6, -84.9, -52.95), (-64.6, -70.4, -63.3, -52.0), (-98.0, -49.9, -62.0, -47.6)]                             # x0, z0, x1, z1 where people may stand; the last one is the lane outside the fence


def arch(q, c): return q[1] + math.sqrt(q[0] ** 2 - c * c)


def court_floor(k=104):
    """Painted concrete as in the photographs of 2025: grey field, green keys, a paler green band with the name of the university, white and yellow lines, the seal, joints, cracks and wear."""
    w, h = int(36.4 * k), int(22.2 * k); r = np.random.default_rng(11)
    im = Image.new("RGB", (w, h), (196, 192, 182)); c = Court(im, k); green, band, white, grey = (112, 160, 122), (130, 176, 150), (234, 236, 233), (178, 183, 190)
    c.rect(-16.75, -10.25, 16.75, 10.25, band); c.rect(-14, -7.5, 14, 7.5, grey); c.marks(white, green, 0.05, True, False); y = (218, 184, 74)
    c.line([(-9, -4.5), (9, -4.5), (9, 4.5), (-9, 4.5), (-9, -4.5)], 0.05, y); [c.line([(x, -4.5), (x, 4.5)], 0.05, y) for x in (-3, 3)]
    L = [(ch, 0.965 * a - 0.25, 0.965 * b - 0.25) for ch, a, b in BAND]; c.words(L, -7.74, -8.72, (232, 226, 204)); c.words(L, 7.74, 8.72, (232, 226, 204), -1)
    s = seal(int(1.94 * k)); im.paste(s, tuple(int(v) for v in c.p(5.17 - 0.97, -6.2 - 0.97)), s); d = ImageDraw.Draw(im)
    for i in range(-4, 5): a, b = c.p(-18.2, 0.9 + 2.65 * i), c.p(18.2, 0.9 + 2.65 * i); d.line([a, b], fill=(112, 115, 114), width=2)
    for i in range(-3, 4): a, b = c.p(5.3 * i, -11.1), c.p(5.3 * i, 11.1); d.line([a, b], fill=(134, 137, 135), width=1)
    for _ in range(46):                                                                                                   # hairline cracks
        x, z, t = r.uniform(-18, 18), r.uniform(-11, 11), r.uniform(0, 6.28); p = [c.p(x, z)]
        for _ in range(int(r.integers(4, 16))): t += r.normal(0, 0.45); x += 0.14 * math.cos(t); z += 0.14 * math.sin(t); p.append(c.p(x, z))
        d.line(p, fill=(118, 119, 116), width=1)
    a = np.asarray(im, np.float32); wear = Image.new("L", (w, h)); d = ImageDraw.Draw(wear)
    for _ in range(900): x, z, L, t = r.uniform(0, w), r.uniform(0, h), r.uniform(0.05, 0.9) * k, r.normal(0, 0.5) + r.integers(0, 2) * 1.57; d.line([(x, z), (x + L * math.cos(t), z + L * math.sin(t))], fill=int(r.uniform(8, 40)), width=int(r.integers(1, 5)))
    wear = np.asarray(wear.filter(ImageFilter.GaussianBlur(1.2)), np.float32)[..., None] / 255
    tone = (1 + 0.026 * clouds(w, h, 2.4 * k, 0.8 * k, seed=3) + 0.012 * clouds(w, h, 0.25 * k, 0.09 * k, seed=4) + 0.012 * r.normal(0, 1, (h, w)).astype(np.float32))[..., None]; a = a * tone * (1 - 0.6 * wear)
    g = np.clip(clouds(w, h, 1.6 * k, 0.6 * k, seed=5) - 1.2, 0, 1)[..., None]; a = a * (1 - 0.16 * g) + np.array([120, 104, 84]) * 0.16 * g
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def roof_lining(k=300):
    """The roof sheets from below, 0.84 m across and 2.1 m along the slope: three pans with fine lines, a double line where two sheets overlap."""
    w, h = int(0.84 * k), int(2.1 * k); r = np.random.default_rng(6); x = np.arange(w) / k; a = np.full((h, w), 1.0, np.float32); a *= 1 + 0.02 * np.sin(2 * math.pi * x / 0.035)[None]
    for at, dark, wide in ((0.012, 0.52, 0.010), (0.070, 0.60, 0.008), (0.315, 0.56, 0.009), (0.595, 0.56, 0.009)): d = (x - at + 0.42) % 0.84 - 0.42; a *= 1 - (1 - dark) * np.exp(-(d / wide) ** 2)[None]; a *= 1 + 0.10 * np.exp(-((d - 0.022) / 0.012) ** 2)[None]
    q = np.asarray(Image.fromarray(r.normal(0, 1, (8, 24)).astype(np.float32)).resize((w, h), Image.BICUBIC)); a = a * (1 + 0.025 * q) * (1 + 0.012 * r.normal(0, 1, (h, w)))
    return Image.fromarray(np.clip(a[..., None] * np.array([190, 190, 160]), 0, 255).astype(np.uint8))


def rusty_sheets(k=150):
    """A course of old corrugated sheets, 9.6 x 2.4 m: faded cream paint, rust that runs down from the nails and creeps up from the lower edge."""
    w, h = int(9.6 * k), int(2.4 * k); r = np.random.default_rng(23); x = np.arange(w) / k; y = np.arange(h) / h; wave = 0.5 + 0.5 * np.sin(2 * math.pi * x / 0.0768)
    tone = np.repeat(r.normal(0, 0.035, 12), w // 12 + 1)[:w]; a = np.array([212, 194, 163], np.float32)[None, None] * (0.70 + 0.36 * wave + tone)[None, :, None] * (1 + 0.03 * clouds(w, h, 1.2 * k, 0.4 * k, seed=8))[..., None]
    c = clouds(w, h, 0.9 * k, 0.35 * k, seed=9); run = np.asarray(Image.fromarray(r.normal(0, 1, (3, w // 9)).astype(np.float32)).resize((w, h), Image.BICUBIC)); rust = np.clip(0.55 * c + 0.75 * run + 0.9 * np.maximum(y - 0.80, 0)[:, None] * 5 - 1.05, 0, 1) * (0.55 + 0.45 * wave[None])
    d = Image.new("L", (w, h)); p = ImageDraw.Draw(d)
    for row in (0.04, 0.5, 0.95):
        for i in range(int(9.6 / 0.24)):
            if r.random() < 0.72: q = (i * 0.24 + 0.03) * k; p.ellipse([q - 2, row * h - 2, q + 2, row * h + 2], fill=235); L = r.exponential(0.16) * h; p.polygon([(q - 2, row * h), (q + 2, row * h), (q + 0.5, row * h + L)], fill=int(r.uniform(60, 170)))
    rust = np.clip(rust * 0.85 + np.asarray(d.filter(ImageFilter.GaussianBlur(1.3)), np.float32) / 255 * 0.7, 0, 1)[..., None]; a = a * (1 - rust) + np.array([146, 92, 50]) * (0.75 + 0.4 * wave)[None, :, None] * rust
    a[: max(2, h // 90)] *= 0.55; return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def big_score():
    """Scoreboard on the north girder as it stood in the photograph of the finals."""
    im = Image.new("RGB", (635, 500), (22, 42, 118)); d = ImageDraw.Draw(im); m = lambda s: _font(s, "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf")
    for q in (((420, 20), (520, 60), (470, 130), (560, 190)), ((60, 330), (170, 250), (260, 360), (200, 470)), ((330, 160), (420, 250), (370, 330), (470, 430))): d.line(q, fill=(70, 96, 170), width=14, joint="curve")
    box_ = lambda x0, y0, x1, y1: d.rectangle([x0, y0, x1, y1], fill=(22, 18, 20), outline=(196, 204, 220), width=4)
    d.text((318, 26), "TIME", (228, 232, 240), _font(26), anchor="mm"); box_(180, 44, 456, 140); d.text((318, 93), "10:00", (255, 158, 40), m(86), anchor="mm"); d.polygon([(70, 92), (130, 56), (130, 128)], outline=(226, 230, 240), width=5); d.polygon([(566, 92), (506, 56), (506, 128)], outline=(226, 230, 240), width=5)
    for x, t, s, c in ((112, "HOME", "12", (255, 52, 40)), (318, "PERIOD", "1", (70, 220, 120)), (524, "GUEST", "7", (255, 52, 40))): d.text((x, 176), t, (228, 232, 240), _font(24), anchor="mm"); box_(x - 82, 194, x + 82, 300); d.text((x + (30 if s == "7" else 0), 248), s, c, m(96), anchor="mm")
    for x, t, s, c in ((112, "TFOUL", "0", (70, 230, 130)), (318, "", "24", (255, 52, 40)), (524, "TFOUL", "0", (70, 230, 130))): box_(x - (72 if t else 80), 334, x + (72 if t else 80), 446); d.text((x, 391), s, c, m(100), anchor="mm"); d.text((x, 468), t, (228, 232, 240), _font(22), anchor="mm")
    d.rectangle([0, 0, 634, 499], outline=(60, 62, 70), width=8); return im


def chainlink(K, pts, h, y=0.0, pitch=0.11, gauge=0.0032, step=2.6, low=0.10, mid=None, pipe=0.026, mat="cc_pipe", wire="cc_wire", stop=True):
    """Chain-link fence in a pipe frame along (x, z) points. The wires are flat strips that are seen from both sides."""
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        L = math.dist((ax, az), (bx, bz)); c, s = (bx - ax) / L, (bz - az) / L; g = K.group; n = max(1, round(L / step))
        with K.transform(lambda u, v, d: (ax + u * c - d * s, y + v, az + u * s + d * c)):
            for i in range(n + 1): K.tube(mat, (L * i / n, 0, 0), (L * i / n, h, 0), pipe, 7)
            for v in (h - pipe, low, *([mid] if mid else [])): K.tube(mat, (0, v, 0), (L, v, 0), pipe * 0.85, 6)
            K.group = g if g.endswith("_d") else g + "_d"; lo, hi = low, h - pipe; H = hi - lo; w = gauge
            for sg in (1, -1):
                for i in range(int((L + H) / pitch) + 1):
                    a = i * pitch - H; t0, t1 = max(0.0, -a / H), min(1.0, (L - a) / H)
                    if t1 - t0 < 0.03: continue
                    (p, q), (r_, t) = ((a + H * k, lo + H * k if sg > 0 else hi - H * k) for k in (t0, t1))
                    for o in (1, -1): K.poly(wire, [(p - w, q + sg * w, o * 0.001), (r_ - w, t + sg * w, o * 0.001), (r_ + w, t - sg * w, o * 0.001), (p + w, q - sg * w, o * 0.001)], (0, 0, o))
            K.group = g
            if stop: col(K, 0, L, 0, max(h, 1.3), -0.06, 0.06)


def covered_court(K):
    """Arched roof on yellow columns over the painted court, open to the school and the lane, sheet walls towards the neighbours in the north and behind the east hoop."""
    X, Z = COURT_AT; g = sp.ground(X, Z) + COURT_FLOOR; S = "cc_steel"
    with K.transform(lambda a, y, c: (X + a, g + y, Z + c)):
        K.group = "covered_court"; f0 = math.asin(EAVE / SHEET[0]); n = 24; F = [-f0 + 2 * f0 * i / n for i in range(n + 1)]; at = lambda f, d=0.0: ((SHEET[0] - d) * math.sin(f), SHEET[1] + (SHEET[0] - d) * math.cos(f)); W, E = HALF, HALF
        # floor: one picture for everything painted, bare slab round it
        w, h = 18.2, 11.1; w0, w1 = SPOT - w, SPOT + w; K.poly("court_floor", [(w0, 0, h), (w1, 0, h), (w1, 0, -h), (w0, 0, -h)], (0, 1, 0), [(0, 0), (1, 0), (1, 1), (0, 1)]); x0, x1, z0, z1 = -19.42, 19.3, -11.35, 11.52
        for q in ((x0, x1, h, z1), (x0, x1, z0, -h), (x0, w0, -h, h), (w1, x1, -h, h)): K.poly("cc_slab", [(q[0], 0, q[2]), (q[1], 0, q[2]), (q[1], 0, q[3]), (q[0], 0, q[3])], (0, 1, 0))
        for p, q, m in (((x0, z1), (x1, z1), (0, 0, 1)), ((x0, z0), (x1, z0), (0, 0, -1)), ((x0, z0), (x0, z1), (-1, 0, 0)), ((x1, z0), (x1, z1), (1, 0, 0))): K.poly("cc_slab", [(p[0], -0.5, p[1]), (q[0], -0.5, q[1]), (q[0], 0, q[1]), (p[0], 0, p[1])], m)
        # roof: ribbed sheets over the arc, their underside, flashings at both ends and a gutter along the eaves
        for a, b in zip(F, F[1:]):
            (za, ya), (zb, yb), (zc, yc), (zd, yd) = at(a), at(b), at(a, 0.03), at(b, 0.03); m = (a + b) / 2; ra, rb = SHEET[0] * a, SHEET[0] * b; u0, u1 = -W, E
            K.poly("cc_roof", [(u0, ya, za), (u1, ya, za), (u1, yb, zb), (u0, yb, zb)], (0, math.cos(m), math.sin(m)), [(u0, ra), (u1, ra), (u1, rb), (u0, rb)]); K.poly("cc_lining", [(u0, yc, zc), (u1, yc, zc), (u1, yd, zd), (u0, yd, zd)], (0, -math.cos(m), -math.sin(m)), [(u0 / 0.84, ra / 2.1), (u1 / 0.84, ra / 2.1), (u1 / 0.84, rb / 2.1), (u0 / 0.84, rb / 2.1)])
            (ze, ye), (zf, yf), (zg, yg), (zh, yh) = at(a, -0.02), at(b, -0.02), at(a, 0.17), at(b, 0.17)
            for x, s in ((-W, -1), (E, 1)):
                x += 0.02 * s; i = x - 0.22 * s; K.poly("cc_edge", [(x, ye, ze), (x, yf, zf), (x, yh, zh), (x, yg, zg)], (s, 0, 0)); K.poly("cc_edge", [(x, ye, ze), (x, yf, zf), (i, yf, zf), (i, ye, ze)], (0, math.cos(m), math.sin(m))); K.poly("cc_edge", [(x - 0.03 * s, yc, zc), (x - 0.03 * s, yd, zd), (x - 0.03 * s, yh, zh), (x - 0.03 * s, yg, zg)], (-s, 0, 0)); K.poly("cc_edge", [(x, yg, zg), (x, yh, zh), (x - 0.03 * s, yh, zh), (x - 0.03 * s, yg, zg)], (0, -math.cos(m), -math.sin(m)))
        ze, ye = at(f0)
        for s in (-1, 1): K.box("cc_edge", -W, E, ye - 0.20, ye + 0.01, *sorted((s * (ze - 0.02), s * (ze + 0.13))), "" if s else "", top="cc_edge")
        t = at(0)[1] + 0.05
        for s in (-1, 1): K.poly("cc_roof", [(-W, t, 0), (E, t, 0), (E, at(0.030)[1] + 0.03, s * 0.55), (-W, at(0.030)[1] + 0.03, s * 0.55)], (0, 1, 0.08 * s), [(-W, 0), (E, 0), (E, 0.55), (-W, 0.55)])
        court_walls(K)
        K.group = "covered_court_frame"; court_frame(K)
        g_, K.group = K.group, "COL"; K.poly("none", [(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)], (0, 1, 0)); K.group = g_
    with K.transform(lambda a, y, c: (X + SPOT + a, g - 0.12 + y, Z + c)):                                                   # the furniture of the field, heights from the ground
        K.group = "covered_court_d"
        for s in (-1, 1): court_hoop(K, s)
        goal(K, 16.35, -7.45, -4.65); big_fan(K, 15.6, 0.12, 9.75)
        K.box("cc_board", 15.55, 16.9, 0.12, 1.43, 10.18, 10.26, "y"); col(K, 15.5, 16.95, 0, 1.5, 10.1, 10.3)


def court_frame(K):
    """Yellow columns, girders between them, seven arches, three lattice beams along the hall, purlins, struts, downpipes and lamps."""
    S = "cc_steel"; tube = K.tube
    def ring(m, c, r0, r1, y0, y1, seg=16, top=True, under=True):
        K.cyl(m, c, r0, y0, y1, seg, r1, caps=False); p = lambda r, y, s: [(c[0] + r * math.cos(s * 2 * math.pi * i / seg), y, c[1] + r * math.sin(s * 2 * math.pi * i / seg)) for i in range(seg)]
        if top: K.poly(m, p(r1, y1, 1), (0, 1, 0))
        if under: K.poly(m, p(r0, y0, 1), (0, -1, 0))
    for sz in (-1, 1):
        z = sz * POSTS
        for i, x in enumerate(FRAMES):
            o = (x, z); m = "cc_column"; ring(m, o, 0.41, 0.41, 0, 2.66, 18, False, False); ring(m, o, 0.595, 0.595, 2.66, 2.85, 18); ring(m, o, 0.41, 0.295, 2.85, 4.17, 18, False, False); ring(m, o, 0.39, 0.39, 4.17, 4.34, 18); ring(S, o, 0.083, 0.083, 4.34, arch(UPPER, POSTS), 8, False, False); col(K, x - 0.42, x + 0.42, 0, 2.7, z - 0.42, z + 0.42)
            e = sz * (EAVE - 0.06); y = arch(UPPER, EAVE - 0.06); tube(S, (x, 2.86, sz * (POSTS + 0.52)), (x, y - 0.05, e), 0.080, 8); K.box(S, x - 0.05, x + 0.05, y - 0.12, y - 0.02, *sorted((z + sz * 0.08, e)), ""); K.box(S, x - 0.17, x + 0.17, y - 0.16, y - 0.14, z - 0.17, z + 0.17)
            p = (x + 0.27, sz * (POSTS + 0.60)); tube(S, (x + 0.27, 5.84, sz * (EAVE + 0.05)), (p[0], 2.95, p[1]), 0.045, 6); tube(S, (p[0], 0, p[1]), (p[0], 2.98, p[1]), 0.045, 6)
            if i == 6: continue
            a, b = x, x + 6.0; lo, hi = 4.62, 5.48; tube(S, (a, lo, z), (b, lo, z), 0.048, 6); tube(S, (a, hi, z), (b, hi, z), 0.048, 6)
            for k in range(3): p0, p1, p2 = a + 2 * k, a + 2 * k + 1, a + 2 * k + 2; tube(S, (p0, lo, z), (p1, hi, z), 0.037, 5); tube(S, (p1, hi, z), (p2, lo, z), 0.037, 5)
            for q, s in ((a, 1), (b, -1)):
                for v in (lo, hi): tube(S, (q + s * 0.17, v, z), (q + s * 0.26, v, z), 0.078, 6); [K.poly(S, [(q + s * u, v + 0.078 * math.cos(1.0472 * j), z + 0.078 * math.sin(1.0472 * j)) for j in range(6)], (s * d, 0, 0)) for u, d in ((0.17, -1), (0.26, 1))]                       # bolted flanges
    lo = lambda f: ((LOWER[0] * math.sin(f)), LOWER[1] + LOWER[0] * math.cos(f)); hi = lambda f: (UPPER[0] * math.sin(f), UPPER[1] + UPPER[0] * math.cos(f)); fl, fu, fe = math.asin(POSTS / LOWER[0]), math.asin(POSTS / UPPER[0]), math.asin((EAVE - 0.06) / UPPER[0]); m = 18
    for x in FRAMES:
        P, Q = [lo(-fl + 2 * fl * i / m) for i in range(m + 1)], [hi(-fu + 2 * fu * (i + 0.5) / m) for i in range(m)]; U = [hi(-fe), hi(-fu)] + Q + [hi(fu), hi(fe)]
        for L, r in ((P, 0.058), (U, 0.058)): [tube(S, (x, a[1], a[0]), (x, b[1], b[0]), r, 6) for a, b in zip(L, L[1:])]
        for i, q in enumerate(Q): tube(S, (x, P[i][1], P[i][0]), (x, q[1], q[0]), 0.027, 4); tube(S, (x, q[1], q[0]), (x, P[i + 1][1], P[i + 1][0]), 0.027, 4)
    for c in (-5.9, 0.0, 5.9):                                                                                             # lattice beams that tie the arches together, lamps under the inner ones
        v = arch(LOWER, c); tube(S, (-18, v, c), (18, v, c), 0.052, 6); tube(S, (-18, v + 0.38, c), (18, v + 0.38, c), 0.036, 5)
        for i in range(24): a = -18 + 1.5 * i; (tube(S, (a, v, c), (a, v + 0.38, c), 0.022, 4) if i % 4 else None); tube(S, (a, v + 0.38 * (i % 2), c), (a + 1.5, v + 0.38 * (1 - i % 2), c), 0.022, 4)
        for x in FRAMES[1:6]:
            tube("cc_purlin", (x, v - 0.36, c), (x, v - 0.04, c), 0.014, 4); y = v - 0.60; K.cyl("cc_shade", (x, c), 0.235, y, y + 0.13, 12, 0.15, caps=False); K.cyl("cc_shade", (x, c), 0.15, y + 0.13, y + 0.26, 12, 0.055)
            K.poly("cc_shade", [(x + 0.235 * math.cos(0.5236 * i), y + 0.001, c + 0.235 * math.sin(0.5236 * i)) for i in range(12)], (0, -1, 0)); K.poly("cc_lamp", [(x + 0.15 * math.cos(0.7854 * i), y - 0.012, c + 0.15 * math.sin(0.7854 * i)) for i in range(8)], (0, -1, 0))
    for i in range(24):                                                                                                    # channels that carry the sheets, 1.055 m apart and square to the slope
        f = (i - 11.5) * 1.055 / 19.25; d = 0.028 / 19.2; r0, r1 = UPPER[0] + 0.05, SHEET[0] - 0.03; q = lambda r, t: (UPPER[1] + r * math.cos(t), r * math.sin(t)); a, b, c, e = q(r0, f - d), q(r0, f + d), q(r1, f + d), q(r1, f - d); o = lambda p, x: (x, *p)
        for p, t, nn in ((a, b, (0, -math.cos(f), -math.sin(f))), (b, c, (0, -math.sin(f), math.cos(f))), (a, e, (0, math.sin(f), -math.cos(f)))): K.poly("cc_purlin", [o(p, -HALF + 0.05), o(p, HALF - 0.05), o(t, HALF - 0.05), o(t, -HALF + 0.05)], nn)
    K.box("gym_black", -0.60, 0.67, 4.60, 5.60, -POSTS + 0.11, -POSTS + 0.21, "Z"); K.poly("court_score", [(-0.60, 4.60, -POSTS + 0.21), (0.67, 4.60, -POSTS + 0.21), (0.67, 5.60, -POSTS + 0.21), (-0.60, 5.60, -POSTS + 0.21)], (0, 0, 1), UV)


def court_walls(K):
    """Tan sheets behind the east hoop, old corrugated sheets along the northern boundary, low fences on the other sides."""
    x, H, T = EAST, 9.70, 6.75; k = K.tile["cc_tan"]; K.poly("cc_tan", [(x, 0, -H), (x, 0, H), (x, T, H), (x, T, -H)], (-1, 0, 0), [(z / k, v / k) for z, v in ((-H, 0), (H, 0), (H, T), (-H, T))]); K.poly("cc_back", [(x + 0.10, 0, -H), (x + 0.10, 0, H), (x + 0.10, T, H), (x + 0.10, T, -H)], (1, 0, 0))
    K.box("cc_trim", x, x + 0.10, T, T + 0.02, -H, H, "y"); [K.box("cc_trim", x, x + 0.10, 0, T, *sorted((s * H, s * (H + 0.03))), "y") for s in (-1, 1)]; K.box("cc_line", x - 0.012, x, 3.44, 3.465, -H + 0.02, H - 0.02, "XzZ"); col(K, x - 0.02, x + 0.12, 0, 6, -H, H)
    for z in (-9.2, -4.6, 0.0, 4.6, 9.2): K.box("cc_steel", x + 0.10, x + 0.24, 0, T - 0.05, z - 0.07, z + 0.07, "yx")
    for y in (1.2, 3.1, 5.0, 6.5): K.box("cc_steel", x + 0.10, x + 0.17, y, y + 0.09, -H, H, "x")
    # northern boundary: 3.25 m of sheets in the west, two courses more from the kink on. Tops and joints as seen in photograph b
    X, Z = COURT_AT; low, high = 3.21, [(-83.3, 5.96), (-72.0, 6.27), (-65.5, 6.70), (-57.4, 6.75)]; top = lambda q: float(np.interp(q, [p[0] for p in high], [p[1] for p in high])); P = [(-98.4, -75.7), (-83.3, -75.7), (-72.0, -74.45), (-65.5, -74.95), (-57.4, -74.6)]; run = 0.0
    for (xa, za), (xb, zb) in zip(P, P[1:]):
        L = math.dist((xa, za), (xb, zb)); tall = xb > -83.0; nx, nz = -(zb - za) / L, (xb - xa) / L; A = lambda q, v, d=0.0: (q[0] - X + nx * d, v, q[1] - Z + nz * d); hs = [-0.35, 2.4, 4.8, None] if tall else [-0.35, 2.4, low]
        for j, (v0, v1) in enumerate(zip(hs, hs[1:])):
            va, vb = (v1, v1) if v1 is not None else (top(xa), top(xb)); d = 0.03 * j; u0, u1 = (run + 3.1 * j) / 9.6, (run + L + 3.1 * j) / 9.6; t0 = 0.0 if j else 1 - (2.4 - v0) / 2.4
            K.poly("cc_sheets", [A((xa, za), v0, d), A((xb, zb), v0, d), A((xb, zb), vb, d), A((xa, za), va, d)], (nx, 0, nz), [(u0, t0), (u1, t0), (u1, t0 + (vb - v0) / 2.4), (u0, t0 + (va - v0) / 2.4)])
        ya, yb = (top(xa), top(xb)) if tall else (low, low); K.poly("cc_back", [A((xa, za), -0.35, -0.06), A((xb, zb), -0.35, -0.06), A((xb, zb), yb, -0.06), A((xa, za), ya, -0.06)], (-nx, 0, -nz)); K.poly("cc_trim", [A((xa, za), ya, -0.06), A((xb, zb), yb, -0.06), A((xb, zb), yb, 0.07), A((xa, za), ya, 0.07)], (0, 1, 0)); run += L
        q, K.group = K.group, "COL"; K.poly("none", [A((xa, za), -0.4), A((xb, zb), -0.4), A((xb, zb), 3.2), A((xa, za), 3.2)], (nx, 0, nz)); K.group = q
    K.poly("cc_sheets", [(-83.3 - X, low, -75.70 - Z + 0.03), (-83.3 - X, low, -75.76 - Z), (-83.3 - X, 5.96, -75.76 - Z), (-83.3 - X, 5.96, -75.70 - Z + 0.03)], (-1, 0, 0), [(0, 0), (0.01, 0), (0.01, 1), (0, 1)])
    for q0, q1, a, b in ((P[0], P[1], 5.95, 4.64),): K.poly("cc_net", [(q0[0] - X, low, q0[1] - Z - 0.35), (q1[0] - X, low, q1[1] - Z - 0.35), (q1[0] - X, b, q1[1] - Z - 0.35), (q0[0] - X, a, q0[1] - Z - 0.35)], (0, 0, 1))
    g, K.group = K.group, "covered_court_d"
    # low fences: chain-link behind the columns in the south and at the west end, with a gap beside the covered walk, a pipe rail in front of the sheets in the north
    zs, zn, xw = 10.95, -11.15, -19.0; K.box("cc_slab", xw - 0.12, 16.1, 0, 0.10, zs - 0.10, zs + 0.10, "y"); chainlink(K, [(xw, zs), (16.1, zs)], 1.27, 0.0, 0.115)
    for a, b in ((zn, 7.65), (9.55, zs)): K.box("cc_kerb", xw - 0.07, xw + 0.07, 0, 0.19, a, b, "y"); chainlink(K, [(xw, a), (xw, b)], 1.30, 0.0, 0.115, low=0.24)
    chainlink(K, [(xw, zn), (16.1, zn)], 1.14, 0.0, 0.115, mid=1.06)
    x, z = -67.6 - X, -74.80 - Z; K.box("cc_cooler", x - 0.52, x + 0.52, 0.75, 1.73, z, z + 0.42, "z")                       # air cooler on the sheet wall
    for i in range(11): K.box("cc_cooler", x - 0.47, x + 0.47, 0.82 + 0.08 * i, 0.835 + 0.08 * i, z + 0.42, z + 0.445, "z")
    K.poly("gym_black", [(x - 0.47, 0.80, z + 0.424), (x + 0.47, 0.80, z + 0.424), (x + 0.47, 1.68, z + 0.424), (x - 0.47, 1.68, z + 0.424)], (0, 0, 1)); K.group = g


def volleyball(K, D):
    """Everything for a match, as in the photographs of the finals: net on padded posts, ladder stand for the referee, scorer's table, loudspeakers, white plastic chairs."""
    (x, za), (_, zb) = NET; g = sp.ground(x, za) + COURT_FLOOR; K.group = "covered_court_d"; top = 2.43
    with K.transform(lambda a, y, c: (x + a, g + y, (za + zb) / 2 + c)):
        h = (zb - za) / 2; e = 4.75                                                                                        # half distance of the posts, half length of the net
        for s in (-1, 1):
            K.cyl("vb_pad", (0, s * h), 0.135, 0.02, 1.30, 14); K.cyl("cc_pipe", (0, s * h), 0.036, 1.30, 2.50, 8); K.cyl("gym_black", (0, s * h), 0.36, 0.0, 0.03, 16); col(K, -0.16, 0.16, 0, 2.4, s * h - 0.16, s * h + 0.16)
            K.tube("vb_tape", (0, top - 0.02, s * e), (0, top + 0.01, s * h), 0.006, 4); K.tube("vb_mesh", (0, top - 0.98, s * e), (0, top - 1.08, s * h), 0.006, 4)
            for d in (1, -1): K.poly("vb_tape", [(d * 0.009, top - 1.0, s * 4.47), (d * 0.009, top - 1.0, s * 4.53), (d * 0.009, top, s * 4.53), (d * 0.009, top, s * 4.47)], (d, 0, 0))
            for i in range(9): K.tube("vb_red" if i % 2 == 0 else "vb_tape", (0.012, top - 1.0 + 0.2 * i, s * 4.5), (0.012, top - 0.8 + 0.2 * i, s * 4.5), 0.006, 5)
        sag = lambda c: 0.035 * (1 - (c / e) ** 2)
        for d in (1, -1):
            for i in range(10):
                a, b = -e + 2 * e * i / 10, -e + 2 * e * (i + 1) / 10; q = lambda y0, y1, m, o: K.poly(m, [(d * o, y0 - sag(a), a), (d * o, y0 - sag(b), b), (d * o, y1 - sag(b), b), (d * o, y1 - sag(a), a)], (d, 0, 0)); q(top - 0.07, top, "vb_tape", 0.005); q(top - 1.0, top - 0.93, "vb_hem", 0.005)
            for j in range(1, 9): [K.poly("vb_mesh", [(d * 0.001, top - 0.03 - 0.1 * j - 0.0022 - sag(a), a), (d * 0.001, top - 0.03 - 0.1 * j - 0.0022 - sag(b), b), (d * 0.001, top - 0.03 - 0.1 * j + 0.0022 - sag(b), b), (d * 0.001, top - 0.03 - 0.1 * j + 0.0022 - sag(a), a)], (d, 0, 0)) for a, b in ((-e, 0.0), (0.0, e))]
            for i in range(95): c = -e + 0.05 + 0.1 * i; w = 0.0022; v = sag(c); K.poly("vb_mesh", [(d * 0.001, top - 0.97 - v, c - w), (d * 0.001, top - 0.97 - v, c + w), (d * 0.001, top - 0.05 - v, c + w), (d * 0.001, top - 0.05 - v, c - w)], (d, 0, 0))
        # ladder stand behind the north post: yellow below, black rails above the platform
        a, z0, z1, p = 0.36, -h - 0.55, -h - 1.75, 1.18
        for s in (-1, 1):
            K.tube("vb_ladder", (s * a, 0, z0), (s * a, p, z0), 0.030, 6); K.tube("gym_black", (s * a, p, z0), (s * a, 2.08, z0), 0.028, 6); K.tube("vb_ladder", (s * a, 0, z1 - 0.18), (s * a, p, z1), 0.028, 6); K.tube("gym_black", (s * a, p, z1), (s * a, 2.08, z1), 0.026, 6)
            for y in (2.08, 1.76, 1.46): K.tube("gym_black", (s * a, y, z0), (s * a, y, z1), 0.018, 5)
        for y in (2.08, 1.76, 1.46): K.tube("gym_black", (-a, y, z0), (a, y, z0), 0.018, 5)
        for i in range(5): K.tube("vb_ladder", (-a, 0.17 + 0.235 * i, z0), (a, 0.17 + 0.235 * i, z0), 0.015, 5); K.tube("vb_ladder", (-a, 0.17 + 0.235 * i, z1 - 0.18 * (1 - (0.17 + 0.235 * i) / p)), (a, 0.17 + 0.235 * i, z1 - 0.18 * (1 - (0.17 + 0.235 * i) / p)), 0.015, 5)
        K.box("gym_black", -a - 0.03, a + 0.03, p, p + 0.03, z1 - 0.02, z0 + 0.02); col(K, -a - 0.04, a + 0.04, 0, 1.2, z1 - 0.2, z0 + 0.04)
    with K.transform(lambda a, y, c: (a, g + y, c)):
        x0, x1, z0, z1, t = -84.65, -81.55, -52.72, -52.10, 0.76; K.box("vb_cloth", x0, x1, t - 0.02, t, z0, z1); n = 14           # table with a cloth that hangs in folds towards the court
        for i in range(n):
            a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n; f = lambda q: 0.028 * math.sin(q * 5.1) + 0.012 * math.sin(q * 13.7)
            for d in (1, -1): K.poly("vb_cloth", [(a, 0.10, z0 - 0.02 - f(a) * 0.9 - 0.004 * d), (b, 0.10, z0 - 0.02 - f(b) * 0.9 - 0.004 * d), (b, t - 0.02, z0 - 0.004 * d), (a, t - 0.02, z0 - 0.004 * d)], (0, 0, -d))
        for a, s in ((x0, -1), (x1, 1)): K.poly("vb_cloth", [(a, t - 0.02, z0), (a, t - 0.02, z1), (a + 0.02 * s, 0.14, z1), (a + 0.02 * s, 0.10, z0)], (s, 0, 0)); K.poly("vb_cloth", [(a - 0.006 * s, t - 0.02, z0), (a - 0.006 * s, t - 0.02, z1), (a + 0.014 * s, 0.14, z1), (a + 0.014 * s, 0.10, z0)], (-s, 0, 0))
        for a in (x0 + 0.08, x1 - 0.08): K.tube("gym_steel", (a, 0, z1 - 0.06), (a, t - 0.02, z1 - 0.06), 0.014, 5)
        col(K, x0, x1, 0, t, z0, z1)
        for a, c, q in ((-84.05, -52.42, 0.1), (-83.72, -52.36, -0.2), (-82.4, -52.44, 0.15)): u, v = 0.15 * math.cos(q), 0.15 * math.sin(q); K.poly("vb_paper", [(a - u, t + 0.003, c - 0.105 - v), (a + u, t + 0.003, c - 0.105 + v), (a + u, t + 0.003, c + 0.105 + v), (a - u, t + 0.003, c + 0.105 - v)], (0, 1, 0))
        for a, c in ((-84.4, -52.3), (-82.78, -52.28), (-81.8, -52.5)): K.cyl("vb_water", (a, c), 0.032, t, t + 0.17, 9, 0.030, caps=False); K.cyl("vb_water", (a, c), 0.030, t + 0.17, t + 0.205, 9, 0.013); K.cyl("vb_blue", (a, c), 0.015, t + 0.205, t + 0.225, 8)
        K.box("gym_steel", -83.28, -82.94, t, t + 0.018, -52.50, -52.26); K.poly("gym_black", [(-83.28, t + 0.018, -52.50), (-82.94, t + 0.018, -52.50), (-82.94, t + 0.235, -52.565), (-83.28, t + 0.235, -52.565)], (0, 0.2, 1)); K.poly("gym_steel", [(-83.28, t + 0.018, -52.506), (-82.94, t + 0.018, -52.506), (-82.94, t + 0.235, -52.571), (-83.28, t + 0.235, -52.571)], (0, -0.2, -1))       # laptop, its lid towards the court
        K.box("gym_black", -81.25, -80.55, 0.05, 0.72, -52.35, -51.80); col(K, -81.25, -80.55, 0, 0.72, -52.35, -51.80)      # road case with the amplifier, mixer on top
        [K.box("gym_steel", *q, *y, *z) for q in ((-81.265, -81.225), (-80.575, -80.535)) for y, z in (((0.05, 0.735), (-52.365, -52.325)), ((0.05, 0.735), (-51.825, -51.785)))]; K.box("gym_steel", -81.15, -80.65, 0.72, 0.80, -52.25, -51.92, "y")
        for a, c in ((-85.62, -51.95), (-75.3, -51.95)):                                                                   # loudspeakers on tripods, aimed at the middle of the field
            t_ = math.atan2(-80 - a, -61.25 - c); u, v = math.cos(t_), math.sin(t_); B = lambda p, y, q: (a + p * u + q * v, y, c - p * v + q * u); K.tube("gym_black", (a, 0.12, c), (a, 1.42, c), 0.019, 6)
            for q in (0.3, 2.4, 4.5): K.tube("gym_black", (a, 0.78, c), (a + 0.52 * math.cos(q), 0.02, c + 0.52 * math.sin(q)), 0.013, 4)
            w, d = 0.19, 0.17; y0, y1 = 1.40, 2.12; Q = [(-w, d), (w, d), (w * 0.72, -d), (-w * 0.72, -d)]
            for (p0, q0), (p1, q1) in zip(Q, Q[1:] + Q[:1]): m = B((p0 + p1) / 2, 0, (q0 + q1) / 2); K.poly("gym_black", [B(p0, y0, q0), B(p1, y0, q1), B(p1, y1, q1), B(p0, y1, q0)], (m[0] - a, 0, m[2] - c))
            for y, s in ((y0, -1), (y1, 1)): K.poly("gym_black", [B(p, y, q) for p, q in Q], (0, s, 0))
            K.poly("gym_line", [B(-w + 0.02, y0 + 0.03, d + 0.004), B(w - 0.02, y0 + 0.03, d + 0.004), B(w - 0.02, y1 - 0.03, d + 0.004), B(-w + 0.02, y1 - 0.03, d + 0.004)], (v, 0, u)); col(K, a - 0.3, a + 0.3, 0, 1.6, c - 0.3, c + 0.3)
    D.put("volleyball", -81.35, -53.02, 0.6, 1.0, g + 0.105)                                                               # spare ball in front of the officials; the page lets the same model fly
    import terrain; flat = lambda x, z: g + float(terrain.building(x, z)[0]) - terrain.lift(x, z)                     # the court is level, but copies are lifted with the slope of the ground beside it
    for x, z, w in CHAIRS: D.put("chair_white", x, z, w, 1.0, flat(x, z)); col(K, x - 0.24, x + 0.24, g, g + 0.75, z - 0.24, z + 0.24)
    for x, z, w in TABLE: D.put("chair_white", x, z, w, 1.0, flat(x, z)); col(K, x - 0.24, x + 0.24, g, g + 0.75, z - 0.24, z + 0.24)


def big_fan(K, x, y, z):
    """Industrial fan on a stand: round guard, three blades, facing the court."""
    h = y + 1.45; K.tube("gym_black", (x, y, z), (x, h, z), 0.025, 6); K.cyl("gym_black", (x, z), 0.30, y, y + 0.05, 14); n = 16; P = lambda r, i, d: (x + d, h + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n))
    for r, d in ((0.40, -0.06), (0.40, 0.10), (0.27, -0.10), (0.14, -0.12), (0.27, 0.14)):
        for i in range(n): K.tube("gym_steel", P(r, i, d), P(r, i + 1, d), 0.006, 3)
    for i in range(n): K.tube("gym_steel", P(0.06, i, -0.13), P(0.40, i, -0.06), 0.0035, 3)
    for k in range(3): a = 2.094 * k; q = [(x, h + r * math.cos(a + b), z + r * math.sin(a + b)) for r, b in ((0.05, -0.4), (0.36, -0.38), (0.38, 0.05), (0.33, 0.36), (0.05, 0.5))]; K.poly("gym_foil", q, (-1, 0, 0)); K.poly("gym_foil", [(p[0] + 0.006, p[1], p[2]) for p in q], (1, 0, 0))
    K.cyl("gym_black", (x + 0.03, z), 0.08, h - 0.08, h + 0.08, 8)


def court_hoop(K, s):
    """Older hoop on one dark green post: clear board of 1.8 x 1.2 m in an orange frame, blue shot clock on two thin pipes above it."""
    x = s * 12.8; f = Wall(K, (x, 0.12, 0), "x" if s > 0 else "X"); p = s * 14.45; o = "cc_orange"; g = "cc_green_post"
    f.quad("board_glass", -0.85, 0.85, 2.85, 3.95, 0.0); f.quad("board_glass", 0.85, -0.85, 2.85, 3.95, -0.012)
    for a, b, c, d in ((-0.9, 0.9, 3.94, 4.01), (-0.9, -0.83, 2.81, 4.01), (0.83, 0.9, 2.81, 4.01), (-0.9, 0.9, 2.81, 2.88)): f.box(o, a, b, c, d, -0.03, 0.02)
    for a, b, c, d in ((-0.295, 0.295, 3.46, 3.51), (-0.295, -0.245, 3.03, 3.46), (0.245, 0.295, 3.03, 3.46)): f.box(o, a, b, c, d, 0.001, 0.006)
    f.box(o, -0.09, 0.09, 2.90, 3.05, 0.02, 0.14); ring_net(K, (x - s * 0.375, 3.15, 0), o)
    K.box(g, p - 0.09, p + 0.09, 0.12, 3.55, -0.09, 0.09, "y")
    for y in (3.05, 3.46): K.box(g, *sorted((x + s * 0.09, p - s * 0.09)), y, y + 0.09, -0.045, 0.045)
    for z in (-0.33, 0.33): f.box("cc_steel", z - 0.02, z + 0.02, 2.90, 3.94, -0.09, -0.03)
    f.box("cc_steel", -0.80, 0.80, 3.78, 3.82, -0.09, -0.05)
    for z in (-1, 1): K.tube(g, (x + s * 0.07, 3.90, z * 0.78), (x + s * 0.12, 3.20, z * 0.30), 0.018, 4)
    for z in (-0.055, 0.055): f.box("cc_steel", z - 0.012, z + 0.012, 3.3, 4.22, -0.075, -0.05)
    f.box("gym_black", -0.23, 0.23, 4.20, 4.82, -0.10, 0.0, "f"); f.quad("court_clock", -0.23, 0.23, 4.20, 4.82, 0.0, UV); K.box("cc_slab", p - 0.35, p + 0.35, 0.12, 0.20, -0.35, 0.35, "y"); col(K, p - 0.35, p + 0.35, 0, 3, -0.35, 0.35)


def goal(K, x, z0, z1):
    """Five-a-side goal in yellow and black."""
    H, w = 2.08, 0.04; m = ("haz_yellow", "haz_black"); n = 10
    for z in (z0, z1):
        for i in range(n): K.box(m[i % 2], x - w, x + w, 0.12 + H * i / n, 0.12 + H * (i + 1) / n, z - w, z + w, "yY")
    n = 15
    for i in range(n): K.box(m[i % 2], x - w, x + w, 0.12 + H, 0.12 + H + 2 * w, z0 - w + (z1 - z0 + 2 * w) * i / n, z0 - w + (z1 - z0 + 2 * w) * (i + 1) / n, "")
    s = 1 if x > 0 else -1; b = 0.55
    for z in (z0, z1): K.tube("cc_steel", (x, 2.15, z), (x + s * b, 0.16, z), 0.018, 4); K.tube("cc_steel", (x, 0.16, z), (x + s * b, 0.16, z), 0.018, 4)
    K.tube("cc_steel", (x + s * b, 0.16, z0), (x + s * b, 0.16, z1), 0.018, 4)


# ------------------------------------------------------------------ Central Recreation and Fitness Center
for _n, _f, _c, _o in (
    ("rec_cream", "metal", "#e4dcbc", dict(dirt=0.16, streak=0.14)), ("rec_grey", "metal", "#b9bab1", dict(dirt=0.16, streak=0.14)), ("rec_white", "metal", "#d4d6db", dict(dirt=0.16, streak=0.14)), ("rec_pale", "metal", "#dddcd9", dict(dirt=0.16, streak=0.14)),
    ("rec_frame", "metal", "#c6c8cb", dict(dirt=0.25, streak=0.3)), ("rec_joint", "metal", "#8f918f", dict(dirt=0.2, streak=0)), ("rec_groove", "metal", "#3c3d38", dict(dirt=0.2, streak=0)), ("rec_cap", "metal", "#e9e9e6", dict(dirt=0.3)), ("rec_fascia", "metal", "#868a8d", dict(dirt=0.3, streak=0.3)),
    ("rec_base", "smooth", "#eceeef", dict(dirt=0.16, streak=0.10)), ("rec_side", "smooth", "#cfd0cd", dict(dirt=0.30, streak=0.30)), ("rec_soffit", "metal", "#64655f", dict(dirt=0.2, streak=0)), ("rec_roof", "seam", "#6b8479", dict(pitch=0.45, dirt=0.35)), ("rec_win", "metal", "#3d474c", dict(dirt=0.1, streak=0)),
    ("rec_glass", "mirror", "#bfd9e2", {}), ("rec_letters", "metal", "#1c1d20", dict(dirt=0.1, streak=0)), ("rec_sink", "steel", "#aeb1b2", dict(dirt=0.3)), ("rec_dark", "metal", "#15171a", dict(dirt=0.1, streak=0)), ("rec_kerb", "paint", "#d8ab3a", dict(wear=0.45)), ("rec_block", "stucco", "#cdc0a4", dict(dirt=1.0, streak=0.4)), ("rec_block_b", "stucco", "#b9ad95", dict(dirt=1.0, streak=0.5)), ("rec_rubber", "plastic", "#1a1a1b", dict(dirt=0.45, streak=0)), ("rec_spot", "light", "#e9ebe6", dict(power=0.7)),
    ("shed_floor", "slab", "#b4afa4", dict(dirt=0.3)), ("shed_green", "seam", "#1f7064", dict(pitch=0.30, dirt=0.35)), ("shed_gutter", "metal", "#1c4a40", dict(dirt=0.4)), ("shed_under", "smooth", "#cfccc2", dict(dirt=0.45, streak=0)), ("shed_post", "metal", "#d9d6cc", dict(dirt=0.5, streak=0.4, rust=0.15)), ("shed_cream", "seam", "#d8c9ab", dict(pitch=0.32, dirt=0.35)), ("shed_red", "metal", "#73392c", dict(dirt=0.5, rust=0.2)),
    ("shed_board", "wood", "#a59484", dict(dirt=0.3, keep=0.35)), ("shed_batten", "wood", "#6a5a4e", dict(dirt=0.3, keep=0.35)), ("shed_pale", "smooth", "#bdb1a1", dict(dirt=0.35)), ("rec_blue", "metal", "#2f6fa8", dict(dirt=0.1, streak=0)), ("shed_wall", "smooth", "#c9b99d", dict(dirt=0.7, streak=0.6)), ("shed_panel", "metal", "#dcdcd6", dict(dirt=0.6, streak=0.5)), ("event_tent", "fabric", "#eceae6", dict(dirt=0.45, streak=0.35)), ("event_skirt", "fabric", "#cfd1d3", dict(dirt=0.8, streak=0.7)),
):
    look.define(_n, _f, _c, **_o)


def letters(K, P, s, x0, x1, y0, y1, style="bold", d=0.09):
    """The centre's lettering as raised strokes. P(u, v, w) maps metres along the wall, up and out. `style`: bold (RECREATION, CENTRAL) or line (AND FITNESS CENTER)."""
    n = len(s.replace(" ", "")); gaps = s.count(" "); H = y1 - y0
    wd = dict(I=0.34, M=1.15, N=1.0, A=1.12, C=1.02, O=1.16, T=0.86, E=0.80, L=0.72, R=0.92, F=0.80, S=0.92, D=1.0) if style == "bold" else dict(I=0.30)
    W = sum(wd.get(c, 1.0) for c in s if c != " "); sp_ = 0.17 if style == "bold" else 0.22; k = (x1 - x0) / (W + sp_ * (n - 1) + 0.55 * gaps); x = x0
    def bar(poly):
        pts = [(x + a * w, y0 + b * H) for a, b in poly]; ar = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
        if ar < 0: pts.reverse()
        K.poly("rec_letters", [P(a, b, d) for a, b in pts], tuple(np.array(P(0, 0, 1)) - np.array(P(0, 0, 0))))
        for (a, b), (c, e) in zip(pts, pts[1:] + pts[:1]): m = np.array(P(e - b, -(c - a), 0)) - np.array(P(0, 0, 0)); K.poly("rec_letters", [P(a, b, 0), P(c, e, 0), P(c, e, d), P(a, b, d)], tuple(m))
    def ring(a0, a1, t, n=14, ex=1.0):                                                       # part of a round letter
        for i in range(n):
            u, v = math.radians(a0 + (a1 - a0) * i / n), math.radians(a0 + (a1 - a0) * (i + 1) / n); ro, ri = 0.5, 0.5 - t; tx, ti = 0.5, 0.5 - t * H / w if w else 0.3
            bar([(0.5 + tx * math.cos(u), 0.5 + ro * math.sin(u)), (0.5 + tx * math.cos(v), 0.5 + ro * math.sin(v)), (0.5 + ti * math.cos(v), 0.5 + ri * math.sin(v)), (0.5 + ti * math.cos(u), 0.5 + ri * math.sin(u))])
    r = lambda a, b, c, e: bar([(a, b), (c, b), (c, e), (a, e)])
    for c in s:
        if c == " ": x += 0.55 * k; continue
        w = wd.get(c, 1.0) * k; h = 0.17 if style == "bold" else 0.085; v = h * H / w
        if style == "bold":
            if c == "C": ring(42, 318, h)
            elif c == "O": ring(0, 360, h, 18)
            elif c == "E": r(0, 0, v, 1); r(v, 1 - h, 1, 1); r(v * 1.35, 0.5 - h / 2, 0.92, 0.5 + h / 2); r(v, 0, 1, h)
            elif c == "N": r(0, 0, v, 1); r(1 - v, 0, 1, 1); bar([(v, 1), (v, 0.70), (1 - v, 0), (1 - v, 0.30)])
            elif c == "T": r(0, 1 - h, 1, 1); r(0.5 - v / 2, 0, 0.5 + v / 2, 1 - h)
            elif c == "A": bar([(0, 0), (v * 1.05, 0), (0.5 + v * 0.1, 0.86), (0.5 - v * 0.42, 1)]); bar([(1, 0), (1 - v * 1.05, 0), (0.5 - v * 0.1, 0.86), (0.5 + v * 0.42, 1)]); bar([(0.36, 0.20), (0.64, 0.20), (0.60, 0.34), (0.40, 0.34)])
            elif c == "I": r(0.5 - v / 2, 0, 0.5 + v / 2, 1)
            elif c == "L": r(0, 0, v, 1); r(v * 1.4, 0, 1, h)
            elif c == "R":
                r(0, 0, v, 1); r(v, 1 - h, 0.62, 1); r(v * 1.6, 0.36, 0.62, 0.36 + h); bar([(0.62, 1), (0.86, 0.94), (0.86 - v * 0.6, 0.80), (0.62, 1 - h)]); bar([(0.86, 0.94), (1, 0.78), (1, 0.58), (1 - v, 0.58), (1 - v, 0.76)]); bar([(1, 0.58), (0.86, 0.42), (0.62, 0.36), (0.62, 0.53), (1 - v, 0.60)])
                bar([(0.46, 0.36), (0.72, 0.36), (1, 0), (1 - v * 1.25, 0)])
        else:                                                                               # thin outlines leaning forward are simplified to upright double strokes
            q = lambda a, b, c_, e: r(a, b, c_, e)
            if c == "I": q(0.5 - v / 2, 0, 0.5 + v / 2, 1)
            elif c == "T": q(0, 1 - h, 1, 1); q(0.5 - v / 2, 0, 0.5 + v / 2, 1 - h)
            elif c == "N": q(0, 0, v, 0.92); q(1 - v, 0, 1, 0.92); q(0, 1 - h, 1, 1)
            elif c == "D": q(0, 0, v, 1); q(1 - v, 0, 1, 1); q(v, 1 - h, 1 - v, 1); q(v, 0, 1 - v, h); q(v, 0.46, 1 - v, 0.46 + h)
            else:
                if c in "FECA": q(0, 0, v, 1)
                if c in "FECSAR": q(0 if c in "S" else v, 1 - h, 1, 1)
                if c in "FESAR": q(v if c != "S" else 0, 0.48, 1 if c in "SAR" else 0.9, 0.48 + h)
                if c in "ECS": q(v if c != "S" else 0, 0, 1, h)
                if c == "S": q(0, 0.48, v, 1); q(1 - v, 0, 1, 0.5)
                if c in "A": q(1 - v, 0, 1, 1)
                if c == "R": q(0, 0, v, 1); q(1 - v, 0.52, 1, 1); bar([(0.55, 0.48), (0.75, 0.48), (1, 0), (0.82, 0)])
        x += w + sp_ * k


def rec_window(K, F, u0, u1, v0, v1, n, deep=0.16):
    """Wide window of the front: one tall light over two low ones in every bay."""
    r1, r2 = v0 + (v1 - v0) * 0.275, v0 + (v1 - v0) * 0.54; F.quad("rec_glass", u0, u1, v0, v1, -deep); f = "rec_win"
    for i in range(n + 1): u = u0 + (u1 - u0) * i / n; w = 0.045 if 0 < i < n else 0.05; F.box(f, max(u0, u - w), min(u1, u + w), v0, v1, -deep, -deep + 0.09, "btu")
    for v in (v0 + 0.04, r1, r2, v1 - 0.04): F.box(f, u0, u1, v - 0.04, v + 0.04, -deep, -deep + 0.08, "blr")
    for i in range(n):                                                                     # sashes that open sit a little proud of the fixed light
        a, b = u0 + (u1 - u0) * (i + 0.06) / n, u0 + (u1 - u0) * (i + 0.94) / n
        for c, d in ((v0 + 0.07, r1 - 0.04), (r1 + 0.04, r2 - 0.04)): F.box(f, a, b, d - 0.05, d, -deep, -deep + 0.075, "blrt"); F.box(f, a, a + 0.05, c, d - 0.05, -deep, -deep + 0.075, "btu"); F.box(f, b - 0.05, b, c, d - 0.05, -deep, -deep + 0.075, "btu")


def recreation(K):
    """Front solved from the 2023 photograph taken before it and the 2019 view from the air; long sides and back are not in any photo."""
    inside = os.environ.get("NEU_REC") != "bare"       # "bare" leaves the rooms out
    if inside: import b_recreation_in               # the rooms; it takes helpers from here, so it is loaded late
    b = B["recreation"]; x0, z0, x1, z1 = b["roof"]; C = (z0 + z1) / 2; H = (z1 - z0) / 2; g = sp.ground(x1 + 4, C); He, Hr = 13.6, 17.1; X = x1 - 0.1; XW = x0 + 0.1; s = (Hr - He) / H
    rake = lambda u, off=0.0: He + s * (H - abs(u)) - off
    from shapely.geometry import Polygon, box
    with K.transform(lambda a, y, c: (a, g + y, c)):
        K.group = "recreation"
        # roof planes, white gutters and caps
        for sg in (1, -1): q = [(x0 + 0.45, He - 0.32, C + sg * (H - 0.45)), (x1 - 0.45, He - 0.32, C + sg * (H - 0.45)), (x1 - 0.45, Hr - 0.30, C), (x0 + 0.45, Hr - 0.30, C)]; slope(K, "rec_roof", q if sg > 0 else [q[1], q[0], q[3], q[2]])
        K.box("rec_cap", x0 + 0.45, x1 - 0.45, Hr - 0.33, Hr - 0.17, C - 0.32, C + 0.32, "xXy")
        for sg in (1, -1): z = C + sg * H; K.box("rec_cap", x0 + 0.02, x1 - 0.02, He - 0.42, He - 0.10, *sorted((z, z - sg * 0.50)), "xX")
        # the front: u runs north from the line of the ridge
        F = Wall(K, (X, 0, C), "X"); P = F.p; dirn = lambda u, v, d: tuple(np.array(P(u, v, d)) - np.array(P(0, 0, 0))); fw, gw = 0.96, 0.24; fu = H - fw - gw; V0, rows, cols = 4.50, 0.52, 16; cw = 2 * fu / cols; top_ = 4.02
        wins = [(-3.90, 3.94, 5.97, 8.83, 8), (6.50, 11.50, 5.97, 8.83, 5), (-11.50, -6.50, 5.97, 8.83, 5)]; T = 1.02
        for sg in (-1, 1):                                                                   # broad frame round the gable
            F.poly("rec_frame", [(sg * H, rake(H)), (0, rake(0)), (0, rake(0, fw * T)), (sg * (H - fw), rake(H - fw, fw * T))]); F.poly("rec_frame", [(sg * H, 0), (sg * H, rake(H)), (sg * (H - fw), rake(H - fw, fw * T)), (sg * (H - fw), 0)])
            a, c = (-H, 0) if sg < 0 else (0, H)
            K.poly("rec_cap", [P(a, rake(a) + 0.10, 0.06), P(c, rake(c) + 0.10, 0.06), P(c, rake(c) + 0.10, -0.55), P(a, rake(a) + 0.10, -0.55)], (0, 1, 0)); K.poly("rec_cap", [P(a, rake(a) - 0.10, 0.06), P(c, rake(c) - 0.10, 0.06), P(c, rake(c) + 0.10, 0.06), P(a, rake(a) + 0.10, 0.06)], dirn(0, 0, 1)); K.poly("rec_cap", [P(a, rake(a) - 0.35, -0.55), P(c, rake(c) - 0.35, -0.55), P(c, rake(c) + 0.10, -0.55), P(a, rake(a) + 0.10, -0.55)], dirn(0, 0, -1))
            K.poly("rec_cap", [P(sg * H, rake(H) - 0.35, 0), P(sg * H, rake(H) - 0.35, -0.55), P(sg * H, rake(H) + 0.10, -0.55), P(sg * H, rake(H) + 0.10, 0)], dirn(sg, 0, 0)); K.poly("rec_cap", [P(sg * H, rake(H) - 0.10, 0.06), P(sg * H, rake(H) - 0.10, 0), P(sg * H, rake(H) + 0.10, 0), P(sg * H, rake(H) + 0.10, 0.06)], dirn(sg, 0, 0)); K.poly("rec_cap", [P(a, rake(a) - 0.10, 0.06), P(c, rake(c) - 0.10, 0.06), P(c, rake(c) - 0.10, 0), P(a, rake(a) - 0.10, 0)], (0, -1, 0))
            for i in range(9):                                                               # joints of the frame panels
                u = sg * (1.0 + 2.05 * i)
                if abs(u) < H - fw: F.poly("rec_joint", [(u - 0.006, rake(u) - 0.10), (u + 0.006, rake(u) - 0.10), (u + 0.006, rake(u, fw * T)), (u - 0.006, rake(u, fw * T))], 0.002)
            for v in (2.4, 4.9, 7.3, 9.7, 11.9): F.quad("rec_joint", *sorted((sg * (H - fw), sg * H)), v - 0.006, v + 0.006, 0.002)
        # shadow gap between frame and cladding
        inner = [(-(H - fw), V0), (-(H - fw), rake(H - fw, fw * T)), (0, rake(0, fw * T)), (H - fw, rake(H - fw, fw * T)), (H - fw, V0)]; field = [(-fu, V0), (-fu, rake(fu, (fw + gw) * T)), (0, rake(0, (fw + gw) * T)), (fu, rake(fu, (fw + gw) * T)), (fu, V0)]; dp, mid = -0.20, np.array(P(0, 8.0))
        for p, q in zip(inner, inner[1:]): K.poly("rec_groove", [P(*p, 0), P(*q, 0), P(*q, dp), P(*p, dp)], tuple(mid - (np.array(P(*p)) + np.array(P(*q))) / 2))
        for (p, q), (r, t) in zip(zip(inner, inner[1:]), zip(field, field[1:])): F.poly("rec_groove", [p, q, t, r], dp)
        for p, q in zip(field, field[1:]): K.poly("rec_groove", [P(*p, dp), P(*q, dp), P(*q, -0.03), P(*p, -0.03)], tuple((np.array(P(*p)) + np.array(P(*q))) / 2 - mid))
        # cladding: four shades take turns up every column, and each column to the north starts one row higher
        area = Polygon(field)
        for a, c, d, e, _ in wins: area = area.difference(box(a, d, c, e))
        f0, f1 = wins[0][2], wins[0][3]
        F.poly("rec_joint", [(-fu, V0), (fu, V0), (fu, f0), (-fu, f0)], -0.05); F.poly("rec_joint", [(-fu, f1)] + field[1:4] + [(fu, f1)], -0.05)
        for a, c in ((-fu, wins[2][0]), (wins[2][1], wins[0][0]), (wins[0][1], wins[1][0]), (wins[1][1], fu)): F.quad("rec_joint", a, c, f0, f1, -0.05)
        for i in range(cols):
            a, c = -fu + cw * i, -fu + cw * (i + 1)
            for j in range(24): F.shape(("rec_cream", "rec_white", "rec_pale", "rec_grey")[(j - i + 1) % 4], area.intersection(box(a + 0.006, V0 + rows * j + 0.005, c - 0.006, V0 + rows * (j + 1) - 0.005)), -0.03)
        for a, c, d, e, n in wins:
            rec_window(K, F, a, c, d, e, n)
            for p, q, m in (((a, d), (c, d), (0, 1, 0)), ((a, e), (c, e), (0, -1, 0)), ((a, d), (a, e), dirn(1, 0, 0)), ((c, d), (c, e), dirn(-1, 0, 0))): K.poly("rec_win", [P(*p, -0.16), P(*q, -0.16), P(*q, -0.03), P(*p, -0.03)], m)
        K.group = "recreation_d"
        letters(K, P, "CENTRAL", -3.99, -0.58, 11.29, 11.90); letters(K, P, "RECREATION", -3.99, 4.07, 10.21, 11.20); letters(K, P, "AND", -4.02, -2.92, 9.66, 10.02, "line"); letters(K, P, "FITNESS CENTER", -2.52, 3.98, 9.62, 10.10, "line")
        F.box("rec_letters", -2.55, 3.93, 9.46, 9.54, 0, 0.07, "b")
        K.group = "recreation"
        # ground floor: white wall, slot windows, deep canopy over the entrance
        d0, d1 = -1.81, 1.71; slots = [(-5.45, -2.35), (2.24, 5.20), (7.32, 10.20), (11.46, 14.35), (-10.30, -7.45), (-14.0, -11.1)]; fl = H - fw
        opened(K, F, "rec_base", -fl, fl, 0, top_, [(d0, d1, 0, 2.42)] + [(a, c, 2.02, 2.40) for a, c in slots], 0.18)
        F.quad("rec_groove", -fl, fl, top_, V0, -0.30); K.poly("rec_groove", [P(-fl, top_, 0), P(fl, top_, 0), P(fl, top_, -0.30), P(-fl, top_, -0.30)], (0, 1, 0)); K.poly("rec_groove", [P(-fl, V0, -0.05), P(fl, V0, -0.05), P(fl, V0, -0.30), P(-fl, V0, -0.30)], (0, -1, 0))
        for a, c in slots:
            F.quad("rec_dark", a, c, 2.02, 2.40, -0.10)
            for i in range(5): u = a + (c - a) * i / 4; F.box("rec_win", max(a, u - 0.02), min(c, u + 0.02), 2.02, 2.40, -0.10, -0.06, "btu")
        q = P
        if not inside:                                                                      # shallow lobby behind the open doors
            K.poly("terrazzo", [q(d0 - 1, 0.12, 0), q(d1 + 1, 0.12, 0), q(d1 + 1, 0.12, -5), q(d0 - 1, 0.12, -5)], (0, 1, 0)); K.poly("rec_side", [q(d0 - 1, 0, -5), q(d1 + 1, 0, -5), q(d1 + 1, 3, -5), q(d0 - 1, 3, -5)], dirn(0, 0, 1)); K.poly("rec_soffit", [q(d0 - 1, 2.95, -0.18), q(d1 + 1, 2.95, -0.18), q(d1 + 1, 2.95, -5), q(d0 - 1, 2.95, -5)], (0, -1, 0))
            for u, n in ((d0 - 1, 1), (d1 + 1, -1)): K.poly("rec_side", [q(u, 0, -0.18), q(u, 0, -5), q(u, 3, -5), q(u, 3, -0.18)], dirn(n, 0, 0))
            for a, c in ((d0 - 1, d0), (d1, d1 + 1)): K.poly("rec_side", [q(a, 0, -0.18), q(c, 0, -0.18), q(c, 3, -0.18), q(a, 3, -0.18)], dirn(0, 0, -1))
            K.poly("rec_side", [q(d0, 2.42, -0.18), q(d1, 2.42, -0.18), q(d1, 3, -0.18), q(d0, 3, -0.18)], dirn(0, 0, -1))
        F.box("rec_win", d0, d0 + 0.07, 0, 2.42, -0.16, -0.06); F.box("rec_win", d1 - 0.07, d1, 0, 2.42, -0.16, -0.06); F.box("rec_win", d0, d1, 2.35, 2.42, -0.16, -0.06, "t")
        if not inside: F.quad("rec_dark", -1.5, 1.3, 0.12, 2.3, -4.98)
        for u in () if inside else (-0.75, 0.55): F.box("rec_win", u - 0.03, u + 0.03, 0.12, 2.3, -4.97, -4.94, "bt")
        for x, z in () if inside else ((X - 1.4, C + 0.9), (X - 3.4, C - 0.8)): K.poly("rec_spot", [(x - 0.3, 2.94, z - 0.3), (x + 0.3, 2.94, z - 0.3), (x + 0.3, 2.94, z + 0.3), (x - 0.3, 2.94, z + 0.3)], (0, -1, 0))
        c0, c1, dc = -7.15, 7.45, 2.30
        F.quad("rec_fascia", c0, c1, 3.58, 4.20, dc); K.poly("rec_soffit", [P(c0, 3.36, 0), P(c1, 3.36, 0), P(c1, 3.58, dc), P(c0, 3.58, dc)], (0, -1, 0)); K.poly("rec_frame", [P(c0, 4.00, 0), P(c1, 4.00, 0), P(c1, 4.20, dc), P(c0, 4.20, dc)], (0, 1, 0))
        for u, n in ((c0, -1), (c1, 1)): K.poly("rec_fascia", [P(u, 3.36, 0), P(u, 3.58, dc), P(u, 4.20, dc), P(u, 4.00, 0)], dirn(n, 0, 0))
        K.group = "recreation_d"
        for i in range(-3, 4): u = 2.27 * i - 0.01; F.quad("rec_white", u - 0.008, u + 0.008, 3.59, 4.19, dc + 0.003)
        for i in range(7):
            for d, u in ((1.75, -6.4 + 2.12 * i), (0.45, -6.3 + 2.12 * i)): c = P(u, 3.36 + 0.0957 * d - 0.012, d); K.poly("rec_spot", [(c[0] + 0.075 * math.cos(t * math.pi / 4), c[1], c[2] + 0.075 * math.sin(t * math.pi / 4)) for t in range(8)], (0, -1, 0))
        F.box("rec_base", -2.42, 9.4, -0.3, 0.12, 0, 2.05, "bl", "shed_floor"); F.box("rec_kerb", -2.42, 9.4, -0.3, 0.125, 2.05, 2.13, "bl"); F.box("rec_kerb", -2.50, -2.42, -0.3, 0.125, 0, 2.13, "br")          # begins beside the door, as the yellow edge does in the photograph of 2023
        # Left of the entrance a white board with a hygiene poster, steel box posts under the canopy, a notice box. The two wash basins of 2023 gave way to a flower bed (photograph of May 2026)
        F.box("rec_base", -5.40, -1.95, 0.0, 1.98, 0.0, 0.05, "bu")
        for u in (-4.42, -2.85): F.box("rec_joint", u, u + 0.01, 0.0, 1.97, 0.05, 0.053, "bu")
        F.quad("rec_poster", -2.80, -2.00, 0.16, 1.94, 0.052, UV)
        for u, v in ((6.03, 0.12), (-5.75, 0.0)): F.box("rec_fascia", u, u + 0.18, v, 3.40, 0, 0.12, "bt")
        F.box("rec_blue", 5.62, 5.95, 1.22, 1.78, 0, 0.05, "b")
        # black rubber ramp for trolleys at the left end of the platform
        a, c, h = -2.42, -0.20, 0.112; K.poly("rec_rubber", [P(a, h, 2.13), P(c, h, 2.13), P(c, 0.012, 2.86), P(a, 0.012, 2.86)], (0, 1, 0)); F.quad("rec_rubber", a, c, 0, 0.012, 2.86)
        for u, n in ((a, -1), (c, 1)): K.poly("rec_rubber", [P(u, 0, 2.13), P(u, h, 2.13), P(u, 0.012, 2.86), P(u, 0, 2.86)], dirn(n, 0, 0))
        for k in range(1, 9): t = k / 9; F.box("rec_dark", a + 0.03, c - 0.03, h - (h - 0.012) * t - 0.004, h - (h - 0.012) * t + 0.004, 2.13 + 0.73 * t, 2.14 + 0.73 * t, "bu")
        # bracket with two spikes on the canopy
        for u, t in ((6.02, 0.03), (6.12, -0.02)): K.tube("rec_dark", P(u, 4.15, 1.9), P(u + t, 4.95, 1.9), 0.02, 5)
        K.tube("rec_dark", P(6.12, 4.70, 1.9), P(6.75, 4.20, 1.9), 0.015, 4); F.box("rec_dark", 5.98, 6.16, 4.60, 4.72, 1.84, 1.96)
        K.group = "recreation"
        # long sides and back: rendered walls between piers, windows of the court level, slots below (not seen in any photo)
        for sg in (1, -1):
            z = C + sg * (H - 0.45); G = Wall(K, (0, 0, z), "Z" if sg > 0 else "z"); u = (lambda x: x) if sg > 0 else (lambda x: -x); n = 7; e = (X - XW - 1.4) / n; a0 = XW + 0.6; hs = []
            for i in range(n): c = a0 + e * (i + 0.5); hs.append((*sorted((u(c - 2.0), u(c + 2.0))), 5.97, 8.83)); hs.append((*sorted((u(c - 1.45), u(c + 1.45))), 2.02, 2.40))
            lo, hi = sorted((u(XW), u(X - 0.8))); opened(K, G, "rec_side", lo, hi, 0, He - 0.4, hs, 0.14)
            for i, h in enumerate(hs):
                if i % 2 == 0: rec_window(K, G, *h, 4, 0.14)
                else: G.quad("rec_dark", *h, -0.10)
            for i in range(n + 1): c = u(a0 + e * i); G.box("rec_side", c - 0.28, c + 0.28, 0, He - 0.42, 0, 0.16, "tub")
            for i in range(0, n, 2): c = u(a0 + e * i + 0.42); K.cyl("rec_base", G.p(c, 0, 0.10)[::2], 0.07, 0, He - 0.42, 8, caps=False)
            for v in (4.7, 9.6):
                for i in range(n): a, c = sorted((u(a0 + e * i + 0.28), u(a0 + e * (i + 1) - 0.28))); G.box("rec_side", a, c, v, v + 0.12, 0, 0.05, "blr")
        G = Wall(K, (XW, 0, C), "x"); G.poly("rec_side", [(-H + 0.45, 0), (H - 0.45, 0), (H - 0.45, rake(H - 0.45) - 0.1), (0, Hr - 0.1), (-H + 0.45, rake(H - 0.45) - 0.1)])
        for a, c in ((-H, 0), (0, H)): Q = G.p; K.poly("rec_cap", [Q(a, rake(a) + 0.10, 0.06), Q(c, rake(c) + 0.10, 0.06), Q(c, rake(c) + 0.10, -0.55), Q(a, rake(a) + 0.10, -0.55)], (0, 1, 0)); K.poly("rec_cap", [Q(a, rake(a) - 0.55, 0.06), Q(c, rake(c) - 0.55, 0.06), Q(c, rake(c) + 0.10, 0.06), Q(a, rake(a) + 0.10, 0.06)], (-1, 0, 0)); K.poly("rec_cap", [Q(a, rake(a) - 0.35, -0.55), Q(c, rake(c) - 0.35, -0.55), Q(c, rake(c) + 0.10, -0.55), Q(a, rake(a) + 0.10, -0.55)], (1, 0, 0)); K.poly("rec_cap", [Q(a, rake(a) - 0.55, 0.06), Q(c, rake(c) - 0.55, 0.06), Q(c, rake(c) - 0.55, 0), Q(a, rake(a) - 0.55, 0)], (0, -1, 0)); e = a if a else c; K.poly("rec_cap", [Q(e, rake(H) - 0.55, 0.06), Q(e, rake(H) - 0.55, -0.55), Q(e, rake(H) + 0.10, -0.55), Q(e, rake(H) + 0.10, 0.06)], (0, 0, 1 if Q(e, 0)[2] > C else -1))
        for i in range(-3, 4): c = i * 4.9; G.box("rec_side", c - 0.28, c + 0.28, 0, rake(c) - 0.6, 0, 0.16, "tub")
        for v in (4.7, 9.6): G.box("rec_side", -H + 0.45, H - 0.45, v, v + 0.12, 0, 0.05, "b")
        for z, q in ((C + H, 1), (C - H, -1)):                                               # returns of the front frame
            K.box("rec_frame", X - 0.8, X, 0, He - 0.40, *sorted((z, z - q * 0.45)), "yYX")
        # solid but for the lobby
        if inside: b_recreation_in.rooms(K, X, C); [col(K, *v) for v in ((XW, X - 53.3, 0, He, z0 + 0.4, z1 - 0.4), (XW, X, 0, He, z0 + 0.3, C - 17.1), (XW, X, 0, He, C + 17.1, z1 - 0.3), (X - 0.3, X, 0, He, C - d0, z1 - 0.4), (X - 0.3, X, 0, He, z0 + 0.4, C - d1), (X - 0.3, X, 2.5, He, C - d1, C - d0))]
        else: col(K, XW, X - 5.0, 0, He, z0 + 0.4, z1 - 0.4); col(K, X - 5.0, X, 0, He, C - d0, z1 - 0.4); col(K, X - 5.0, X, 0, He, z0 + 0.4, C - d1)
        gg, K.group = K.group, "COL"; K.poly("none", [P(-2.5, 0.12, -5), P(9.4, 0.12, -5), P(9.4, 0.12, 2.1), P(-2.5, 0.12, 2.1)], (0, 1, 0)); K.group = gg


def sheds(K):
    """The two open sheds in front of the centre and the event tents between them. Outlines from the satellite picture; the north eave of the
    green one is set 0.9 m further south, where the photograph taken along its gutter puts it."""
    x0, z0, x1, z1 = -258.8, 61.4, -224.9, 78.1; g = sp.ground(x1, z0)
    with K.transform(lambda a, y, c: (a, g + y, c)):
        K.group = "recreation"; y, zc = 3.46, (z0 + z1) / 2; p, q = (-249.7, y + 2.85, zc), (-232.9, y + 2.85, zc); c = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
        for f in ([c[2], c[3], p, q], [c[0], c[1], q, p], [c[1], c[2], q], [c[3], c[0], p]): slope(K, "shed_green", f)
        for a, d in ((p, q), (c[0], p), (c[3], p), (c[1], q), (c[2], q)): K.tube("shed_green", (a[0], a[1] + 0.02, a[2]), (d[0], d[1] + 0.02, d[2]), 0.08, 5)
        for a0, a1, b0, b1, sk in ((x0 - 0.12, x1 + 0.12, z0 - 0.12, z0 + 0.02, ""), (x0 - 0.12, x1 + 0.12, z1 - 0.02, z1 + 0.12, ""), (x0 - 0.12, x0 + 0.02, z0 + 0.02, z1 - 0.02, "zZ"), (x1 - 0.02, x1 + 0.12, z0 + 0.02, z1 - 0.02, "zZ")): K.box("shed_gutter", a0, a1, y - 0.24, y + 0.02, b0, b1, sk)
        K.poly("shed_under", [(x0 + 0.02, y - 0.22, z0 + 0.02), (x1 - 0.02, y - 0.22, z0 + 0.02), (x1 - 0.02, y - 0.22, z1 - 0.02), (x0 + 0.02, y - 0.22, z1 - 0.02)], (0, -1, 0))
        K.box("shed_floor", x0 + 0.6, x1 - 0.6, -0.4, 0.13, z0 + 0.7, z1 - 0.5, "y"); xs = [x0 + 1.0 + (x1 - x0 - 2.0) * i / 6 for i in range(7)]; zs = (z0 + 1.0, zc, z1 - 0.9)
        for x in xs:
            for z in zs: K.box("shed_post", x - 0.09, x + 0.09, 0.13, y - 0.42, z - 0.09, z + 0.09, "yY"); K.box("cc_slab", x - 0.16, x + 0.16, 0.13, 0.22, z - 0.16, z + 0.16, "y"); col(K, x - 0.09, x + 0.09, 0, 3, z - 0.09, z + 0.09)
            K.box("shed_post", x - 0.05, x + 0.05, y - 0.42, y - 0.22, z0 + 0.3, z1 - 0.3, "Y")
        for z in zs: K.box("shed_post", x0 + 0.3, x1 - 0.3, y - 0.36, y - 0.23, z - 0.05, z + 0.05, "Y")
        # the east end is closed with panels, lattice and a low wall
        F = Wall(K, (x1 - 0.95, 0, 0), "X"); u = lambda z: -z
        for a, d, v0, v1, m in ((z1 - 0.9, z1 - 5.2, 0.13, 2.45, "shed_panel"), (z1 - 5.4, z1 - 9.3, 0.13, 2.65, "rec_base"), (z1 - 9.5, z0 + 3.6, 0.13, 0.95, "shed_panel"), (z0 + 3.4, z0 + 1.1, 0.13, 2.65, "rec_base")): F.box(m, u(a), u(d), v0, v1, -0.05, 0.05, "u")
        n = 28; a, d = u(z1 - 9.5), u(z0 + 3.6); K.group = "recreation_d"
        for i in range(n + 1): t = a + (d - a) * i / n; F.box("shed_gutter", t - 0.012, t + 0.012, 0.95, 2.62, -0.012, 0.012, "tu")
        for v in (1.55, 2.10, 2.62): F.box("shed_gutter", a, d, v, v + 0.03, -0.016, 0.016)
        for i in range(8):
            for z in (zc + 3.9, zc - 3.9): x = x0 + 3.2 + 3.7 * i; K.box("gym_white", x - 0.6, x + 0.6, y - 0.29, y - 0.23, z - 0.05, z + 0.05, "Y")
        K.group = "recreation"; col(K, x1 - 1.02, x1 - 0.88, 0, 2.7, z0 + 1.1, z1 - 0.9)
        for z in (zc - 3.3, zc + 3.3):                                                                                     # tables near the entrance, the rest stays free
            for i in range(3): table(K, x0 + 3.4 + 4.4 * i, 0.13, z)
    x0, x1, z0, z1 = -258.8, -227.1, 32.2, 51.2; X, Z, w = (x0 + x1) / 2, (z0 + z1) / 2, 0.0209                           # turned 1.2 degrees, as the satellite shows
    with K.transform(lambda a, y, c: (X + (a - X) + (c - Z) * w, g + y, Z - (a - X) * w + (c - Z))):
        K.group = "recreation"; zr = 42.4; ys, yr, yh, yn = 2.95, 3.90, 4.95, 4.05                                             # two roof planes at different heights with a gap at the ridge
        slope(K, "shed_cream", [(x0, ys, z1), (x1, ys, z1), (x1, yr, zr - 0.1), (x0, yr, zr - 0.1)]); slope(K, "shed_cream", [(x1, yn, z0), (x0, yn, z0), (x0, yh, zr + 0.25), (x1, yh, zr + 0.25)])
        for q in ([(x0, ys - 0.06, z1), (x1, ys - 0.06, z1), (x1, yr - 0.06, zr - 0.1), (x0, yr - 0.06, zr - 0.1)], [(x1, yn - 0.06, z0), (x0, yn - 0.06, z0), (x0, yh - 0.06, zr + 0.25), (x1, yh - 0.06, zr + 0.25)]): K.poly("cc_lining", q, (0, -1, 0))
        K.box("shed_red", x0, x1, yh - 0.22, yh + 0.01, zr + 0.20, zr + 0.27); K.box("shed_red", x0, x1, ys - 0.20, ys + 0.01, z1 - 0.03, z1 + 0.06); K.box("shed_red", x0, x1, yn - 0.20, yn + 0.01, z0 - 0.06, z0 + 0.03)
        for x, s in ((x0, -1), (x1, 1)):
            for (a, za), (d, zd) in (((ys, z1), (yr, zr - 0.1)), ((yn, z0), (yh, zr + 0.25))): K.poly("shed_red", [(x, a - 0.2, za), (x, d - 0.2, zd), (x, d + 0.01, zd), (x, a + 0.01, za)], (s, 0, 0)); K.poly("shed_red", [(x - s * 0.03, a - 0.2, za), (x - s * 0.03, d - 0.2, zd), (x - s * 0.03, d - 0.05, zd), (x - s * 0.03, a - 0.05, za)], (-s, 0, 0)); K.poly("shed_red", [(x, a - 0.2, za), (x, d - 0.2, zd), (x - s * 0.03, d - 0.2, zd), (x - s * 0.03, a - 0.2, za)], (0, -1, 0))
        K.poly("shed_cream", [(x0, yr - 0.06, zr - 0.1), (x1, yr - 0.06, zr - 0.1), (x1, yr, zr - 0.1), (x0, yr, zr - 0.1)], (0, 0, -1)); [K.poly("shed_red", [(x, yr - 0.2, zr - 0.1), (x + d, yr - 0.2, zr - 0.1), (x + d, yr + 0.01, zr - 0.1), (x, yr + 0.01, zr - 0.1)], (0, 0, -1)) for x, d in ((x0, 0.03), (x1, -0.03))]; top = lambda z: yn + (yh - yn) * (z - z0) / (zr + 0.25 - z0) - 0.065
        K.box("shed_floor", x0 + 0.4, x1 - 0.4, -0.4, 0.10, z0 + 0.6, z1 - 0.7, "y"); xs = [x0 + 0.8 + (x1 - x0 - 1.6) * i / 7 for i in range(8)]
        for x in xs:
            for z, h in ((z1 - 1.0, ys + 0.02), (zr, yh - 0.25), (z0 + 0.8, yn + 0.02)): K.box("shed_red", x - 0.06, x + 0.06, 0.10, h, z - 0.06, z + 0.06, "yY"); col(K, x - 0.08, x + 0.08, 0, 3, z - 0.08, z + 0.08)
            K.group = "recreation_d"; K.tube("shed_red", (x, ys - 0.08, z1 - 0.2), (x, yr - 0.15, zr), 0.045, 4); K.tube("shed_red", (x, ys - 0.38, z1 - 1.0), (x, ys - 0.08, zr), 0.035, 4); K.tube("shed_red", (x, yn - 0.08, z0 + 0.2), (x, yh - 0.15, zr), 0.045, 4); K.tube("shed_red", (x, yn - 0.35, z0 + 0.8), (x, yn - 0.05, zr), 0.035, 4)
            for k in range(5): t = (k + 0.5) / 5; a, d = z1 - 0.9 + (zr - z1 + 0.9) * t, z0 + 0.8 + (zr - z0 - 0.8) * t; K.tube("shed_red", (x, ys - 0.38 + 0.30 * t, a), (x, ys - 0.08 + (yr - ys - 0.08) * min(1, t + 0.05), a), 0.02, 4); K.tube("shed_red", (x, yn - 0.35 + 0.30 * t, d), (x, yn - 0.08 + (yh - yn - 0.08) * min(1, t + 0.05), d), 0.02, 4)
            K.group = "recreation"
        # closed room at the east end, as in the view from the air; board partition under the south eave near the entrance
        e0 = x1 - 6.2; F = Wall(K, (x1 - 0.5, 0, 0), "X"); opened(K, F, "shed_wall", -(zr - 0.2), -(z0 + 0.7), 0, 3.80, [(-(z0 + 6.6), -(z0 + 5.4), 0.95, 2.1), (-(z0 + 3.6), -(z0 + 2.7), 0, 2.1)], 0.12); F.quad("rec_dark", -(z0 + 6.6), -(z0 + 5.4), 0.95, 2.1, -0.10); F.quad("door", -(z0 + 3.6), -(z0 + 2.7), 0, 2.1, -0.08)
        p, q = z0 + 0.7, zr - 0.2; F.poly("shed_wall", [(-q, 3.80), (-p, 3.80), (-p, top(p)), (-q, top(q))]); F = Wall(K, (e0, 0, 0), "x"); F.poly("shed_wall", [(p, 0), (q, 0), (q, top(q)), (p, top(p))]); F = Wall(K, (0, 0, q), "Z"); F.quad("shed_wall", e0, x1 - 0.5, 0, top(q)); F = Wall(K, (0, 0, p), "z"); F.quad("shed_wall", -(x1 - 0.5), -e0, 0, top(p)); col(K, e0, x1 - 0.5, 0, 3.7, z0 + 0.7, zr - 0.2)
        F = Wall(K, (0, 0, z1 - 1.35), "Z"); a0, a1 = x0 + 0.95, x0 + 13.0; F.box("shed_board", a0, a1, 0.10, 2.72, -0.05, 0.05, "u"); col(K, a0, a1, 0, 2.7, z1 - 1.42, z1 - 1.28); K.group = "recreation_d"; n = 9
        for i in range(n + 1): t = a0 + (a1 - a0) * i / n; F.box("shed_batten", t - 0.03, t + 0.03, 0.10, 2.72, 0.05, 0.075, "bu")
        for i in range(n):
            t = a0 + (a1 - a0) * i / n
            if i in (1, 2, 5, 6): F.box("shed_batten", t + 0.12, t + 1.22, 1.05, 1.10, 0.05, 0.07, "b"); F.box("shed_batten", t + 0.12, t + 1.22, 1.95, 2.00, 0.05, 0.07, "b"); F.quad("shed_pale", t + 0.14, t + 1.20, 1.10, 1.95, 0.056)
    with K.transform(lambda a, y, c: (a, g + y, c)):
        K.group = "recreation_d"
        tent(K, -262.30, -258.40, 66.50, 71.35, 3.75)          # beside the building in the satellite view and in May 2026; the two tents of 2023 stood across the driveway


def poster(w=512, h=1140):
    """Hygiene poster beside the entrance: red octagon and the words that can be read in the photograph; the others are only strokes."""
    im = Image.new("RGB", (w, h), "#f1f1ee"); d = ImageDraw.Draw(im); f = lambda n: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", n)
    c, m, R = w * 0.5, 235, 172; oct_ = lambda r: [(c + r * math.cos(math.pi * (i + 0.5) / 4), m + r * math.sin(math.pi * (i + 0.5) / 4)) for i in range(8)]
    d.polygon(oct_(R), fill="#a5181f"); d.line(oct_(R * 0.93) + oct_(R * 0.93)[:1], fill="#f1f1ee", width=6); d.text((c, m), "STOP", fill="#f1f1ee", font=f(98), anchor="mm")
    def line(y, n, parts_):
        x = 34
        for q in parts_:
            if isinstance(q, str): d.text((x, y), q, fill="#17181a", font=f(n), anchor="ls"); x += d.textlength(q + " ", font=f(n)); continue
            z = (int(x), int(y - n * 0.75), int(x + q * n * 0.62), int(y + 4)); s = im.crop(z); e = ImageDraw.Draw(s)          # a word that cannot be read: worn, out of focus
            for k in range(q): u = k * n * 0.62; e.rectangle([u + 2, n * 0.12, u + n * 0.42, n * 0.70], outline="#55565a", width=max(3, n // 9))
            im.paste(s.filter(ImageFilter.GaussianBlur(n / 9)), z[:2]); x += q * n * 0.62 + n * 0.3
    line(520, 74, [6, 3]); line(628, 74, [8]); line(720, 46, [4, "WITH SOAP"]); line(792, 46, ["AT LEAST", 6]); line(864, 46, ["REDUCE THE", 4]); line(936, 46, [2, "DISEASES"])
    return im


def beds(K, D):
    """Flower bed left of the entrance as in the photograph of May 2026: a kerb of rough painted blocks, burgundy leaves in front, green ones behind them. Outline from that
    photograph, good to about 0.7 m. The shrubs on the other side, seen from the air in 2019, are gone in the photograph of 2023."""
    from shapely.geometry import LineString, Polygon
    from parts import col_poly
    g = sp.ground(-262, 57.1); K.group = "recreation"; r = random.Random(7); rim = [(-263.52, 59.74), (-261.45, 59.74), (-260.98, 60.12), (-260.74, 60.90), (-260.26, 62.40), (-259.64, 64.10), (-259.16, 65.32), (-259.34, 65.72), (-263.52, 65.72)]
    line = LineString(rim); bed = Polygon(rim); n = round(line.length / 0.41); K.flat("soil", bed, g + 0.13)
    for i in range(n):                                                        # single blocks, not quite level
        a, b = line.interpolate((i + 0.02) / n, True), line.interpolate((i + 0.98) / n, True); K.prism(("rec_block", "rec_block_b")[r.random() < 0.35], LineString([a, b]).buffer(0.075 + r.uniform(-0.008, 0.006), cap_style=2), g - 0.2, g + 0.165 + r.uniform(-0.014, 0.010))
    col_poly(K, rim, g - 0.2, g + 0.95)
    for off, step, kind, lo, hi in ((0.24, 0.30, "ti_plant", 0.30, 0.38), (0.62, 0.62, "bush_green", 0.52, 0.66), (1.05, 0.46, "ti_plant", 0.42, 0.52), (1.70, 0.80, "shrub_bright", 0.55, 0.70)):
        q = bed.buffer(-off).exterior; m = int(q.length / step)
        for i in range(m):
            p = q.interpolate(i * step)
            if p.x > -262.9 and (off < 1.5 or p.x > -262.4) and p.distance(line) < off + 0.12: D.put(kind, p.x + r.uniform(-0.06, 0.06), p.y + r.uniform(-0.06, 0.06), r.uniform(0, 6.28), r.uniform(lo, hi), g + 0.12)
    # raised paving between bed and shed with the yellow edge that shows at the left of the photograph
    K.box("shed_floor", -263.5, -258.2, g - 0.3, g + 0.13, 65.80, 71.7, "yX"); K.box("rec_kerb", -259.10, -258.2, g - 0.3, g + 0.135, 65.72, 65.80, "yZ"); gg, K.group = K.group, "COL"; K.poly("none", [(-263.5, g + 0.13, 65.8), (-258.2, g + 0.13, 65.8), (-258.2, g + 0.13, 71.7), (-263.5, g + 0.13, 71.7)], (0, 1, 0)); K.group = gg


def table(K, x, y, z):
    K.box("rec_base", x - 0.9, x + 0.9, y + 0.71, y + 0.75, z - 0.35, z + 0.35)
    for a in (-0.8, 0.8):
        for d in (-0.26, 0.26): K.box("rec_win", x + a - 0.02, x + a + 0.02, y, y + 0.71, z + d - 0.02, z + d + 0.02, "yY")
        K.box("rec_win", x + a - 0.015, x + a + 0.015, y + 0.12, y + 0.15, z - 0.24, z + 0.24, "zZ")
    for s in (-1, 1): K.box("shed_red", x - 0.9, x + 0.9, y + 0.42, y + 0.45, z + s * 0.62 - 0.13, z + s * 0.62 + 0.13); [K.box("rec_win", x + a - 0.02, x + a + 0.02, y, y + 0.42, z + s * 0.62 - 0.10, z + s * 0.62 + 0.10, "yY") for a in (-0.7, 0.7)]


def tent(K, x0, x1, z0, z1, p):
    """White event tent: steel poles, four sagging slopes to a peak, a skirt of 32 cm."""
    e, k = 2.57, x0; c = np.array(((x0 + x1) / 2, p, (z0 + z1) / 2)); n = 5; m = "event_tent"; q = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    for (ax, az), (bx, bz) in zip(q, q[1:] + q[:1]):
        A, B_ = np.array([ax, e, az]), np.array([bx, e, bz]); out = np.array([bz - az, 0, -(bx - ax)]); out = out / np.linalg.norm(out)
        def at(i, j): t = i / n; w = A + (B_ - A) * j / 4; v = w + (c - w) * t; v[1] = e + (p - e) * t**1.35 - 0.05 * math.sin(math.pi * j / 4) * (1 - t); return v
        for i in range(n):
            for j in range(4):
                f = [at(i, j), at(i, j + 1), at(i + 1, j + 1), at(i + 1, j)]
                for tri in ([f[0], f[1], f[2]], [f[0], f[2], f[3]])[: 1 if i == n - 1 else 2]: K.poly(m, tri, (out[0], 1.5, out[2]), smooth=True); K.poly(m, [v - np.array([0, 0.015, 0]) for v in tri], (-out[0], -1.5, -out[2]), smooth=True)
        w = [0.03 * math.sin(j * 2.1 + k) for j in range(7)]; h = [0.33 + 0.012 * (j % 2) for j in range(7)]
        for j in range(6):
            a, b = A + (B_ - A) * j / 6, A + (B_ - A) * (j + 1) / 6; f = [a, b, b + out * w[j + 1] - np.array([0, h[j + 1], 0]), a + out * w[j] - np.array([0, h[j], 0])]
            for tri in ([f[0], f[1], f[2]], [f[0], f[2], f[3]]): K.poly("event_skirt", tri, tuple(out)); K.poly("event_skirt", [v - out * 0.005 for v in tri], tuple(-out))
        K.tube("shed_post", tuple(A - np.array([0, 0.05, 0])), tuple(B_ - np.array([0, 0.05, 0])), 0.02, 4)
    for x, z in q: K.tube("shed_post", (x, 0, z), (x, e, z), 0.022, 6); K.tube("shed_post", (x, e - 0.05, z), (c[0], p - 0.1, c[2]), 0.016, 4); col(K, x - 0.05, x + 0.05, 0, 2, z - 0.05, z + 0.05)


def define_pictures():
    if "hunters_floor" in look.SPEC: return
    look.define("hunters_floor", "image", image=jpg("sp_hunters_floor", hunters_floor()), roughness=0.075); small_pictures(); look.define("rec_poster", "image", image=picture("sp_rec_poster", poster()), roughness=0.6)
    banner("banner_blue", 1400, 680, "blue"); banner("banner_green", 1400, 660, "green"); banner("banner_dark", 1300, 600, "dark"); look.define("gym_room", "smooth", "#c8ab98", dirt=0.2, streak=0.0, base=-99); look.define("court_floor", "image", image=jpg("sp_court_floor", court_floor()), roughness=0.30)
    look.define("cc_lining", "image", image=jpg("sp_lining", roof_lining()), roughness=0.6); look.define("cc_sheets", "image", image=jpg("sp_sheets", rusty_sheets()), roughness=0.55); look.define("court_score", "image", image=picture("sp_big_score", big_score()), power=0.5, roughness=0.35)


def build(K, D):
    define_pictures()
    gym(K); covered_court(K); volleyball(K, D); recreation(K); sheds(K); beds(K, D)
