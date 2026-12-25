"""UNLAD Trade Center at 12 Central Avenue: a low building around a court full of tents, its shop front with the blue sign on the
front yard, the front building with Embrace Cafe, and the stalls, tents and the big UTC letters between them.

Seen in photographs: sign band, shop front with light boxes, mural corner, UTC letters, tents, stalls, barricades. Everything that
faces the court and the whole front building are drawn after the satellite view and the shop front; see the notes of the module.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import look
import site_plan as P
from b_gate import F_BOLD, F_SERIF, _f, bars, beam, block, disc, letters, wall
from kit import Face
from parts import UV, col, picture, slope, turned, wall_with_openings, window

F_ITALIC = "/usr/share/fonts/truetype/freefont/FreeSerifBoldItalic.ttf"
F_BLACK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
U = P.BUILDINGS["unlad"]

for n, f, c, o in (
    ("unlad_roof", "seam", "#b9c0dc", dict(pitch=0.5, dirt=0.45)), ("unlad_wall", "stucco", "#ede5d2", dict(dirt=0.35, streak=0.22)), ("unlad_grey", "smooth", "#8f8a86", {}), ("unlad_blue", "metal", "#2f6c9c", dict(dirt=0.5, streak=0.6)),
    ("unlad_sign", "metal", "#2b429b", dict(dirt=0.25, streak=0.35)), ("unlad_white", "plastic", "#f3f3f0", dict(dirt=0.2)), ("unlad_soffit", "smooth", "#cfccc4", dict(dirt=0.35)),
    ("unlad_glass", "glass", "#121a1c", {}), ("unlad_frost", "plastic", "#9ca39f", {}),
    ("unlad_floor", "tile", "#c9c4ba", {}), ("unlad_kerb", "concrete", "#b5b1a8", {}), ("unlad_shutter", "shutter", "#b9bcbb", {}), ("unlad_box", "metal", "#6f757a", {}), ("unlad_back", "metal", "#9aa0a6", dict(rust=0.15)),
    ("utc_white", "metal", "#dcdbd3", dict(dirt=0.8, streak=0.9, rust=0.12)), ("utc_green", "metal", "#0f5f49", dict(dirt=0.4)), ("utc_blue", "metal", "#2350b4", dict(dirt=0.8, streak=0.7, rust=0.05)),
    ("tent_top", "fabric", "#f1ebdd", dict(dirt=0.5, streak=0.6)), ("tent_seam", "fabric", "#a39a87", dict(dirt=0.7)), ("utc_stain", "metal", "#b0a48d", dict(dirt=0.6)), ("hall_steel", "metal", "#a9a89c", dict(dirt=0.5, rust=0.08)), ("hall_floor", "concrete", "#8d8a82", dict(dirt=0.35)), ("hall_under", "metal", "#5b6a78", dict(dirt=0.4)), ("hall_post", "metal", "#d8cba6", dict(rust=0.45, dirt=0.9)), ("hall_pipe", "metal", "#7f7a70", dict(rust=0.25, dirt=0.7)), ("tent_grime", "fabric", "#9d9585", dict(dirt=0.6)), ("utc_rust", "metal", "#7d4a2c", {}), ("utc_scratch", "metal", "#1d2c55", {}), ("leaf_dry", "plastic", "#7a5a34", {}), ("tent_peach", "fabric", "#f6e6d2", dict(dirt=0.25)), ("tent_blue", "fabric", "#1c3f9c", dict(dirt=0.3)), ("tent_pole", "metal", "#c9ccc8", dict(rust=0.15, dirt=0.6)),
    ("pallet_a", "wood", "#a9805a", dict(keep=0.35, dirt=0.4)), ("pallet_b", "wood", "#8f6c4e", dict(keep=0.35, dirt=0.4)), ("pallet_c", "wood", "#b3a796", dict(keep=0.25, dirt=0.5)), ("stall_top", "wood", "#cfc4b2", dict(keep=0.3)),
    ("barricade", "metal", "#dcd8c9", dict(rust=0.22, dirt=0.7)), ("mono_white", "plastic", "#e9e9e6", {}), ("mono_blue", "plastic", "#23509f", {}), ("mono_green", "plastic", "#1f7a4a", {}), ("table_top", "plastic", "#d8d3c8", {}),
    ("gen_red", "metal", "#b8242a", dict(dirt=0.5)), ("cooler_blue", "plastic", "#234a9c", {}), ("drum_green", "plastic", "#0f7a56", {}), ("cooler_dark", "plastic", "#14306b", {}),
    ("tarp_green", "fabric", "#2c8a5a", {}), ("coal", "concrete", "#1c1a19", {}), ("tray_foil", "metal", "#c9cbcc", dict(rough=(0.2, 0.4))), ("grill_black", "metal", "#22201f", dict(rust=0.2)),
    ("pot_clay", "stucco", "#9a5a44", {}), ("bulb", "light", "#ffe3b0", dict(power=1.2)),
    ("sheet_blue", "corrugated", "#6fb2d8", dict(dirt=0.5)), ("nb_wall", "stucco", "#dccfb4", dict(dirt=0.45, streak=0.5)), ("nb_band", "stucco", "#b85a4d", dict(dirt=0.6, streak=0.6)),
    ("nb_roof", "corrugated", "#8f4a42", dict(dirt=0.6)), ("nb_frame", "metal", "#4b4f58", {}), ("nb_slat", "metal", "#787d86", dict(dirt=0.4)), ("teal_post", "metal", "#4bb0a2", {}),
    ("shed_wall", "stucco", "#d3b3a6", dict(dirt=0.6)), ("grille_blue", "metal", "#2c6fb0", {}),
    ("unlad_case", "metal", "#2c4488", dict(dirt=0.25, streak=0.3)), ("unlad_band", "smooth", "#857b76", {}), ("unlad_stain", "smooth", "#cfc8b9", dict(dirt=0.7)), ("unlad_under", "metal", "#8e989d", dict(dirt=0.5)), ("unlad_mullion", "metal", "#e4e6e1", dict(dirt=0.3, streak=0.25)),
    ("unlad_pier", "smooth", "#4d4744", {}), ("unlad_steel", "steel", "#c3c6c7", dict(rough=(0.18, 0.35))), ("unlad_brown", "metal", "#2b2320", dict(dirt=0.25, streak=0.2)), ("unlad_pane", "clear", "#dbe6e1", dict(rough=(0.0, -0.06))), ("unlad_fascia", "smooth", "#ece6dc", dict(dirt=0.5, streak=0.6)),
    ("guard_wall", "stucco", "#ecd9c8", dict(dirt=0.45, streak=0.45)), ("guard_roof", "corrugated", "#d0824f", dict(dirt=0.6, relief=26.0)), ("guard_lamp", "plastic", "#e9dfc2", dict(dirt=0.3)), ("guard_leaf", "plastic", "#1f8a4e", {}),
): look.define(n, f, c, **o)


# ------------------------------------------------------------------ the flared letters of the sign
def _ell(x, y, a, b, q=6): return affinity.scale(Point(x, y).buffer(1, q), a, b)


def glyph(ch, T=0.195, t=0.095):
    """Capital letter one unit high, thick and thin strokes as on the sign. Returns outline and width."""
    B = box; pl = lambda *p: Polygon(p); u = unary_union; half = lambda e, y: e.intersection(box(-1, -1, 3, y)); right = lambda e, x: e.intersection(box(x, -1, 3, 3))
    if ch == "U": w = 0.80; return u([B(0, 0.36, w, 1), half(_ell(w / 2, 0.36, w / 2, 0.37), 0.361)]).difference(u([B(T, 0.38, w - 0.125, 1.2), half(_ell((T + w - 0.125) / 2, 0.38, (w - 0.125 - T) / 2, 0.29), 0.381)])), w
    if ch == "N": return u([B(0, 0, 0.115, 1), B(0.725, 0, 0.84, 1), pl((0, 1), (0.215, 1), (0.84, 0), (0.645, 0))]), 0.84
    if ch == "L": return u([B(0, 0, T, 1), pl((0, 0), (0.55, 0), (0.565, 0.135), (0.50, t), (0, t))]), 0.56
    if ch == "A": return u([pl((0, 0), (0.105, 0), (0.47, 0.93), (0.36, 1)), pl((0.36, 1), (0.53, 1), (0.92, 0), (0.70, 0)), pl((0.18, 0.27), (0.72, 0.27), (0.70, 0.355), (0.20, 0.355))]), 0.92
    if ch == "D": return u([B(0, 0, 0.32, 1), right(_ell(0.32, 0.5, 0.55, 0.5), 0.319)]).difference(u([B(T, t, 0.32, 1 - t), right(_ell(0.32, 0.5, 0.345, 0.5 - t), 0.319)])), 0.87
    if ch == "T": return u([B(0.275, 0, 0.47, 1), pl((-0.01, 0.865), (0.01, 1), (0.735, 1), (0.755, 0.865), (0.70, 1 - t), (0.045, 1 - t))]), 0.745
    if ch == "E": return u([B(0, 0, T, 1), pl((0, 0), (0.60, 0), (0.62, 0.135), (0.55, t), (0, t)), pl((0, 0.47), (0.50, 0.455), (0.50, 0.575), (0, 0.56)), pl((0, 1), (0.58, 1), (0.59, 0.865), (0.53, 1 - t), (0, 1 - t))]), 0.61
    if ch == "R":
        return u([u([B(0, 0.46, 0.36, 1), right(_ell(0.36, 0.73, 0.325, 0.27), 0.359)]).difference(u([B(T, 0.55, 0.36, 1 - t), right(_ell(0.36, 0.73, 0.135, 0.18), 0.359)])), B(0, 0, T,
                1), pl((0.27, 0.50), (0.48, 0.50), (0.85, 0), (0.625, 0))]), 0.83
    if ch == "C": return _ell(0.46, 0.5, 0.46, 0.515, 8).difference(_ell(0.535, 0.5, 0.335, 0.42, 8)).difference(pl((0.60, 0.5), (1.3, 1.02), (1.3, -0.02))), 0.84
    raise KeyError(ch)


def flared(K, s, width, cap, depth, face, side):
    """The sign's own lettering, centred on the origin with its front towards +z."""
    x, out = 0.0, []
    for ch in s:
        if ch == " ": x += 0.36; continue
        g, w = glyph(ch); out.append(affinity.translate(g, x, -0.5)); x += w + 0.115
    k = width / (x - 0.115); g = [affinity.scale(affinity.translate(q, -(x - 0.115) / 2, 0), k, -cap, origin=(0, 0)) for q in out]
    with K.transform(lambda x, y, z: (x, -z, y)):
        for q in g: K.prism(side, q.simplify(0.004), 0, depth, topmat=face)


