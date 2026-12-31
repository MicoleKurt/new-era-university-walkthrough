"""Main gate on Central Avenue, its hall, and the covered walk from there to the rotunda.

Two sources disagree about the gate: the photograph published in July 2026 shows open sky above the lanes and a long planted
island, the satellite view a white roof across both lanes and a small round planter. The roof is built by default;
NEU_GATE=july builds the state of the photograph instead (used to check proportions against it).
"""
import math
import os

import bpy
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import LineString, Point, Polygon, box

import look
import site_plan as P
from b_ground import level
from kit import Face
from parts import UV, col, picture, slope, turned

JULY = os.environ.get("NEU_GATE") == "july"
F_SERIF, F_SANS, F_BOLD = (f"/usr/share/fonts/truetype/dejavu/{n}.ttf" for n in ("DejaVuSerif-Bold", "DejaVuSans", "DejaVuSans-Bold"))

for n, f, c, o in (
    ("gate_wall", "tilebrick", "#ab948b", dict(dirt=0.45, streak=0.40, relief=12.0, var=1.0)), ("gate_panel", "tilebrick", "#b09c90", {}), ("gate_brick", "tilebrick", "#6f5250", dict(dirt=0.7)),
    ("gate_cream", "smooth", "#cfc3b6", dict(dirt=0.40, streak=0.35)), ("gate_cap", "smooth", "#d8ccba", dict(dirt=0.7)), ("gate_brown", "smooth", "#a39486", {}), ("gate_char", "smooth", "#50565e", dict(dirt=0.4)),
    ("gate_bronze", "metal", "#5a4c43", dict(dirt=0.3, streak=0.2, rough=(0.25, 0.45))), ("gate_steel", "metal", "#bfb6a7", dict(rust=0.22, dirt=0.45)), ("gate_kick", "metal", "#c2b6a5", dict(rust=0.30, dirt=0.9, streak=0.9)),
    ("gate_dark", "metal", "#3a322c", dict(rust=0.3)), ("gate_stain", "concrete", "#c6c7c2", dict(dirt=0.8, streak=1.0)), ("gate_kerb", "slab", "#c9c4b8", dict(dirt=0.8)), ("gate_yellow", "paint", "#d99a1e", dict(wear=0.3)),
    ("led_frame", "metal", "#b9bcbf", dict(dirt=0.6, streak=0.8)), ("led_post", "metal", "#a4b3b8", dict(dirt=0.6)), ("led_back", "metal", "#8f9396", {}),
    ("hall_clad", "smooth", "#cdcfcd", dict(dirt=0.35, streak=0.30)), ("hall_edge", "metal", "#a3aeb9", dict(streak=0.7)), ("hall_soffit", "smooth", "#96999d", dict(dirt=0.4, streak=0.2)), ("hall_floor", "granite", "#a9a7a1", dict(dirt=0.5)),
    ("hall_bars", "metal", "#cfccc2", dict(dirt=0.6)), ("gate_roof", "seam", "#e4e3dd", dict(dirt=0.7)), ("gate_roof_grey", "corrugated", "#8f9498", dict(dirt=0.7)), ("gate_white", "smooth", "#e8e6df", dict(dirt=0.45)),
    ("gate_awning", "plastic", "#ece6d2", dict(dirt=0.5)), ("cabin", "corrugated", "#dfe0dc", dict(dirt=0.6, streak=0.8)), ("isle_brick", "tilebrick", "#775650", dict(dirt=0.8)),
    ("isle_cap", "concrete", "#7d7a74", dict(dirt=1.0)), ("isle_turf", "lawn", "#567d36", dict(m=1.1)),
    ("seat_steel", "steel", "#aeb3b6", {}), ("tube_light", "light", "#f4f7ff", dict(power=9.0)), ("gate_glass", "glass", "#141a1c", {}), ("gate_wood", "wood", "#7a5638", {}),
    ("walk_roof", "seam", "#dad9d2", dict(pitch=0.46, dirt=1.0)), ("walk_rust", "seam", "#cfc6ba", dict(pitch=0.46, dirt=1.0, rust=0.5)), ("walk_under", "corrugated", "#9a9e9d", dict(dirt=0.7)),
    ("walk_steel", "metal", "#c9c5b4", dict(dirt=0.8, rust=0.10)),
    ("walk_post", "metal", "#d9d6c9", dict(dirt=0.8, streak=0.6)), ("walk_base", "smooth", "#8d5347", dict(dirt=0.8)), ("walk_gutter", "concrete", "#5d5a53", dict(dirt=1.0)),
    ("fence_white", "metal", "#e6e6e1", dict(dirt=0.5, rust=0.08)), ("gen_red", "metal", "#b8242a", dict(dirt=0.5)),
): look.define(n, f, c, **o)


# ------------------------------------------------------------------ helpers, also used by b_unlad
def letters(K, s, width, cap, depth, face, side=None, font=F_SERIF, res=2, spacing=1.0, bold=0.0, back=None):
    """Raised letters centred on the origin, front towards +z, exactly `width` wide with capitals `cap` high. Backs only on request."""
    c = bpy.data.curves.new("t", "FONT"); c.body, c.size, c.extrude, c.resolution_u, c.space_character, c.offset = s, 1.0, 0.5, res, spacing, bold; c.font = bpy.data.fonts.load(font, check_existing=True)
    o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    f = ImageFont.truetype(font, 1000); b, e = f.getbbox("E", anchor="ls"), None; capsize = -b[1] / 1000 * _em(c.font)
    x0, x1 = min(v.co.x for v in me.vertices), max(v.co.x for v in me.vertices); sx, sy = width / (x1 - x0), cap / capsize; xm = (x0 + x1) / 2
    for p in me.polygons:
        n = p.normal
        if n.z < -0.5 and not back: continue
        K.poly(back if n.z < -0.5 else face if n.z > 0.5 else side or face, [((me.vertices[i].co.x - xm) * sx, (me.vertices[i].co.y - capsize / 2) * sy, (me.vertices[i].co.z + 0.5) * depth) for i in p.vertices], (n.x / sx, n.y / sy, n.z / depth))
    bpy.data.objects.remove(o)


def _em(font, cache={}):
    """Blender scales fonts by their line height, PIL by the em; this is the ratio between the two."""
    if font.filepath not in cache:
        c = bpy.data.curves.new("e", "FONT"); c.body, c.size, c.font = "E", 1.0, font; o = bpy.data.objects.new("e", c); bpy.context.scene.collection.objects.link(o)
        me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); h = max(v.co.y for v in me.vertices); bpy.data.objects.remove(o)
        cache[font.filepath] = h / (-ImageFont.truetype(font.filepath, 1000).getbbox("E", anchor="ls")[1] / 1000)
    return cache[font.filepath]


def beam(K, mat, a, b, w, h, caps=False):
    """Straight bar with a flat section `w` wide and `h` high from a to b."""
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); s = np.cross(d, (0, 1, 0) if abs(d[1]) < 0.95 else (0, 0, 1)); s /= np.linalg.norm(s); u = np.cross(s, d); s, u = s * w / 2, u * h / 2
    c = [s + u, -s + u, -s - u, s - u]
    for i in range(4): p, q = c[i], c[(i + 1) % 4]; K.poly(mat, [a + p, a + q, b + q, b + p], p + q)
    if caps: K.poly(mat, [a + q for q in c], -d); K.poly(mat, [b + q for q in c], d)


def wall(K, mat, pts, y0, y1, t, top=None):
    """Upright wall along (x, z) points, closed at the ends."""
    K.prism(mat, LineString(pts).buffer(t / 2, cap_style=2, join_style=2), y0, y1, topmat=top)


def block(K, pts, y0, y1, t=0.25):
    """Invisible wall along (x, z) points."""
    g, K.group = K.group, "COL"; K.prism("none", LineString(pts).buffer(t / 2, cap_style=2, join_style=2), y0, y1); K.group = g


def bars(K, mat, a, b, y0, y1, pitch=0.115, r=0.010, rails=(), rail_mat=None, rr=0.018, foot=(0.0, 0.0), ends=True):
    """Steel bars from a to b (x, z) with rails at the given heights. `foot` = ground level at both ends where the ground slopes; no bars at the ends if posts stand there."""
    a, b = np.array(a, float), np.array(b, float); n = max(1, round(np.linalg.norm(b - a) / pitch)); f = lambda t: foot[0] + (foot[1] - foot[0]) * t
    for i in range(n + 1) if ends else range(1, n): p = a + (b - a) * i / n; K.tube(mat, (p[0], f(i / n) + y0, p[1]), (p[0], f(i / n) + y1, p[1]), r, 4)
    for y in rails: beam(K, rail_mat or mat, (a[0], f(0) + y, a[1]), (b[0], f(1) + y, b[1]), rr * 2, rr * 2)


