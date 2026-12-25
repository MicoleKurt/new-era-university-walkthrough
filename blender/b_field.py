"""The open field north of the Integrated School: its covered stage, dressed for a school program, the flag pole beside it, the lamps along the
lane, two tents and the dry grass.

The stage is measured in the photograph of 28 February 2026 (camera solved on the school behind it: roof, truss, posts, cloth and screens to
about 5 cm) and in the older one from the Professional Schools Building (platform, cheek walls, flag pole, lamps). events.py reads the places
of the people from the constants below: x, height above the ground, z, yaw, looking along (sin yaw, cos yaw).
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from shapely.geometry import Polygon

import look
from parts import FONTS, col, picture

X, FRONT_Z, BACK_Z = -184.75, -110.05, -104.30        # middle of the stage; front of the platform and face of the back wall
N, S, W = -110.80, -103.45, 8.52                      # front and rear edge of the roof, half its width
H = 0.90                                              # platform above the field
END, POST, STEPS = 7.35, 7.24, 9.45                   # half length of the platform, post axis, foot of the steps at the west end

# ------------------------------------------------------------------ for events.py
_N = math.pi                                          # looking north, to the audience
STAGE_PLACES = [(X + 2.62, H, -109.02, _N - 0.10), (X + 0.75, H, -107.35, _N - 0.05), (X - 0.35, H, -107.10, _N), (X - 1.50, H, -107.30, _N + 0.06), (X - 2.62, H, -107.05, _N + 0.12)]      # emcee at the lectern, then four guests
FRONT = (X, -108.5)                                   # what the audience looks at
CROWD = [(-191.9, -112.6), (-177.7, -112.6), (-176.6, -121.6), (-193.0, -121.6)]      # standing and clapping in front of the stage
SIT = [(-179.6, -123.3, -0.32), (-180.9, -123.8, -0.22), (-186.6, -123.6, 0.0), (-188.0, -124.0, 0.12), (-191.4, -123.2, 0.40)]        # on the grass behind them, facing the stage
TENTS = [(-176.05, -114.90, "field_blue", "field_white"), (-193.75, -114.90, "field_khaki", "field_khaki")]      # middle, colour of the valance, colour of the top
CHAIRS = [(-176.9, -115.6, -0.55), (-176.1, -115.8, -0.45), (-175.3, -115.75, -0.60), (-192.9, -115.6, 0.55), (-193.7, -115.8, 0.45), (-194.5, -115.7, 0.60)]      # white garden chairs below the tents: x, z, yaw

for _n, _f, _c, _o in (
    # grass with straw in it: between the dry lawn of 2026-02-28_open_field_a.jpg and the green one of 2014-16 and the satellite view; the pure straw tone looks like sand from afar
    ("g_field", "lawn", "#6c7d3a", dict(m=2.6, keep=0.25, var=0.7)), ("g_field_dry", "lawn", "#8f8454", dict(m=2.6)),
    ("stage_tan", "smooth", "#a48d84", dict(dirt=0.5, streak=0.45)), ("stage_lip", "smooth", "#917c73", dict(dirt=0.6, streak=0.4)), ("stage_wall", "smooth", "#b9b1a2", dict(dirt=0.45, streak=0.35)), ("stage_front", "stucco", "#c0a482", dict(dirt=0.6, streak=0.5)), ("stage_floor", "slab", "#8c8379", dict(dirt=0.8)),
    ("stage_steel", "metal", "#b3a89d", dict(dirt=0.5, streak=0.4, rust=0.08)), ("stage_chord", "metal", "#9d8672", dict(dirt=0.5, streak=0.3, rust=0.12)), ("stage_frame", "metal", "#a27c55", dict(dirt=0.5, streak=0.3)), ("stage_under", "corrugated", "#80604a", dict(dirt=0.6, streak=0.0)), ("stage_purlin", "metal", "#75563f", dict(dirt=0.5)), ("stage_roof", "corrugated", "#8f9ca0", dict(dirt=0.7)),
    ("stage_yellow", "fabric", "#dfb53c", dict(dirt=0.1, streak=0)), ("stage_white", "fabric", "#e9e4d8", dict(dirt=0.12, streak=0)), ("stage_black", "metal", "#1b1c1f", dict(dirt=0.25, streak=0)), ("stage_cone", "metal", "#2c2d31", dict(dirt=0.3, streak=0)), ("stage_flood", "light", "#fff8ea", dict(power=22.0)), ("stage_tube", "light", "#f1f5ff", dict(power=8.0)),
    ("field_wood", "wood", "#7a4a2c", {}), ("field_blue", "fabric", "#23409a", dict(dirt=0.2, streak=0.1)), ("field_white", "fabric", "#e7e8ec", dict(dirt=0.25, streak=0.1)), ("field_khaki", "fabric", "#c3a67e", dict(dirt=0.3, streak=0.1)), ("field_chair", "plastic", "#e6e4de", dict(dirt=0.3, streak=0.1)), ("field_pole", "metal", "#e3e2dd", dict(dirt=0.4, streak=0.35, rust=0.06)),
    ("field_tile", "tile", "#8f7f70", dict(m=1.2, dirt=0.8)), ("field_coping", "castcrete", "#cfc9bc", dict(dirt=0.7, streak=0.6)), ("field_cooler", "plastic", "#3f6fae", dict(dirt=0.3)), ("field_shade", "plastic", "#e8e8e2", {}),
): look.define(_n, _f, _c, **_o)


def lawn(x, z):
    """Finished level, grass included."""
    try: from b_ground import level
    except ImportError: from site_plan import ground as level
    return float(level(x, z))


# ------------------------------------------------------------------ banner and screen
def _font(size, kind="sans"): return ImageFont.truetype(FONTS[kind], int(size))


def _line(d, x, y, s, kind, fill, width):
    """A centred line, set as wide as asked."""
    f = _font(200 * width / d.textlength(s, font=_font(200, kind)), kind); d.text((x, y), s, font=f, fill=fill, anchor="mm")


def banner():
    """White tarpaulin with the name of the university and of the week."""
    w, h = 2048, 992; im = Image.new("RGB", (w, h), (244, 243, 238)); d = ImageDraw.Draw(im); green, gold = (14, 92, 54), (222, 160, 28)
    d.polygon([(0, h - 150), (w * 0.42, h - 58), (w, h - 170), (w, h), (0, h)], green); d.polygon([(0, h - 116), (w * 0.42, h - 38), (w, h - 130), (w, h - 112), (w * 0.42, h - 20), (0, h - 98)], gold); d.rectangle((0, 0, w, 26), green); d.rectangle((0, 26, w, 36), gold)
    _line(d, w / 2, 292, "NEW ERA UNIVERSITY", "sans", green, 1720); d.line((w * 0.20, 430, w * 0.80, 430), gold, 9); _line(d, w / 2, 590, "FOUNDATION WEEK", "serif", (32, 34, 38), 1330)
    return im.filter(ImageFilter.GaussianBlur(0.7))


def screen():
    """Picture on the LED wall: a half sun over blue, the same words below it, seams between the cabinets."""
    w, h = 1536, 768; y, x = np.mgrid[0:h, 0:w].astype(float); a = np.zeros((h, w, 3)); t = y / h; mid = h * 0.54
    for i, (p, q) in enumerate(((8, 40), (26, 96), (84, 176))): a[..., i] = p + (q - p) * (1 - t) ** 1.3
    r, an, up = np.hypot(x - w / 2, y - mid), np.arctan2(mid - y, x - w / 2), y < mid; a += (np.exp(-r / 260) * up)[..., None] * np.array([120, 92, 30]); a[(np.cos(an * 22) > 0.1) & up & (r > 150) & (r < 150 + 90 * (1 + 0.4 * np.cos(an * 11)))] = (250, 198, 58); a[up & (r < 128)] = (255, 226, 120)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); _line(d, w / 2, h * 0.68, "FOUNDATION WEEK", "sans", (255, 255, 255), 1180); _line(d, w / 2, h * 0.84, "NEW ERA UNIVERSITY", "sans", (252, 214, 96), 760)
    for i in range(1, 8): d.line((w * i / 8, 0, w * i / 8, h), (10, 20, 44), 1)
    for i in range(1, 4): d.line((0, h * i / 4, w, h * i / 4), (10, 20, 44), 1)
    return im


look.define("stage_banner", "image", "#ffffff", image=picture("stage_banner", banner()), roughness=0.55)
look.define("stage_led", "image", "#ffffff", image=picture("stage_led", screen()), roughness=0.4, power=1.6)


# ------------------------------------------------------------------ small parts
def bar(K, m, a, b, w, h, up=(0, 1, 0)):
    """Rectangular bar from a to b, w wide and h high."""
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); s = np.cross(d, up); s = s / np.linalg.norm(s); t = np.cross(s, d); c = [s * i * w / 2 + t * j * h / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4): j = (i + 1) % 4; K.poly(m, [a + c[i], a + c[j], b + c[j], b + c[i]], tuple(c[i] + c[j]))
    K.poly(m, [a + q for q in c], tuple(-d)); K.poly(m, [b + q for q in c], tuple(d))


def pleats(K, m, a0, a1, y0, y1, z, seed, pitch=0.17, deep=0.035):
    """Hanging cloth in soft folds, seen from the north."""
    r = random.Random(seed); n = max(2, round((a1 - a0) / pitch * 2)); q = [(a0 + (a1 - a0) * i / n, z - (deep * r.uniform(0.5, 1.2) if i % 2 else 0.004)) for i in range(n + 1)]
    for (a, c), (b, e) in zip(q, q[1:]): K.poly(m, [(a, y0, c), (b, y0, e), (b, y1, e), (a, y1, c)], (e - c, 0, a - b), smooth=True)


def swag(K, m, a0, a1, y, z, d0, d1, sag, folds=5, n=12):
    """Draped cloth between two points of its upper edge: d0 and d1 are its depths at the ends, sag what it hangs through between them."""
    def p(i, j): s, t = i / n, j / (2 * folds); g = 4 * s * (1 - s); return a0 + (a1 - a0) * s, y - 0.05 * g * (1 - t) - (d0 + (d1 - d0) * s + sag * g) * t, z - 0.02 - 0.05 * g * math.sin(math.pi * folds * t) ** 2 - 0.05 * t
    for i in range(n):
        for j in range(2 * folds):
            for f in ((p(i, j), p(i + 1, j), p(i + 1, j + 1)), (p(i, j), p(i + 1, j + 1), p(i, j + 1))):
                if min(math.dist(f[0], f[1]), math.dist(f[1], f[2]), math.dist(f[2], f[0])) > 2e-3: K.poly(m, f, (0, 0, -1), smooth=True)


def chair(K, x, y, z, yaw, m="field_chair"):
    """Stacking garden chair with arms, as they stand on the field in 2026-02-28_open_field_b.jpg. It faces along (sin yaw, cos yaw)."""
    s, c = math.sin(yaw), math.cos(yaw); P = lambda a, b, d: (x + a * c + d * s, y + b, z - a * s + d * c); V = lambda a, b, d: (a * c + d * s, b, -a * s + d * c)
    slab = lambda p, n: K.poly(m, [P(*q) for q in p], V(*n))
    seat = [(-0.21, -0.20), (0.21, -0.20), (0.23, 0.23), (-0.23, 0.23)]; slab([(a, 0.435, d) for a, d in seat], (0, 1, 0)); slab([(a, 0.405, d) for a, d in seat], (0, -1, 0)); slab([(-0.23, 0.405, 0.23), (0.23, 0.405, 0.23), (0.23, 0.435, 0.23), (-0.23, 0.435, 0.23)], (0, 0, 1))
    for k in (-1, 1): slab([(k * 0.21, 0.405, -0.20), (k * 0.23, 0.405, 0.23), (k * 0.23, 0.435, 0.23), (k * 0.21, 0.435, -0.20)], (k, 0, 0))
    for i in range(5): a = -0.17 + 0.085 * i; q = [(a - 0.03, 0.435, -0.205), (a + 0.03, 0.435, -0.205), (a + 0.033, 0.77, -0.285), (a - 0.033, 0.77, -0.285)]; slab(q, (0, 0.2, 1)); slab([(u, v, w - 0.012) for u, v, w in q], (0, -0.2, -1))
    top = [(-0.23, 0.74, -0.265), (0.0, 0.76, -0.300), (0.23, 0.74, -0.265)]
    for (a, b, d), (e, f, g) in zip(top, top[1:]): slab([(a, b, d), (e, f, g), (e, f + 0.09, g - 0.02), (a, b + 0.09, d - 0.02)], (0, 0.2, 1)); slab([(a, b, d - 0.02), (e, f, g - 0.02), (e, f + 0.09, g - 0.04), (a, b + 0.09, d - 0.04)], (0, -0.2, -1))
    for k in (-1, 1):
        for a, b, w in (((k * 0.20, 0.42, 0.20), (k * 0.245, 0.0, 0.265), 0.05), ((k * 0.20, 0.42, -0.19), (k * 0.235, 0.0, -0.27), 0.05), ((k * 0.225, 0.42, 0.17), (k * 0.255, 0.64, 0.19), 0.045), ((k * 0.225, 0.42, -0.2), (k * 0.235, 0.80, -0.275), 0.045)): bar(K, m, P(*a), P(*b), w, 0.03, V(0, 0, 1))
        bar(K, m, P(k * 0.25, 0.655, 0.21), P(k * 0.24, 0.66, -0.25), 0.055, 0.025)


# ------------------------------------------------------------------ stage
def stage(K):
    """Open-air stage that faces north: platform of rendered masonry with steps at its west end, steel roof on three frames, lattice girder between two slim posts."""
    g = lawn(X, N - 1.0); zf, zb, zp = FRONT_Z, BACK_Z, -109.90; fall = 0.66 / (S - N); under = lambda z, e=0.0: 4.22 - fall * (z - N) + e      # the roof falls to the rear; `under` is its lower side
    with K.transform(lambda a, y, c: (X + a, g + y, c)):
        K.group = "stage"
        # platform; its front is carried on as a cheek wall past the steps
        K.poly("stage_floor", [(-END, H, zf), (END, H, zf), (END, H, zb), (-END, H, zb)], (0, 1, 0)); K.box("stage_front", -END, END, -0.5, H - 0.08, zf, zf + 0.22, "yYZx"); K.box("stage_front", -STEPS, -END, -0.5, H - 0.08, zf, zf + 0.22, "yYX"); K.box("stage_tan", -STEPS - 0.03, END + 0.03, H - 0.08, H + 0.012, zf - 0.04, zf + 0.24, "", "stage_floor")
        K.poly("stage_front", [(END, -0.5, zf + 0.22), (END, -0.5, zb), (END, H, zb), (END, H, zf + 0.22)], (1, 0, 0)); K.poly("stage_front", [(-END, -0.5, zb), (END, -0.5, zb), (END, H, zb), (-END, H, zb)], (0, 0, 1))
        n = 6; t = (STEPS - END) / n; z0, z1 = zf + 0.22, zb - 0.55
        for i in range(n):
            a, y = -END - t * i, H - H / n * i; b, y1 = a - t, y - H / n; foot = y1 if i < n - 1 else -0.4; K.poly("stage_front", [(a, foot, z0), (a, y, z0), (a, y, z1), (a, foot, z1)], (-1, 0, 0))
            if i < n - 1: K.poly("stage_floor", [(a, y1, z0), (b, y1, z0), (b, y1, z1), (a, y1, z1)], (0, 1, 0)); K.poly("stage_front", [(a, -0.4, z1), (b, -0.4, z1), (b, y1, z1), (a, y1, z1)], (0, 0, 1))
        K.poly("stage_front", [(-END, -0.5, z1), (-END, -0.5, zb), (-END, H, zb), (-END, H, z1)], (-1, 0, 0))
        K.group = "COL"; K.poly("none", [(-END, H, z0), (-END, H, z1), (-STEPS, 0, z1), (-STEPS, 0, z0)], (0, 1, 0)); K.group = "stage"; col(K, -END, END, 0, H, zf, zb); col(K, -STEPS, -END, 0, H + 0.02, zf, zf + 0.24)
        # low side walls beside the back wall, their tops falling to the front
        for s in (-1, 1):
            a0, a1, za = s * 7.05, s * 7.20, zb - 2.0
            for a, q in ((a0, -s), (a1, s)): K.poly("stage_wall", [(a, H, zb), (a, H, za), (a, H + 0.72, za), (a, H + 0.92, zb)], (q, 0, 0))
            K.poly("stage_wall", [(a0, H, za), (a1, H, za), (a1, H + 0.72, za), (a0, H + 0.72, za)], (0, 0, -1)); K.poly("stage_wall", [(a0, H + 0.72, za), (a1, H + 0.72, za), (a1, H + 0.92, zb), (a0, H + 0.92, zb)], (0, 1, 0)); col(K, *sorted((a0, a1)), H, H + 1, za, zb)
        top = under(zb, -0.12); K.box("stage_wall", -7.20, 7.20, -0.5, top, zb, zb + 0.18, "yY"); col(K, -7.20, 7.20, 0, 3.3, zb, zb + 0.18)
        for a in (-7.06, -3.53, 0.0, 3.53, 7.06): K.box("stage_wall", a - 0.14, a + 0.14, -0.5, top, zb + 0.18, zb + 0.30, "yYz")
        # roof: sheets, their ribbed underside and the brown boards round the edge
        w = W - 0.04; K.poly("stage_roof", [(-w, under(N, 0.10), N + 0.04), (w, under(N, 0.10), N + 0.04), (w, under(S, 0.10), S - 0.04), (-w, under(S, 0.10), S - 0.04)], (0, 1, 0)); K.poly("stage_under", [(-w, under(N), N + 0.04), (w, under(N), N + 0.04), (w, under(S), S - 0.04), (-w, under(S), S - 0.04)], (0, -1, 0))
        K.box("stage_tan", -W, W, 4.00, 4.31, N, N + 0.04); K.box("stage_lip", -W - 0.012, W + 0.012, 4.31, 4.38, N - 0.014, N + 0.06); y0 = under(S, -0.22); K.box("stage_tan", -W, W, y0, y0 + 0.36, S - 0.04, S)
        for s in (-1, 1):
            a, b = sorted((s * W, s * w)); za, zc = N + 0.04, S - 0.04
            for x, d in ((a, -1), (b, 1)): K.poly("stage_tan", [(x, 4.00, za), (x, y0, zc), (x, y0 + 0.36, zc), (x, 4.36, za)], (d, 0, 0))
            K.poly("stage_tan", [(a, 4.00, za), (b, 4.00, za), (b, y0, zc), (a, y0, zc)], (0, -1, 0)); K.poly("stage_lip", [(a, 4.36, za), (b, 4.36, za), (b, y0 + 0.36, zc), (a, y0 + 0.36, zc)], (0, 1, 0))
        K.group = "stage_d"
        for i in range(10): z = N + 0.38 + 0.72 * i; K.box("stage_purlin", -w, w, under(z, -0.13), under(z, -0.004), z - 0.03, z + 0.03, "xXY")
        # three frames: tapering rafter and rear column with a haunch between them
        for a in (-POST, 0.0, POST):
            c, h0, m = zb - 0.10, N + 0.05, "stage_frame"; lo = lambda z: under(z, -0.33 - 0.16 * (z - N) / (S - N)); k, foot = (c - 1.15, 2.72) if a else (c - 0.62, 2.98); up = (0, 0, 1)      # the middle one has a smaller haunch, half hidden by the cloth
            for s in (-1, 1):
                x = a + s * 0.008
                for q in ([(under(h0, -0.13), h0), (under(c, -0.13), c), (lo(c), c), (lo(h0), h0)], [(lo(k), k), (lo(c) + 0.02, c), (foot, c), (foot, c - 0.30)], [(foot, c - 0.30), (foot, c), (H, c), (H, c - 0.20)]): K.poly(m, [(x, y, z) for y, z in q], (s, 0, 0))
            bar(K, m, (a, lo(h0), h0), (a, lo(k), k), 0.16, 0.014); bar(K, m, (a, lo(k), k), (a, foot, c - 0.30), 0.18, 0.014); bar(K, m, (a, foot, c - 0.30), (a, H, c - 0.20), 0.18, 0.014, up); bar(K, m, (a, under(c, -0.13), c), (a, H, c), 0.18, 0.014, up); col(K, a - 0.09, a + 0.09, H, 3.2, c - 0.34, zb)
        # lattice girder over the front: one upper pipe, two lower ones, closer lacing in the middle, curved braces at the posts
        t1, t0, m = 3.89, 3.45, "stage_chord"
        for y, d in ((t1, 0.026), (t0, 0.026), (t0 - 0.07, 0.024)): K.tube(m, (-POST, y, zp), (POST, y, zp), d, 8)
        side = [-POST + 0.36 + 0.86 * i for i in range(4)]; at = side + list(np.linspace(side[-1] + 0.46, -side[-1] - 0.46, 18)) + [-v for v in side[::-1]]
        for a in at:
            for s in (-1, 1): K.tube(m, (a, t1 - 0.02, zp), (max(-POST, min(POST, a + s * (0.40 if abs(a) > 4.2 else 0.23))), t0 + 0.02, zp), 0.013, 5)
        for a in (-3.62, 0.0, 3.62): K.tube(m, (a, t0, zp), (a, t1, zp), 0.013, 5)
        curve = lambda u: 2.92 + 0.46 * (1 - (1 - u / 1.62) ** 2.3)          # height of the brace at a distance u from the post
        for s in (-1, 1):
            K.cyl("stage_steel", (s * POST, zp), 0.066, H - 0.02, under(zp, -0.02), 14, caps=False); K.cyl("stage_steel", (s * POST, zp), 0.13, H, H + 0.02, 12); arc = [(s * (POST - u), curve(u), zp) for u in (0, 0.2, 0.45, 0.75, 1.1, 1.62)]
            for u, v in zip(arc, arc[1:]): K.tube(m, u, v, 0.024, 6)
            for a, b in ((0.28, 0.62), (0.62, 0.62), (0.62, 0.98)): K.tube(m, (s * (POST - a), t0 - 0.07, zp), (s * (POST - b), curve(b), zp), 0.012, 5)
            col(K, s * POST - 0.12, s * POST + 0.12, H, 3.4, zp - 0.12, zp + 0.12)
        # flood lamp and two tubes, all lit in the photograph; slack cables along the girder
        K.box("stage_black", 0.14, 0.40, 3.60, 3.84, zp - 0.12, zp - 0.05, "z"); K.poly("stage_flood", [(0.16, 3.62, zp - 0.121), (0.38, 3.62, zp - 0.121), (0.38, 3.82, zp - 0.121), (0.16, 3.82, zp - 0.121)], (0, 0, -1)); K.box("stage_chord", -1.18, -0.90, 3.50, 3.64, zp - 0.06, zp + 0.02)
        for a in (3.05, -3.25): z = -107.6; y = under(z, -0.36); K.box("stage_white", a - 0.03, a + 0.03, y, y + 0.045, z - 0.62, z + 0.62); K.box("stage_tube", a - 0.013, a + 0.013, y - 0.028, y, z - 0.60, z + 0.60)
        for y, sag in ((3.78, 0.16), (3.70, 0.10)):
            p = [(-POST + 2 * POST * k / 12, y - sag * 4 * (k / 12) * (1 - k / 12), zp + 0.05) for k in range(13)]; [K.tube("stage_black", u, v, 0.005, 3) for u, v in zip(p, p[1:])]
        dress(K, zb - 0.42)
        for a in (-7.38, 7.18): speakers(K, a, -0.02, -111.55, 0.014 * a)


def dress(K, z):
    """Cloth, banner, LED wall and lectern, placed as in the photograph of February 2026; the words are those of this program. z is the plane of the cloth."""
    pleats(K, "stage_yellow", -3.36, 3.02, H + 0.02, 3.46, z, 5)
    for a0, a1, d0, d1, sag in ((1.10, 2.24, 0.32, 0.0, 0.36), (-0.86, 1.10, 0.32, 0.32, 0.60), (-1.95, -0.86, 0.0, 0.32, 0.36)): swag(K, "stage_white", a0, a1, 3.47, z - 0.05, d0, d1, sag)
    K.box("stage_white", -1.98, 2.27, 3.44, 3.50, z - 0.08, z - 0.03)
    # banner: a tarpaulin with a slight belly, laced to a pipe
    b0, b1, y0, y1, n, k = 2.99, 7.04, 1.56, 3.49, 8, 4; P = lambda i, j: (b1 + (b0 - b1) * i / n, y0 + (y1 - y0) * j / k, z - 0.05 - 0.030 * math.sin(math.pi * i / n) * math.sin(math.pi * j / k) - 0.012 * math.sin(5.1 * i + j))
    for i in range(n):
        for j in range(k): K.poly("stage_banner", [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)], (0, 0, -1), [(i / n, j / k), ((i + 1) / n, j / k), ((i + 1) / n, (j + 1) / k), (i / n, (j + 1) / k)], True)
    K.tube("stage_steel", (b0 - 0.1, y1 + 0.02, z - 0.04), (b1 + 0.08, y1 + 0.02, z - 0.04), 0.02, 6)
    # LED wall of 8 x 4 cabinets on a black frame
    a0, a1, y0, y1, c = -7.12, -3.28, 1.56, 3.48, z - 0.40; K.box("stage_black", a0 - 0.02, a1 + 0.02, y0 - 0.02, y1 + 0.02, c + 0.004, c + 0.10); K.poly("stage_led", [(a1, y0, c), (a0, y0, c), (a0, y1, c), (a1, y1, c)], (0, 0, -1), [(0, 0), (1, 0), (1, 1), (0, 1)])
    for a in (a0 + 0.25, (a0 + a1) / 2, a1 - 0.25): K.box("stage_black", a - 0.025, a + 0.025, H, y0, c + 0.03, c + 0.08); bar(K, "stage_black", (a, H + 0.02, c - 0.30), (a, H + 0.02, c + 0.36), 0.05, 0.04)
    # lectern with microphone
    a, c = 2.62, -109.42; t = lambda q, y, d: (a + q, H + y, c + d); wood = "field_wood"; K.box(wood, a - 0.26, a + 0.26, H, H + 0.06, c - 0.20, c + 0.20); K.box(wood, a - 0.20, a + 0.20, H + 0.06, H + 1.02, c - 0.13, c + 0.13); K.box("stage_yellow", a - 0.14, a + 0.14, H + 0.42, H + 0.84, c - 0.137, c - 0.131)
    for p, q in (([(-0.30, 1.02, -0.20), (0.30, 1.02, -0.20), (0.30, 1.16, -0.18), (-0.30, 1.16, -0.18)], (0, 0, -1)), ([(-0.30, 1.16, -0.18), (0.30, 1.16, -0.18), (0.30, 1.04, 0.24), (-0.30, 1.04, 0.24)], (0, 1, 0)), ([(-0.30, 1.02, -0.20), (0.30, 1.02, -0.20), (0.30, 1.02, 0.24), (-0.30, 1.02, 0.24)], (0, -1, 0)),
                 ([(-0.30, 1.02, 0.24), (0.30, 1.02, 0.24), (0.30, 1.04, 0.24), (-0.30, 1.04, 0.24)], (0, 0, 1)), *(([(s * 0.30, 1.02, -0.20), (s * 0.30, 1.02, 0.24), (s * 0.30, 1.04, 0.24), (s * 0.30, 1.16, -0.18)], (s, 0, 0)) for s in (-1, 1))): K.poly(wood, [t(*v) for v in p], q)
    K.tube("stage_black", t(0.08, 1.12, -0.10), t(0.04, 1.40, 0.06), 0.007, 5); K.tube("stage_black", t(0.04, 1.40, 0.06), t(0.03, 1.46, 0.10), 0.017, 7); K.poly("stage_white", [t(-0.12, 1.132, -0.05), t(0.09, 1.132, -0.05), t(0.09, 1.070, 0.17), t(-0.12, 1.070, 0.17)], (0, 1, 0)); col(K, a - 0.28, a + 0.28, H, H + 1.2, c - 0.22, c + 0.24)
    for a in (1.2, -3.6):                                                # monitor wedges on the floor
        c = -109.45; p = [(c - 0.17, 0.0), (c + 0.20, 0.0), (c + 0.14, 0.30), (c - 0.12, 0.36)]
        for s in (-1, 1): K.poly("stage_black", [(a + s * 0.28, H + v, u) for u, v in p], (s, 0, 0))
        for (u, v), (e, f), q in zip(p[1:], p[2:] + p[:1], ((0, 0.2, 1), (0, 1, 0.3), (0, 0, -1))): K.poly("stage_black", [(a - 0.28, H + v, u), (a + 0.28, H + v, u), (a + 0.28, H + f, e), (a - 0.28, H + f, e)], q)
        col(K, a - 0.28, a + 0.28, H, H + 0.36, c - 0.17, c + 0.2)


def speakers(K, a, y, z, turn):
    """Two narrow line-array boxes on a tripod stand, as they hang on both sides of the photograph."""
    c, s = math.cos(turn), math.sin(turn); P = lambda u, v, d: (a + u * c - d * s, y + v, z + u * s + d * c); m = "stage_black"
    for v, tilt in ((2.30, 0.10), (2.55, 0.02)):
        Q = [P(u, h - tilt * (d + 0.18), d) for d in (-0.18, 0.17) for h in (v, v + 0.225) for u in (-0.31, 0.31)]; mid = np.mean(Q, 0)
        for f in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)): p = [Q[i] for i in f]; K.poly(m, p, tuple(np.mean(p, 0) - mid))
        K.poly("stage_cone", [P(u, h, -0.184) for u, h in ((-0.29, v + 0.015), (0.29, v + 0.015), (0.29, v + 0.21), (-0.29, v + 0.21))], (s, 0, -c))
    K.tube(m, P(0, 0.72, 0), P(0, 2.30, 0), 0.019, 8); K.tube(m, P(0, 0.22, 0), P(0, 1.18, 0), 0.026, 8)
    for i in range(3): w = 2 * math.pi * i / 3 + 0.4; e = (0.55 * math.cos(w), 0.55 * math.sin(w)); K.tube(m, P(0, 0.95, 0), P(e[0], 0.02, e[1]), 0.012, 5); K.tube(m, P(0, 0.42, 0), P(e[0] * 0.57, 0.42, e[1] * 0.57), 0.008, 4)
    p = [P(0.05, 2.35, 0.17), P(0.10, 1.2, 0.25), P(0.12, 0.03, 0.30), P(0.10, 0.02, 0.9)]; [K.tube(m, u, v, 0.007, 4) for u, v in zip(p, p[1:])]; col(K, a - 0.32, a + 0.32, y, y + 2.0, z - 0.32, z + 0.32)


# ------------------------------------------------------------------ field
def tent(K, x, z, valance, top, half=1.5):
    """Folding canopy of 3 x 3 m: pyramid of cloth with a short valance on a scissor frame."""
    g = lawn(x, z); e, h, peak = 1.93, 2.13, 3.02; c = [(-half, -half), (half, -half), (half, half), (-half, half)]; K.group = "stage_d"
    with K.transform(lambda a, y, b: (x + a, g + y, z + b)):
        for (a, b), (d, f) in zip(c, c[1:] + c[:1]):
            m = ((a + d) / 2, (b + f) / 2); q = 0.52
            for p in ([(a, h, b), (d, h, f), (d * q, 2.50, f * q), (a * q, 2.50, b * q)], [(a * q, 2.50, b * q), (d * q, 2.50, f * q), (0, peak, 0)]): K.poly(top, p, (m[0], 1.5, m[1])); K.poly(top, [(i, j - 0.008, l) for i, j, l in p], (-m[0], -1.5, -m[1]))
            for i in range(5):
                p = [(a + (d - a) * u / 5, v, b + (f - b) * u / 5) for u, v in ((i, e - 0.012 * (i % 2)), (i + 1, e - 0.012 * ((i + 1) % 2)), (i + 1, h), (i, h))]; K.poly(valance, p, (m[0], 0, m[1])); K.poly(valance, [(u * 0.996, j, l * 0.996) for u, j, l in p], (-m[0], 0, -m[1]))
            for (i, j), (u, v) in (((a, b), (d, f)), ((d, f), (a, b))): K.tube("stage_steel", (i * 0.97, 1.78, j * 0.97), ((i * 0.6 + u * 0.4) * 0.97, 2.08, (j * 0.6 + v * 0.4) * 0.97), 0.010, 4)
        for a, b in c: a, b = a * 0.97, b * 0.97; K.box("stage_steel", a - 0.018, a + 0.018, 0.0, 2.10, b - 0.018, b + 0.018, "yY"); K.box("stage_steel", a - 0.05, a + 0.05, 0.0, 0.012, b - 0.05, b + 0.05, "y"); col(K, a - 0.06, a + 0.06, 0, 2.0, b - 0.06, b + 0.06)


def table(K, x, z, yaw, cloth):
    """Folding table with a cloth almost to the ground."""
    y = lawn(x, z); c, s = math.cos(yaw), math.sin(yaw); P = lambda a, b, d: (x + a * c + d * s, y + b, z - a * s + d * c); q = [(-0.9, -0.3), (0.9, -0.3), (0.9, 0.3), (-0.9, 0.3)]
    K.poly(cloth, [P(a, 0.75, d) for a, d in q], (0, 1, 0))
    for (a, d), (e, f) in zip(q, q[1:] + q[:1]): i, j = a + e, d + f; K.poly(cloth, [P(a, 0.05, d), P(e, 0.05, f), P(e, 0.75, f), P(a, 0.75, d)], (i * c + j * s, 0, -i * s + j * c))
    u, v = 0.92 * abs(c) + 0.32 * abs(s), 0.92 * abs(s) + 0.32 * abs(c); col(K, x - u, x + u, y, y + 0.8, z - v, z + v)


def flagpole(K):
    """White pole on a low tiled platform with chamfered corners in the north and four pale seats. Plan from the satellite view, height and the cone at its foot from the older photograph."""
    x, z = -171.0, -105.4; g = lawn(x, z); y = lambda v: g + v; K.group = "stage"; square = lambda a, b, r: Polygon([(a - r, b - r), (a + r, b - r), (a + r, b + r), (a - r, b + r)])
    P = Polygon([(-173.1, -103.05), (-168.4, -103.05), (-168.4, -106.6), (-169.6, -107.9), (-172.0, -107.9), (-173.1, -106.6)]); I = P.buffer(-0.28, join_style=2)
    K.prism("field_coping", P.difference(I), y(-0.3), y(0.32)); K.flat("field_tile", I, y(0.30)); K.prism("field_coping", square(x, z, 0.95), y(0.30), y(0.46), topmat="field_tile")
    for a, b in ((-172.5, -106.3), (-169.0, -106.3), (-172.5, -103.65), (-169.0, -103.65)): K.prism("field_coping", square(a, b, 0.33), y(0.30), y(0.74)); col(K, a - 0.33, a + 0.33, y(0.3), y(0.74), b - 0.33, b + 0.33)
    m = "field_pole"; K.cyl(m, (x, z), 0.50, y(0.46), y(1.02), 20, 0.26); K.cyl(m, (x, z), 0.27, y(1.02), y(1.08), 20, 0.20)
    for v0, v1, r0, r1 in ((1.08, 4.2, 0.075, 0.062), (4.2, 7.2, 0.056, 0.047), (7.2, 9.7, 0.040, 0.032)): K.cyl(m, (x, z), r0, y(v0), y(v1), 12, r1)
    K.cyl(m, (x, z), 0.02, y(9.7), y(9.78), 10, 0.07, False); K.cyl(m, (x, z), 0.07, y(9.78), y(9.87), 10, 0.015)
    K.group = "stage_d"; K.tube("stage_white", (x + 0.085, y(1.5), z), (x + 0.055, y(9.6), z), 0.005, 3); K.box("stage_steel", x + 0.07, x + 0.09, y(1.45), y(1.60), z - 0.05, z + 0.05); col(K, x - 0.5, x + 0.5, y(0.3), y(2.6), z - 0.5, z + 0.5)
    col(K, -173.1, -168.4, y(-0.3), y(0.32), -106.6, -103.05); col(K, -172.4, -169.2, y(-0.3), y(0.32), -107.9, -106.6)


def lamp(K, x, z, h=3.80):
    """White post with a conical metal shade, one on either side of the stage along the lane."""
    y = lawn(x, z); K.group = "stage_d"; m = "field_pole"; n = 18
    K.cyl(m, (x, z), 0.13, y - 0.05, y + 0.10, 12, 0.10); K.cyl(m, (x, z), 0.050, y + 0.10, y + h - 0.42, 12, 0.036, False); K.cyl("field_shade", (x, z), 0.075, y + h - 0.42, y + h - 0.262, 12, 0.10, False); K.cyl(m, (x, z), 0.29, y + h - 0.262, y + h - 0.05, n, 0.035); K.cyl(m, (x, z), 0.02, y + h - 0.05, y + h, 8, 0.012)
    K.poly(m, [(x + 0.29 * math.cos(2 * math.pi * i / n), y + h - 0.262, z + 0.29 * math.sin(2 * math.pi * i / n)) for i in range(n)], (0, -1, 0)); col(K, x - 0.12, x + 0.12, y, y + 2.4, z - 0.12, z + 0.12)


def build(K, D):
    stage(K); flagpole(K)
    for x in (-162.1, -203.65): lamp(K, x, -103.35)
    for x, z, a, b in TENTS: tent(K, x, z, a, b)
    K.group = "stage_d"
    for x, z, w in CHAIRS: y = lawn(x, z); chair(K, x, y, z, w); col(K, x - 0.25, x + 0.25, y, y + 0.45, z - 0.25, z + 0.25)
    table(K, -176.1, -114.55, 0.0, "stage_white"); table(K, -193.7, -114.55, 0.0, "stage_yellow"); x, z = -174.95, -114.7; y = lawn(x, z); K.box("field_cooler", x - 0.19, x + 0.19, y, y + 0.36, z - 0.29, z + 0.29, "yY"); K.box("field_white", x - 0.20, x + 0.20, y + 0.36, y + 0.42, z - 0.30, z + 0.30)