# ------------------------------------------------------------------ pictures
def tree_logo(S=512, bg="#f6f7f4"):
    """Round badge: tree of leaves, house, chart and book above water."""
    im = Image.new("RGB", (S, S), bg); d = ImageDraw.Draw(im); c = S / 2; g = "#1f7f73"
    d.rectangle([c - S * .022, S * .40, c + S * .022, S * .665], fill=g)
    for a, r in [(-80, .30), (-55, .33), (-30, .35), (0, .36), (30, .35), (55, .33), (80, .30), (-62, .20), (-25, .22), (25, .22), (62, .20)]:
        A = math.radians(a); x, y = c + S * r * math.sin(A), S * .50 - S * r * math.cos(A) * 1.05; L, W = S * .055, S * .026; u = (math.sin(A), -math.cos(A)); n = (-u[1], u[0])
        d.polygon([(x - u[0] * L, y - u[1] * L), (x + n[0] * W, y + n[1] * W), (x + u[0] * L, y + u[1] * L), (x - n[0] * W, y - n[1] * W)], fill=g); d.line([(c, S * .56), (x - u[0] * L, y - u[1] * L)], fill=g, width=max(2, S // 170))
    h = S * .20; d.polygon([(h - S * .075, S * .60), (h, S * .53), (h + S * .075, S * .60)], fill=g); d.rectangle([h - S * .055, S * .60, h + S * .055, S * .675], fill=g); d.rectangle([h - S * .018, S * .625, h + S * .018, S * .675], fill=bg)
    b = S * .80; d.polygon([(b - S * .07, S * .56), (b, S * .585), (b, S * .67), (b - S * .07, S * .645)], fill=g); d.polygon([(b + S * .07, S * .56), (b, S * .585), (b, S * .67), (b + S * .07, S * .645)], outline=g, width=4)
    d.line([(S * .60, S * .66), (S * .64, S * .62), (S * .67, S * .64), (S * .71, S * .585)], fill=g, width=5); d.rectangle([S * .06, S * .69, S * .94, S * .745], fill=g)
    for j in range(3): d.line([(S * .10 + i * S * .02, S * (.79 + j * .055) + math.sin(i * 0.9 + j) * S * .012) for i in range(41)], fill=g, width=6)
    return im


# the brush lettering of the Haircuts and Embrace signs: strokes of a broad pen, one unit = height of the small letters
SCRIPT = dict(
    H=(1.62, [(-0.35, 1.55), (-0.10, 1.95), (0.25, 2.08)], [(0.34, 2.12), (0.30, 1.2), (0.16, 0.0)], [(1.30, 2.15), (1.22, 1.2), (1.12, 0.28), (1.26, 0.0), (1.58, 0.25)], [(-0.05, 0.98), (0.6, 1.08), (1.42, 1.18)]),
    a=(1.02, [(0.76, 0.86), (0.46, 1.0), (0.13, 0.68), (0.10, 0.28), (0.32, 0.0), (0.60, 0.24), (0.78, 0.86)], [(0.82, 0.98), (0.76, 0.30), (0.88, 0.0), (1.12, 0.22)]), i=(0.44, [(0.18, 0.98), (0.12, 0.30), (0.24, 0.0), (0.50, 0.24)], [(0.24, 1.42), (0.27, 1.50)]),
    r=(0.72, [(0.16, 0.98), (0.10, 0.0)], [(0.12, 0.50), (0.32, 0.92), (0.58, 0.98), (0.66, 0.84)]), c=(0.80, [(0.72, 0.80), (0.46, 1.0), (0.13, 0.66), (0.12, 0.26), (0.40, 0.0), (0.86, 0.26)]),
    u=(1.00, [(0.16, 0.98), (0.10, 0.30), (0.28, 0.0), (0.60, 0.26), (0.74, 0.98)], [(0.76, 0.98), (0.70, 0.26), (0.84, 0.0), (1.08, 0.22)]), t=(0.60, [(0.36, 1.72), (0.24, 0.40), (0.36, 0.0), (0.66, 0.22)], [(0.0, 1.08), (0.70, 1.16)]),
    s=(0.72, [(0.66, 0.88), (0.42, 1.02), (0.20, 0.78), (0.44, 0.52), (0.60, 0.24), (0.34, 0.0), (0.04, 0.14)]), f=(0.66, [(0.80, 1.74), (0.62, 2.0), (0.40, 1.55), (0.22, 0.2), (0.06, -0.62), (-0.18, -0.72), (-0.16, -0.40), (0.30, 0.06), (0.70, 0.24)], [(0.02, 0.98), (0.66, 1.04)]),
    e=(0.80, [(0.12, 0.42), (0.54, 0.60), (0.60, 0.92), (0.36, 1.02), (0.12, 0.62), (0.16, 0.16), (0.44, 0.0), (0.86, 0.26)]))


def script(s, h, pen=0.21, lean=0.36, accent=False):
    """Mask of a word in brush script; `h` = height of the small letters in pixels. Cropped to the ink."""
    S = 3; k = h * S; W = int((sum(SCRIPT[c][0] for c in s) + 2.6) * k); H = int(3.6 * k); im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im); x = 0.7
    todo = []
    for c in s: w, *st = SCRIPT[c]; todo += [[(x + a, b) for a, b in q] for q in st]; x += w
    if accent: todo.append([(x - 0.42, 1.34), (x - 0.16, 1.72)])
    for q in todo:
        P_ = curve(q, 26, False) + [q[-1]]
        for (a, b), (a2, b2) in zip(P_, P_[1:]):
            for t in np.linspace(0, 1, 4, False):
                u, v = a + (a2 - a) * t, b + (b2 - b) * t; X, Y = (u + v * lean) * k, H - (v + 1.0) * k
                for o in np.linspace(-0.5, 0.5, 7): r = pen * 0.30 * k * (1 - abs(o) * 0.5); cx, cy = X + o * pen * k * 0.80, Y - o * pen * k * 0.62; d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    im = im.crop(im.getbbox()); return im.resize((max(1, im.width // S), max(1, im.height // S)), Image.LANCZOS)


def put(im, mask, x, y, fill, w=None, h=None):
    """Pastes a mask with its lower left corner at (x, y), `w` pixels wide and `h` high if asked."""
    if w: mask = mask.resize((int(w), int(h or max(1, mask.height * w / mask.width))), Image.LANCZOS)
    im.paste(fill, (int(x), int(y - mask.height)), mask); return mask.width


def spaced(d, xy, s, font, fill, gap):
    """Text with extra room between its letters, left end and baseline at xy."""
    x, y = xy
    for ch in s: d.text((x, y), ch, font=font, fill=fill, anchor="ls"); x += d.textlength(ch, font=font) + gap
    return x - gap


def cup_logo(S=420):
    """Mark of Embrace Cafe: plum cup held by a green and an orange hand, a heart above it. Drawn after the brand's own signs in simplified form."""
    im = Image.new("RGBA", (S * 2, S * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im); k = S * 2 / 100; T = lambda *p: [(x * k, y * k) for x, y in p]; plum = "#7a2255"
    d.line(curve(T((16, 48), (6, 50), (6, 62), (18, 70), (30, 74)), 10, False), fill=plum, width=int(6 * k), joint="curve")
    d.polygon(curve(T((17, 40), (50, 42), (90, 41), (88, 58), (78, 74), (64, 84), (46, 84), (32, 78), (22, 62)), 12), fill=plum); d.polygon(T((17, 40.5), (90, 40.5), (89, 52), (18, 52)), fill=plum); d.polygon(T((10, 90), (94, 91), (88, 96), (14, 95)), fill=plum)
    for col_, flip in (("#8dbb3c", 0), ("#e8662a", 1)):
        f = (lambda x, y: (106 - x, y + 13)) if flip else (lambda x, y: (x, y)); arm = [f(*q) for q in ((20, 47), (34, 50), (44, 46), (50, 50), (50, 58), (40, 64), (26, 62))]; d.polygon(curve(T(*arm), 8), fill="#fff"); d.polygon(curve(T(*[f(x + 0.6, y) for x, y in ((21, 49), (34, 52), (43, 48), (48, 51), (48, 57), (39, 62), (27, 60))]), 8), fill=col_)
        for a, b in (((46, 50), (57, 46)), ((47, 53), (60, 51)), ((47, 55.5), (59, 56)), ((45, 58), (56, 60.5))): d.line(T(f(*a), f(*b)), fill=col_, width=int(3.0 * k)); q = T(f(*b))[0]; r = 1.5 * k; d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=col_)
    d.line(curve(T((52, 34), (40, 24), (31, 14), (36, 5), (45, 7), (51, 17)), 12, False), fill="#d8452e", width=int(2.6 * k), joint="curve"); d.line(curve(T((52, 34), (62, 24), (73, 13), (68, 4), (58, 6), (51, 17)), 12, False), fill="#e8702a", width=int(2.6 * k), joint="curve")
    return im.resize((S, S), Image.LANCZOS)


def badge(d, c, r, light=False):
    """Round mark of Officially UNLAD: green ring, star, red ribbon with the name, two waves."""
    x, y = c; d.ellipse([x - r, y - r, x + r, y + r], outline="#2c7a55", width=max(2, int(r * .07))); f = _f(int(r * .27), F_SERIF); s = "OFFICIALLY"
    for i, ch in enumerate(s): a = math.radians(-62 + 124 * i / (len(s) - 1)); t = Image.new("L", (int(r), int(r)), 0); ImageDraw.Draw(t).text((r / 2, r / 2), ch, font=f, fill=255, anchor="mm"); t = t.rotate(-math.degrees(a), Image.BICUBIC); d._image.paste("#d08a34", (int(x + r * .78 * math.sin(a) - t.width / 2), int(y - r * .78 * math.cos(a) - t.height / 2)), t)
    star = [(x + r * .15 * (1 if i % 2 == 0 else .42) * math.sin(i * math.pi / 5), y - r * .42 - r * .15 * (1 if i % 2 == 0 else .42) * math.cos(i * math.pi / 5)) for i in range(10)]; d.polygon(star, fill="#d08a34")
    for s_ in (-1, 1): d.polygon([(x + s_ * r * 1.02, y - r * .14), (x + s_ * r * 1.36, y - r * .14), (x + s_ * r * 1.24, y + r * .10), (x + s_ * r * 1.36, y + r * .34), (x + s_ * r * 1.02, y + r * .34)], fill="#9c2329")
    d.rectangle([x - r * 1.14, y - r * .25, x + r * 1.14, y + r * .25], fill="#cc2f35"); d.text((x, y), "UNLAD", font=_f(int(r * .52), F_SERIF), fill="#fbfaf6", anchor="mm")
    for j, q in enumerate(("#d9772f", "#2c7a55")): d.line([(x - r * .62 + r * 1.24 * i / 30, y + r * (.48 + .17 * j) + math.sin(i * .72) * r * .05) for i in range(31)], fill=q, width=max(2, int(r * .055)))


def lightbox(kind):
    """Signs in blue cases above the shops. Layout and colours from the opening photographs, 2.55 x 0.79 m."""
    W, H = 1020, 316; im = Image.new("RGB", (W, H), "#f3f5f1"); d = ImageDraw.Draw(im); g = "#1b8a68"
    if kind == "haircuts":
        put(im, script("Haircuts", 74), 268, 196, g, 622, 168); d.polygon(curve([(258, 240), (360, 218), (600, 206), (890, 200), (640, 222), (410, 242), (320, 252)], 8), fill=g); d.text((900, 262), "by UNLAD", font=_f(40, F_SERIF), fill="#c9352f", anchor="rm")
        for s in (-1, 1): d.ellipse([132 + s * 34 - 22, 214, 132 + s * 34 + 22, 262], outline="#6f8f86", width=8); d.line([(132 + s * 29, 219), (150 - s * 54, 92)], fill="#6f8f86", width=9)
    elif kind == "goodwill":
        f = _f(62, F_SERIF); e = spaced(d, (62, 122), "UNLAD", f, g, 7); b = spaced(d, (e + 74, 122), "GOODWILL", f, g, 7); c = e + 36; d.ellipse([c - 9, 62, c + 9, 80], fill="#d2453a"); d.polygon([(c - 5, 82), (c + 6, 82), (c + 26, 54), (c + 9, 96), (c + 15, 124), (c + 3, 106), (c - 12, 124), (c - 6, 96)], fill="#d2453a")
        f = _f(112, "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"); t = Image.new("L", (1400, 200), 0); ImageDraw.Draw(t).text((20, 140), "Preloved Goods", font=f, fill=255, anchor="ls"); t = t.crop(t.getbbox()); put(im, t, 60, 272, g, b - 62)
    elif kind == "officially":
        badge(d, (196, 158), 119); d.text((398, 92), "OFFICIALLY", font=_f(58, F_SERIF), fill="#2c7a55", anchor="ls"); t = Image.new("L", (900, 260), 0); ImageDraw.Draw(t).text((20, 200), "UNLAD", font=_f(170, F_SERIF), fill=255, anchor="ls"); t = t.crop(t.getbbox()).resize((560, 124), Image.LANCZOS); put(im, t, 396, 276, "#cf2e33")
    elif kind == "embrace":                  # colours of the word on the LED wall and on the pizza box; cup and heart are the brand's mark
        W, H = 1300, 278; im = Image.new("RGB", (W, H), "#f5f4ef"); d = ImageDraw.Draw(im); m = cup_logo(236); im.paste(m, (70, 20), m); f = _f(150, "/usr/share/fonts/opentype/inter/Inter-Light.otf"); x = 360
        for t, q in (("em", "#6f9c33"), ("brace", "#e0682c")): d.text((x, 176), t, font=f, fill=q, anchor="ls", stroke_width=2, stroke_fill=q); x += d.textlength(t, font=f)
        put(im, script("cafe", 84, 0.17, accent=True), x + 8, 240, "#7a2255", 268, 206)
    return im


def rent():
    """The posters on the empty stalls. Telephone number and name of the real ones are only smudges here."""
    im = Image.new("RGB", (740, 640), "#eceae8"); d = ImageDraw.Draw(im); d.rectangle([34, 40, 706, 600], outline="#8d8a88", width=4); d.text((370, 104), "COMMERCIAL SPACE", font=_f(52), fill="#c8747a", anchor="mm")
    d.rectangle([40, 158, 700, 318], fill="#2f7050"); t = Image.new("L", (900, 150), 0); ImageDraw.Draw(t).text((450, 75), "FOR RENT", font=_f(150), fill=255, anchor="mm")
    t = t.crop(t.getbbox()).resize((596, 112), Image.LANCZOS); im.paste("#f2f1ee", (72, 182), t); d.text((370, 352), "FOR INQUIRIES TEXT OR CALL", font=_f(35), fill="#cc7f84", anchor="mm")
    m = Image.new("L", im.size, 0); e = ImageDraw.Draw(m); rng = np.random.default_rng(6)
    for i in range(44): x = 84 + i * 13.2; e.line([(x, 404 + rng.integers(0, 3) * 26), (x + rng.uniform(-6, 14), 462 - rng.integers(0, 3) * 13)], fill=int(rng.integers(120, 256)), width=9)     # grey bars, no digits
    for i in range(16): x = 172 + i * 26; e.line([(x, 536), (x + rng.integers(6, 14), 514), (x + 16, 536)], fill=150, width=6)
    im.paste("#55555c", (0, 0), m.filter(ImageFilter.GaussianBlur(7.5))); return im


def slab(ch, n=0):
    """Rough slab capital of the barbecue signs, 100 units high. Returns outline and width; `n` counts how often the letter came before."""
    B, u = box, unary_union; pl = lambda *p: Polygon(p); el = lambda x, y, a, b: affinity.scale(Point(x, y).buffer(1, 12), a, b); right = lambda e, x: e.intersection(box(x, -60, 200, 200)); low = lambda e, y: e.intersection(box(-60, -60, 200, y))
    hook = pl((30, 102), (18, 105), (6, 101), (-1, 91), (-3, 80), (3, 86), (8, 89), (13, 90), (30, 90))       # the letters B and R start with a hook to the left
    if ch == "B":
        top, bot = right(el(28, 74, 24, 28), 27).difference(el(27, 74, 11, 15)), right(el(28, 26, 28, 28), 27).difference(el(27, 27, 13, 15))
        return u([B(12, -2, 28, 100), top, bot, hook if n % 2 == 0 else pl((12, 100), (-2, 97), (-6, 84), (4, 88), (12, 88))]), 58
    if ch == "A": return u([pl((-1, 0), (14, 0), (36, 97), (24, 100)), pl((22, 100), (37, 100), (47, 40), (51, 6), (47, -14), (36, -23), (29, -22), (35, -10), (33, 20)), pl((9, 26), (40, 26), (39, 37), (11, 37))]), 53
    if ch == "R":
        return u([B(12, -12, 28, 98), pl((5, -16), (32, -14), (32, -8), (6, -9)), right(el(28, 73, 23, 29), 27).difference(el(27, 73, 9, 16)), hook, pl((27, 52), (41, 47), (50, 20), (59, 2), (70, -5), (78, -4), (76, -13), (62, -16), (50, -9), (38, 14))]), 62
    if ch == "E": return u([B(0, 0, 17, 100), pl((0, 100), (40, 101), (42, 82), (37, 87), (0, 87)), pl((0, 59), (31, 60), (32, 45), (0, 46)), pl((0, 14), (32, 13), (44, 21), (41, 0), (0, -1))]), 45
    if ch == "C": return u([el(29, 50, 29, 52).difference(el(33, 50, 17, 37)).difference(pl((32, 50), (90, 76), (90, 16))), pl((41, 71), (56, 68), (57, 86), (48, 92))]), 58
    if ch == "U": k = 8 if n else 0; return u([B(5, 30, 21, 100), B(35 + k, 30, 50 + k, 100), low(el(27.5 + k / 2, 31, 22.5 + k / 2, 33), 31).difference(el(28 + k / 2, 33, 7 + k / 2, 19)), B(-1, 92, 26, 100), B(30 + k, 92, 55 + k, 100)]), 56 + k
    if ch == "S":
        c = np.array([(40, 74), (35, 88), (23, 93), (12, 86), (10, 72), (20, 57), (31, 43), (36, 28), (30, 12), (18, 6), (7, 12), (1, 24)], float); q = np.vstack([c[:1], c, c[-1:]]); t = np.linspace(0, 1, 7)[:-1, None]
        w = np.vstack([0.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t ** 2 + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * t ** 3) for i in range(1, len(q) - 2)] + [c[-1:]])
        return LineString(w).buffer(7.6, cap_style=2), 45
    if ch == "T": return u([B(18, 0, 35, 100), pl((-2, 100), (55, 100), (56, 80), (50, 87), (3, 87), (-3, 78))]), 54
    if ch == "D": return u([B(8, 2, 24, 97), right(el(23, 49, 33, 49), 22).difference(el(22, 49, 18, 35)), pl((-3, -5), (10, -7), (26, 0), (26, 11), (8, 10)), pl((2, 98), (26, 98), (26, 86), (9, 86))]).difference(right(el(22, 49, 18, 35), 23)), 57
    if ch == "I": return pl((0, 0), (17, -1), (18, 96), (1, 97)), 19
    if ch == "O": return el(29, 48, 29, 50).difference(el(29, 48, 13, 35)), 60
    raise KeyError(ch)


def bbq_name(im, name, the, express, white="#ecebe9", seed=5):
    """THE BARBECUE STUDIO EXPRESS with worn letters. `name` = x0, x1, y of the capitals' top and foot; `the` the same upright; `express` for the slanted line."""
    S = 3; W, H = im.width * S, im.height * S; m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m); rng = np.random.default_rng(seed); parts, x, seen = [], 0.0, {}
    def fill(p):
        for q in getattr(p, "geoms", [p]): d.polygon(list(q.exterior.coords), fill=255); [d.polygon(list(r.coords), fill=0) for r in q.interiors]
    for ch in "BARBECUE STUDIO":
        if ch == " ": x += 26; continue
        g, w = slab(ch, seen.get(ch, 0)); seen[ch] = seen.get(ch, 0) + 1; parts.append(affinity.translate(affinity.scale(g, 1, 1 + rng.uniform(-0.02, 0.03), origin=(0, 0)), x, rng.uniform(-1.5, 1.5))); x += w + 4
    x0, x1, y0, y1 = name; kx, ky = (x1 - x0) / (x - 4) * S, (y1 - y0) / 100 * S
    for g in parts: fill(affinity.affine_transform(g, (kx, 0, 0, -ky, x0 * S, y1 * S)))
    x0, x1, y0, y1 = the; k = (x1 - x0) / 100 * S; at = 0; long = (y1 - y0) * S / (46 + 50 + 36 + 16)        # THE reads upwards, its H has a slanted bar
    for g, w in ((unary_union([box(16, 0, 31, 100), box(0, 84, 46, 100)]), 46), (unary_union([box(0, 0, 14, 100), box(36, 0, 50, 100), Polygon([(8, 32), (42, 56), (42, 72), (8, 48)])]),
            50), (unary_union([box(0, 0, 14, 100), box(0, 0, 36, 15), box(0, 42, 31, 57), box(0, 85, 36, 100)]), 36)):
        fill(affinity.affine_transform(g, (0, -k, -long, 0, x1 * S, y1 * S - at * long))); at += w + 8
    x0, x1, y0, y1 = express; f = _f(200); b = f.getbbox("E", anchor="ls"); cap = -b[1]; gap = 44; w = [f.getlength(c) for c in "EXPRESS"]; t = Image.new("L", (int(sum(w) + gap * 6 + 120), 260), 0); e = ImageDraw.Draw(t); at = 10
    for c, v in zip("EXPRESS", w): e.text((at, 220), c, font=f, fill=255, anchor="ls", stroke_width=5, stroke_fill=255); at += v + gap
    q = t.getbbox(); sl = 0.21; hh = q[3] - q[1]; ww = q[2] - q[0]; tw, th = int((x1 - x0) * S), int((y1 - y0) * S); fx, fy = (ww + sl * hh) / tw, hh / th
    m.paste(255, (int(x0 * S), int(y0 * S)), t.transform((tw, th), Image.AFFINE, (fx, sl * fy, q[0] - sl * hh, 0, fy, q[1]), Image.BICUBIC))
    wear = Image.new("L", (W, H), 255); d2 = ImageDraw.Draw(wear)
    for i in range(int(W * H / 5200)): a, b, r = rng.uniform(0, W), rng.uniform(0, H), rng.exponential(1.5) + 0.8; d2.ellipse([a - r * rng.uniform(1, 2.4), b - r, a + r * rng.uniform(1, 2.4), b + r], fill=int(rng.uniform(40, 170)))
    a = np.minimum(np.asarray(m), np.asarray(wear)); im.paste(white, (0, 0), Image.fromarray(a).resize(im.size, Image.LANCZOS)); return im


def cloud(shape, cells, rng):
    """Soft noise between 0 and 1 from several grids."""
    a = np.zeros(shape, np.float32)
    for i, (r, c) in enumerate(cells): a += np.asarray(Image.fromarray(rng.random((r, c), np.float32)).resize(shape[::-1], Image.BICUBIC)) * 0.6 ** i
    a -= a.min(); return a / a.max()


def bbq():
    """Board above the barbecue stand: dark planks."""
    rng = np.random.default_rng(3); H, W = 300, 1500; a = np.ones((H, W, 3), np.float32); ys = [0, 74, 128, 190, 246, H]
    for i, (y0, y1) in enumerate(zip(ys, ys[1:])):
        xs = [0] + sorted(rng.integers(200, W - 100, 2)) + [W]; grain = cloud((y1 - y0, W), ((9, 12), (22, 30), (y1 - y0, 60)), rng)
        for x0, x1 in zip(xs, xs[1:]): a[y0:y1, x0:x1] *= rng.uniform(0.9, 1.1); a[y0:y1, x0 : x0 + 2] *= 0.8
        a[y0:y1] *= (0.72 + 0.56 * grain)[..., None]; a[y0 : y0 + 2] *= 0.7
    v, u = np.mgrid[0:H, 0:W]; k = np.exp(-(((u / W - 0.55) / 0.36) ** 2 + ((v / H - 0.6) / 0.75) ** 2))[..., None]; a *= np.array([52, 42, 52]) * (1 - k) + np.array([98, 64, 60]) * k
    return bbq_name(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (190, 1378, 26, 188), (118, 156, 26, 194), (522, 1012, 228, 282))


def bbq_front():
    """Printed cloth round the counter: skewers over embers, a brushed white frame, the name."""
    rng = np.random.default_rng(4); W, H = 1500, 540; a = np.ones((H, W, 3), np.float32) * np.array([30, 21, 26]); Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    def soft(x, y, rx, ry, c, k=1.0): m = np.exp(-(((X - x) / rx) ** 2 + ((Y - y) / ry) ** 2) ** 2)[..., None] * k; a[:] = a * (1 - m) + np.array(c, np.float32) * m
    def chunk(x, y, r, w, deg, c, wet=1.0):
        """One piece of meat: rounded, lit from above, charred and glazed in spots."""
        R = int(max(r, w) * 1.3) + 2; x0, x1, y0, y1 = max(0, int(x - R)), min(W, int(x + R)), max(0, int(y - R)), min(H, int(y + R))
        if x1 - x0 < 4 or y1 - y0 < 4: return
        s, t = math.sin(math.radians(deg)), math.cos(math.radians(deg)); dx, dy = X[y0:y1, x0:x1] - x, Y[y0:y1, x0:x1] - y; n = cloud(dx.shape, ((3, 3), (7, 7), (15, 15)), rng); u, v = (dx * t + dy * s) / r, (-dx * s + dy * t) / w
        q = np.abs(u) ** 2.6 + np.abs(v) ** 2.6 + (n - 0.5) * 0.7; h = np.sqrt(np.clip(1 - q, 0, 1)); gy, gx = np.gradient(h * min(r, w) * 0.9 + n * 9); lit = np.clip((1 + 0.9 * gy + 0.45 * gx) / np.sqrt(1 + gx * gx + gy * gy), 0, 1.6)
        col = np.array(c, np.float32) * (0.10 + 0.78 * lit ** 1.5)[..., None] * (1 - 0.75 * np.clip((n - 0.55) * 4, 0, 1))[..., None]; f = cloud(dx.shape, ((9, 9), (24, 24)), rng)
        g = np.clip((lit - 0.95) * 3, 0, 1) * np.clip((f - 0.66) * 7, 0, 1) * wet; col = col + g[..., None] * np.array([225, 190, 160]); m = np.clip((1 - q) * 5, 0, 1)[..., None]
        a[y0:y1, x0:x1] = a[y0:y1, x0:x1] * (1 - m) + col * m
    def row(x0, y0, x1, y1, r, w, cols, lean=52, wet=1.0):
        L = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L / (w * 1.45)))
        for i in range(n + 1):
            t = i / n; c = np.array(cols[rng.integers(len(cols))]) * rng.uniform(0.8, 1.15)
            chunk(x0 + (x1 - x0) * t + rng.normal(0, 3), y0 + (y1 - y0) * t + rng.normal(0, 5), r * rng.uniform(0.85, 1.2), w * rng.uniform(0.85, 1.15), lean + rng.uniform(-16, 16), c, wet)
    for q in ((130, 60, 150, 90, (150, 128, 156)), (60, 230, 60, 120, (72, 48, 78)), (330, 60, 190, 60, (104, 134, 58)), (520, 40, 120, 50, (118, 150, 64)), (300, 110, 120, 30, (196, 176, 186)),
            (480, 120, 110, 26, (90, 120, 52)), (640, 60, 110, 70, (158, 118, 104)), (880, 40, 120, 40, (96, 84, 60)), (1430, 40, 50, 24, (196, 96, 160)), (1440, 120, 40, 40, (130, 160, 60)), (400, 460, 300, 60, (38, 22, 30))):
        soft(*q)
    meat, glaze, onion = ((176, 58, 22), (150, 40, 16), (196, 84, 32), (110, 30, 16)), ((222, 118, 52), (204, 92, 36), (180, 66, 28)), ((226, 206, 214), (206, 176, 200), (190, 104, 160), (232, 222, 224))
    for q in ((170, 180, 620, 120, 62, 26, meat), (150, 250, 860, 165, 66, 28, meat), (170, 320, 880, 225, 66, 28, meat), (190, 372, 760, 290, 60, 26, meat), (420, 398, 720, 350, 46, 22, meat),
            (610, 128, 940, 158, 60, 27, glaze, 24), (880, 116, 1290, 150, 74, 25, glaze, 14), (650, 372, 1060, 292, 24, 19, onion, 70, 0.4), (700, 396, 940, 352, 22, 16, onion, 60, 0.4), (215, 408, 500, 402, 22, 13, onion, 30, 0.4)):
        row(*q)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for i in range(9): x, y = 750 + i * 47 + rng.uniform(-12, 12), 24 + rng.uniform(-14, 20); d.line([(x, y), (x + 170, y + 62)], fill=(206, 152, 82), width=5); d.line([(x, y - 1), (x + 170, y + 61)], fill=(236, 190, 120), width=2)
    for i in range(6): y = 318 - i * 17; d.line([(640 + i * 30, y), (1430, y - 128 + i * 6)], fill=(20, 15, 18), width=7); d.line([(640 + i * 30, y - 4), (1430, y - 132 + i * 6)], fill=(150, 138, 136), width=2)
    d.line([(880, 505), (1190, 425)], fill=(120, 100, 96), width=13); a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.1)), np.float32).copy()
    for x, y, r in ((560, 482, 46), (725, 478, 40), (775, 486, 26), (862, 470, 22)):
        n = cloud((H, W), ((30, 80), (70, 190)), rng); m = np.exp(-(((X - x) / r) ** 2 + ((Y - y) / (r * 0.55)) ** 2))
        a += (m * np.clip((n - 0.35) * 3, 0, 1.3))[..., None] * np.array([255, 104, 26]) + (m ** 3 * (n > 0.6))[..., None] * np.array([40, 90, 50])
    im = Image.fromarray(np.clip(a + rng.normal(0, 3, (H, W, 1)), 0, 255).astype(np.uint8)); S = 2; m = Image.new("L", (W * S, H * S), 0); d = ImageDraw.Draw(m)
    # frame drawn with a dry brush: ragged edges, streaks in the middle of the long sides
    def side(p, q, w, dry):
        p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p); t = (q - p) / L; o = np.array([-t[1], t[0]]); n = int(L / 5); e = [np.convolve(rng.normal(0, 1, n + 9), np.ones(5) / 5, "valid")[: n + 1] * 1.9 for _ in range(2)]
        d.polygon([tuple((p + t * L * i / n + o * (-w / 2 + e[0][i])) * S) for i in range(n + 1)] + [tuple((p + t * L * i / n + o * (w / 2 + e[1][i])) * S) for i in range(n, -1, -1)], fill=255)
        if dry:
            for k in range(26):
                s = L * rng.uniform(0.36, 0.60); l = rng.uniform(40, 190); y = dry * (w / 2 + rng.uniform(-9, 9)); g = p + t * s + o * y
                d.line([tuple(g * S), tuple((g + t * l) * S)], fill=int(rng.integers(2) * 255), width=int(rng.integers(2, 6)))
    side((78, 100), (1392, 84), 27, -1); side((80, 430), (1384, 412), 27, 1); side((91, 92), (94, 440), 29, 0); side((1376, 76), (1362, 420), 28, 0); im.paste("#eceae8", (0, 0), m.resize((W, H), Image.LANCZOS))
    bbq_name(im, (204, 1326, 158, 274), (128, 176, 146, 308), (330, 1156, 310, 383)); d = ImageDraw.Draw(im)
    for q in ((0, 0, W, 24), (0, H - 34, W, H), (0, 0, 21, H), (W - 38, 0, W, H)): d.rectangle(q, fill="#ebeae8")
    return im