def disc(K, mat, side, c, r, t, n=36, facing=(0, 0, 1)):
    """Round plate with an image on its front, standing upright; only for fronts that face +z."""
    x, y, z = c; a = [2 * math.pi * i / n for i in range(n)]
    K.poly(mat, [(x + r * math.cos(q), y + r * math.sin(q), z + t) for q in a], (0, 0, 1), [(0.5 + 0.5 * math.cos(q), 0.5 + 0.5 * math.sin(q)) for q in a])
    for i in range(n):
        p, q = a[i], a[(i + 1) % n]
        K.poly(side,
                [(x + r * math.cos(p), y + r * math.sin(p), z), (x + r * math.cos(q), y + r * math.sin(q), z), (x + r * math.cos(q), y + r * math.sin(q), z + t), (x + r * math.cos(p), y + r * math.sin(p), z + t)],
                (math.cos((p + q) / 2), math.sin((p + q) / 2), 0), smooth=True)


def tubes(K, spots, y, length=1.2, along="x"):
    """Fluorescent battens under a ceiling."""
    for x, z in spots:
        a, b = (length / 2, 0.035) if along == "x" else (0.035, length / 2); K.box("gate_white", x - a, x + a, y - 0.05, y, z - b, z + b, "Yy")
        K.poly("tube_light", [(x - a, y - 0.052, z - b), (x + a, y - 0.052, z - b), (x + a, y - 0.052, z + b), (x - a, y - 0.052, z + b)], (0, -1, 0))


# ------------------------------------------------------------------ pictures for signs
def _f(size, path=F_BOLD): return ImageFont.truetype(path, size)


def seal(S=768):
    """The university's seal in simplified form: green rim, white band with the name, half sun above an open book, 1975."""
    im = Image.new("RGB", (S, S), "#f4f2ea"); d = ImageDraw.Draw(im); c = S / 2; ring = lambda r, col, w: d.ellipse([c - r, c - r, c + r, c + r], outline=col, width=w)
    d.ellipse([2, 2, S - 2, S - 2], fill="#f4f2ea"); ring(c - 4, "#1d6b3c", 16); ring(c * 0.70, "#b3282d", 7)
    def around(s, r, a0, a1, flip=False):
        f = _f(int(S * 0.098), F_SERIF); w = [f.getlength(ch) for ch in s]; tot = sum(w); pos = 0
        for ch, k in zip(s, w):
            a = math.radians(a0 + (a1 - a0) * (pos + k / 2) / tot); pos += k; t = Image.new("L", (int(k) + 24, int(S * 0.15)), 0); ImageDraw.Draw(t).text((t.width / 2, t.height / 2), ch, font=f, fill=255, anchor="mm")
            t = t.rotate(-math.degrees(a) + (180 if flip else 0), Image.BICUBIC, True); im.paste("#1c1c1c", (int(c + r * math.sin(a) - t.width / 2), int(c - r * math.cos(a) - t.height / 2)), t)
    around("NEW ERA UNIVERSITY", c * 0.835, -112, 112); around("PHILIPPINES", c * 0.835, 218, 142, True)
    y = S * 0.50; k = S * 0.115
    for i in range(7):
        a = math.radians(180 - i * 30); u, v = math.cos(a), -math.sin(a); n = (-v, u); r0, r1 = k * 0.9, k * 1.75
        d.polygon([(c + u * r0 + n[0] * k * .30, y + v * r0 + n[1] * k * .30), (c + u * r1 + n[0] * k * .42, y + v * r1 + n[1] * k * .42), (c + u * r1 * 1.12, y + v * r1 * 1.12),
                (c + u * r1 - n[0] * k * .42, y + v * r1 - n[1] * k * .42), (c + u * r0 - n[0] * k * .30, y + v * r0 - n[1] * k * .30)], fill="#d9a21f")
    d.pieslice([c - k * 1.15, y - k * 1.15, c + k * 1.15, y + k * 1.15], 180, 360, fill="#d9a21f")
    for s in (-1, 1):
        d.polygon([(c, y + S * .055), (c + s * S * .16, y + S * .035), (c + s * S * .19, y + S * .125), (c, y + S * .145)], fill="#fbfaf5", outline="#333")
        d.polygon([(c, y + S * .145), (c + s * S * .19, y + S * .125), (c + s * S * .19, y + S * .142), (c, y + S * .165)], fill="#b3282d")
    d.text((c, y + S * .225), "1975", font=_f(int(S * .085), F_SERIF), fill="#1c1c1c", anchor="mm"); return im


def directory():
    """Green board on the pavement; wording as on the photograph and on the same board below the Main Building."""
    im = Image.new("RGB", (1200, 700), "#0f5a3a"); d = ImageDraw.Draw(im); d.rectangle([8, 8, 1191, 691], outline="#3f8264", width=3)
    s = seal(256).resize((92, 92), Image.LANCZOS); m = Image.new("L", (92, 92), 0); ImageDraw.Draw(m).ellipse([1, 1, 90, 90], fill=255); im.paste(s, (356, 40), m)
    d.text((470, 86), "NEW ERA UNIVERSITY", font=_f(36, F_SERIF), fill="#e9efe9", anchor="lm")
    for i, t in enumerate(("Main Building", "NEU Library", "NEU Museum", "College of Communication Building", "Integrated School Building A & B", "Open Field", "Professional Schools Building", "School of Management")):
        y = 180 + i * 62; d.rectangle([92, y - 17, 126, y + 17], fill="#e4ebe4"); d.polygon([(100, y + 9), (109, y - 10), (118, y + 9)], fill="#0f5a3a"); d.text((172, y), t, font=_f(40, F_SANS), fill="#e9efe9", anchor="lm")
    return im


def no_sticker():
    """White notice with a blue heading that cannot be read in the photograph, so it is only a strip here."""
    im = Image.new("RGB", (560, 860), "#ecedec"); d = ImageDraw.Draw(im); d.rectangle([60, 44, 500, 74], fill="#2b4a8c")
    d.text((280, 210), "NO", font=_f(150), fill="#c22a33", anchor="mm"); d.text((280, 400), "STICKER", font=_f(104), fill="#23423a", anchor="mm"); d.rectangle([16, 500, 544, 844], fill="#b3202c")
    d.text((280, 588), "NO", font=_f(140), fill="#f4f2ee", anchor="mm"); d.text((280, 752), "ENTRY", font=_f(140), fill="#f4f2ee", anchor="mm"); return im