def curve(pts, n=8, closed=True):
    """Soft outline through points (Catmull-Rom), for painted figures."""
    p = np.array(pts, float); m = len(p); g = (lambda i: p[i % m]) if closed else (lambda i: p[min(max(i, 0), m - 1)]); out = []
    for i in range(m if closed else m - 1):
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for t in np.linspace(0, 1, n, False): out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out


def painted(im, seed, size=3):
    """Paint on a wall: flattened strokes, uneven cover, some dirt from below."""
    rng = np.random.default_rng(seed); a = np.asarray(im.filter(ImageFilter.MedianFilter(size)), np.float32); H, W = a.shape[:2]; n = cloud((H, W), ((8, 16), (60, 40), (200, 90)), rng)
    a = a * (0.90 + 0.18 * n)[..., None]; low = np.clip((np.linspace(0, 1, H) - 0.86) / 0.14, 0, 1)[:, None] * (0.4 + 0.6 * cloud((H, W), ((3, 30), (9, 90)), rng))
    a = a * (1 - 0.35 * low[..., None]) + np.array([120, 108, 92]) * 0.35 * low[..., None]
    return Image.fromarray(np.clip(a + rng.normal(0, 2.5, (H, W, 1)), 0, 255).astype(np.uint8))


def strokes(d, rng, box_, cols, n, size, lean=(-1.2, 1.2)):
    x0, y0, x1, y1 = box_
    for _ in range(n):
        x, y, l, t = rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(0.4, 1.0) * size, rng.uniform(*lean)
        d.line(curve([(x, y), (x + l * math.cos(t) * .5 + rng.uniform(-9, 9), y + l * math.sin(t) * .5), (x + l * math.cos(t), y + l * math.sin(t))], 5, False), fill=cols[rng.integers(len(cols))], width=int(rng.uniform(.10, .22) * size))


def mural(kind):
    """The wall paintings of the yard, redrawn in simple form: doodle pattern, barber, woman at work, market people. The figures have no features on the wall either."""
    rng = np.random.default_rng(dict(pattern=5, pattern2=11, barber=3, woman=4, work=9)[kind])
    if kind.startswith("pattern"):
        W, H, z = 1100, 512, 0.733; Y, X = np.mgrid[0:H, 0:W].astype(np.float32) / z; n = [cloud((H, W), ((4, 7),), rng) - 0.5 for _ in range(2)]; wx, wy = X + 300 * n[0], Y + 260 * n[1]; ink = (36, 31, 46); a = np.zeros((H, W, 3), np.uint8)
        s = np.array([(1500 * (i + rng.uniform(.15, .85)) / 8, 700 * (j + rng.uniform(.15, .85)) / 4) for i in range(8) for j in range(4)])
        D = np.stack([(wx - x) ** 2 + ((wy - y) * 1.15) ** 2 for x, y in s]); c = D.argmin(0); D = np.sort(np.partition(D, 1, 0)[:2], 0); edge = np.sqrt(D[1]) - np.sqrt(D[0]) < 15
        pal = [(228, 198, 86), (163, 128, 194), (224, 142, 152), (46, 142, 102), (62, 122, 204), (220, 212, 224), (232, 226, 206), (214, 96, 84), (150, 160, 78)]
        for i, (x, y) in enumerate(s):
            m = c == i
            if not m.any(): continue
            ys, xs = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]; w = np.s_[ys[0] : ys[-1] + 1, xs[0] : xs[-1] + 1]; m = m[w]; k, q, g = int(rng.integers(6)), rng.uniform(0, 6.28), rng.uniform(44, 66)
            u, v = (X[w] - x) * math.cos(q) + (Y[w] - y) * math.sin(q), (Y[w] - y) * math.cos(q) - (X[w] - x) * math.sin(q); f = a[w]; f[m] = pal[rng.integers(len(pal))]
            if k == 0: t = np.hypot((u + (np.floor(v / g) % 2) * g / 2) % g - g / 2, v % g - g / 2) < g * 0.23                 # dots
            elif k == 1: t = np.abs(np.sin(v / 13 + 1.6 * np.sin(u / 41))) > 0.93                                            # waves
            elif k == 2: t = np.abs(np.sin(u / 17)) > 0.94                                                                   # stripes
            elif k == 3: t = (np.abs(v % 34 - 17) > 14.5) | (np.abs((u + (np.floor(v / 34) % 2) * 30) % 60 - 30) > 27)      # bricks
            elif k == 4: t = np.abs(np.hypot(u, v) % 40 - 20) > 17                                                           # rings
            else: t = np.abs(np.hypot(u % 70 - 35, v % 48) % 24 - 12) > 10                                                   # scales
            f[m & t] = ink
        a[edge] = ink; return painted(Image.fromarray(a), 1)
    skin, hair = "#e6c4a4", "#2a2730"
    if kind == "barber":
        W, H = 800, 728; T = lambda *p: [((x - 735) * 1.455 + 29, (y - 180) * 1.368) for x, y in p]; im = Image.new("RGB", (W, H), "#86bcd2"); d = ImageDraw.Draw(im)
        strokes(d, rng, (-60, -40, W, H), ["#93c4d7", "#7db4cb", "#a3ccda", "#8abfd3"], 150, 120); strokes(d, rng, (600, -20, W + 40, H), ["#a9bfc8", "#a3b8c2", "#b4c3c6"], 60, 110)
        strokes(d, rng, (0, 0, 640, H * .9), ["#c4dfe6"], 18, 70); im.paste(im.filter(ImageFilter.GaussianBlur(2.5)))
        d.polygon(curve(T((948, 700), (962, 520), (948, 400), (958, 330), (992, 298), (1030, 322), (1046, 392), (1022, 420), (1030, 480), (1046, 590), (1050, 700))), fill="#23232d")
        d.polygon(curve(T((950, 372), (956, 322), (990, 296), (1026, 316), (1044, 384), (1014, 404), (1000, 384), (972, 392))), fill="#157f55")
        d.polygon(curve(T((948, 214), (972, 208), (986, 236), (984, 274), (966, 304), (948, 300), (936, 262))), fill=skin); d.polygon(curve(T((938, 222), (956, 204), (982, 212), (994, 240), (988, 268), (980, 244), (962, 232))), fill=hair)
        d.polygon(curve(T((768, 610), (800, 530), (850, 448), (896, 404), (930, 420), (962, 476), (984, 560), (992, 720), (752, 720))), fill="#2f63bd")
        [d.line(curve(T(*q), 8, False), fill=c, width=int(w * .73)) for q, c, w in ((((880, 430), (850, 520), (806, 610), (790, 690)), "#6f9be0", 15),
                (((912, 440), (900, 540), (870, 640), (866, 700)), "#5a89d6", 12), (((936, 450), (948, 540), (950, 690)), "#1f4c9c", 14), (((830, 500), (880, 560), (930, 540)), "#7fa8e6", 9))]
        d.polygon(curve(T((862, 318), (880, 300), (900, 330), (908, 392), (892, 412), (872, 402), (858, 372))), fill=skin); d.polygon(curve(T((866, 322), (884, 290), (914, 288), (934, 316), (930, 356), (914, 388), (900, 382), (892, 342))), fill=hair)
        d.line(curve(T((1024, 392), (1016, 446), (990, 452), (950, 412), (922, 374)), 8, False), fill=skin, width=39, joint="curve"); d.ellipse([*T((906, 352))[0], *T((938, 390))[0]], fill=skin); return painted(im, 2)
    if kind == "woman":
        W, H = 420, 750; T = lambda *p: [((x - 1272) * 2.06 + 15, (y - 180) * 1.425) for x, y in p]; im = Image.new("RGB", (W, H), "#e9bd6a"); d = ImageDraw.Draw(im)
        strokes(d, rng, (-40, -40, W, H), ["#ecc47a", "#e5b45e", "#edcb88", "#e8b965"], 90, 120); im.paste(im.filter(ImageFilter.GaussianBlur(2.5)))
        d.polygon(curve(T((1336, 660), (1332, 520), (1352, 478), (1384, 462), (1420, 470), (1456, 452), (1474, 520), (1474, 700))), fill="#1f6f4b")
        d.polygon(curve(T((1368, 440), (1410, 440), (1408, 490), (1388, 520), (1368, 488))), fill=skin); d.polygon(T((1358, 470), (1386, 520), (1372, 530), (1346, 486)), fill="#175a3c")
        d.polygon(T((1412, 466), (1388, 520), (1400, 530), (1428, 480)), fill="#175a3c")
        d.ellipse([*T((1366, 252))[0], *T((1412, 304))[0]], fill=hair); d.polygon(curve(T((1340, 366), (1346, 304), (1388, 282), (1430, 306), (1436, 368), (1424, 400), (1350, 400))), fill=hair)
        d.polygon(curve(T((1350, 378), (1388, 352), (1424, 378), (1422, 428), (1396, 464), (1374, 462), (1352, 424))), fill=skin)
        d.line(curve(T((1342, 350), (1388, 322), (1434, 350)), 8, False), fill="#3f6fb8", width=25)
        d.polygon(curve(T((1276, 530), (1330, 518), (1382, 526), (1384, 600), (1366, 640), (1290, 630))), fill="#e0c872")
        d.line(curve(T((1300, 560), (1350, 556), (1372, 600)), 6, False), fill="#c9ab52", width=8); d.line(curve(T((1300, 640), (1330, 662), (1372, 650)), 6, False), fill=skin, width=30)
        d.rectangle([*T((1420, 536))[0], *T((1448, 598))[0]], fill="#cfd6cf"); d.polygon(T((1300, 700), (1380, 690), (1380, 900), (1300, 900)), fill="#a8343a")
        d.polygon(T((1384, 690), (1474, 700), (1474, 900), (1384, 900)), fill="#d99f3a"); return painted(im, 3)
    # market people on the corner of the shop front
    W, H = 1000, 1060; im = Image.new("RGB", (W, H), "#5f6f9c"); d = ImageDraw.Draw(im); strokes(d, rng, (-40, -40, W, H), ["#6d7ca8", "#54628c", "#7a6f8c", "#8a7a70", "#6a5f7c"], 170, 170)
    for q, c in (((60, 60, 420, 300), "#4a5f9a"), ((470, 40, 940, 190), "#d5cfc6"), ((500, 210, 930, 330), "#7f8fb4")): d.rectangle(q, fill=c, outline="#33384c", width=9)
    strokes(d, rng, (90, 90, 360, 260), ["#8fa0cc", "#c9d0e0"], 26, 60, (-.2, .2)); strokes(d, rng, (500, 60, 880, 170), ["#7d87a8", "#b04a48"], 18, 80, (-.15, .15))
    def person(x, y, s, shirt, hat=None, arm=1, sk="#a8764e"):
        """Bust with one arm forward; x, y = chin, s = height of the head."""
        d.polygon(curve([(x - s * .95, y + s * 2.6), (x - s * .92, y + s * .75), (x - s * .45, y + s * .22), (x + s * .45, y + s * .22), (x + s * .92, y + s * .75), (x + s * .95, y + s * 2.6)]), fill=shirt)
        d.line(curve([(x, y + s * .3), (x + arm * s * .25, y + s * 1.2), (x + arm * s * .2, y + s * 2.2)], 6, False), fill=tuple(int(v * .72) for v in Image.new("RGB", (1, 1), shirt).getpixel((0, 0))), width=int(s * .12))
        d.polygon(curve([(x - s * .36, y - s * .62), (x, y - s * .95), (x + s * .36, y - s * .62), (x + s * .30, y - s * .12), (x, y + s * .08), (x - s * .30, y - s * .12)]), fill=sk)
        d.line(curve([(x + arm * s * .75, y + s * .7), (x + arm * s * 1.0, y + s * 1.5), (x + arm * s * .3, y + s * 1.75)], 6, False), fill=sk, width=int(s * .30), joint="curve")
        if hat: d.polygon(curve([(x - s * .85, y - s * .55), (x - s * .3, y - s * 1.15), (x + s * .3, y - s * 1.15), (x + s * .85, y - s * .55)]), fill=hat)
        else: d.polygon(curve([(x - s * .42, y - s * .45), (x - s * .34, y - s * .98), (x + s * .1, y - s * 1.12), (x + s * .42, y - s * .85), (x + s * .40, y - s * .45), (x + s * .1, y - s * .68)]), fill=hair)
    for q in ((430, 430, 96, "#6b4a86", None, 1), (270, 420, 92, "#e2ddd4", "#ece7da", -1), (610, 440, 100, "#d9e2e2", None, -1), (850, 520, 104, "#2d8a8c", None, -1),
            (130, 540, 118, "#c9b58c", "#5b4a3c", 1), (480, 640, 96, "#a5673c", None, 1), (690, 700, 92, "#c98a3a", "#d9c28c", 1), (170, 800, 120, "#bfb39a", None, 1),
            (420, 860, 104, "#35708f", None, -1), (640, 900, 100, "#a33f42", "#e7d9b8", 1), (880, 880, 112, "#d8a24a", None, -1)):
        person(*q)
    for x, y, r, c in ((300, 1000, 120, "#c79a55"), (560, 1020, 110, "#8a5f38"), (780, 1010, 120, "#b9884a")):
        d.pieslice([x - r, y - r * .7, x + r, y + r * .7], 0, 180, fill=c, outline="#4a3524", width=6)
        for _ in range(16): u, v = x + rng.uniform(-.8, .8) * r, y - rng.uniform(0, .35) * r; d.ellipse([u - 20, v - 17, u + 20, v + 17], fill=["#d8a03a", "#b5402f", "#7f9a3f", "#e0c060"][rng.integers(4)])
    return painted(im.resize((760, 806), Image.LANCZOS), 4, 5)


_MADE = []


def pictures():
    if _MADE: return
    _MADE.append(1)
    for n, im in (("unlad_logo", tree_logo()), ("box_haircuts", lightbox("haircuts")), ("box_goodwill", lightbox("goodwill")), ("box_officially", lightbox("officially")),
            ("box_embrace", lightbox("embrace")), ("stall_rent", rent()), ("bbq_banner", bbq()), ("bbq_front", bbq_front()), *((f"mural_{k}", mural(k)) for k in ("pattern", "pattern2", "barber", "woman", "work"))):
        look.define(n, "image", image=picture(n, im), roughness=0.55)


# ------------------------------------------------------------------ building
EAVE, HIGH = 3.45, 3.95            # outer eave, and the roof edge at the court


def bx(F, mat, u0, u1, v0, v1, d0, d1, skip="", top=None):
    """Box on a facade. `skip` names faces as seen from the front: f front, b back, l left, r right, y underneath, Y on top."""
    t = dict(zip("fblr", {(0, 1): "ZzxX", (0, -1): "zZXx", (1, 0): "XxZz", (-1, 0): "xXzZ"}[F.n])); F.box(mat, u0, u1, v0, v1, d0, d1, "".join(t.get(c, c) for c in skip), top)


def shopfront(K, F, u0, u1, H=2.3, door=None, d=-0.10, posters=()):
    """Glazed front between two piers: frames, frosted lower band, optional pair of doors from door[0] to door[1]."""
    F.quad("unlad_glass", u0, u1, 0, H, d); n = max(1, round((u1 - u0) / 1.15)); g, F.k.group = F.k.group, "unlad_d"; us = [u0 + (u1 - u0) * i / n for i in range(n + 1)]
    for u in us: bx(F, "alu", max(u0, u - 0.03), min(u1, u + 0.03), 0, H, d, d + 0.06, "b")
    for v in (0.0, H - 0.07): bx(F, "alu", u0, u1, v, v + 0.07, d, d + 0.055, "b")
    for a, b in zip(us, us[1:]):
        if door and a < door[1] - 0.1 and b > door[0] + 0.1: bx(F, "alu", a + 0.03, b - 0.03, 2.05, 2.11, d, d + 0.05, "blr"); bx(F, "metal", b - 0.16, b - 0.13, 0.85, 1.35, d + 0.05, d + 0.08)
        else: F.quad("unlad_frost", a + 0.03, b - 0.03, 0.07, 0.92, d + 0.012)
    for u, v, w, h in posters: F.quad("unlad_white", u, u + w, v, v + h, d + 0.015)
    F.k.group = g


def glazed(K, F, u0, u1, H, doors=(), d=-0.09, posts=None, frost=0.72, frame="unlad_mullion", bar=0.055, sill=0.0, frameless=False):
    """Front of a shop with a room behind it: panes that can be seen through, frames, a frosted band, and gaps for the open doors [(a, b)]."""
    g, K.group = K.group, "unlad_d"; cuts = sorted({u0, u1, *[u for q in doors for u in q], *(posts or ())}); gap = lambda a, b: any(p - 0.01 <= a and b <= q + 0.01 for p, q in doors)
    for a, b in zip(cuts, cuts[1:]):
        if gap(a, b): bx(F, frame, a, b, H - bar, H, d - 0.03, d + 0.03) if not frameless else None; continue
        for v, w in ((sill, sill + bar), (H - bar, H)): bx(F, frame, a, b, v, w, d - 0.03, d + 0.03)
        K.group = "unlad"; bx(F, "unlad_pane", a, b, sill + bar, H - bar, d - 0.004, d + 0.004, "lryY"); K.group = "unlad_d"
        if frost > sill:
            for q, n in ((d + 0.006, 1), (d - 0.006, -1)): K.poly("unlad_frost", [F.p(a, sill + bar, q), F.p(b, sill + bar, q), F.p(b, frost, q), F.p(a, frost, q)], (F.n[0] * n, 0, F.n[1] * n))
    for u in cuts:
        if frameless and any(abs(u - v) < 0.01 for q in doors for v in q) and u not in (u0, u1): continue
        bx(F, frame, max(u0, u - bar / 2), min(u1, u + bar / 2), sill, H - bar, d - 0.035, d + 0.035, "yY")
    K.group = g


def leaf(K, F, u, side, w, H, d=-0.09, frame=None, frost=0.0, turn=90.0):
    """Door leaf hinged at u and swung into the room by `turn` degrees. `side` = +1 if the closed leaf would lie towards larger u. Frameless glass with a long steel handle, or in a frame."""
    a = math.radians(turn); du, dd = side * math.cos(a), -math.sin(a); at = lambda s, v, o=0.0: F.p(u + du * s - dd * o * side, v, d + dd * s + du * o * side); g, K.group = K.group, "unlad_d"; h = H - 0.05
    nrm = lambda o: tuple(p - q for p, q in zip(at(0, 0, o), at(0, 0, 0)))
    for o in (0.005, -0.005): K.poly("unlad_pane", [at(0.01, 0.02, o), at(w, 0.02, o), at(w, h, o), at(0.01, h, o)], nrm(o))
    if frost:
        for o in (0.007, -0.007): K.poly("unlad_frost", [at(0.02, 0.10, o), at(w - 0.02, 0.10, o), at(w - 0.02, frost, o), at(0.02, frost, o)], nrm(o))
    if frame:
        for s0, s1, v0, v1 in ((0.0, 0.07, 0.01, h), (w - 0.07, w, 0.01, h), (0.07, w - 0.07, 0.01, 0.10), (0.07, w - 0.07, h - 0.07, h)): plate(K, frame, at, s0, s1, v0, v1, 0.02)
        for o in (0.045, -0.045): K.tube("unlad_steel", at(w - 0.05, 0.92, o), at(w - 0.05, 1.32, o), 0.011, 6); [K.tube("unlad_steel", at(w - 0.05, v, 0), at(w - 0.05, v, o), 0.008, 4) for v in (0.98, 1.26)]
    else:                       # patch fittings at the hinge, H-shaped handle through the glass
        for v0, v1 in ((0.0, 0.07), (h - 0.07, h)): plate(K, "unlad_steel", at, 0.0, 0.15, v0, v1, 0.016)
        for o in (0.05, -0.05): K.tube("unlad_steel", at(w - 0.09, 0.55, o), at(w - 0.09, 1.50, o), 0.014, 8)
        for v in (0.72, 1.33): K.tube("unlad_steel", at(w - 0.09, v, -0.05), at(w - 0.09, v, 0.05), 0.009, 5)
    p, q = at(0, 0), at(w, 0); block(K, [(p[0], p[2]), (q[0], q[2])], p[1], p[1] + 2.0, 0.05); K.group = g


def plate(K, mat, at, s0, s1, v0, v1, t):
    """Flat bar on a door leaf; at(s, v, o) gives points of the leaf."""
    P_ = {(i, j, k): at((s0, s1)[i], (v0, v1)[j], (-t, t)[k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)}; c = np.mean(list(P_.values()), 0)
    for q in (((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)), ((0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)), ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))):
        K.poly(mat, [P_[i] for i in q], np.mean([P_[i] for i in q], 0) - c)


def fascia(K, pts, y, h=0.46):
    """Blue eave with three horizontal ribs along (x, z) points, outside to the right of their direction."""
    side = lambda d: LineString(pts).buffer(d, single_sided=True, join_style=2, cap_style=2)       # above zero = outwards
    K.prism("unlad_blue", side(-0.09), y, y + h)
    for j in range(3): K.prism("unlad_blue", side(0.030 if j % 2 == 0 else 0.010), y + h * j / 3 + 0.012, y + h * (j + 1) / 3 - 0.012, bottom=True)


def signbox(K, F, u, v, image, w=2.55, h=0.79, d=0.16):
    """Light box in a blue case; u is its middle, v its lower edge."""
    a, b, t = u - w / 2, u + w / 2, 0.028; bx(F, "unlad_case", a, b, v, v + h, 0, d, "bf"); F.quad(image, a + t, b - t, v + t, v + h - t, d - 0.006, UV)
    for q in ((a, b, v, v + t), (a, b, v + h - t, v + h), (a, a + t, v + t, v + h - t), (b - t, b, v + t, v + h - t)): bx(F, "unlad_case", *q, d - 0.01, d + 0.004, "b")


def open_wing(K, facing, origin, L, depth, y, step=2.8, posts=None):
    """Side of the court: an open shed on cream posts, light steel trusses under dark sheets, tubes on thin rods, as in the picture of October 2025. Step and height of the posts are measured in it. u runs along the court's edge; `posts` gives their places where stalls stand between them."""
    F = Face(K, (origin[0], y, origin[1]), facing); U_ = posts or [L * i / max(1, round(L / step)) for i in range(max(1, round(L / step)) + 1)]; n = len(U_) - 1; low = lambda d: HIGH + (EAVE - HIGH) * d / (depth + 0.35) - 0.09; K.group = "unlad_d"; s_ = 0.62
    for i in range(n + 1):
        u = min(max(U_[i], 0.12), L - 0.12); bx(F, "unlad_wall", u - 0.09, u + 0.09, -0.3, low(s_), -s_ - 0.09, -s_ + 0.09, "yY"); c = F.p(u, 0, -s_); col(K, c[0] - 0.12, c[0] + 0.12, y, y + 2.2, c[2] - 0.12, c[2] + 0.12)
        beam(K, "unlad_wall", F.p(u, 3.12, -s_ + 0.05), F.p(u, 3.80, 0.02), 0.09, 0.09); beam(K, "hall_steel", F.p(u, low(0.05), -0.05), F.p(u, low(depth), -depth), 0.05, 0.06); beam(K, "hall_steel", F.p(u, 3.20, -s_), F.p(u, 3.20, -depth), 0.05, 0.05); q = np.linspace(s_ + 0.1, depth - 0.1, 7)
        for k, (a, b) in enumerate(zip(q, q[1:])): beam(K, "hall_steel", F.p(u, 3.2 if k % 2 else low(a) - 0.02, -a), F.p(u, low(b) - 0.02 if k % 2 else 3.2, -b), 0.022, 0.022)
    for d in np.linspace(0.5, depth - 0.3, 6): beam(K, "hall_steel", F.p(0, low(d) + 0.035, -d), F.p(L, low(d) + 0.035, -d), 0.05, 0.07)
    for i in range(n):
        u = (U_[i] + U_[i + 1]) / 2; d = depth * 0.42; a, b = F.p(u - 0.6, 2.55, -d), F.p(u + 0.6, 2.55, -d); beam(K, "unlad_white", a, b, 0.09, 0.05, True); beam(K, "hall_tube", (a[0], a[1] - 0.04, a[2]), (b[0], b[1] - 0.04, b[2]), 0.035, 0.03)
        for t in (-0.45, 0.45): p = F.p(u + t, 0, -d); K.tube("iron_black", (p[0], y + 2.57, p[2]), (p[0], y + low(d), p[2]), 0.004, 3)
    K.group = "unlad"


def building(K, y):
    """Three wings round the court, all roofs falling outwards, and the link to the front building."""
    K.group = "unlad"; x0, z0, x1 = U["west"][0], U["west"][1], U["west"][2]; e0, e1 = U["east"][0], U["east"][2]; zn = U["north"][3]; e, h = y + EAVE, y + HIGH
    ze, zw = 149.8, 157.4; sw = (-109.6, 166.0); se = (e1, 139.0)       # both side wings are cut off along the plot boundary
    slope(K, "unlad_roof", [(x0 - 0.35, e, z0 - 0.35), (x0 - 0.35, e, 159.3), (x1, h, zw), (x1, h, zn)])
    slope(K, "unlad_roof", [(e1 + 0.35, e, z0 - 0.35), (x0 - 0.35, e, z0 - 0.35), (x1, h, zn), (e0, h, zn)])
    slope(K, "unlad_roof", [(e1 + 0.35, e, se[1] + 0.1), (e1 + 0.35, e, z0 - 0.35), (e0, h, zn), (e0, h, ze)])
    slope(K, "unlad_roof", [(x0 - 0.35, e, 159.3), (sw[0], e + 0.05, sw[1]), (x1, h, zw)])
    # outer walls, eaves, gable ends
    out = [(e0, ze), se, (e1, z0), (x0, z0), (x0, 160.0)]; wall(K, "unlad_wall", out, y, e - 0.02, 0.2); rim = [(e0 - 0.05, ze + 0.1), (e1 + 0.35, se[1] + 0.1), (e1 + 0.35, z0 - 0.35), (x0 - 0.35, z0 - 0.35), (x0 - 0.35, 159.9)]
    for p, q in zip(rim, rim[1:]): beam(K, "unlad_blue", (p[0], e - 0.07, p[1]), (q[0], e - 0.07, q[1]), 0.06, 0.18)
    K.poly("unlad_wall", [(e0, e - 0.02, ze + 0.1), (e1 + 0.1, e - 0.02, se[1] + 0.1), (e0, h, ze + 0.1)], (0.6, 0, 0.8)); wall(K, "unlad_wall", [(x1, zw), (XR + 0.12, ZS + 0.02)], y, e - 0.05, 0.2)
    K.poly("unlad_wall", [(x1 + 0.09, e - 0.05, zw + 0.05), (sw[0] + 0.09, e - 0.05, sw[1] + 0.05), (x1 + 0.09, h, zw + 0.05)], (0.8, 0, 0.5))
    beam(K, "unlad_blue", (x1 + 0.12, e - 0.07, zw + 0.1), (sw[0] + 0.12, e - 0.07, sw[1] + 0.1), 0.06, 0.18); block(K, out, y, y + 3.4, 0.3); block(K, [(x1, zw), (XR, ZS)], y, y + 3.4, 0.3)
    # concrete floor under the sheds, a hand above the ground of the plan
    for q in ([(x0, z0), (x1, z0), (x1, zw), (-106.1, 160.1), (x0, 160.1)], [(x1, z0), (e0, z0), (e0, zn), (x1, zn)], [(e0, z0), (e1, z0), (e1, se[1]), (e0, ze)]): K.poly("hall_floor", [(a, y + 0.015, c) for a, c in q], (0, 1, 0))
    # court fronts
    open_wing(K, "X", (x1, zw), zw - zn, x1 - x0, y); open_wing(K, "Z", (x1, zn), e0 - x1, zn - z0, y, posts=[0.0] + [x - x1 for x in (-101.69, -98.93, -96.03)] + [e0 - x1]); open_wing(K, "x", (e0, zn), ze - zn, e1 - e0, y, posts=[z - zn for z in (117.5, 119.42, 122.85, 124.86, 129.75, 132.35, 135.75, 138.7, 141.6, 144.5, 147.2, ze)]); g = 0.05
    for q in ([(x0 - 0.35, e, z0 - 0.35), (x0 - 0.35, e, 159.3), (x1, h, zw), (x1, h, zn)], [(e1 + 0.35, e, z0 - 0.35), (x0 - 0.35, e, z0 - 0.35), (x1, h, zn), (e0, h, zn)], [(e1 + 0.35, e, se[1] + 0.1), (e1 + 0.35, e, z0 - 0.35), (e0, h, zn), (e0, h, ze)], [(x0 - 0.35, e, 159.3), (sw[0], e + 0.05, sw[1]), (x1, h, zw)]): K.poly("hall_under", [(a, b - g, c) for a, b, c in q], (0, -1, 0))
    wall(K, "unlad_wall", [(x0, 160.15), (-106.1, 160.15)], y, h - 0.4, 0.14); block(K, [(x0, 160.15), (-106.1, 160.15)], y, y + 3, 0.2)
    fascia(K, [(e0 - 0.02, ze), (e0 - 0.02, zn + 0.02), (x1 + 0.02, zn + 0.02), (x1 + 0.02, zw)][::-1], h - 0.44, 0.44)
    link(K, y); front(K, y)