def screen():
    """Switched-off LED wall. In both photographs it is an even dark grey, about half as bright as its frame: cabinets with slightly different tones, thin joints, fine lamp rows."""
    rng = np.random.default_rng(7); W, H, nx, ny = 1200, 800, 12, 8; a = np.full((H, W, 3), 66.0)
    for j in range(ny):
        for i in range(nx): a[j * H // ny:(j + 1) * H // ny, i * W // nx:(i + 1) * W // nx] += rng.normal(0, 2.0)
    a[1::4] -= 6
    for k in (0, 1): a[k :: H // ny] -= 13; a[:, k :: W // nx] -= 13
    a += np.array([0, 1.5, 6]); a += rng.normal(0, 1.2, (H, W, 1)); return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def cladding(w, h, nx, ny, seed, runs=1.0, px=400):
    """Aluminium panels of the screen's casing, w by h metres: joints, rivets, a different tone per panel, dirt running down from the joints."""
    rng = np.random.default_rng(seed); W, H = int(w * px), int(h * px); a = np.ones((H, W, 3), np.float32) * np.array([183, 186, 189]); X, Y = [W * i // nx for i in range(nx + 1)], [H * j // ny for j in range(ny + 1)]
    for i in range(nx):
        for j in range(ny): a[Y[j] : Y[j + 1], X[i] : X[i + 1]] *= rng.uniform(0.955, 1.03)
    soft = np.convolve(rng.random(W + 80), np.ones(33) / 33, "same")[40 : 40 + W]; soft = (soft - soft.min()) / (np.ptp(soft) + 1e-6)
    for y0 in Y[:-1]:
        for _ in range(int(W / 5 * runs)):
            x = int(rng.integers(0, W)); L = int(rng.exponential(0.30) * px * (0.4 + soft[x])) + 4; k = rng.uniform(0.04, 0.30) * (0.3 + soft[x]); t = rng.integers(1, 5); q = a[y0 : y0 + L, x : x + t]
            q *= 1 - k * np.linspace(1, 0, L)[: q.shape[0], None, None]
    a = (np.roll(a, 1, 1) + 2 * a + np.roll(a, -1, 1)) / 4
    if h > 4 and w > 0.5:                                   # pale patch and run high on the side, as in fbgroup_sites.jpg
        yy, xx = np.mgrid[0:H, 0:W]; yy, xx = yy / H, xx / W; patch = np.exp(-(((xx - 0.42 - 0.03 * np.sin(yy * 90)) / 0.10) ** 2 + ((yy - 0.32) / 0.028) ** 2))
        run = np.exp(-(((xx - 0.45) / 0.07) ** 2)) * np.clip((yy - 0.31) * 30, 0, 1) * np.clip((0.62 - yy) * 5, 0, 1)
        a *= 1 + 0.17 * patch[..., None] + 0.05 * run[..., None]
    for x in X[1:-1]: a[:, x - 1 : x + 1] *= 0.62; a[:, x + 1 : x + 3] *= 1.05
    for y in Y[1:-1]: a[y - 1 : y + 1] *= 0.62; a[y + 1 : y + 3] *= 1.05
    yy, xx = np.mgrid[-4:5, -4:5]; dot = np.clip(2.5 - np.hypot(xx, yy), 0, 1)[..., None]
    for i in range(nx):
        for j in range(ny):
            x0, x1, y0, y1 = X[i] + 14, X[i + 1] - 14, Y[j] + 14, Y[j + 1] - 14; m, n = max(1, round((x1 - x0) / px / 0.36)), max(1, round((y1 - y0) / px / 0.36))
            for x, y in {(int(x0 + (x1 - x0) * u / m), y) for u in range(m + 1) for y in (y0, y1)} | {(x, int(y0 + (y1 - y0) * v / n)) for v in range(n + 1) for x in (x0, x1)}:
                if 5 < x < W - 5 and 5 < y < H - 5: a[y - 4 : y + 5, x - 4 : x + 5] *= 1 - 0.28 * dot
    a *= 1 - 0.09 * np.clip(np.linspace(-7, 1, H), 0, 1)[:, None, None]; return Image.fromarray(np.clip(a + rng.normal(0, 1.3, (H, W, 1)), 0, 255).astype(np.uint8))


def fascia():
    """Curved cream edge of the walk: joints every few metres and black mildew streaks where the rain runs off. Runs along u, v goes round the curve."""
    rng = np.random.default_rng(11); W, H = 2048, 256; a = np.ones((H, W, 3), np.float32) * np.array([222, 218, 205]); x = np.arange(W)
    n = np.convolve(np.tile(rng.random(W), 3), np.ones(60) / 60, "same")[W : 2 * W]; n = (n - n.min()) / (n.max() - n.min())
    for i in rng.integers(0, W, 900):
        k = n[i]; L = int(rng.uniform(14, 60) * k); y = int(H * 0.60 + rng.normal(0, 5)); w = rng.integers(1, 4); s = rng.uniform(0.35, 0.95) * k
        a[y : y + L, i : i + w] *= 1 - s * np.linspace(1, 0.1, max(L, 1))[: a[y : y + L, i : i + w].shape[0], None, None] * 0.75
    a *= (1 - 0.10 * n)[None, :, None]; a[int(H * 0.86) :] *= 0.80; a[:, :5] *= 0.45; a[:, W // 2 : W // 2 + 5] *= 0.5
    return Image.fromarray(np.clip(a + rng.normal(0, 1.5, (H, W, 1)), 0, 255).astype(np.uint8))


_MADE = []


def pictures():
    if _MADE: return
    _MADE.append(1)
    for n, im, o in (("gate_seal", seal(), {}), ("gate_directory", directory(), {}), ("gate_sticker", no_sticker(), {}), ("led_screen", screen(), dict(roughness=0.42)),
            ("led_side", cladding(0.85, 4.42, 2, 4, 3), dict(roughness=0.4)), ("led_edge", cladding(6.5, 0.27, 12, 1, 5, 2.2), dict(roughness=0.4)),
            ("led_jamb", cladding(0.27, 3.88, 1, 5, 8), dict(roughness=0.4)), ("walk_fascia", fascia(), dict(roughness=0.45))):
        look.define(n, "image", image=picture(n, im), **o)


# ------------------------------------------------------------------ sign wall with the LED screen
W0, W1, W2 = (-13.85, 182.7), (-8.55, 176.6), (-8.4, 169.35)       # wall face: avenue end, corner, gate


def local(a, b):
    """Frame of a wall seen from its front: length, and the transform that puts +x from a to b with +z in front."""
    return math.dist(a, b), turned(a[0], a[1], math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))


def sign_wall(K, D, b):
    H = 2.42; L, T = local(W0, W1); K.group = "gate"
    back = LineString([W0, W1, W2]).buffer(-0.22, single_sided=True, join_style=2, cap_style=2); K.prism("gate_wall", back, b, b + H); K.prism("gate_cap", back.buffer(0.03, join_style=2), b + H, b + H + 0.06, bottom=True)
    e = (W0[0] - 0.30, W0[1] + 0.85); left = LineString([e, W0]).buffer(-0.22, single_sided=True, join_style=2, cap_style=2).difference(back); K.prism("gate_char", left, b, b + H + 0.03)
    K.prism("gate_cap", left.buffer(0.02, join_style=2).difference(back.buffer(0.03, join_style=2)), b + H + 0.03, b + H + 0.09)
    # planter in three parts, the middle one stands forward
    M = lambda pts: [T(u, 0, d)[::2] for u, d in pts]
    front = M([(0.05, 0.58), (3.0, 0.58), (3.0, 0.98), (6.05, 0.98), (6.05, 0.60), (L - 0.15, 0.60)]) + [(-7.78, 176.75), (-7.78, 169.45)]
    bed = Polygon([W0] + front + [W2, W1]).buffer(0); K.prism("gate_brick", bed, b, b + 0.52, topmat="soil"); f = LineString([M([(0.05, 0.0)])[0]] + front + [(W2[0], 169.45)])
    rim = f.buffer(0.14, single_sided=True, join_style=2); rim = rim.intersection(bed) if rim.intersection(bed).area > 0.5 else f.buffer(-0.14, single_sided=True, join_style=2).intersection(bed)
    K.prism("gate_brick", rim, b + 0.52, b + 0.57); K.prism("gate_cap", rim.buffer(0.025, join_style=2), b + 0.57, b + 0.64, bottom=True)
    # clipped hedge, one metre pieces with gaps where the wall shows
    def hedge(p, q, n, y=0.50):
        for i in range(n): t = (i + 0.5) / n; x, z = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t; D.put("hedge_green", x, z, math.atan2(-(q[1] - p[1]), q[0] - p[0]), 0.98, b + y)
    (p0, p1, p2, p3) = M([(0.25, 0.33), (1.25, 0.33), (1.40, 0.36), (L + 0.12, 0.36)]); hedge(p0, p1, 1); hedge(p2, p3, round(math.dist(p2, p3))); hedge((-8.10, 176.4), (-8.10, 172.4), 4); hedge((-8.10, 172.2), (-8.10, 169.6), 3)
    # letters
    K.group = "gate_d"
    with K.transform(T):
        with K.transform(lambda x, y, z: (x + 0.42 + 3.6, y + b + 1.83, z)): letters(K, "NEW ERA UNIVERSITY", 7.2, 0.47, 0.055, "gate_bronze", res=1, bold=0.012)
        with K.transform(lambda x, y, z: (x + 0.42 + 3.5, y + b + 1.40, z)): letters(K, "NO.9 CENTRAL AVENUE, NEW ERA, QUEZON CITY", 6.0, 0.165, 0.03, "gate_bronze", font=F_SANS, res=1, bold=0.012)
    block(K, [e, W0, W1, W2], b, b + 2.6, 0.5); block(K, [M([(0.1, 0.45)])[0], M([(3.0, 0.85)])[0], M([(6.0, 0.85)])[0], (-7.95, 176.6), (-7.95, 169.4)], b, b + 1.3, 0.3)
    led(K, b); huts(K, b)


def led(K, b):
    A, B = (-12.25, 181.15), (-9.45, 175.3); L, T = local(A, B); y0, y1, t = b + 2.98, b + 7.40, 0.85; K.group = "gate"
    with K.transform(T):
        F = Face(K, (0, 0, 0), "Z"); k = 0.27; F.box("led_frame", 0, L, y0, y1, -t, 0, "zZxX")
        for u0, u1, v0, v1, m in ((0, L, y1 - k, y1, "led_edge"), (0, L, y0, y0 + k, "led_edge"), (0, k, y0 + k, y1 - k, "led_jamb"), (L - k, L, y0 + k, y1 - k, "led_jamb")): F.quad(m, u0, u1, v0, v1, 0.0, UV)
        Face(K, (0, 0, -t), "x").quad("led_side", 0, t, y0, y1, 0.0, UV); Face(K, (L, 0, 0), "X").quad("led_side", 0, t, y0, y1, 0.0, UV)
        for p in (((k, y0 + k), (k, y1 - k), (1, 0, 0)), ((L - k, y0 + k), (L - k, y1 - k), (-1, 0, 0)), ((k, y0 + k), (L - k, y0 + k), (0, 1, 0)), ((k, y1 - k), (L - k, y1 - k), (0, -1, 0))):
            (a, c, n) = p; K.poly("led_frame", [(a[0], a[1], -0.06), (c[0], c[1], -0.06), (c[0], c[1], 0), (a[0], a[1], 0)], n)
        F.quad("led_screen", k, L - k, y0 + k, y1 - k, -0.06, UV); K.poly("led_back", [(0, y0, -t), (L, y0, -t), (L, y1, -t), (0, y1, -t)], (0, 0, -1))
        for u in (1.32, L - 1.32): K.box("led_post", u - 0.33, u + 0.33, b, y0 - 0.10, -t + 0.1, -0.12, "yY")
        K.group = "gate_d"
        # corner trims, head plates of the posts with their bolts, welded seams, a plywood box left on one post
        for u in (0.0, L): K.box("alu", u - 0.012, u + 0.012, y0 - 0.004, y1 + 0.004, -0.012, 0.012)
        for u in (1.32, L - 1.32):
            K.box("led_post", u - 0.42, u + 0.42, y0 - 0.10, y0 - 0.055, -t + 0.02, -0.04); K.box("led_back", u - 0.36, u + 0.36, y0 - 0.055, y0, -t + 0.05, -0.08, "yY")
            K.box("gate_dark", u - 0.332, u + 0.332, b + 2.52, b + 2.535, -t + 0.098, -0.118, "yY")
            for x in (-0.36, -0.12, 0.12, 0.36): K.cyl("gate_dark", (u + x, -0.075), 0.017, y0 - 0.055, y0 - 0.025, 6); K.cyl("gate_dark", (u + x, -t + 0.055), 0.017, y0 - 0.055, y0 - 0.025, 6)
            for s in (-1, 1):
                for n in (1, -1): K.poly("led_post", [(u + s * 0.33, y0 - 0.10, -0.42 + n * 0.006), (u + s * 0.42, y0 - 0.10, -0.42 + n * 0.006), (u + s * 0.33, y0 - 0.34, -0.42 + n * 0.006)], (0, 0, n))
        K.box("gate_wood", L - 0.98, L - 0.50, y0 - 0.46, y0 - 0.12, -0.52, -0.16)
        for i in range(1, 6): u = L * i / 6; K.box("led_back", u - 0.03, u + 0.03, y0, y1, -t - 0.05, -t, "Z")
        K.box("led_post", 0.5, 1.15, y0 + 0.35, y0 + 1.25, -t - 0.16, -t, "Z"); K.tube("gate_dark", (0.82, b, -t - 0.10), (0.82, y0 + 0.35, -t - 0.10), 0.028, 6)
        for v in (0.33, 0.66): K.box("led_back", 0, L, y0 + (y1 - y0) * v - 0.03, y0 + (y1 - y0) * v + 0.03, -t - 0.09, -t - 0.05)
        for u in (L * 0.5 - 0.2, L * 0.5 + 0.2): K.tube("led_back", (u, b + 0.1, -t - 0.25), (u, y1 + 0.5, -t - 0.25), 0.02, 4)
        for i in range(22): K.tube("led_back", (L * 0.5 - 0.2, b + 0.4 + i * 0.3, -t - 0.25), (L * 0.5 + 0.2, b + 0.4 + i * 0.3, -t - 0.25), 0.012, 4)


def huts(K, b):
    """White site cabin and a lean-to right behind the wall; only their tops show from the street."""
    K.group = "gate"; K.box("cabin", -10.95, -8.72, b, b + 3.08, 169.45, 173.75, "yY"); slope(K, "gate_roof", [(-8.66, b + 3.08, 173.81), (-8.66, b + 3.08, 169.39), (-11.0, b + 3.20, 169.39), (-11.0, b + 3.20, 173.81)]); K.box("gate_white", -11.01, -8.65, b + 3.04, b + 3.22, 169.38, 173.82, "yY")
    slope(K, "gate_roof", [(-8.8, b + 2.55, 175.9), (-8.8, b + 2.70, 174.0), (-10.4, b + 2.95, 174.0), (-10.4, b + 2.80, 175.2)])
    slope(K, "gate_roof_grey", [(-11.1, b + 2.65, 175.0), (-11.1, b + 2.65, 169.2), (-14.4, b + 2.95, 169.2), (-14.4, b + 2.95, 175.0)])
    K.box("gate_stain", -14.3, -11.15, b, b + 2.62, 169.3, 169.42, "yY"); K.box("gate_stain", -14.3, -14.18, b, b + 2.9, 169.42, 174.9, "yY")


# ------------------------------------------------------------------ gates, piers, guard booth
GZ = 169.1           # line of the gates


def leaf(K, b, hinge, length, deg):
    """Steel gate leaf: spear bars, three rows of small diamonds, solid plate at the foot. `deg` turns it about the hinge, 0 points east."""
    K.group = "gate_d"
    with K.transform(turned(hinge[0], hinge[1], deg)):
        y = lambda h: b + h; n = round(length / 0.115)
        for u in (0.0, length): beam(K, "gate_steel", (u, y(0.05), 0), (u, y(1.98), 0), 0.05, 0.05)
        for h, w in ((2.0, 0.035), (1.72, 0.03), (1.16, 0.03), (0.66, 0.03), (0.40, 0.045)): beam(K, "gate_steel", (0, y(h), 0), (length, y(h), 0), w, w)
        for i in range(1, n):
            u = length * i / n; K.tube("gate_steel", (u, y(0.40), 0), (u, y(2.02), 0), 0.012, 4); K.cyl("gate_steel", (u, 0), 0.016, y(2.02), y(2.12), 4, 0.001, False)
            if i % 2:
                for h in (1.86, 1.16, 0.53):
                    for s, v in ((1, 0.045), (-1, 0.045)): K.poly("gate_steel", [(u - 0.032, y(h), s * 0.014), (u, y(h - v), s * 0.014), (u + 0.032, y(h), s * 0.014), (u, y(h + v), s * 0.014)], (0, 0, s))
        for s in (1, -1): K.poly("gate_kick", [(0, y(0.07), s * 0.012), (length, y(0.07), s * 0.012), (length, y(0.38), s * 0.012), (0, y(0.38), s * 0.012)], (0, 0, s))
        for i in range(4): u = length * i / 3; K.box("gate_dark", u - 0.012, u + 0.012, y(0.05), y(0.38), -0.02, 0.02, "y")
        K.box("gate_dark", 0, length, y(0.04), y(0.075), -0.022, 0.022)
        block(K, [(0, 0), (length, 0)], b, b + 2.1, 0.12)


def piers(K, D, b):
    K.group = "gate"; z = GZ
    K.box("gate_cream", -8.62, -8.18, b, b + 2.72, z - 0.22, z + 0.22, "yY"); K.box("gate_brown", -8.68, -8.12, b + 2.72, b + 2.84, z - 0.28, z + 0.28)
    # pier between the lanes: two half-round ends, tiled panel with the seal, low plinth in front
    xa, xb, r = -1.94, 0.39, 0.21; foot = box(xa, z - 0.12, xb, z + 0.10)
    for x in (xa, xb): K.cyl("gate_cream", (x, z), r, b, b + 2.60, 16, caps=False)
    K.box("gate_panel", xa, xb, b, b + 2.60, z - 0.12, z + 0.10, "yYxX"); K.prism("gate_brown", foot.union(Point(xa, z).buffer(r + 0.05, 4)).union(Point(xb, z).buffer(r + 0.05, 4)), b + 2.60, b + 2.76, bottom=True)
    pl = box(xa + 0.02, z + 0.10, xb - 0.02, z + 0.52); K.prism("gate_cream", pl, b, b + 0.30); K.prism("gate_cream", pl.buffer(0.02, join_style=2), b + 0.30, b + 0.50, bottom=True)
    K.prism("gate_brown", pl.buffer(0.045, join_style=2), b + 0.50, b + 0.60, bottom=True, topmat="gate_cap")
    disc(K, "gate_seal", "gate_cap", ((xa + xb) / 2, b + 1.78, z + 0.10), 0.48, 0.05)
    # round post, stained wall and the plant pot on top of the post
    K.cyl("gate_cream", (6.93, z), 0.18, b, b + 2.42, 16, caps=False); K.cyl("gate_brown", (6.93, z), 0.26, b + 2.42, b + 2.54, 16)
    K.poly("gate_brown", [(6.93 + 0.26 * math.cos(a), b + 2.42, z + 0.26 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, False)], (0, -1, 0))
    D.put("agave", 6.93, z, 0.4, 0.62, b + 2.54); K.box("gate_stain", 7.08, 8.16, b, b + 2.46, z - 0.09, z + 0.09, "y")
    K.group = "gate_d"
    for x, y in ((xa, 2.15), (xb, 2.15), (6.93, 1.95)): K.box("gate_dark", x - 0.09, x + 0.09, b + y, b + y + 0.13, z + 0.17, z + 0.30)
    K.tube("led_post", (0.70, b, z + 0.1), (0.72, b + 6.4, z + 0.1), 0.022, 5); K.tube("led_post", (7.02, b + 2.4, z), (6.88, b + 5.3, z), 0.018, 5); K.tube("iron_black", (6.88, b + 5.25, z), (3.4, b + 3.2, z - 2.0), 0.006, 3)
    # leaves: closed in the photograph, folded back along the lanes while the campus is open
    if JULY: leaf(K, b, (-8.12, z), 2.94, 0); leaf(K, b, (-2.20, z), 2.94, 180); leaf(K, b, (0.65, z), 2.98, -18); leaf(K, b, (6.70, z), 2.98, 180)
    else: leaf(K, b, (-8.05, z - 0.05), 2.94, -91); leaf(K, b, (-2.24, z - 0.05), 2.94, -89); leaf(K, b, (0.68, z - 0.05), 2.98, -92); leaf(K, b, (6.66, z - 0.05), 2.98, -88)
    col(K, -8.68, -8.12, b, b + 2.8, z - 0.28, z + 0.28); col(K, xa - 0.25, xb + 0.25, b, b + 2.7, z - 0.25, z + 0.6); col(K, 6.72, 8.2, b, b + 2.5, z - 0.2, z + 0.2)


def booth(K, b):
    """Guard booth on the island between the lanes, behind the pier."""
    f = b + 0.14; x0, x1, z0, z1, h = (-1.87, -0.32, 156.8, 161.9, 2.12) if JULY else (-1.50, 0.40, 157.3, 161.9, 2.12); K.group = "gate"
    from parts import wall_with_openings, window
    S, N, W, E = Face(K, (x0, f, z1), "Z"), Face(K, (x1, f, z0), "z"), Face(K, (x0, f, z0), "x"), Face(K, (x1, f, z1), "X"); w, d = x1 - x0, z1 - z0
    win = dict(S=[(w - 0.85, w - 0.12, 0.98, 2.0)], W=[(d - 1.35, d - 0.2, 0.98, 2.0), (0.35, 1.15, 0.02, 2.0)], E=[(0.2, 1.5, 0.98, 2.0)], N=[])
    for F, k, m in ((S, "S", w), (N, "N", w), (W, "W", d), (E, "E", d)): wall_with_openings(K, F, "gate_cream", 0, m, 0, h, win[k], 0.10)
    K.group = "gate_d"
    for F, k in ((S, "S"), (W, "W"), (E, "E")):
        for a, c, y0, y1 in win[k]: window(K, F, a, c, y0, y1, 1 if y0 < 0.5 else 2, 1, "gate_dark", "gate_glass", 0.08, 0.07, None)
    K.group = "gate"; K.box("gate_white", x0 - 0.4, x1 + 0.35, f + h, f + h + 0.02, z0 - 0.35, z1 + 0.4, "xXYzZ")
    K.box("gate_brown", x0 - 0.40, x1 + 0.35, f + h, f + h + 0.24, z0 - 0.35, z1 + 0.40, "yY")
    K.box("gate_cream", x0 - 0.46, x1 + 0.41, f + h + 0.24, f + h + 0.40, z0 - 0.41, z1 + 0.46, "Y", )
    K.poly("gate_stain", [(x0 - 0.46, f + h + 0.40, z0 - 0.41), (x1 + 0.41, f + h + 0.40, z0 - 0.41), (x1 + 0.41, f + h + 0.40, z1 + 0.46), (x0 - 0.46, f + h + 0.40, z1 + 0.46)], (0, 1, 0))
    col(K, x0, x1, b, b + 2.6, z0, z1)


def island(K, D, b):
    """Planted islands in the forecourt: the long one of the photograph or the round planter of the satellite view."""
    K.group = "gate"
    def make(g, h=0.36): K.prism("isle_brick", g, b, b + h - 0.07); K.prism("isle_cap", g.buffer(0.03), b + h - 0.07, b + h, bottom=True, topmat="isle_cap"); K.flat("isle_turf", g.buffer(-0.16), b + h + 0.012)
    if JULY:
        g = Polygon([(-1.15, 181.6), (-0.95, 182.5), (-0.2, 183.1), (0.7, 183.0), (1.2, 182.3), (1.22, 181.2), (0.75, 176.5), (0.35, 173.6), (-0.1, 173.2), (-0.6, 173.5), (-0.9, 175.5)]).buffer(0.25, 6).buffer(-0.25, 6); make(g)
        K.group = "gate_d"
        for x, z, s in ((0.1, 181.2, 0.66), (-0.05, 178.3, 0.7), (-0.15, 175.6, 0.62)): K.cyl("sand_mulch", (x, z), 0.50, b + 0.372, b + 0.392, 16); D.put("agave", x, z, x * 9, s * 2.1, b + 0.37)
        block(K, list(g.exterior.coords), b, b + 0.7, 0.1)
    else: make(Point(-0.55, 177.45).buffer(1.36, 9)); col(K, -1.85, 0.75, b, b + 0.8, 176.15, 178.75)


look.define("sand_mulch", "soil", "#c39a62")


# ------------------------------------------------------------------ hall, canopy, east block
def hall(K, D, b):
    X = (8.32, 11.39, 14.46, 17.53, 20.12); Z = (169.4, 165.2, 161.0, 156.8, 152.55); f, top = b + 0.44, b + 3.42; K.group = "gate"
    # floor in two low steps, and the strip of pavement between the lane and the hall
    K.prism("gate_kerb", Polygon([(6.92, 151.4), (7.75, 151.4), (7.75, 172.05), (7.52, 172.05), (7.52, 173.4), (6.92, 171.2)]), b, b + 0.14)
    K.box("hall_clad", 7.75, 20.35, b, b + 0.29, 151.4, 172.05, "yY"); K.box("hall_floor", 7.75, 20.35, b + 0.29, f, 151.4, 170.05, "yYx", None)
    K.poly("hall_floor", [(7.75, b + 0.29, 170.05), (20.35, b + 0.29, 170.05), (20.35, b + 0.29, 172.05), (7.75, b + 0.29, 172.05)], (0, 1, 0))
    K.poly("hall_floor", [(7.75, f, 151.4), (20.35, f, 151.4), (20.35, f, 170.05), (7.75, f, 170.05)], (0, 1, 0))
    K.poly("hall_clad", [(7.75, b + 0.29, 151.4), (7.75, b + 0.29, 170.05), (7.75, f, 170.05), (7.75, f, 151.4)], (-1, 0, 0))
    col(K, 6.92, 7.75, b - 0.3, b + 0.14, 151.4, 172.05); col(K, 7.75, 20.4, b - 0.3, b + 0.29, 151.4, 172.05); col(K, 7.75, 20.4, b, f, 151.4, 170.05)
    # columns clad in grey panels, beams between them
    for i, x in enumerate(X):
        for j, z in enumerate(Z):
            if i in (0, 1, 2, 3) or j == 0: K.box("hall_clad", x - 0.18, x + 0.18, f if z < 170.05 else b + 0.29, top, z - 0.18, z + 0.18, "yY"); col(K, x - 0.2, x + 0.2, b, top, z - 0.2, z + 0.2)
    for z in Z: K.box("hall_clad", 7.62, 20.30, top - 0.14, top + 0.10, z - 0.13, z + 0.13, "Y")
    for x in X[:4]: K.box("hall_clad", x - 0.11, x + 0.11, top - 0.10, top + 0.10, 152.0, 169.27, "YZ")
    # roof: thin edge, soffit, white ribbed sheet that falls a little towards the street
    x0, x1, z0, z1 = 7.60, 20.38, 152.1, 172.12; ya, yb = b + 3.68, b + 3.86
    K.poly("hall_soffit", [(x0, top + 0.10, z0), (x1, top + 0.10, z0), (x1, top + 0.10, z1), (x0, top + 0.10, z1)], (0, -1, 0))
    slope(K, "gate_roof", [(x0, ya, z1), (x1, ya, z1), (x1, yb, z0), (x0, yb, z0)])
    K.poly("hall_edge", [(x0, top + 0.10, z1), (x1, top + 0.10, z1), (x1, ya + 0.02, z1), (x0, ya + 0.02, z1)], (0, 0, 1))
    K.poly("hall_edge", [(x0, top + 0.10, z0), (x1, top + 0.10, z0), (x1, yb + 0.02, z0), (x0, yb + 0.02, z0)], (0, 0, -1))
    K.poly("hall_edge", [(x0, top + 0.10, z0), (x0, top + 0.10, z1), (x0, ya + 0.02, z1), (x0, yb + 0.02, z0)], (-1, 0, 0))
    # walls: closed towards the block next door, wide doorway to the walk, panel above the stained wall
    K.box("hall_clad", 20.12, 20.30, f, top, 152.4, 169.3, "yYX"); K.box("hall_clad", 12.75, 20.12, f, top, 152.4, 152.6, "yYX"); K.box("hall_clad", 8.5, 9.15, f, top, 152.4, 152.6, "yYx")
    K.box("hall_clad", 9.15, 12.75, f + 2.55, top, 152.4, 152.6, "YxX"); K.box("hall_clad", 7.625, 8.14, b + 2.5, top, 169.3, 169.42, "Y")
    col(K, 20.1, 20.4, b, top, 152.4, 172.0); col(K, 12.75, 20.2, b, top, 152.35, 152.65); col(K, 8.2, 9.15, b, top, 152.35, 152.65)
    K.box("hall_clad", 8.24, 8.40, f, f + 0.85, 152.75, 164.4, "yz", "gate_cap"); K.box("hall_clad", 8.24, 8.40, f, f + 0.85, 166.6, 169.2, "yZ", "gate_cap"); col(K, 8.2, 8.45, b, b + 2.9, 152.7, 164.4); col(K, 8.2, 8.45, b, b + 2.9, 166.6, 169.3)
    # bars, lights, benches and a guard's table
    K.group = "gate_d"; bh = b + 2.80
    for i, (p, q) in enumerate(zip(X, X[1:])):
        if i == 0:                       # way in: two leaves stand open
            bars(K, "hall_bars", (p + 0.18, 169.5), (p + 0.50, 169.5), f + 0.08, bh, rails=(f + 0.08, f + 1.15, bh))
            bars(K, "hall_bars", (q - 0.50, 169.5), (q - 0.18, 169.5), f + 0.08, bh, rails=(f + 0.08, f + 1.15, bh)); beam(K, "hall_bars", (p + 0.18, bh, 169.5), (q - 0.18, bh, 169.5), 0.05, 0.05)
            for x, s in ((p + 0.52, 1), (q - 0.52, -1)): bars(K, "hall_bars", (x, 169.45), (x + s * 0.12, 168.45), f + 0.06, bh - 0.06, rails=(f + 0.08, f + 1.15, bh - 0.08)); block(K, [(x, 169.45), (x + s * 0.12, 168.45)], b, bh, 0.08)
            block(K, [(p + 0.18, 169.5), (p + 0.50, 169.5)], b, bh, 0.1); block(K, [(q - 0.50, 169.5), (q - 0.18, 169.5)], b, bh, 0.1)
        else: bars(K, "hall_bars", (p + 0.18, 169.5), (q - 0.18, 169.5), f + 0.08, bh, rails=(f + 0.08, f + 1.15, bh)); block(K, [(p, 169.5), (q, 169.5)], b, bh, 0.1)
    for a, c in ((152.75, 156.62), (156.98, 160.82), (161.18, 164.4), (166.6, 169.2)): bars(K, "hall_bars", (8.32, a), (8.32, c), f + 0.85, bh, 0.13, rails=(f + 1.75, bh))
    tubes(K, [(x, z) for x in (9.86, 12.93, 16.0, 18.9) for z in (167.3, 163.1, 158.9, 154.7)], top + 0.10); K.cyl("iron_black", (10.1, 171.2), 0.09, top - 0.06, top + 0.10, 10, 0.12, False)
    K.poly("iron_black", [(10.1 + 0.09 * math.cos(a), top - 0.06, 171.2 + 0.09 * math.sin(a)) for a in np.linspace(0, 6.28, 10, False)], (0, -1, 0))
    for r in range(5):
        z = 154.9 + r * 1.5
        for s in range(5):
            x = 15.6 + s * 0.56; K.box("seat_steel", x - 0.25, x + 0.25, f + 0.40, f + 0.43, z - 0.22, z + 0.22)
            K.poly("seat_steel", [(x - 0.25, f + 0.45, z - 0.23), (x + 0.25, f + 0.45, z - 0.23), (x + 0.25, f + 0.82, z - 0.33), (x - 0.25, f + 0.82, z - 0.33)], (0, 0, 1))
            K.poly("seat_steel", [(x - 0.25, f + 0.45, z - 0.232), (x + 0.25, f + 0.45, z - 0.232), (x + 0.25, f + 0.82, z - 0.332), (x - 0.25, f + 0.82, z - 0.332)], (0, 0, -1))
        beam(K, "iron_black", (15.3, f + 0.36, z), (18.1, f + 0.36, z), 0.05, 0.05); [K.box("iron_black", x - 0.025, x + 0.025, f, f + 0.36, z - 0.2, z + 0.2, "y") for x in (15.9, 17.5)]; col(K, 15.3, 18.1, b, f + 0.8, z - 0.33, z + 0.24)
    K.box("gate_wood", 11.75, 13.35, f + 0.72, f + 0.76, 167.4, 168.1); [K.box("iron_black", x - 0.02, x + 0.02, f, f + 0.72, z - 0.02, z + 0.02, "yY") for x in (11.8, 13.3) for z in (167.45, 168.05)]; col(K, 11.7, 13.4, b, f + 0.8, 167.35, 168.15)


def canopy(K, b):
    """White flat roof over both lanes, resting on the edge of the hall's roof. Only its top is known, columns and underside follow the hall."""
    x0, x1, z0, z1, y0, y1 = -8.85, 9.05, 160.1, 168.42, b + 3.90, b + 4.20; K.group = "gate"
    K.box("hall_edge", x0, x1, y0, y1, z0, z1, "yY"); slope(K, "gate_roof", [(x1, y1 - 0.07, z1), (x1, y1 - 0.07, z0), (x0, y1 - 0.02, z0), (x0, y1 - 0.02, z1)])
    K.poly("gate_white", [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0))
    P_ = [(-8.42, 161.2), (-8.42, 167.4), (-1.70, 167.4), (0.92, 167.4), (-1.70, 161.2), (0.92, 161.2)]
    for x, z in P_: g = b + (0.14 if x > -3 else 0); K.box("hall_clad", x - 0.15, x + 0.15, g, y0 - 0.22, z - 0.15, z + 0.15, "yY"); col(K, x - 0.17, x + 0.17, b, y0, z - 0.17, z + 0.17)
    for z in (161.2, 167.4): K.box("hall_clad", x0 + 0.12, 8.2, y0 - 0.24, y0, z - 0.12, z + 0.12, "Y")
    for x in (-8.42, -1.70, 0.92): K.box("hall_clad", x - 0.09, x + 0.09, y0 - 0.18, y0, 161.32, 167.28, "YzZ")
    K.group = "gate_d"; tubes(K, [(x, z) for x in (-6.6, -3.8, 2.4, 5.6) for z in (163.0, 165.6)], y0)
    # cream strip over the way in, right above the gate line
    K.group = "gate"; a, c = b + 3.55, b + 3.30; q = [(0.45, a, 168.75), (5.85, a, 168.75), (5.85, c, 169.95), (0.45, c, 169.95)]; K.poly("gate_awning", q, (0, 1, 0))
    K.poly("gate_awning", [(x, y - 0.035, z) for x, y, z in q], (0, -1, 0)); K.box("gate_awning", 0.45, 5.85, c - 0.12, c + 0.004, 169.95, 169.975)
    for (p, r), n in (((q[0], q[1]), (0, 0, -1)), ((q[0], q[3]), (-1, 0, 0)), ((q[1], q[2]), (1, 0, 0))): K.poly("gate_awning", [p, r, (r[0], r[1] - 0.035, r[2]), (p[0], p[1] - 0.035, p[2])], n)          # edges of the sheet
    K.group = "gate_d"
    for x in (0.55, 2.3, 4.0, 5.75):
        beam(K, "hall_edge", (x, y0 + 0.05, 168.45), (x, a - 0.05, 168.76), 0.03, 0.03); beam(K, "hall_edge", (x, a - 0.06, 168.75), (x, c - 0.06, 169.94), 0.03, 0.04)
        beam(K, "hall_edge", (x, y0 + 0.03, 168.44), (x, c - 0.04, 169.9), 0.02, 0.02)


def east_block(K, b):
    """Plain flat-roofed block beside the hall. No photograph shows it: walls, windows and door are an estimate in the hall's style."""
    from parts import wall_with_openings, window
    x0, x1, z0, z1 = 20.72, 28.75, 151.0, 174.05; f, y = b + 0.14, b + 4.15; K.group = "gate"
    S, E, N, W = Face(K, (x0, f, z1), "Z"), Face(K, (x1, f, z1), "X"), Face(K, (x1, f, z0), "z"), Face(K, (x0, f, z0), "x"); H = 4.75 - 0.14; d, w = z1 - z0, x1 - x0
    we = [(1.4 + i * 3.6, 3.4 + i * 3.6, 1.05, 2.45) for i in range(6)]; ws = [(5.75, 7.45, 1.05, 2.45)]
    wall_with_openings(K, E, "gate_white", 0, d, 0, H, we, 0.10); wall_with_openings(K, S, "gate_white", 0, w, 0, H, ws, 0.10); N.quad("gate_white", 0, w, 0, H); W.quad("gate_white", 0, d, 0, H)
    K.box("hall_edge", x0 - 0.04, x1 + 0.04, f + H, f + H + 0.07, z1 - 0.2, z1 + 0.04); K.box("hall_edge", x1 - 0.2, x1 + 0.04, f + H, f + H + 0.07, z0 - 0.04, z1 - 0.2)
    K.poly("gate_white", [(x0, y, z1 - 0.18), (x1 - 0.18, y, z1 - 0.18), (x1 - 0.18, f + H, z1 - 0.18), (x0, f + H, z1 - 0.18)], (0, 0, -1))
    K.poly("gate_white", [(x1 - 0.18, y, z0), (x1 - 0.18, y, z1 - 0.18), (x1 - 0.18, f + H, z1 - 0.18), (x1 - 0.18, f + H, z0)], (-1, 0, 0))
    slope(K, "gate_roof", [(x0, y, z0), (x0, y, z1 - 0.18), (x1 - 0.18, y + 0.12, z1 - 0.18), (x1 - 0.18, y + 0.12, z0)])
    # porch block on the street side and the low wall in front of it
    A = Face(K, (20.72, f, 179.0), "Z"); AW, AE = Face(K, (20.72, f, z1), "x"), Face(K, (25.35, f, 179.0), "X")
    wall_with_openings(K, A, "gate_white", 0, 4.63, 0, 3.25, [(0.7, 2.0, 0.0, 2.25), (2.6, 4.1, 1.05, 2.25)], 0.10); wall_with_openings(K, AW, "gate_white", 0, 4.95, 0, 3.25, [], 0.1)
    AE.quad("gate_white", 0, 4.95, 0, 3.25)
    K.box("hall_edge", 20.6, 25.47, f + 3.25, f + 3.49, z1, 179.12, "yzY"); slope(K, "gate_roof", [(20.6, f + 3.40, 179.12), (25.47, f + 3.40, 179.12), (25.47, f + 3.46, z1), (20.6, f + 3.46, z1)])
    K.box("gate_white", 17.92, 18.10, b + 0.1, b + 1.0, 172.05, 177.45, "y", "gate_cap"); col(K, 17.9, 18.12, b, b + 1.1, 172.05, 177.45); col(K, x0, x1, b, b + 4, z0, z1); col(K, 20.72, 25.35, b, b + 3, z1, 179.0)
    K.group = "gate_d"
    for F, ho in ((E, we), (S, ws), (A, [(2.6, 4.1, 1.05, 2.25)])):
        for a, c, u, v in ho: window(K, F, a, c, u, v, 2, 1, "alu", "gate_glass", 0.09, 0.05, None); F.box("gate_cap", a - 0.08, c + 0.08, u - 0.07, u + 0.006, -0.09, 0.07)
    window(K, A, 0.7, 2.0, 0.02, 2.25, 2, 1, "alu", "gate_glass", 0.09, 0.07, None)


def signs(K, b):
    """Directory board, the parking notices on their stands, and the yellow strip along the kerb of the pavement."""
    K.group = "gate_d"; edge = [(6.9, 168.5), (6.9, 171.2), (7.5, 173.4), (9.6, 176.2), (15.0, 182.4)]; ring = [offsets(edge, d) for d in (0.26, 0.010, -0.07)]
    for j in range(4):
        q = [[(float(r[k][0]), float(r[k][1])) for k in (j, j + 1)] for r in ring]; at = lambda p, h: (p[0], b + h, p[1])
        K.poly("gate_kerb", [at(q[0][0], 0.008), at(q[0][1], 0.008), at(q[1][1], 0.012), at(q[1][0], 0.012)], (0, 1, 0))
        K.poly("gate_yellow", [at(q[1][0], 0.0), at(q[1][1], 0.0), at(q[1][1], 0.148), at(q[1][0], 0.148)], (q[0][0][0] - q[1][0][0], 0, q[0][0][1] - q[1][0][1]))
        K.poly("gate_yellow", [at(q[1][0], 0.148), at(q[1][1], 0.148), at(q[2][1], 0.148), at(q[2][0], 0.148)], (0, 1, 0))
    K.group = "gate_d"; p = b + 0.14; x0, x1, z = 8.42, 9.89, 173.72; F = Face(K, (x0, b, z), "Z"); w = x1 - x0
    F.box("sign_green", 0, w, 1.34, 2.21, -0.04, 0, "Z"); F.quad("gate_directory", 0, w, 1.34, 2.21, 0.0, UV)
    for u in (0.40, w - 0.40): K.box("iron_black", x0 + u - 0.025, x0 + u + 0.025, p, b + 1.34, z - 0.05, z, "yY")
    K.box("iron_black", x0 + 0.12, x1 - 0.12, p, p + 0.05, z - 0.20, z + 0.14, "y"); col(K, x0 + 0.1, x1 - 0.1, b, b + 2.2, z - 0.2, z + 0.15)
    for x, z, g in ((7.72, 171.2, 0.14), (0.35, 170.25, 0.0)):
        q = b + g; K.cyl("gate_white", (x, z), 0.27, q, q + 0.07, 16, 0.24); K.tube("gate_white", (x, q + 0.05, z), (x, q + 1.10, z), 0.03, 6); F = Face(K, (x - 0.325, q, z + 0.035), "Z")
        F.box("gate_white", 0, 0.65, 1.06, 2.05, -0.03, 0, "Z"); F.quad("gate_sticker", 0, 0.65, 1.06, 2.05, 0.0, UV); col(K, x - 0.2, x + 0.2, b, b + 2, z - 0.2, z + 0.2)


# ------------------------------------------------------------------ covered walk
C = [(10.95, 149.0)] + [(10.95, 149.0 - 5.155 * i) for i in range(1, 18)] + [(11.0, 56.3), (15.7, 54.05), (18.4, 49.75), (19.6, 44.65), (19.8, 39.5), (19.95, 34.5)]      # posts, from the hall to the rotunda
HALF, GUT, EDGE = 2.68, 2.98, 3.22      # half width, heights of gutter and edge above the road


def offsets(pts, d):
    """Points at distance d to the right of a line, mitred at its corners."""
    P_ = np.array(pts, float); t = np.diff(P_, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.stack([-t[:, 1], t[:, 0]], 1); out = [P_[0] + n[0] * d]
    for i in range(1, len(P_) - 1): m = n[i - 1] + n[i]; m /= np.linalg.norm(m); out.append(P_[i] + m * d / float(m @ n[i]))
    return np.array(out + [P_[-1] + n[-1] * d])


def walk(K, D, b):
    line = C + [(20.0, 32.6)]; c = np.array(line); r = offsets(line, HALF); l = offsets(line, -HALF); g, e = b + GUT, b + EDGE; K.group = "walk"      # going north, l is the side of the drive
    v = lambda p, y: (float(p[0]), y, float(p[1])); k = len(line) - 1
    r[-2:, 0] += 0.35
    for i in range(k):
        rusty = i >= k - 3
        slope(K, "walk_roof", [v(c[i], g), v(c[i + 1], g), v(l[i + 1], e), v(l[i], e)]); slope(K, "walk_rust" if rusty else "walk_roof", [v(c[i], g), v(c[i + 1], g), v(r[i + 1], e), v(r[i], e)])
        for s in (l, r): K.poly("walk_under", [v(c[i], g - 0.05), v(c[i + 1], g - 0.05), v(s[i + 1], e - 0.05), v(s[i], e - 0.05)], (0, -1, 0))
    # rounded north end: closes the V between the two sheets
    end = [l[-1], l[-1] + np.array([0.85, -1.35]), np.array([21.4, 31.2]), r[-1] + np.array([0.15, -0.55]), r[-1]]; n_ = [np.array(q, float) for q in end]; m = c[-1]
    for a, q in zip(n_, n_[1:]): K.poly("walk_roof", [v(m, g), v(a, e), v(q, e)], (0, 1, 0)); K.poly("walk_under", [v(m, g - 0.05), v(a, e - 0.05), v(q, e - 0.05)], (0, -1, 0))
    # gutter along the middle, dark joints on the inner side of the bends
    q0, q1 = offsets(line, 0.13), offsets(line, -0.13)
    for i in range(k): K.poly("walk_gutter", [v(q0[i], g + 0.022), v(q0[i + 1], g + 0.022), v(q1[i + 1], g + 0.022), v(q1[i], g + 0.022)], (0, 1, 0))
    for i in range(18, k):
        s = r if i == 18 else l; a, q = c[i], s[i]; t = (q - a) / np.linalg.norm(q - a); w = np.array([-t[1], t[0]]) * 0.09
        K.poly("walk_gutter", [v(a + w + t * 0.13, g + 0.035), v(a - w + t * 0.13, g + 0.035), v(q - w - t * 0.1, e + 0.018), v(q + w - t * 0.1, e + 0.018)], (0, 1, 0))
    # rounded edge all the way round
    rim = [*l, *n_[1:-1], *r[::-1]]; fascia_strip(K, rim, e)
    # steelwork
    for i, p in enumerate(C):
        a = c[i]; t = c[min(i + 1, k)] - c[max(i - 1, 0)]; t /= np.linalg.norm(t); f = float(level(*a)); K.group = "walk"; K.cyl("walk_post", tuple(a), 0.11, f + 0.42, g - 0.08, 12, caps=False)
        foot(K, a, math.degrees(math.atan2(t[1], t[0])), f); col(K, a[0] - 0.3, a[0] + 0.3, f - 0.2, b + 2.5, a[1] - 0.3, a[1] + 0.3); K.group = "walk_d"
        for s in (l, r):
            q = s[i]; u = (q - a); L = np.linalg.norm(u); u /= L; at = lambda d, top: v(a + u * d, (g + (e - g) * d / L - 0.10) if top else (g - 0.36 + (e - 0.24 - g + 0.36) * d / L))
            beam(K, "walk_steel", at(0, 1), at(L - 0.12, 1), 0.05, 0.05); beam(K, "walk_steel", at(0.05, 0), at(L - 0.12, 0), 0.05, 0.05)
            for j in range(6): x0, x1 = L * j / 6.4 + 0.08, L * (j + 1) / 6.4; beam(K, "walk_steel", at(x0, j % 2), at(x1, 1 - j % 2), 0.03, 0.03)
    K.group = "walk_d"
    for f in (0.26, 0.56, 0.84):
        for s in (l, r):
            q = c + (s - c) * f; y = g + (e - g) * f - 0.095
            for i in range(k): beam(K, "walk_steel", v(q[i], y), v(q[i + 1], y), 0.045, 0.085)
    for s in (l, r):
        q = c + (s - c) * 0.943
        for i in range(k): beam(K, "walk_steel", v(q[i], e - 0.305), v(q[i + 1], e - 0.305), 0.10, 0.10)
    # link roof to the hall
    K.group = "walk"; x0, x1, z0, z1 = 7.95, 14.95, 148.95, 152.3; slope(K, "gate_roof_grey", [(x0, b + 3.30, z0), (x1, b + 3.30, z0), (x1, b + 3.42, z1), (x0, b + 3.42, z1)])
    K.poly("walk_under", [(x0, b + 3.25, z0), (x1, b + 3.25, z0), (x1, b + 3.37, z1), (x0, b + 3.37, z1)], (0, -1, 0))
    K.box("walk_steel", x0, x1, b + 3.16, b + 3.32, z0 - 0.04, z0, "z"); K.box("walk_steel", x0, x1, b + 3.16, b + 3.32, z0 - 0.045, z0 - 0.04, "yYxXZ")
    for x in (8.35, 14.5): K.box("walk_post", x - 0.06, x + 0.06, b + 0.14, b + 3.2, 150.2, 150.32, "yY"); col(K, x - 0.1, x + 0.1, b, b + 3, 150.1, 150.4)
    rail(K); trestles(K)


def foot(K, a, deg, y):
    """Red-brown pyramid at the foot of a post."""
    with K.transform(turned(a[0], a[1], deg)):
        K.box("walk_base", -0.37, 0.37, y - 0.08, y + 0.10, -0.37, 0.37, "yY"); lo = [(-0.37, -0.37), (0.37, -0.37), (0.37, 0.37), (-0.37, 0.37)]; hi = [(x * 0.42, z * 0.42) for x, z in lo]
        for i in range(4): p, q, r, s = lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]; K.poly("walk_base", [(p[0], y + 0.10, p[1]), (q[0], y + 0.10, q[1]), (r[0], y + 0.44, r[1]), (s[0], y + 0.44, s[1])], (p[0] + q[0], 0.4, p[1] + q[1]))
        K.poly("walk_base", [(x, y + 0.44, z) for x, z in hi], (0, 1, 0))


def fascia_strip(K, pts, e):
    """Half-round cream edge along a line of (x, z); the outside lies to the left of its direction."""
    prof = [(-0.02, 0.055), (0.10, 0.045), (0.19, -0.01), (0.235, -0.10), (0.225, -0.20), (0.16, -0.29), (0.05, -0.34), (-0.10, -0.345)]; s = [0.0]
    for p, q in zip(prof, prof[1:]): s.append(s[-1] + math.dist(p, q))
    line = [offsets(pts, -o) for o, _ in prof]; run = 0.0
    for i in range(len(pts) - 1):
        L = math.dist(pts[i], pts[i + 1])
        for j in range(len(prof) - 1):
            a, b_, c_, d = line[j][i], line[j][i + 1], line[j + 1][i + 1], line[j + 1][i]; y0, y1 = e + prof[j][1], e + prof[j + 1][1]; w = (np.array(pts[i + 1]) - np.array(pts[i]))
            w = np.array([w[1], -w[0]]) / L; dy, do = prof[j + 1][1] - prof[j][1], prof[j + 1][0] - prof[j][0]
            K.poly("walk_fascia", [(a[0], y0, a[1]), (b_[0], y0, b_[1]), (c_[0], y1, c_[1]), (d[0], y1, d[1])], (w[0] * -dy, do, w[1] * -dy),
                    [(run / 5.0, 1 - s[j] / s[-1]), ((run + L) / 5.0, 1 - s[j] / s[-1]), ((run + L) / 5.0, 1 - s[j + 1] / s[-1]), (run / 5.0, 1 - s[j + 1] / s[-1])], True)
        run += L


def trestles(K):
    """Two steel barriers that are kept at the end of the walk."""
    K.group = "walk_d"
    for x, z, deg, L, cols in ((20.35, 32.9, -8, 1.45, ("gen_red",)), (21.9, 34.9, -6, 1.75, ("yellow", "black"))):
        y = float(level(x, z))
        with K.transform(turned(x, z, deg)):
            n = 9; at = lambda i: -L / 2 + L * i / n
            for i in range(n): beam(K, cols[i % len(cols)], (at(i), y + 0.78, 0), (at(i + 1), y + 0.78, 0), 0.045, 0.045, True)
            for s in (-1, 1):
                for w in (-0.26, 0.26):
                    for i in range(5): a, b = np.array([s * L * 0.40, y + 0.78, 0]), np.array([s * L * 0.46, y, w]); beam(K, cols[i % len(cols)], a + (b - a) * i / 5, a + (b - a) * (i + 1) / 5, 0.035, 0.035)
                beam(K, cols[0], (s * L * 0.44, y + 0.24, -0.18), (s * L * 0.44, y + 0.24, 0.18), 0.03, 0.03)
            block(K, [(-L / 2, 0), (L / 2, 0)], y, y + 0.9, 0.3)


def rail(K):
    """White steel fence on the kerb between the queue and the rotunda; it follows the fall of the road."""
    pts = [(17.25, 40.6), (16.55, 44.4), (14.6, 48.75), (11.7, 51.95), (9.0, 53.95), (7.75, 55.8), (7.15, 58.4), (6.95, 61.8)]; K.group = "walk_d"
    h = [float(level(*p)) for p in pts]
    for i in range(len(pts) - 1): bars(K, "fence_white", pts[i], pts[i + 1], 0.12, 1.08, 0.125, 0.009, (0.12, 1.08), foot=(h[i], h[i + 1]), ends=False); block(K, pts[i : i + 2], min(h[i : i + 2]) - 0.2, max(h[i : i + 2]) + 1.1, 0.1)
    for p, y in zip(pts, h): K.tube("fence_white", (p[0], y - 0.05, p[1]), (p[0], y + 1.1, p[1]), 0.025, 6)


def build(K, D):
    pictures(); b = P.ground(0.0, GZ)
    sign_wall(K, D, b); piers(K, D, b); booth(K, b); island(K, D, b); hall(K, D, b); east_block(K, b); signs(K, b)
    if not JULY: canopy(K, b)
    walk(K, D, P.ground(11.0, 100.0))