# Shops along the yard, solved from three photographs of the opening: west end, painted corner, east end, back wall, shop front, front of the western part
XL, XM, XR, ZN, ZS, ZW = -140.7, -128.86, -109.0, 160.3, 164.6, 167.0
BBQ = (-123.0, 184.2, -11.5)                                             # barbecue tent: south-east corner and turn, from g1.jpg
SIGN = (-127.65, -110.05)                                                # ends of the sign band
FLOOR, GLASS, TOP = 0.17, 2.46, 3.90                                     # shop floor above the yard; upper edge of the glass and of the wall above the floor
EDGE, RISE = (3.83, 4.40), 1.18                                          # lower and upper edge of the blue eave above the yard; how much the roof gains from the back wall to the edge of the western part
# glass front of each shop and the opening of its door, as u = x + 128
UNITS = dict(officially=(-0.26, 8.53, 2.95, 4.65), goodwill=(8.71, 14.73, 8.77, 10.37), haircuts=(14.95, 18.55, 15.00, 16.84))
CAFE = dict(floor=0.12, top=2.42, door=(5.13, 6.93), panes=((3.35, 5.08), (6.98, 8.71)), z=(171.2, 181.25), x=-147.05)      # Embrace Cafe: along the east wall from its south end; extent of its room


def link(K, y):
    """Shops along the yard. The roof falls to the back, like that of the open hall which stood here in 2021 and whose posts and sheets were kept."""
    K.group = "unlad"; e = y + EAVE; zb = ZN - 0.4; zf = 165.95; zw = ZW + 0.55; h = lambda z: e + (y + EDGE[1] - e) * (z - zb) / (zf - zb); f = y + FLOOR; xm = XM + 0.55; x0, x1 = -110.9, XR + 0.55
    slope(K, "unlad_roof", [(XL, e, zb), (xm, e, zb), (xm, h(zw), zw), (XL, h(zw), zw)]); slope(K, "unlad_roof", [(xm, e, zb), (x0, e, zb), (x1, h(zf), zf), (xm, h(zf), zf)])
    xe = lambda z: x0 + (x1 - x0) * (z - zb) / (zf - zb)                 # the east end follows the corner of the court building
    for z0, z1, v in ((zb, ZS, e - 0.02), (ZS, zf, y + EDGE[0])): K.poly("unlad_wall", [(xe(z0), v, z0), (xe(z1), v, z1), (xe(z1), h(z1), z1), (xe(z0), max(v, h(z0)), z0)], (0.9, 0, -0.4))
    K.poly("unlad_wall", [(XL + 0.012, e, zb), (XL + 0.012, y + 2.9, zb), (XL + 0.012, y + 2.9, zw - 0.09), (XL + 0.012, h(zw), zw - 0.09)], (-1, 0, 0))
    wall(K, "unlad_wall", [(XL, ZN), (-110.4, ZN)], y, h(ZN) - 0.05, 0.2); beam(K, "unlad_blue", (XL, e - 0.07, zb), (-110.4, e - 0.07, zb), 0.06, 0.18); block(K, [(XL, 161.3), (XL, ZN), (-110.4, ZN)], y, y + 3.4, 0.3)
    wall(K, "unlad_wall", [(XL + 0.11, ZN + 0.1), (XL + 0.11, 161.3)], y, e - 0.02, 0.2)          # closes the slot towards the front building
    # raised floor with the striped kerb
    K.poly("unlad_floor", [(XM, f, ZS - 0.1), (XR + 0.5, f, ZS - 0.1), (XR + 0.5, f, 166.1), (XM, f, 166.1)], (0, 1, 0))
    K.poly("unlad_floor", [(XL, f, ZW - 0.1), (XM + 0.3, f, ZW - 0.1), (XM + 0.3, f, 168.3), (XL, f, 168.3)], (0, 1, 0)); col(K, XM, XR + 0.5, y - 0.3, f, ZN, 166.1); col(K, XL, XM + 0.3, y - 0.3, f, ZW, 168.3)
    def kerb(a, b, z):
        """Leaning stripes, 20 cm each, on the front of the kerb."""
        n = round((b - a) / 0.2); at = lambda i, o: min(b, max(a, a + (b - a) * i / n + o)); K.group = "unlad"
        for i in range(-1, n + 1): q = [(at(i, 0), f - 0.17), (at(i + 1, 0), f - 0.17), (at(i + 1, 0.07), f), (at(i, 0.07), f)]; K.poly("yellow" if i % 2 else "black", [(u, v, z) for u, v in q], (0, 0, 1)) if q[1][0] - q[0][0] > 0.01 or q[2][0] - q[3][0] > 0.01 else None
    kerb(XM + 0.3, XR + 0.5, 166.1); kerb(XL, XM + 0.3, 168.3); K.poly("unlad_kerb", [(XM + 0.3, y, 166.1), (XM + 0.3, y, 168.3), (XM + 0.3, f, 168.3), (XM + 0.3, f, 166.1)], (1, 0, 0))
    K.poly("unlad_kerb", [(XR + 0.5, y, ZS), (XR + 0.5, y, 166.1), (XR + 0.5, f, 166.1), (XR + 0.5, f, ZS)], (1, 0, 0))
    # shop fronts: panes with rooms behind them, wall with light boxes above
    F = Face(K, (-128.0, f, ZS), "Z"); L, R = XM + 128, XR + 128; F.quad("unlad_wall", L, R, GLASS, TOP); K.poly("unlad_soffit", [F.p(L, GLASS, -0.16), F.p(R, GLASS, -0.16), F.p(R, GLASS, 0), F.p(L, GLASS, 0)], (0, -1, 0))
    for a, b, m in ((L, -0.26, "unlad_wall"), (8.53, 8.71, "unlad_pier"), (14.73, 14.95, "unlad_wall"), (18.55, R, "unlad_wall")): bx(F, m, a, b, 0, GLASS, -0.16, 0.0, "yYb")
    for (k, (a, b, p, q)), posts in zip(UNITS.items(), ((1.35, 5.95, 7.25), (11.62, 13.2), ())): glazed(K, F, a, b, GLASS, [(p, q)], posts=posts, frost=0.84 if k == "haircuts" else 0.72)
    for k, w in (("officially", 0.83), ("goodwill", 0.78)): p, q = UNITS[k][2:]; leaf(K, F, p + 0.03, 1, w, GLASS, frame="unlad_mullion"); leaf(K, F, q - 0.03, -1, w, GLASS, frame="unlad_mullion")
    p, q = UNITS["haircuts"][2:]; leaf(K, F, p + 0.04, 1, 0.88, GLASS, frost=0.84); leaf(K, F, q - 0.04, -1, 0.88, GLASS, frost=0.84)
    # western part: its shops have never been photographed from near by, their glass stays dark
    G = Face(K, (XL, f, ZW), "Z"); LG = XM - XL; G.quad("unlad_wall", 0, LG, GLASS, TOP + 0.24); bx(G, "unlad_wall", LG - 0.36, LG, 0, GLASS, -0.1, 0, "yYbr")
    for a, b, dr in ((0.0, 3.6, (0.3, 1.5)), (3.6, 7.4, (3.8, 5.0)), (7.4, LG - 0.36, (9.6, 10.8))): bx(G, "unlad_wall", a, a + 0.14, 0, GLASS, -0.12, 0, "yYb"); shopfront(K, G, a + 0.14, b, GLASS, dr)
    M = Face(K, (XM, f, ZW), "X"); M.quad("mural_work", 0, ZW - ZS, 0.0, TOP, 0.0, [(0.14, 0), (0.80, 0), (0.80, 1), (0.14, 1)]); M.poly("unlad_wall", [(0, TOP), (ZW - ZS, TOP), (0, TOP + 0.28)])
    # underside of the eave, struts, lamps
    K.poly("unlad_under", [(XM, h(ZS) - 0.10, ZS), (xe(ZS), h(ZS) - 0.10, ZS), (x1 - 0.1, h(zf) - 0.10, zf - 0.06), (XM, h(zf) - 0.10, zf - 0.06)], (0, -1, 0)); K.poly("unlad_under", [(XL, h(ZW) - 0.10, ZW), (xm - 0.05, h(ZW) - 0.10, ZW), (xm - 0.05, h(zw) - 0.10, zw - 0.06), (XL, h(zw) - 0.10, zw - 0.06)], (0, -1, 0))
    K.poly("unlad_under", [(XM, h(zf) - 0.10, zf - 0.06), (xm - 0.05, h(zf) - 0.10, zf - 0.06), (xm - 0.05, h(ZW) - 0.10, ZW), (XM, h(ZW) - 0.10, ZW)], (0, -1, 0)); K.group = "unlad_d"
    for i in range(6): u = 1.95 + i * 3.24; beam(K, "unlad_back", F.p(u - 0.16, TOP - 0.18, 0.0), F.p(u + 0.10, TOP - 0.05, 1.22), 0.05, 0.09)
    for i in range(6):
        c = F.p(0.75 + i * 3.12, 0, 0.62); v = h(c[2]) - 0.11; K.cyl("unlad_mullion", (c[0], c[2]), 0.075, v - 0.19, v, 12, caps=False); K.poly("bulb", [(c[0] + 0.07 * math.cos(q), v - 0.186, c[2] + 0.07 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 10, False)], (0, -1, 0))
    # light boxes, the ledge above the glass, the grey field and the three pale marks of an older sign beside the Goodwill box
    for u, img in ((3.965, "box_officially"), (11.62, "box_goodwill"), (16.49, "box_haircuts")): signbox(K, F, u, GLASS + 0.04, img)
    signbox(K, G, -132.28 - XL, GLASS + 0.04, "unlad_white"); bx(F, "unlad_mullion", L, R, GLASS - 0.01, GLASS + 0.045, 0, 0.05, "b"); F.quad("unlad_band", 6.9, 10.22, GLASS + 0.05, 3.08, 0.004)
    for u, r in ((13.12, 0.15), (13.52, 0.19), (14.02, 0.20)): F.poly("unlad_stain", [(u + r * math.cos(q), 3.18 + r * 0.86 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 16, False)], 0.004)
    # blue eave and the sign band above it
    K.group = "unlad"; w0 = h(zw) - 0.57 - y; fascia(K, [(XL, zw), (xm, zw), (xm, zf)], y + w0, 0.57); fascia(K, [(xm, zf), (x1, zf), (x1, ZS)], y + EDGE[0], 0.57)
    s0, s1 = SIGN; b0 = y + EDGE[1] + 0.02; b1 = b0 + 1.64; K.box("unlad_sign", s0, s1, b0, b1, zf - 0.10, zf + 0.06, "z")
    K.poly("unlad_back", [(s0, b0, zf - 0.10), (s1, b0, zf - 0.10), (s1, b1, zf - 0.10), (s0, b1, zf - 0.10)], (0, 0, -1)); K.group = "unlad_d"; t0, t1 = -125.70, -110.40
    with K.transform(lambda x, yy, z: (x + (t0 + t1) / 2, yy + b0 + 0.30 + 0.555, z + zf + 0.06)): flared(K, "UNLAD TRADE CENTER", t1 - t0, 1.11, 0.10, "unlad_white", "unlad_white")
    disc(K, "unlad_logo", "unlad_white", (s0 + 1.0, (b0 + b1) / 2, zf + 0.06), 0.60, 0.06, 28)
    for i in range(8): x = s0 + 0.6 + i * (s1 - s0 - 1.2) / 7; beam(K, "unlad_back", (x, b1 - 0.15, zf - 0.10), (x, h(zf - 1.25) + 0.02, zf - 1.25), 0.05, 0.05)
    # walls for people: the doors stay free
    X = lambda u: -128 + u; o, g, c = (UNITS[k] for k in ("officially", "goodwill", "haircuts")); block(K, [(XL, ZW), (XM, ZW), (XM, ZS), (X(o[2]), ZS)], y, y + 3.4, 0.2)
    for a, b in ((o[3], g[2]), (g[3], c[2]), (c[3], XR + 128.6)): block(K, [(X(a), ZS), (X(b), ZS)], y, y + 3.4, 0.2)


def front(K, y):
    """Front building with Embrace Cafe: hip roof as on the satellite view, the cafe's front as in the video of November 2021, eave and corner as in that of December. The avenue side is an estimate."""
    K.group = "unlad"; x0, z0, x1, z1 = U["front"]; e = y + EAVE; H = 3.08; o = 0.75; r = e + 1.15; xr, za, zb = -146.3, z0 + 6.6, z1 - 6.3
    c = [(x0 - 0.2, e, z0 - 0.4), (x1 + o, e, z0 - 0.4), (x1 + o, e, z1 + o), (x0 - 0.2, e, z1 + o)]; p, q = (xr, r, za), (xr, r, zb)
    for f in ([c[0], c[1], p], [c[1], c[2], q, p], [c[2], c[3], q], [c[3], c[0], p, q]): slope(K, "unlad_roof", f)
    S, E, N, W = Face(K, (x0, y, z1), "Z"), Face(K, (x1, y, z1), "X"), Face(K, (x1, y, z0), "z"), Face(K, (x0, y, z0), "x"); w, d = x1 - x0, z1 - z0
    N.quad("unlad_wall", 0, w, 0, H + 0.3); W.quad("unlad_wall", 0, d, 0, H + 0.3); f, T = CAFE["floor"], CAFE["floor"] + CAFE["top"]; (d0, d1), panes = CAFE["door"], CAFE["panes"]
    wall_with_openings(K, E, "unlad_wall", 0, d, 0, H, [(d0, d1, 0.0, T), *((a, b, f + 0.75, T) for a, b in panes)], 0.14); sw = ((1.1, 2.83), (5.3, 7.03), (8.6, 10.33)); wall_with_openings(K, S, "unlad_wall", 0, w, 0, H, [(a, b, f + 0.75, T) for a, b in sw], 0.14)
    A = Face(K, (x1, y + f, z1), "X"); B = Face(K, (x0, y + f, z1), "Z"); glass = dict(frost=0.0, frame="unlad_brown", bar=0.09, sill=0.75)
    for a, b in panes: glazed(K, A, a, b, CAFE["top"], **glass)
    for a, b in sw:
        if x0 + a > CAFE["x"]: glazed(K, B, a, b, CAFE["top"], **glass)
        else: window(K, B, a, b, 0.75, CAFE["top"], 1, 1, "unlad_brown", "unlad_glass", 0.12, 0.09, None)
    K.group = "unlad_d"; bx(E, "unlad_kerb", d0 - 0.1, d1 + 0.1, 0, f, -0.14, 0.30, "yb"); [leaf(K, A, u, s_, 0.89, CAFE["top"], turn=t) for u, s_, t in ((d0 + 0.01, 1, 96.0), (d1 - 0.01, -1, 88.0))]
    # boxed white eave with a blue edge, wide enough to walk under
    K.group = "unlad"; X1, Z1 = x1 + o, z1 + o
    K.poly("unlad_soffit", [(x0 - 0.2, y + H, z1), (X1, y + H, z1), (X1, y + H, Z1), (x0 - 0.2, y + H, Z1)], (0, -1, 0)); K.poly("unlad_soffit", [(x1, y + H, ZW), (X1, y + H, ZW), (X1, y + H, z1), (x1, y + H, z1)], (0, -1, 0))
    for m, v, t, k in (("unlad_fascia", H, 0.30, 0.0), ("unlad_blue", H + 0.30, 0.16, 0.04)):
        K.box(m, X1 - 0.08, X1 + k, y + v, y + v + t, ZW, Z1 + k, "zy" if not k else "z"); K.box(m, x0 - 0.2, X1 - 0.08, y + v, y + v + t, Z1 - 0.08, Z1 + k, "Xy" if not k else "X"); K.box(m, x0 - 0.2 - k, x0 - 0.12, y + v, y + v + t, z0 - 0.4, Z1 - 0.08, "Zy" if not k else "Z")
    beam(K, "unlad_blue", (x0 - 0.2, e - 0.07, z0 - 0.4), (x1 + o, e - 0.07, z0 - 0.4), 0.06, 0.18); K.group = "unlad_d"; signbox(K, S, 7.0, T + 0.05, "box_embrace", 2.0, 0.43, 0.10)
    # small things on the yard side: louvre with its hood near the corner, down pipes, a flush door, a camera under the eave
    bx(E, "unlad_brown", 0.95, 1.55, 1.95, 2.45, -0.02, 0.015, "b"); [K.poly("nb_slat", [E.p(1.0, 1.99 + i * 0.09, 0.05), E.p(1.5, 1.99 + i * 0.09, 0.05), E.p(1.5, 2.07 + i * 0.09, 0.02), E.p(1.0, 2.07 + i * 0.09, 0.02)], (1, 0.3, 0)) for i in range(5)]; bx(E, "unlad_wall", 0.88, 1.62, 2.52, 2.57, 0, 0.14, "b")
    for u in (0.25, 9.55, 13.3): c = E.p(u, 0, 0.07); K.cyl("unlad_soffit", (c[0], c[2]), 0.05, y, y + H, 10, caps=False)
    bx(E, "unlad_brown", 11.0, 12.0, 0.0, 2.16, -0.02, 0.02, "yb"); bx(E, "unlad_grey", 11.06, 11.94, 0.02, 2.10, 0.0, 0.03, "yb"); c = E.p(11.86, 1.0, 0.06); K.cyl("unlad_steel", (c[0], c[2]), 0.025, c[1] - 0.025, c[1] + 0.025, 8)
    c = E.p(2.1, H - 0.10, 0.42); K.box("unlad_white", c[0] - 0.02, c[0] + 0.02, c[1], y + H, c[2] - 0.02, c[2] + 0.02, "yY"); beam(K, "unlad_white", (c[0], c[1], c[2]), (c[0] + 0.17, c[1] - 0.05, c[2] - 0.13), 0.06, 0.06, True)
    for i in range(3):
        u = 3.2 + i * 6.2; bx(W, "unlad_wall", u - 0.7, u + 0.7, 2.24, 2.32, 0, 0.12, "b"); W.quad("unlad_glass", u - 0.6, u + 0.6, 1.2, 2.2, 0.012); bx(W, "unlad_brown", u - 0.62, u + 0.62, 1.14, 1.21, 0, 0.05, "b"); bx(W, "unlad_brown", u - 0.03, u + 0.03, 1.21, 2.2, 0.01, 0.04, "b"); bx(W, "unlad_brown", u - 0.62, u + 0.62, 2.18, 2.24, 0, 0.05, "b")
    # walls for people; behind the cafe's room everything is closed
    za, zb = CAFE["z"]; col(K, x0, CAFE["x"], y, y + 4, z0, z1); col(K, CAFE["x"], x1, y, y + 4, z0, za); col(K, x0, x1, y - 0.3, y + f, z0, z1); col(K, x1, x1 + 0.30, y - 0.3, y + f, z1 - d1 - 0.1, z1 - d0 + 0.1)
    block(K, [(x0, z1 - 0.07), (x1 - 0.07, z1 - 0.07), (x1 - 0.07, z1 - d0)], y, y + 3.4, 0.14); block(K, [(x1 - 0.07, z1 - d1), (x1 - 0.07, za)], y, y + 3.4, 0.14)


def guardhouse(K, y):
    """Guard house at the way in from the avenue, after the video of December 2021: tiled hip roof on a cream box, barred window above a low wall, open door towards the yard, and the wall to the corner of the front building."""
    cx, cz, a = -139.35, 183.45, 0.95; K.group = "unlad"; h, t, o = 2.06, 0.30, 1.38
    # roof sheet in tile waves: a stepped surface per side, so that the waves show against the sky
    e, r = y + h + t, y + h + t + 0.80; C = [(cx - o, cz - o), (cx + o, cz - o), (cx + o, cz + o), (cx - o, cz + o)]
    for (ax, az), (bx_, bz) in zip(C, C[1:] + C[:1]):
        n = 26; q = [i / n for i in range(n + 1)]; w = lambda i: 0.022 * (1 if i % 2 else -1)
        for i in range(n):
            f0, f1 = q[i], q[i + 1]; p0, p1 = (ax + (bx_ - ax) * f0, e + w(i), az + (bz - az) * f0), (ax + (bx_ - ax) * f1, e + w(i + 1), az + (bz - az) * f1); m0, m1 = min(f0, 1 - f0) * 2, min(f1, 1 - f1) * 2
            nx, nz = cx - (ax + bx_) / 2, cz - (az + bz) / 2; top = lambda p_, m, k: (p_[0] + nx * m, e + (r - e) * m + w(k), p_[2] + nz * m); K.poly("guard_roof", [p0, p1, top(p1, m1, i + 1), top(p0, m0, i)] if m0 > 0.001 and m1 > 0.001 else [p0, p1, top(p1, m1, i + 1)] if m1 > 0.001 else [p0, p1, top(p0, m0, i)], (-nx * 0.5, 1, -nz * 0.5))
    for (ax, az) in C: beam(K, "guard_roof", (ax, e + 0.03, az), (cx, r + 0.03, cz), 0.13, 0.05)
    k = o - 0.10; K.box("unlad_fascia", cx - k, cx + k, y + h, y + h + t + 0.02, cz - k, cz + k, "Y"); w = 0.20
    for sx in (-1, 1):
        for sz in (-1, 1): x, z = cx + sx * (a - w / 2), cz + sz * (a - w / 2); K.box("guard_wall", x - w / 2, x + w / 2, y - 0.4, y + h, z - w / 2, z + w / 2, "yY")
    low = lambda x0, x1, z0, z1, v=1.12: (K.box("guard_wall", x0, x1, y - 0.4, y + v, z0, z1, "y"), K.box("unlad_fascia", x0 - 0.02, x1 + 0.02, y + v, y + v + 0.05, z0 - 0.02, z1 + 0.02))
    i, b = a - w, 0.10; low(cx - i, cx + i, cz + a - 0.15, cz + a - 0.05); low(cx + a - 0.15, cx + a - 0.05, cz + 0.15, cz + i); K.box("guard_wall", cx - a + 0.05, cx - a + 0.15, y - 0.4, y + h, cz - i, cz + i, "yY"); low(cx - i, cx - 0.05, cz - a + 0.05, cz - a + 0.15)
    K.poly("unlad_kerb", [(cx - a, y + 0.06, cz - a), (cx + a, y + 0.06, cz - a), (cx + a, y + 0.06, cz + a), (cx - a, y + 0.06, cz + a)], (0, 1, 0)); K.group = "unlad_d"
    for u in (-0.42, -0.14, 0.14, 0.42): K.box("guard_wall", cx + u - 0.025, cx + u + 0.025, y + 1.13, y + h, cz + a - 0.125, cz + a - 0.075, "yY")
    for u in (0.17, 0.34, 0.51): K.box("guard_wall", cx + a - 0.125, cx + a - 0.075, y + 1.13, y + h, cz + u - 0.025, cz + u + 0.025, "yY")
    for u in (-0.55, -0.30): K.box("guard_wall", cx + u - 0.025, cx + u + 0.025, y + 1.13, y + h, cz - a + 0.075, cz - a + 0.125, "yY")
    # what stands inside: meter box, desk with a log book, shelf, chair, green paper leaves on the post
    K.box("unlad_box", cx - a + 0.15, cx - a + 0.27, y + 1.45, y + 1.80, cz - 0.35, cz - 0.02); K.box("pallet_a", cx - 0.72, cx - 0.30, y + 0.72, y + 0.76, cz + 0.05, cz + 0.75); K.box("pallet_b", cx - 0.70, cx - 0.66, y, y + 0.72, cz + 0.08, cz + 0.72, "yY"); K.box("pallet_b", cx - 0.36, cx - 0.32, y, y + 0.72, cz + 0.68, cz + 0.72, "yY")
    K.box("unlad_white", cx - 0.60, cx - 0.39, y + 0.76, y + 0.785, cz + 0.22, cz + 0.52, "y"); K.box("cooler_blue", cx - 0.68, cx - 0.42, y + 0.06, y + 0.62, cz - 0.70, cz - 0.42); chair(K, cx + 0.12, cz + 0.42, 90, y + 0.06, "mono_white")
    for j, (u, v) in enumerate(((0.03, 1.62), (0.05, 1.42), (0.02, 1.24))): c = (cx + a - w + 0.0 - 0.004, y + v, cz - a + 0.02 + u + 0.05); K.poly("guard_leaf", [(cx + a + 0.004, c[1] + 0.09 * math.sin(q), c[2] + 0.055 * math.cos(q) * (1 + 0.4 * math.sin(q))) for q in np.linspace(0, 2 * math.pi, 8, False)], (1, 0, 0))
    for p, q in (((cx - a, cz - a), (cx - a, cz + a)), ((cx - a, cz + a), (cx + a, cz + a)), ((cx + a, cz + a), (cx + a, cz + 0.15)), ((cx - a, cz - a), (cx, cz - a))): block(K, [p, q], y, y + 2.0, 0.2)
    col(K, cx + a - 0.2, cx + a, y, y + 2, cz - a, cz - a + 0.2)
    # wall to the corner of the front building, with two lanterns on its top
    K.group = "unlad"; q = [(U["front"][2] - 0.05, U["front"][3]), (U["front"][2] - 0.05, 185.35)]; wall(K, "guard_wall", q, y - 0.5, y + 1.86, 0.15); K.group = "unlad_d"
    for z in (182.35, 182.72): K.box("guard_lamp", q[0][0] - 0.09, q[0][0] + 0.09, y + 1.89, y + 2.06, z - 0.12, z + 0.12, "yY"); K.box("nb_frame", q[0][0] - 0.11, q[0][0] + 0.11, y + 2.06, y + 2.09, z - 0.14, z + 0.14); K.box("nb_frame", q[0][0] - 0.10, q[0][0] + 0.10, y + 1.86, y + 1.89, z - 0.13, z + 0.13, "y")
    block(K, q, y, y + 2.2, 0.2)


# ------------------------------------------------------------------ tents
# A tarpaulin lets light through. The browser needs a second face below because it hides back faces; in shot.py that would only darken the tents.
UNDERSIDE = os.path.basename(getattr(sys.modules["__main__"], "__file__", "") or "") != "shot.py"


def tent(K, x0, x1, z0, z1, y, eave=2.35, peak=1.15, long=None, mat="tent_top", skirt="", drop=0.32, legs=None, ceiling=UNDERSIDE, rolled="", fine=1):
    """Peaked tarpaulin on a tube frame. `long` = "x" or "z" makes a ridge along that direction with hipped ends; `skirt` lists sides with a blue cloth, `rolled` those where it is rolled up under the edge. `fine` > 1 refines the canvas and gives it wrinkles that run out from the corners, seams and a dirty hem."""
    cx, cz, a, b = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2; m = min(a, b); e = y + eave; K.group = "unlad_d"
    # grid lines that let the hips run along cell diagonals, so that they stay sharp
    if long:
        L = max(a, b); end = np.linspace(0, m, 4 * fine + 1); along = np.unique(np.round(np.concatenate([end - L, np.linspace(m - L, L - m, max(1, round((L - m) * fine / 0.45)) + 1), L - end]), 5)); across = np.linspace(-m, m, 8 * fine + 1)
        us, vs = (along, across) if long == "x" else (across, along)
    else: us, vs = np.linspace(-a, a, 9), np.linspace(-b, b, 9)
    nx, nz = len(us) - 1, len(vs) - 1
    def h(u, v):
        k = min(a - abs(u), b - abs(v)) / m if long else min(1 - abs(u) / a, 1 - abs(v) / b)
        k = max(0.0, k); s = peak * (k ** 1.08); p = 2.5
        if long and 0 < k < 0.98: t = (u if long == "x" else v); s -= 0.05 * abs(math.sin(math.pi * (t + 50 * p) / p)) * (1 - abs(2 * k - 1))
        if fine > 1:
            for su in (-1, 1):
                for sv in (-1, 1): q, w = a - su * u, b - sv * v; r = math.hypot(q, w) + 1e-6; t_ = math.atan2(w, q); s += min(1, r / 0.5) * math.exp(-r / 2.4) * (0.075 * math.sin(8 * t_ + su + 2 * sv) + 0.030 * math.sin(15 * t_ + 3 * su - sv)) * (1 if k > 0 else 0.25)
            s -= 0.085 * math.sin(math.pi * min(1, k * 1.15)) - 0.010 * math.sin(3.1 * u + 1.7 * v) * k
        return e + s
    P_ = [[(cx + u, h(u, v), cz + v) for v in vs] for u in us]
    for i in range(nx):
        for j in range(nz):
            q = [P_[i][j], P_[i + 1][j], P_[i + 1][j + 1], P_[i][j + 1]]; w = (us[i] + us[i + 1]) * (vs[j] + vs[j + 1])
            tri = ((q[0], q[1], q[2]), (q[0], q[2], q[3])) if w > 0 else ((q[0], q[1], q[3]), (q[1], q[2], q[3]))
            for t in tri:
                K.poly(mat, t, (0, 1, 0), smooth=fine > 1)
                if ceiling: K.poly(mat, [(p[0], p[1] - 0.02, p[2]) for p in t], (0, -1, 0))
    if fine > 1:                # welded seams up the long sides, grey with dirt
        for t in np.arange(-max(a, b) + 0.9, max(a, b) - 0.5, 1.45):
            for sd in (-1, 1):
                top = min(m, max(a, b) - abs(t)) - 0.05; g = [(cx + (sd * (m - q) if long == "z" else t), cz + (t if long == "z" else sd * (m - q))) for q in np.linspace(0.02, top, 9)]; o = (0, 0.026) if long == "z" else (0.026, 0)
                for (ax, az), (bx_, bz) in zip(g, g[1:]): K.poly("tent_seam", [(X + i * o[0], h(X + i * o[0] - cx, Z + i * o[1] - cz) + 0.006, Z + i * o[1]) for X, Z, i in ((ax, az, -1), (ax, az, 1), (bx_, bz, 1), (bx_, bz, -1))], (0, 1, 0))
    # valance with a slightly wavy hem, both sides
    C = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; N = [(0, -1), (1, 0), (0, 1), (-1, 0)]
    for s, (p, q, n) in enumerate(zip(C, C[1:] + C[:1], N)):
        L = math.dist(p, q); k = max(4, int(L / 0.6)); T = [i / k for i in range(k + 1)]; hem = [e - drop - 0.03 * math.sin(i * 2.4 + s) for i in range(k + 1)]; pt = lambda t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        for i in range(k):
            (ax, az), (bx, bz) = pt(T[i]), pt(T[i + 1]); f = [(ax, e, az), (bx, e, bz), (bx, hem[i + 1], bz), (ax, hem[i], az)]; K.poly(mat, f, (n[0], 0, n[1]))
            if ceiling: K.poly(mat, [(x - n[0] * 0.012, yy, z - n[1] * 0.012) for x, yy, z in f], (-n[0], 0, -n[1]))
        if fine > 1:
            up = lambda i, c: 0.022 + (0.02 if i % 3 == c else 0); o = (n[0] * .004, n[1] * .004)
            for i in range(k): (ax, az), (bx, bz) = pt(T[i]), pt(T[i + 1]); K.poly("tent_grime", [(ax + o[0], hem[i], az + o[1]), (bx + o[0], hem[i + 1], bz + o[1]), (bx + o[0], hem[i + 1] + up(i, 0), bz + o[1]), (ax + o[0], hem[i] + up(i, 1), az + o[1])], (n[0], 0, n[1]))
        if "nesw"[s] in skirt:            # hangs crooked and in folds
            c = max(8, round(L / 0.3)) * (2 if fine > 1 else 1); fold = lambda i, r: 0.05 + 0.030 * r * math.sin(i * 1.3 + 0.6 * math.sin(i * 0.37))
            at = lambda i, r: (pt(i / c)[0] - n[0] * fold(i, r), e - drop * 0.7 - r * (drop * 0.3 + 0.60 + 0.10 * math.sin(i / c * 5.0 + 1) + 0.02 * math.sin(i * 0.9)), pt(i / c)[1] - n[1] * fold(i, r))
            for i in range(c):
                for r0, r1 in ((0.0, 0.45), (0.45, 1.0)):
                    for sgn, off in ((1, 0.0), (-1, 0.012)): K.poly("tent_blue", [(x - n[0] * off, yy, z - n[1] * off) for x, yy, z in (at(i, r0), at(i + 1, r0), at(i + 1, r1), at(i, r1))], (n[0] * sgn, 0, n[1] * sgn), smooth=True)
        if "nesw"[s] in rolled:
            for i in range(k):
                (ax, az), (bx_, bz) = pt(T[i]), pt(T[i + 1]); lo = lambda j: e - drop - 0.21 - 0.045 * math.sin(j * 1.9)
                for sgn, off in ((1, 0.05), (-1, 0.065)):
                    K.poly("tent_blue", [(ax - n[0] * off, e - drop * 0.7, az - n[1] * off), (bx_ - n[0] * off, e - drop * 0.7, bz - n[1] * off), (bx_ - n[0] * off, lo(i + 1), bz - n[1] * off),
                            (ax - n[0] * off, lo(i), az - n[1] * off)], (n[0] * sgn, 0, n[1] * sgn))
        # ladder truss under the edge
        t_ = (np.array(q) - np.array(p)) / L; a_, b_ = np.array(p) - np.array(n) * 0.10 + t_ * 0.10, np.array(q) - np.array(n) * 0.10 - t_ * 0.10; ks = max(2, round(L / 0.9))
        for hh in (0.06, 0.28): beam(K, "tent_pole", (a_[0], e - hh, a_[1]), (b_[0], e - hh, b_[1]), 0.028, 0.028)
        for i in range(ks + 1): r = a_ + (b_ - a_) * i / ks; beam(K, "tent_pole", (r[0], e - 0.06, r[1]), (r[0], e - 0.28, r[1]), 0.02, 0.02)
    # legs and rafters
    if legs is None:
        n = max(1, round(2 * a / 4.2)), max(1, round(2 * b / 4.2))
        legs = {(x0 + 0.1 + (2 * a - 0.2) * i / n[0], zz) for i in range(n[0] + 1) for zz in (z0 + 0.1, z1 - 0.1)} | {(xx, z0 + 0.1 + (2 * b - 0.2) * i / n[1]) for i in range(n[1] + 1) for xx in (x0 + 0.1, x1 - 0.1)}
    for x, z in sorted({(round(x, 3), round(z, 3)) for x, z in legs}):
        K.tube("tent_pole", (x, y, z), (x, e - 0.06, z), 0.024, 6); col(K, x - 0.06, x + 0.06, y, y + 2, z - 0.06, z + 0.06)
        ex, ez = (cx, cz) if not long else (min(max(x, x0 + m), x1 - m), cz) if long == "x" else (cx, min(max(z, z0 + m), z1 - m)); K.tube("tent_pole", (x, e - 0.10, z), (ex, e + peak - 0.20, ez), 0.013, 4)


def tents(K, D, y):
    # court: two rows of peaked tents with a long one on the west side, a wide low one at the way in
    for a, b in ((120.3, 124.0), (124.0, 127.7), (127.7, 131.3), (131.3, 135.0), (135.0, 138.6), (138.6, 142.3)): tent(K, -98.75, -95.25, a + 0.035, b - 0.035, y, 2.85, 1.0, legs=())
    tent(K, -102.75, -98.95, 120.2, 123.8, y, 2.85, 1.0, legs=()); tent(K, -103.55, -98.95, 123.9, 138.3, y, 2.95, 0.75, long="z", legs=()); tent(K, -102.75, -98.95, 138.5, 142.3, y, 2.85, 1.0, legs=())
    tent(K, -103.45, -95.1, 144.3, 148.7, y, 2.7, 0.55, long="x", mat="tent_peach"); K.poly("tent_top", [(-102.8, y + 2.9, 117.95), (-99.7, y + 2.9, 117.95), (-99.7, y + 2.75, 119.3), (-102.8, y + 2.75, 119.3)], (0, 1, 0))
    for x, z, a, b, h, k in ((-98.5, 152.15, 2.2, 2.43, 2.45, 1.2), (-99.95, 156.05, 1.48, 1.40, 2.3, 0.8)):
        with K.transform(turned(x, z, 26)): tent(K, -a, a, -b, b, y, h, k)
    # front yard; the barbecue tent stands a little turned in g1.jpg, with a steep roof
    tent(K, -132.6, -115.2, 168.95, 174.1, y, 2.6, 1.9, long="x"); tent(K, -122.1, -117.35, 176.2, 181.1, y, 2.3, 1.9, skirt="n", drop=0.24)
    with K.transform(turned(*BBQ)):
        tent(K, -5.6, 0.0, -9.4, 0.0, y, 2.95, 2.7, long="z", skirt="e", rolled="s", drop=0.33, legs=[(x, z) for x in (-5.5, -0.1) for z in (-0.1, -3.1, -6.2, -9.3)], fine=2)
        K.group = "unlad_d"; F = Face(K, (-3.7, y, 0.02), "Z"); bx(F, "grill_black", 0, 2.75, 2.23, 2.64, 0, 0.03, "f"); F.quad("bbq_banner", 0, 2.75, 2.23, 2.64, 0.03, UV)


# ------------------------------------------------------------------ stalls, furniture, letters, clutter
def stall(K, x, z, deg, y, rng, w=1.5, poster=False, rack=True):
    """Counter of pallet boards with a slatted frame behind it."""
    K.group = "unlad_d"
    with K.transform(turned(x, z, deg)):
        h, d = 0.98, 0.66; K.box("stall_top", -w / 2 - 0.04, w / 2 + 0.04, y + h, y + h + 0.035, -d / 2 - 0.04, d / 2 + 0.04); n = round(w / 0.107); m = round(d / 0.107); mat = lambda: ("pallet_a", "pallet_b", "pallet_c")[rng.integers(3)]
        for i in range(n):
            a = -w / 2 + w * i / n; t = mat(); o = rng.uniform(0.0, 0.012); K.poly(t, [(a + 0.004, y + 0.06, d / 2 + o), (a + w / n - 0.004, y + 0.06, d / 2 + o), (a + w / n - 0.004, y + h, d / 2 + o), (a + 0.004, y + h, d / 2 + o)], (0, 0, 1))
        for s in (-1, 1):
            for i in range(m): a = -d / 2 + d * i / m; K.poly(mat(), [(s * w / 2, y + 0.06, a + 0.004), (s * w / 2, y + 0.06, a + d / m - 0.004), (s * w / 2, y + h, a + d / m - 0.004), (s * w / 2, y + h, a + 0.004)], (s, 0, 0))
        K.box("grill_black", -w / 2 + 0.01, w / 2 - 0.01, y + 0.06, y + h, -d / 2 + 0.02, d / 2 - 0.004, "yY"); col(K, -w / 2, w / 2, y, y + 1.1, -d / 2, d / 2)
        if rack:
            zb = -d / 2 - 0.95; b = w / 2 + 0.05
            for s in (-1, 1):
                K.box("pallet_b", s * b - 0.025, s * b + 0.025, y, y + 2.2, zb - 0.045, zb + 0.045, "yY"); beam(K, "pallet_b", (s * b, y + 0.42, zb), (s * b, y + 0.02, zb + 0.32), 0.04, 0.07)
                beam(K, "pallet_b", (s * b, y + 0.42, zb), (s * b, y + 0.02, zb - 0.32), 0.04, 0.07)
            K.box("pallet_b", -b - 0.03, b + 0.03, y + 2.2, y + 2.25, zb - 0.05, zb + 0.05)
            for i in range(7): K.box("pallet_b", -b, b, y + 0.95 + i * 0.145, y + 1.037 + i * 0.145, zb + 0.045, zb + 0.062, "xXz")
            for i in range(7): K.poly("pallet_b", [(-b, y + 0.95 + i * 0.145, zb + 0.044), (b, y + 0.95 + i * 0.145, zb + 0.044), (b, y + 1.037 + i * 0.145, zb + 0.044), (-b, y + 1.037 + i * 0.145, zb + 0.044)], (0, 0, -1))
            if poster: K.poly("stall_rent", [(-0.41, y + 1.13, zb + 0.075), (0.41, y + 1.13, zb + 0.075), (0.41, y + 1.84, zb + 0.075), (-0.41, y + 1.84, zb + 0.075)], (0, 0, 1), UV)
            col(K, -b, b, y, y + 2, zb - 0.08, zb + 0.08)


def chair(K, x, z, deg, y, mat):
    """Stacking plastic chair."""
    with K.transform(turned(x, z, deg)):
        K.box(mat, -0.21, 0.21, y + 0.42, y + 0.45, -0.20, 0.21)
        for s in (-1, 1):
            beam(K, mat, (s * 0.20, y + 0.42, 0.19), (s * 0.24, y, 0.24), 0.035, 0.035); beam(K, mat, (s * 0.20, y + 0.42, -0.19), (s * 0.23, y, -0.25), 0.035, 0.035)
            beam(K, mat, (s * 0.20, y + 0.44, -0.19), (s * 0.20, y + 0.83, -0.27), 0.035, 0.045); beam(K, mat, (s * 0.24, y + 0.64, 0.17), (s * 0.23, y + 0.66, -0.23), 0.045, 0.02)
        for i in range(3): K.box(mat, -0.19 + i * 0.13, -0.07 + i * 0.13, y + 0.50, y + 0.80, -0.262, -0.245, "xXyY")
        K.box(mat, -0.20, 0.20, y + 0.79, y + 0.85, -0.28, -0.25)


def table(K, D, x, z, deg, y, rng, seats=4):
    K.group = "unlad_d"
    with K.transform(turned(x, z, deg)):
        K.box("table_top", -0.6, 0.6, y + 0.72, y + 0.75, -0.38, 0.38)
        for a in (-0.52, 0.52):
            for b in (-0.3, 0.3): K.box("tent_pole", a - 0.015, a + 0.015, y, y + 0.72, b - 0.015, b + 0.015, "yY")
    c = ("mono_white", "mono_blue")[rng.choice(2, p=(0.7, 0.3))]; T = turned(x, z, deg); col(K, x - 0.5, x + 0.5, y, y + 0.8, z - 0.5, z + 0.5)
    for i in range(seats): s = 1 if i % 2 else -1; u = -0.3 + 0.6 * (i // 2); q = T(u + rng.normal(0, 0.05), 0, s * (0.62 + rng.uniform(0, 0.25))); chair(K, q[0], q[2], deg + (180 if s > 0 else 0) + rng.normal(0, 12), y, c)


def barricade(K, x, z, deg, y, L=2.05, mat="barricade"):
    """Tubular crowd barrier on two feet."""
    K.group = "unlad_d"
    with K.transform(turned(x, z, deg)):
        for s in (-1, 1): K.tube(mat, (s * L / 2, y + 0.07, 0), (s * L / 2, y + 1.08, 0), 0.021, 6); beam(K, mat, (s * (L / 2 - 0.12), y + 0.05, -0.32), (s * (L / 2 - 0.12), y + 0.05, 0.32), 0.04, 0.04, True)
        for h in (1.08, 0.24): K.tube(mat, (-L / 2, y + h, 0), (L / 2, y + h, 0), 0.021, 6)
        for i in range(1, round(L / 0.135)): u = -L / 2 + L * i / round(L / 0.135); K.tube(mat, (u, y + 0.24, 0), (u, y + 1.08, 0), 0.010, 4)
        block(K, [(-L / 2, 0), (L / 2, 0)], y, y + 1.1, 0.1)


def utc(K, y):
    """The big UTC letters on their blue base. Place, turn and widths from g1.jpg: all letters are one height, so their size gives the distance."""
    with K.transform(turned(-119.96, 183.75, -5)):                     # front left corner of the base
        K.group = "unlad_d"; b = y + 0.14; h = b + 0.76; K.box("utc_blue", -1.0, 5.72, y + 0.02, b, -1.25, 0.22, "y"); K.box("utc_blue", 0.0, 5.62, b, h, -0.60, 0.0, "y")
        K.box("utc_blue", 2.9, 5.62, b, b + 0.17, 0.0, 0.30, "yz"); col(K, -0.05, 5.67, y, h + 1.8, -0.62, 0.05)
        with K.transform(lambda x, yy, z: (x + 2.82, yy + b + 0.36, z)): letters(K, "UNLAD TRADE CENTER", 5.03, 0.30, 0.035, "utc_white", font="/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf", res=2)
        for ch, a, w in (("U", 0.0, 1.73), ("T", 1.76, 1.42), ("C", 3.35, 1.76)):
            with K.transform(lambda x, yy, z: (x + a + w / 2, yy + h + 0.875, z - 0.42)): letters(K, ch, w, 1.75, 0.42, "utc_white", "utc_green", F_BLACK, 5, back="utc_green")
        weather(K, b, h)


def weather(K, b, h):
    """Rust along the joints of the letters, scratched edges and dry leaves on the base, as in g1.jpg. Local coordinates of the base."""
    rng = np.random.default_rng(77); V, F, *_r = K.parts[("unlad_d", "utc_green")]; W, G, *_r = K.parts[("unlad_d", "utc_white")]
    front = unary_union([Polygon([W[i][:2] for i in f]).buffer(1e-4) for f in G if all(abs(W[i][2]) < 1e-3 and W[i][1] > h - 0.01 for i in f)])
    for f in F:                       # side faces touch the white front with one edge
        q = [V[i] for i in f if V[i][2] > -0.001 and h - 0.01 < V[i][1] < h + 1.77]
        if len(q) != 2 or len(f) != 4: continue
        a, c = np.array(q[0][:2]), np.array(q[1][:2]); L = np.linalg.norm(c - a)
        if L < 0.02: continue
        d = (c - a) / L; n = np.array((-d[1], d[0])); n = n if front.contains(Point((a + c) / 2 + n * 0.02)) else -n; k = max(1, int(L / 0.16))
        for i in range(k):
            if rng.random() < 0.86: u, v, w = a + d * L * i / k, a + d * L * (i + rng.uniform(.6, 1)) / k, rng.uniform(0.012, 0.034) * (0.5 + rng.random()); K.poly("utc_rust", [(*u, 0.0022), (*v, 0.0022), (*(v + n * w), 0.0022), (*(u + n * w), 0.0022)], (0, 0, 1))
    x0_, _, x1_, _ = front.bounds; got = 0          # dirt that ran down the white faces
    for i in range(900):
        x, t, l, w = rng.uniform(x0_, x1_), h + rng.uniform(0.35, 1.74), rng.uniform(0.15, 0.60), rng.uniform(0.006, 0.022)
        if got < 46 and front.contains(Polygon([(x - w, t), (x + w, t), (x + w, t - l), (x - w, t - l)])) and not front.contains(Point(x, t + 0.09)): got += 1; K.poly("utc_stain", [(x - w, t, 0.0017), (x - w * .25, t - l, 0.0017), (x + w * .25, t - l, 0.0017), (x + w, t, 0.0017)], (0, 0, 1))
    for yy in (h, b):
        x = 0.0
        while x < 5.57: l = rng.uniform(0.05, 0.45); e = min(5.62, x + l); K.poly("utc_scratch", [(x, yy - rng.uniform(.012, .055), 0.003), (e, yy - rng.uniform(.012, .055), 0.003), (e, yy, 0.003), (x, yy, 0.003)], (0, 0, 1)) if yy == h else None; x += l + rng.uniform(0.02, 0.35)
    for i in range(80):               # leaves gather on the step and in front of it
        x, z = rng.uniform(-0.95, 5.6), (rng.uniform(0.02, 0.20), rng.uniform(0.24, 0.50), rng.uniform(-1.2, -0.65))[i % 3]; yy = (b if z < 0.22 else b - 0.14) + 0.006; r, t = rng.uniform(0.03, 0.065), rng.uniform(0, 6.28)
        if 2.8 < x and 0 < z < 0.38: continue
        K.poly("leaf_dry", [(x + r * math.cos(t), yy, z + r * math.sin(t)), (x + r * .4 * math.cos(t + 1.6), yy, z + r * .4 * math.sin(t + 1.6)), (x - r * math.cos(t), yy, z - r * math.sin(t)), (x + r * .4 * math.cos(t - 1.6), yy, z + r * .4 * math.sin(t - 1.6))], (0, 1, 0))


def cloth(K, F, image, u0, u1, v0, v1, d, part=1.0):
    """Printed cloth hanging in slight waves, white behind. `part` = how much of the picture's width is shown."""
    n = max(3, round((u1 - u0) / 0.2)); at = lambda i, low, o=0.0: F.p(u0 + (u1 - u0) * i / n, v0 + 0.008 * math.sin(i * 1.7) if low else v1, d + o + (0.018 if low else 0.004) * math.sin(i * 2.1 + low))
    for i in range(n):
        a, b = i / n * part, (i + 1) / n * part
        for q, t in (((at(i, 1), at(i + 1, 1), at(i + 1, 0)), ((a, 0), (b, 0), (b, 1))), ((at(i, 1), at(i + 1, 0), at(i, 0)), ((a, 0), (b, 1), (a, 1)))):
            K.poly(image, q, (F.n[0], 0, F.n[1]), t); K.poly("unlad_white", [(p[0] - F.n[0] * 0.006, p[1], p[2] - F.n[1] * 0.006) for p in q], (-F.n[0], 0, -F.n[1]))


def yard(K, D, y):
    rng = np.random.default_rng(12); utc(K, y)
    for (x0, z0), (x1, z1) in (((-120.35, 181.4), (-121.15, 184.2)), ((-121.2, 184.33), (-118.85, 184.7)), ((-118.75, 184.75), (-116.4, 184.95)), ((-116.3, 184.95), (-113.95, 184.95))):
        barricade(K, (x0 + x1) / 2, (z0 + z1) / 2, math.degrees(math.atan2(z1 - z0, x1 - x0)), y, math.dist((x0, z0), (x1, z1)) - 0.04)
    # stalls under and beside the front tents: x, z, turn, poster, rack
    for x, z, d, p, k in ((-131.0, 170.6, 0, 0, 1), (-128.4, 170.7, 0, 0, 1), (-125.7, 170.6, 0, 1, 1), (-122.9, 170.7, 0, 0, 1), (-120.0, 170.6, 0, 1, 1),
            (-121.4, 178.0, -6, 1, 1), (-119.45, 177.9, -6, 0, 1), (-117.6, 177.7, -6, 0, 0), (-115.7, 177.4, -6, 1, 1)): stall(K, x, z, d, y, rng, poster=bool(p), rack=bool(k))
    heap(K, -119.45, 177.9, y + 1.015, 1.1, 0.62, 0.42, "tent_blue", 3); heap(K, -122.9, 170.7, y + 1.015, 0.95, 0.55, 0.36, "tarp_green", 8)
    barbecue(K, y, rng); boundary(K, D, y); court(K, D, y, rng)


def heap(K, x, z, y, w, d, h, mat, seed):
    """Tarpaulin thrown over goods on a counter."""
    rng = np.random.default_rng(seed); n, m = 9, 6; g = rng.uniform(0.72, 1.0, (n + 1, m + 1))
    at = lambda i, j: (x - w / 2 + w * i / n, y + h * g[i, j] * (min(1, 2.6 * min(i / n, 1 - i / n)) * min(1, 2.2 * min(j / m, 1 - j / m))) ** 0.45 + 0.004, z - d / 2 + d * j / m); K.group = "unlad_d"
    for i in range(n):
        for j in range(m): a, b, c, e = at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1); K.poly(mat, (a, b, c), (0, 1, 0), smooth=True); K.poly(mat, (a, c, e), (0, 1, 0), smooth=True)


def barbecue(K, y, rng):
    """The Barbecue Studio stand under its tent, after g1.jpg: counter with printed cloth, long grill, steel trays, drum, cool boxes, serving table."""
    K.group = "unlad_d"
    with K.transform(turned(*BBQ)):
        F = Face(K, (-2.62, y, -1.90), "Z"); L = 2.62; cloth(K, F, "bbq_front", 0, L, 0.05, 0.95, 0.04); cloth(K, Face(K, (0.0, y, -1.86), "X"), "bbq_front", 0, 0.76, 0.05, 0.95, 0.0, 0.29)
        for i in range(4): K.box("pallet_b" if i % 2 else "pallet_a", -2.60 + i * 0.155, -2.60 + i * 0.155 + 0.115, y + 0.90, y + 0.925, -2.62, -1.90)      # slatted top beside the grill
        K.box("stall_top", -1.98, -0.02, y + 0.90, y + 0.93, -2.02, -1.88); K.box("grill_black", -2.60, -0.02, y + 0.80, y + 0.90, -2.60, -1.90, "yY")
        for u in (-2.56, -1.3, -0.08):
            for w in (-2.56, -1.94): K.box("pallet_b", u - 0.03, u + 0.03, y, y + 0.80, w - 0.03, w + 0.03, "yY")
        grill(K, -1.36, -2.38, y); K.box("stall_top", -0.72, 0.0, y + 0.88, y + 0.92, -4.9, -2.75); [K.box("pallet_c", u - 0.03, u + 0.03, y, y + 0.88, w - 0.03, w + 0.03, "yY") for u in (-0.66, -0.06) for w in (-4.84, -2.81)]
        for i in range(3): tray(K, -0.36, -3.1 - i * 0.66, y + 0.92, 0.60, 0.56)
        # serving table with trays over burners
        K.box("grill_black", -4.9, -2.3, y + 0.02, y + 0.78, -5.35, -4.65, "y"); [tray(K, -4.55 + i * 0.62, -5.0, y + 0.92, 0.55, 0.42, True) for i in range(4)]
        K.cyl("drum_green", (-2.84, -2.22), 0.24, y + 0.01, y + 0.80, 20, 0.27, False)
        K.cyl("drum_green", (-2.84, -2.22), 0.29, y + 0.78, y + 0.83, 20); K.cyl("drum_green", (-2.84, -2.22), 0.22, y + 0.83, y + 0.85, 20)
        K.poly("drum_green", [(-2.84 + 0.29 * math.cos(q), y + 0.78, -2.22 + 0.29 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 20, False)], (0, -1, 0))
        for x, z, d in ((-3.72, -2.05, 4), (-3.66, -2.95, -3)):
            with K.transform(turned(x, z, d)):
                K.box("cooler_blue", -0.37, 0.37, y, y + 0.40, -0.23, 0.23, "yY"); K.box("cooler_blue", -0.39, 0.39, y + 0.40, y + 0.50, -0.25, 0.25); K.box("cooler_dark", -0.12, 0.12, y + 0.30, y + 0.34, 0.23, 0.245, "z")
        for q in ((-2.66, 0.0, -2.66, -1.84), (-0.74, 0.02, -4.92, -2.7), (-4.92, -2.28, -5.37, -4.63), (-3.14, -2.54, -2.52, -1.92), (-4.12, -3.27, -3.22, -1.78)): col(K, q[0], q[1], y, y + 1.0, q[2], q[3])


def tray(K, x, z, y, w, d, burner=False):
    """Steel serving tray, on a stand over its burner if asked."""
    K.box("seat_steel", x - w / 2, x + w / 2, y, y + 0.05, z - d / 2, z + d / 2, "y"); K.box("tray_foil", x - w / 2 + 0.02, x + w / 2 - 0.02, y + 0.045, y + 0.056, z - d / 2 + 0.02, z + d / 2 - 0.02, "yxXzZ")
    if burner:
        for u in (-1, 1):
            for v in (-1, 1): K.box("grill_black", x + u * (w / 2 - 0.03) - 0.008, x + u * (w / 2 - 0.03) + 0.008, y - 0.15, y, z + v * (d / 2 - 0.03) - 0.008, z + v * (d / 2 - 0.03) + 0.008, "yY")


def grill(K, x, z, y, L=1.5):
    """Long charcoal grill: trough between two round end plates that carried the lid, grate, chimney."""
    K.box("grill_black", x - L / 2, x + L / 2, y + 0.80, y + 1.0, z - 0.27, z + 0.27, "Y"); K.box("coal", x - L / 2 + 0.02, x + L / 2 - 0.02, y + 0.93, y + 0.94, z - 0.25, z + 0.25, "yxXzZ")
    for a in (z - 0.282, z + 0.27): K.box("grill_black", x - L / 2, x + L / 2, y + 0.94, y + 1.0, a, a + 0.012, "y")
    for i in range(15): K.box("seat_steel", x - L / 2 + 0.05 + i * (L - 0.1) / 14 - 0.004, x - L / 2 + 0.05 + i * (L - 0.1) / 14 + 0.004, y + 0.985, y + 0.993, z - 0.27, z + 0.27, "zZ")
    q = [(0.29 * math.cos(t), 0.29 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 22, False)]
    for s in (-1, 1):
        u = x + s * (L / 2 + 0.006)
        for m in (-1, 1): K.poly("grill_black", [(u + m * 0.006, y + 1.04 + b, z + a) for a, b in q], (m, 0, 0))
        for (a, b), (c, d) in zip(q, q[1:] + q[:1]): K.poly("grill_black", [(u - 0.006, y + 1.04 + b, z + a), (u + 0.006, y + 1.04 + b, z + a), (u + 0.006, y + 1.04 + d, z + c), (u - 0.006, y + 1.04 + d, z + c)], (0, b + d, a + c), smooth=True)
    K.box("grill_black", x - L / 2 - 0.10, x - L / 2 - 0.02, y + 1.12, y + 1.42, z - 0.04, z + 0.04)
    for u in (-L / 2 + 0.08, L / 2 - 0.08):
        for w in (-0.2, 0.2): K.box("grill_black", x + u - 0.02, x + u + 0.02, y, y + 0.80, z + w - 0.02, z + w + 0.02, "yY")


def along(a, b):
    """For K.transform(): x runs from a to b, z points out of the wall to the left of that direction, seen from above with north up."""
    return turned(a[0], a[1], math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))


def neighbour(K, y):
    """The cream house whose wall closes the yard on the east. Height, red band, windows and paintings from g1.jpg, outline from the satellite view; its street side is an estimate. The walls reach below the yard because the land falls away here."""
    P1, P2, P3, P4 = (-113.9, 185.5), (-109.8, 179.0), (-109.2, 178.9), (-106.6, 171.2)
    for q in ([P1, P2, (-104.2, 179.0), (-104.2, 185.5)], [P3, P4, (-101.5, 171.2), (-101.5, 178.9)]):
        g = Polygon(q); K.group = "unlad"; K.prism("nb_wall", g, y - 0.5, y + 3.86); K.prism("nb_band", g.buffer(0.03, join_style=2).difference(g.buffer(-0.16, join_style=2)), y + 3.84, y + 4.30, bottom=True)
        K.flat("nb_roof", g.buffer(-0.16, join_style=2), y + 4.08); block(K, q + q[:1], y, y + 4.0, 0.2)
    def louvre(u0, u1, v0, v1):
        K.box("nb_frame", u0 - 0.03, u1 + 0.03, y + v0 - 0.03, y + v1 + 0.03, 0.0, 0.03, "z"); K.box("nb_wall", u0 - 0.12, u1 + 0.12, y + v1 + 0.08, y + v1 + 0.14, 0.0, 0.15, "z"); n = round((v1 - v0) / 0.105)
        for i in range(n): v = y + v0 + (v1 - v0) * i / n; K.poly("nb_slat", [(u0, v, 0.062), (u1, v, 0.062), (u1, v + 0.095, 0.034), (u0, v + 0.095, 0.034)], (0, 0.3, 1))
    K.group = "unlad_d"
    with K.transform(along(P4, P3)):
        for u in (1.05, 2.12, 3.12, 4.19, 5.29, 6.38, 7.42): louvre(u, u + 0.55, 2.45, 3.27)
        paint(K, "mural_pattern", 0.0, 1.69, y, 0.567, 1.0); paint(K, "mural_barber", 2.18, 4.06, y); paint(K, "mural_woman", 4.16, 5.16, y)
        K.tube("nb_wall", (1.95, y + 1.9, 0.03), (1.95, y + 3.84, 0.03), 0.03, 6); K.box("grill_black", 3.12, 3.32, y + 1.90, y + 2.05, 0.10, 0.17); K.box("grill_black", 3.21, 3.23, y + 1.96, y + 1.98, 0.0, 0.12, "z")
    with K.transform(along(P2, P1)):
        louvre(1.95, 2.45, 2.45, 3.27); louvre(4.56, 5.32, 2.45, 3.27)
        # long blue lean-to: its front end is in g1.jpg, its length is on the satellite view
        a, b = 0.05, 7.05; K.box("sheet_blue", a, b, y - 0.4, y + 1.0, 0.0, 2.35, "yYz"); K.box("nb_wall", a, b, y + 1.0, y + 2.3, 0.0, 2.27, "yYzZ")
        K.poly("unlad_glass", [(a, y + 1.0, 2.22), (b, y + 1.0, 2.22), (b, y + 2.2, 2.22), (a, y + 2.2, 2.22)], (0, 0, 1))
        bars(K, "grille_blue", (a, 2.32), (b, 2.32), y + 1.0, y + 2.15, 0.13, 0.008, (y + 1.02, y + 1.58, y + 2.12))
        for u in (a, a + (b - a) / 3, a + (b - a) * 2 / 3, b): K.box("sheet_blue", u - 0.05, u + 0.05, y + 1.0, y + 2.2, 2.25, 2.36)
        slope(K, "sheet_blue", [(a - 0.2, y + 2.12, 2.95), (b + 0.2, y + 2.12, 2.95), (b + 0.2, y + 2.60, 0.0), (a - 0.2, y + 2.60, 0.0)])
        K.poly("unlad_back", [(a - 0.2, y + 2.09, 2.95), (b + 0.2, y + 2.09, 2.95), (b + 0.2, y + 2.57, 0.0), (a - 0.2, y + 2.57, 0.0)], (0, -1, 0)); col(K, a, b, y, y + 2.3, 0.0, 2.4)
    F = Face(K, (P1[0], y, P1[1]), "Z")                    # avenue side
    for u in (0.9, 4.2): bx(F, "unlad_box", u, u + 2.7, 2.55, 2.85, 0, 0.16, "b"); F.quad("unlad_shutter", u, u + 2.7, 0, 2.55, 0.02); [bx(F, "nb_frame", v - 0.04, v + 0.04, 0, 2.55, 0, 0.05, "b") for v in (u, u + 2.7)]
    bx(F, "nb_frame", 7.75, 8.70, 0, 2.15, 0, 0.04, "b"); bx(F, "nb_slat", 7.82, 8.63, 0.04, 2.08, 0.03, 0.055, "b")


def paint(K, img, u0, u1, y, p0=0.0, p1=1.0, z=0.012):
    """Wall painting from u0 to u1 up to eye height; p0..p1 is the part of the picture that is shown."""
    K.poly(img, [(u0, y + 0.02, z), (u1, y + 0.02, z), (u1, y + 1.80, z), (u0, y + 1.80, z)], (0, 0, 1), [(p0, 0), (p1, 0), (p1, 1), (p0, 1)])


def boundary(K, D, y):
    """East side of the yard: the neighbour's house, the low wall along the lane to the court, kiosk, shed, tank and generator."""
    neighbour(K, y); line = [(-106.55, 171.1), (-105.95, 170.0), (-100.0, 160.0), (-95.0, 150.4)]; K.group = "unlad"; wall(K, "nb_wall", line, y - 0.5, y + 2.45, 0.16)
    wall(K, "unlad_kerb", line, y + 2.45, y + 2.53, 0.24); block(K, line, y, y + 2.5, 0.3); K.group = "unlad_d"
    with K.transform(along(line[1], line[0])): paint(K, "mural_pattern", 0.0, 1.25, y, 0.247, 0.567, 0.092)
    with K.transform(along(line[2], line[1])): L = math.dist(line[1], line[2]); paint(K, "mural_pattern", L - 0.96, L, y, 0.0, 0.247, 0.092); paint(K, "mural_pattern2", L - 5.4, L - 1.5, y, z=0.092)
    # open kiosk with a white roof and turquoise posts, seen between the stalls in g1.jpg
    with K.transform(turned(-106.95, 168.5, 30)):
        slope(K, "unlad_white", [(-1.6, y + 2.42, 2.05), (1.6, y + 2.42, 2.05), (1.6, y + 2.58, -2.05), (-1.6, y + 2.58, -2.05)])
        K.poly("unlad_white", [(-1.6, y + 2.36, 2.05), (1.6, y + 2.36, 2.05), (1.6, y + 2.52, -2.05), (-1.6, y + 2.52, -2.05)], (0, -1, 0))
        K.box("unlad_white", -1.6, 1.6, y + 2.30, y + 2.42, 2.03, 2.07); [K.box("unlad_white", x - 0.02, x + 0.02, y + 2.30, y + 2.55, -2.05, 2.05) for x in (-1.6, 1.6)]
        for x in (-1.45, 0.0, 1.45):
            for z in (-1.9, 1.9): K.box("teal_post", x - 0.03, x + 0.03, y, y + 2.40, z - 0.03, z + 0.03, "yY")
        for a, b in ((-1.45, -0.03), (0.03, 1.45)): K.box("stall_top", a, b, y + 0.95, y + 1.0, 1.55, 2.0); K.box("unlad_white", a, b, y + 0.08, y + 0.95, 1.86, 1.90); K.box("unlad_white", a + 0.1, b - 0.1, y + 1.45, y + 2.15, -1.92, -1.88)
        col(K, -1.5, 1.5, y, y + 1.0, 1.5, 2.0); col(K, -1.5, 1.5, y, y + 2.2, -1.95, -1.85)
    with K.transform(turned(-104.4, 165.0, 28)):
        K.box("shed_wall", -1.05, 1.05, y - 0.4, y + 2.2, -1.45, 1.45, "yY"); slope(K, "nb_roof", [(-1.25, y + 2.20, 1.6), (1.25, y + 2.20, 1.6), (1.25, y + 2.48, -1.6), (-1.25, y + 2.48, -1.6)])
        K.poly("nb_roof", [(-1.25, y + 2.18, 1.6), (1.25, y + 2.18, 1.6), (1.25, y + 2.46, -1.6), (-1.25, y + 2.46, -1.6)], (0, -1, 0)); K.box("nb_slat", -0.45, 0.40, y, y + 1.95, 1.45, 1.48, "z"); col(K, -1.1, 1.1, y, y + 2.2, -1.5, 1.5)
    K.cyl("unlad_white", (-103.5, 162.3), 0.60, y - 0.3, y + 1.35, 20, 0.60, False); K.cyl("unlad_white", (-103.5, 162.3), 0.60, y + 1.35, y + 1.50, 20, 0.28)
    K.cyl("nb_frame", (-103.5, 162.3), 0.24, y + 1.50, y + 1.54, 14); col(K, -104.1, -102.9, y, y + 1.4, 161.7, 162.9)
    with K.transform(turned(-110.15, 175.6, 108)):
        K.box("gen_red", -1.1, 1.1, y + 0.45, y + 1.28, -0.45, 0.45); K.box("grill_black", 0.35, 0.95, y + 0.62, y + 1.12, 0.45, 0.455, "z")
        K.box("grill_black", -0.7, -0.1, y + 0.85, y + 1.15, 0.45, 0.455, "z"); K.tube("iron_black", (-1.1, y + 0.42, 0), (-1.9, y + 0.35, 0), 0.03, 5); col(K, -1.2, 1.2, y, y + 1.4, -0.6, 0.6)
        for s in (-1, 1): ring_wheel(K, 0.0, y + 0.31, s * 0.56, 0.31)


def ring_wheel(K, x, y, z, r, n=14):
    a = [2 * math.pi * i / n for i in range(n)]
    for i in range(n):
        p, q = a[i], a[(i + 1) % n]
        K.poly("iron_black",
                [(x + r * math.cos(p), y + r * math.sin(p), z - 0.07), (x + r * math.cos(q), y + r * math.sin(q), z - 0.07), (x + r * math.cos(q), y + r * math.sin(q), z + 0.07), (x + r * math.cos(p), y + r * math.sin(p), z + 0.07)],
                (math.cos(p), math.sin(p), 0), smooth=True)
    for s in (-1, 1): K.poly("iron_black", [(x + r * math.cos(q), y + r * math.sin(q), z + s * 0.07) for q in a], (0, 0, s)); K.poly("metal", [(x + r * 0.5 * math.cos(q), y + r * 0.5 * math.sin(q), z + s * 0.072) for q in a], (0, 0, s))


def court(K, D, y, rng):
    """Lamp strings of the front yard. The stalls and tables of the court are in b_unlad_in.hall."""
    K.group = "unlad_d"
    for a, b, h in (((-132.3, 169.2), (-124.0, 173.9), 2.4), ((-124.0, 173.9), (-115.5, 169.2), 2.4), ((-123.4, 174.8), (-117.6, 176.4), 2.3)): strand(K, a, b, y + h)


def strand(K, a, b, h, sag=0.28, n=11):
    """Bulbs on a hanging wire."""
    p = [(a[0] + (b[0] - a[0]) * i / n, h - sag * (1 - (2 * i / n - 1) ** 2), a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
    for q, r in zip(p, p[1:]): K.tube("iron_black", q, r, 0.005, 3)
    for x, yy, z in p[1:-1]: K.cyl("bulb", (x, z), 0.012, yy - 0.10, yy - 0.045, 5, 0.026, False); K.cyl("bulb", (x, z), 0.026, yy - 0.045, yy - 0.01, 5, 0.010, False)


def build(K, D):
    import b_unlad_in                   # shops, cafe and food yard; it takes helpers from here, so it is loaded late
    pictures(); y = P.ground(-122.0, 172.0)
    building(K, y); guardhouse(K, y)
    if os.environ.get("NEU_UTC") != "bare": tents(K, D, y); yard(K, D, y); b_unlad_in.yard(K, y)          # "bare" leaves the yard empty, to compare the shops with the pictures of the opening
    b_unlad_in.rooms(K, y)
