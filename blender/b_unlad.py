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
from parts import UV, col, picture, slope, turned

F_ITALIC = "/usr/share/fonts/truetype/freefont/FreeSerifBoldItalic.ttf"
F_BLACK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
U = P.BUILDINGS["unlad"]

for n, f, c, o in (
    ("unlad_roof", "seam", "#b9c0dc", dict(pitch=0.5, dirt=0.45)), ("unlad_wall", "stucco", "#e6e0d2", dict(dirt=0.5, streak=0.5)), ("unlad_grey", "smooth", "#8f8a86", {}), ("unlad_blue", "metal", "#2f6c9c", dict(dirt=0.5, streak=0.6)),
    ("unlad_sign", "metal", "#2b429b", dict(dirt=0.25, streak=0.35)), ("unlad_white", "plastic", "#f3f3f0", dict(dirt=0.2)), ("unlad_soffit", "smooth", "#cfccc4", dict(dirt=0.35)),
    ("unlad_glass", "glass", "#121a1c", {}), ("unlad_frost", "plastic", "#a9b1b0", {}),
    ("unlad_floor", "tile", "#c9c4ba", {}), ("unlad_kerb", "concrete", "#b5b1a8", {}), ("unlad_shutter", "shutter", "#b9bcbb", {}), ("unlad_box", "metal", "#6f757a", {}), ("unlad_back", "metal", "#9aa0a6", dict(rust=0.15)),
    ("utc_white", "metal", "#e9e9e4", dict(dirt=0.6, streak=0.6, rust=0.06)), ("utc_green", "metal", "#0f5f49", dict(dirt=0.4)), ("utc_blue", "metal", "#2350b4", dict(dirt=0.5, streak=0.4)),
    ("tent_top", "fabric", "#f8f3e7", dict(dirt=0.25, streak=0.3)), ("tent_peach", "fabric", "#f6e6d2", dict(dirt=0.25)), ("tent_blue", "fabric", "#1c3f9c", dict(dirt=0.3)), ("tent_pole", "metal", "#c9ccc8", dict(rust=0.15, dirt=0.6)),
    ("pallet_a", "wood", "#a9805a", dict(keep=0.35, dirt=0.4)), ("pallet_b", "wood", "#8f6c4e", dict(keep=0.35, dirt=0.4)), ("pallet_c", "wood", "#b3a796", dict(keep=0.25, dirt=0.5)), ("stall_top", "wood", "#cfc4b2", dict(keep=0.3)),
    ("barricade", "metal", "#dcd8c9", dict(rust=0.22, dirt=0.7)), ("mono_white", "plastic", "#e9e9e6", {}), ("mono_blue", "plastic", "#23509f", {}), ("mono_green", "plastic", "#1f7a4a", {}), ("table_top", "plastic", "#d8d3c8", {}),
    ("gen_red", "metal", "#b8242a", dict(dirt=0.5)), ("cooler_blue", "plastic", "#234a9c", {}), ("drum_green", "plastic", "#0f7a56", {}), ("cooler_dark", "plastic", "#14306b", {}),
    ("tarp_green", "fabric", "#2c8a5a", {}), ("coal", "concrete", "#1c1a19", {}), ("tray_foil", "metal", "#c9cbcc", dict(rough=(0.2, 0.4))), ("grill_black", "metal", "#22201f", dict(rust=0.2)),
    ("pot_clay", "stucco", "#9a5a44", {}), ("bulb", "light", "#ffe3b0", dict(power=1.2)),
    ("sheet_blue", "corrugated", "#6fb2d8", dict(dirt=0.5)), ("nb_wall", "stucco", "#dccfb4", dict(dirt=0.45, streak=0.5)), ("nb_band", "stucco", "#b85a4d", dict(dirt=0.6, streak=0.6)),
    ("nb_roof", "corrugated", "#8f4a42", dict(dirt=0.6)), ("nb_frame", "metal", "#4b4f58", {}), ("nb_slat", "metal", "#787d86", dict(dirt=0.4)), ("teal_post", "metal", "#4bb0a2", {}),
    ("shed_wall", "stucco", "#d3b3a6", dict(dirt=0.6)), ("grille_blue", "metal", "#2c6fb0", {}),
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


def lightbox(kind):
    im = Image.new("RGB", (900, 280), "#f4f6f3"); d = ImageDraw.Draw(im); g = "#1d8a5c"
    if kind == "haircuts":
        d.text((470, 120), "Haircuts", font=_f(165, F_ITALIC), fill=g, anchor="mm"); d.polygon([(150, 215), (300, 190), (700, 186), (300, 206)], fill=g); d.text((640, 235), "by UNLAD", font=_f(40, F_SERIF), fill="#c0392f", anchor="mm")
        for s in (-1, 1): d.ellipse([92 + s * 26 - 18, 196, 92 + s * 26 + 18, 232], outline=g, width=8); d.line([(92 + s * 26, 200), (110 - s * 30, 90)], fill=g, width=9)
    elif kind == "goodwill": d.text((450, 92), "UNLAD GOODWILL", font=_f(72, F_SERIF), fill=g, anchor="mm"); d.text((450, 196), "Preloved Goods", font=_f(92, F_SERIF), fill=g, anchor="mm")
    elif kind == "officially":
        d.ellipse([345, 20, 555, 230], outline="#c98a5a", width=7); d.polygon([(270, 96), (630, 96), (600, 128), (630, 160), (270, 160), (300, 128)], fill="#c8323a")
        d.text((450, 128), "UNLAD", font=_f(58, F_SERIF), fill="#fff", anchor="mm"); d.line([(385 + i * 6, 190 + math.sin(i * .8) * 6) for i in range(22)], fill="#c8323a", width=5)
    elif kind == "embrace":
        for r in range(9): d.arc([92 + r, 74 + r, 192 - r, 174 - r], 150, 360, fill="#a34d9c"); d.arc([172 + r, 74 + r, 272 - r, 174 - r], 180, 30, fill="#e0752c")
        d.line([(100, 150), (182, 236)], fill="#a34d9c", width=9); d.line([(264, 150), (182, 236)], fill="#e0752c", width=9)
        d.text((300, 150), "embrace", font=_f(112, F_BOLD), fill="#e0752c", anchor="lm"); d.text((835, 236), "café", font=_f(56, F_SERIF), fill="#a34d9c", anchor="rm")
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


def fascia(K, pts, y, h=0.46):
    """Blue eave with three horizontal ribs along (x, z) points, outside to the right of their direction."""
    side = lambda d: LineString(pts).buffer(d, single_sided=True, join_style=2, cap_style=2)       # above zero = outwards
    K.prism("unlad_blue", side(-0.09), y, y + h)
    for j in range(3): K.prism("unlad_blue", side(0.030 if j % 2 == 0 else 0.010), y + h * j / 3 + 0.012, y + h * (j + 1) / 3 - 0.012, bottom=True)


def signbox(K, F, u, v, image, w=2.2, h=0.68, d=0.16):
    bx(F, "unlad_box", u - w / 2, u + w / 2, v, v + h, 0, d, "bf"); bx(F, "unlad_box", u - w / 2 - 0.004, u + w / 2 + 0.004, v + h - 0.02, v + h + 0.004, d - 0.01, d + 0.01)
    bx(F, "unlad_box", u - w / 2 - 0.004, u + w / 2 + 0.004, v - 0.004, v + 0.02, d - 0.01, d + 0.01); F.quad(image, u - w / 2, u + w / 2, v, v + h, d, UV)


def court_side(K, facing, origin, L, y, seed, first=0.0):
    """Units facing the court: shutters, glazed fronts and plain sign boards under the blue eave. An estimate after the street side."""
    F = Face(K, (origin[0], y, origin[1]), facing); rng = np.random.default_rng(seed); n = max(1, round((L - first) / 3.9)); w = (L - first) / n; K.group = "unlad"
    if first: F.quad("unlad_wall", 0, first, 0, HIGH)
    for i in range(n):
        a, b = first + i * w, first + (i + 1) * w; bx(F, "unlad_wall", a, a + 0.18, 0, 2.45, -0.12, 0.0, "yYb"); bx(F, "unlad_wall", b - 0.18, b, 0, 2.45, -0.12, 0.0, "yYb")
        F.quad("unlad_wall", a, b, 2.45, HIGH); K.poly("unlad_soffit", [F.p(a, 2.45, -0.12), F.p(b, 2.45, -0.12), F.p(b, 2.45, 0), F.p(a, 2.45, 0)], (0, -1, 0))
        if rng.random() < 0.45: F.quad("unlad_shutter", a + 0.18, b - 0.18, 0, 2.45, -0.08); bx(F, "unlad_box", a + 0.18, b - 0.18, 2.2, 2.45, -0.08, 0.10, "b")
        else: shopfront(K, F, a + 0.18, b - 0.18, 2.45, door=(a + 0.2, a + 1.4) if rng.random() < 0.5 else (b - 1.4, b - 0.2), posters=[(a + 1.9 + rng.random() * 0.4, 1.1, 0.5, 0.7)] if rng.random() < 0.6 else ())
        if rng.random() < 0.75: K.group = "unlad_d"; c = ("unlad_white", "unlad_sign", "unlad_grey")[rng.integers(3)]; bx(F, c, (a + b) / 2 - 1.05, (a + b) / 2 + 1.05, 2.68, 3.22, 0, 0.09, "b"); K.group = "unlad"
    return F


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
    # court fronts
    court_side(K, "X", (x1, zw), zw - zn, y, 21, 0.0); court_side(K, "Z", (x1, zn), e0 - x1, y, 22); court_side(K, "x", (e0, zn), ze - zn, y, 23)
    fascia(K, [(e0 - 0.02, ze), (e0 - 0.02, zn + 0.02), (x1 + 0.02, zn + 0.02), (x1 + 0.02, zw)][::-1], h - 0.44, 0.44)
    block(K, [(x1, zw), (x1, zn), (e0, zn), (e0, ze)], y, y + 3.5, 0.16)
    link(K, y); front(K, y)


XL, XM, XR, ZN, ZS, ZW = -140.7, -128.0, -109.0, 160.3, 164.7, 167.6     # link: west end, mural corner, east end, back wall, shop front, front of the western part
BBQ = (-123.0, 184.2, -11.5)                                             # barbecue tent: south-east corner and turn, from g1.jpg
XB = -110.4                                                              # east end of the sign band


def link(K, y):
    K.group = "unlad"; e = y + EAVE; r = e + 0.42; zr = 162.6; zf = 165.95
    # low gable; the western part reaches further out
    slope(K, "unlad_roof", [(XB + 0.8, e, ZN - 0.4), (XL, e, ZN - 0.4), (XL, r, zr), (XB + 0.8, r, zr)])
    slope(K, "unlad_roof", [(XM, e + 0.02, zf), (XB + 0.8, e + 0.02, zf), (XB + 0.8, r, zr), (XM, r, zr)])
    slope(K, "unlad_roof", [(XL, e - 0.05, ZW + 0.55), (XM, e - 0.05, ZW + 0.55), (XM, r, zr), (XL, r, zr)])
    K.poly("unlad_wall", [(XM, e + 0.02, zf), (XM, e - 0.05, ZW + 0.55), (XM, r, zr)], (1, 0, 0))
    wall(K, "unlad_wall", [(XL, ZN), (XB, ZN)], y, e - 0.05, 0.2); beam(K, "unlad_blue", (XL, e - 0.07, ZN - 0.4), (XB, e - 0.07, ZN - 0.4), 0.06, 0.18); block(K, [(XL, ZN), (XB, ZN)], y, y + 3.4, 0.3)
    # raised floor with the striped kerb
    f = y + 0.17; K.poly("unlad_floor", [(XM, f, ZS - 0.1), (XR + 0.5, f, ZS - 0.1), (XR + 0.5, f, 166.1), (XM, f, 166.1)], (0, 1, 0))
    K.poly("unlad_floor", [(XL, f, ZW - 0.1), (XM + 0.3, f, ZW - 0.1), (XM + 0.3, f, 168.6), (XL, f, 168.6)], (0, 1, 0)); col(K, XM, XR + 0.5, y - 0.3, f, ZS, 166.1)
    col(K, XL, XM + 0.3, y - 0.3, f, ZW, 168.6)
    def kerb(a, b, z):
        n = round((b - a) / 0.42)
        for i in range(n):
            x = a + (b - a) * i / n; K.poly("yellow" if i % 2 else "black", [(x, y, z), (x + (b - a) / n, y, z), (x + (b - a) / n, f, z), (x, f, z)], (0, 0, 1))
            K.poly("yellow" if i % 2 else "black", [(x, f + 0.003, z - 0.14), (x + (b - a) / n, f + 0.003, z - 0.14), (x + (b - a) / n, f + 0.003, z), (x, f + 0.003, z)], (0, 1, 0))
    kerb(XM + 0.3, XR + 0.5, 166.1); kerb(XL, XM + 0.3, 168.6); K.poly("unlad_kerb", [(XM + 0.3, y, 166.1), (XM + 0.3, y, 168.6), (XM + 0.3, f, 168.6), (XM + 0.3, f, 166.1)], (1, 0, 0))
    K.poly("unlad_kerb", [(XR + 0.5, y, ZS), (XR + 0.5, y, 166.1), (XR + 0.5, f, 166.1), (XR + 0.5, f, ZS)], (1, 0, 0))
    # shop front: glazing below, wall with a grey band and light boxes above
    top = EAVE - 0.17 - 0.06; F = Face(K, (XM, f, ZS), "Z"); L = XR - XM
    F.quad("unlad_wall", 0, L, 2.34, top); units = [(0.0, 3.4, (1.9, 3.2)), (3.4, 8.2, (3.6, 4.9)), (8.2, 12.8, (8.4, 9.7)), (12.8, 17.4, (15.0, 16.3)), (17.4, L, None)]
    for a, b, dr in units: bx(F, "unlad_wall", a, a + 0.14, 0, 2.34, -0.12, 0.0, "yYb"); shopfront(K, F, a + 0.14, b, 2.34, dr, posters=[(b - 1.5, 1.05, 0.55, 0.78)])
    K.poly("unlad_soffit", [F.p(0, 2.34, -0.1), F.p(L, 2.34, -0.1), F.p(L, 2.34, 0), F.p(0, 2.34, 0)], (0, -1, 0))
    K.poly("unlad_soffit", [(XM, f + top, ZS), (XR + 0.5, f + top, ZS), (XR + 0.5, f + top, zf), (XM, f + top, zf)], (0, -1, 0))
    K.poly("unlad_soffit", [(XL, f + top, ZW), (XM + 0.55, f + top, ZW), (XM + 0.55, f + top, ZW + 0.55), (XL, f + top, ZW + 0.55)], (0, -1, 0))
    G = Face(K, (XL, f, ZW), "Z"); LG = XM - XL; G.quad("unlad_wall", 0, LG, 2.34, top); bx(G, "unlad_wall", LG - 0.9, LG, 0, 2.34, -0.1, 0, "yYbr")
    for a, b, dr in ((0.0, 3.9, (0.3, 1.5)), (3.9, 7.8, (4.1, 5.3)), (7.8, LG - 0.9, (8.0, 9.3))): bx(G, "unlad_wall", a, a + 0.14, 0, 2.34, -0.12, 0, "yYb"); shopfront(K, G, a + 0.14, b, 2.34, dr)
    M = Face(K, (XM, f, ZW), "X"); M.quad("mural_work", 0, ZW - ZS, 0.0, top, 0.0, UV)
    K.group = "unlad_d"; F.quad("unlad_grey", 0.14, 4.6, 2.36, 2.98, 0.006); signbox(K, F, 5.9, 2.44, "box_goodwill"); signbox(K, F, 14.6, 2.44, "box_haircuts")
    signbox(K, F, 10.4, 2.44, "unlad_white"); signbox(K, G, 6.2, 2.44, "box_officially"); signbox(K, G, 1.9, 2.44, "unlad_white")
    for i in range(8):
        u = 1.0 + i * 2.5; beam(K, "unlad_back", F.p(u, top - 0.36, 0.0), F.p(u, top - 0.03, 1.05), 0.05, 0.08)
        c = F.p(u + 1.2, top - 0.12, 0.75); K.cyl("unlad_white", (c[0], c[2]), 0.055, c[1], c[1] + 0.12, 8, caps=False)
        K.poly("bulb", [(c[0] + 0.05 * math.cos(q), c[1] + 0.002, c[2] + 0.05 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 8, False)], (0, -1, 0))
    # blue eave and the sign band above it
    K.group = "unlad"; fascia(K, [(XL, ZW + 0.55), (XM + 0.55, ZW + 0.55), (XM + 0.55, zf), (XR + 0.55, zf), (XR + 0.55, ZS)], e - 0.10)
    s0, s1, b0, b1 = XM + 0.35, XB + 0.35, e + 0.38, e + 1.98; K.box("unlad_sign", s0, s1, b0, b1, zf - 0.10, zf + 0.06, "z")
    K.poly("unlad_back", [(s0, b0, zf - 0.10), (s1, b0, zf - 0.10), (s1, b1, zf - 0.10), (s0, b1, zf - 0.10)], (0, 0, -1)); W = s1 - s0
    K.group = "unlad_d"
    with K.transform(lambda x, yy, z: (x + s0 + 2.05 + (W - 2.05 - 0.35) / 2, yy + (b0 + b1) / 2 - 0.02, z + zf + 0.06)): flared(K, "UNLAD TRADE CENTER", W - 2.05 - 0.35, 1.04, 0.10, "unlad_white", "unlad_white")
    disc(K, "unlad_logo", "unlad_white", (s0 + 1.0, (b0 + b1) / 2, zf + 0.06), 0.58, 0.06, 28)
    for i in range(8): x = s0 + 0.6 + i * (W - 1.2) / 7; beam(K, "unlad_back", (x, b1 - 0.15, zf - 0.10), (x, e + 0.12, zf - 1.25), 0.05, 0.05)
    block(K, [(XL, ZW), (XM, ZW), (XM, ZS), (XR + 0.6, ZS)], y, y + 3.4, 0.2)


def front(K, y):
    """Front building with Embrace Cafe: hip roof as on the satellite view, facades estimated in the style of the shop front."""
    K.group = "unlad"; x0, z0, x1, z1 = U["front"]; e = y + EAVE; H = EAVE - 0.05; o = 0.55; r = e + 1.15; xr, za, zb = -146.3, z0 + 6.6, z1 - 6.3
    c = [(x0 - 0.2, e, z0 - 0.4), (x1 + o, e, z0 - 0.4), (x1 + o, e, z1 + o), (x0 - 0.2, e, z1 + o)]; p, q = (xr, r, za), (xr, r, zb)
    for f in ([c[0], c[1], p], [c[1], c[2], q, p], [c[2], c[3], q], [c[3], c[0], p, q]): slope(K, "unlad_roof", f)
    S, E, N, W = Face(K, (x0, y, z1), "Z"), Face(K, (x1, y, z1), "X"), Face(K, (x1, y, z0), "z"), Face(K, (x0, y, z0), "x"); w, d = x1 - x0, z1 - z0
    N.quad("unlad_wall", 0, w, 0, H); W.quad("unlad_wall", 0, d, 0, H); f = y + 0.17
    S.quad("unlad_wall", 0, w, 2.6, H); E.quad("unlad_wall", 0, d, 2.6, H)
    for F, L, parts in ((S, w, ((0.0, 0.8, None), (0.8, 4.6, (3.2, 4.4)), (4.6, 5.0, None), (5.0, 11.6, (7.6, 8.9)), (11.6, w, None))), (E, d, ((0.0, 0.8, None), (0.8, 7.4, (3.6, 4.8)), (7.4, 9.0, None), (9.0, 13.6, (10.0, 11.2)), (13.6, d, None)))):
        for a, b, dr in parts:
            if dr:
                K.poly("unlad_soffit", [F.p(a, 2.6, -0.12), F.p(b, 2.6, -0.12), F.p(b, 2.6, 0), F.p(a, 2.6, 0)], (0, -1, 0)); shopfront(K, F, a, b, 2.6, dr, -0.12)
                [K.poly("unlad_wall", [F.p(u, 0, -0.12), F.p(u, 0, 0), F.p(u, 2.6, 0), F.p(u, 2.6, -0.12)], (s * F.u[0], 0, s * F.u[1])) for u, s in ((a, 1), (b, -1))]
            else: F.quad("unlad_wall", a, b, 0, 2.6)
    K.poly("unlad_soffit", [(x0 - 0.2, e - 0.06, z1), (x1 + o, e - 0.06, z1), (x1 + o, e - 0.06, z1 + o), (x0 - 0.2, e - 0.06, z1 + o)], (0, -1, 0))
    K.poly("unlad_soffit", [(x1, e - 0.06, z0 - 0.4), (x1 + o, e - 0.06, z0 - 0.4), (x1 + o, e - 0.06, z1), (x1, e - 0.06, z1)], (0, -1, 0))
    fascia(K, [(x0 - 0.2, z1 + o), (x1 + o, z1 + o), (x1 + o, ZW + 0.6)], e - 0.14); fascia(K, [(x0 - 0.2, z0 - 0.4), (x0 - 0.2, z1 + o)], e - 0.14)
    beam(K, "unlad_blue", (x0 - 0.2, e - 0.07, z0 - 0.4), (x1 + o, e - 0.07, z0 - 0.4), 0.06, 0.18)
    K.group = "unlad_d"; signbox(K, S, 8.3, 2.68, "box_embrace", 2.9, 0.62); signbox(K, E, 4.1, 2.68, "box_embrace", 2.9, 0.62)
    for i in range(3):
        u = 3.2 + i * 6.2; bx(W, "unlad_wall", u - 0.7, u + 0.7, 2.24, 2.32, 0, 0.12, "b"); W.quad("unlad_glass", u - 0.6, u + 0.6, 1.2, 2.2, 0.012)
        bx(W, "alu", u - 0.62, u + 0.62, 1.16, 1.21, 0, 0.05, "b"); bx(W, "alu", u - 0.03, u + 0.03, 1.2, 2.2, 0.01, 0.04, "b"); bx(W, "alu", u - 0.62, u + 0.62, 2.19, 2.24, 0, 0.05, "b")
    col(K, x0, x1, y, y + 4, z0, z1)


# ------------------------------------------------------------------ tents
# A tarpaulin lets light through. The browser needs a second face below because it hides back faces; in shot.py that would only darken the tents.
UNDERSIDE = os.path.basename(getattr(sys.modules["__main__"], "__file__", "") or "") != "shot.py"


def tent(K, x0, x1, z0, z1, y, eave=2.35, peak=1.15, long=None, mat="tent_top", skirt="", drop=0.32, legs=None, ceiling=UNDERSIDE, rolled=""):
    """Peaked tarpaulin on a tube frame. `long` = "x" or "z" makes a ridge along that direction with hipped ends; `skirt` lists sides with a blue cloth, `rolled` those where it is rolled up under the edge."""
    cx, cz, a, b = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2; m = min(a, b); e = y + eave; K.group = "unlad_d"
    # grid lines that let the hips run along cell diagonals, so that they stay sharp
    if long:
        L = max(a, b); end = np.linspace(0, m, 5); along = np.unique(np.round(np.concatenate([end - L, np.linspace(m - L, L - m, max(1, round((L - m) / 0.45)) + 1), L - end]), 5)); across = np.linspace(-m, m, 9)
        us, vs = (along, across) if long == "x" else (across, along)
    else: us, vs = np.linspace(-a, a, 9), np.linspace(-b, b, 9)
    nx, nz = len(us) - 1, len(vs) - 1
    def h(u, v):
        k = min(a - abs(u), b - abs(v)) / m if long else min(1 - abs(u) / a, 1 - abs(v) / b)
        k = max(0.0, k); s = peak * (k ** 1.08); p = 2.5
        if long and 0 < k < 0.98: t = (u if long == "x" else v); s -= 0.05 * abs(math.sin(math.pi * (t + 50 * p) / p)) * (1 - abs(2 * k - 1))
        return e + s
    P_ = [[(cx + u, h(u, v), cz + v) for v in vs] for u in us]
    for i in range(nx):
        for j in range(nz):
            q = [P_[i][j], P_[i + 1][j], P_[i + 1][j + 1], P_[i][j + 1]]; w = (us[i] + us[i + 1]) * (vs[j] + vs[j + 1])
            tri = ((q[0], q[1], q[2]), (q[0], q[2], q[3])) if w > 0 else ((q[0], q[1], q[3]), (q[1], q[2], q[3]))
            for t in tri:
                K.poly(mat, t, (0, 1, 0), smooth=False)
                if ceiling: K.poly(mat, [(p[0], p[1] - 0.02, p[2]) for p in t], (0, -1, 0))
    # valance with a slightly wavy hem, both sides
    C = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; N = [(0, -1), (1, 0), (0, 1), (-1, 0)]
    for s, (p, q, n) in enumerate(zip(C, C[1:] + C[:1], N)):
        L = math.dist(p, q); k = max(4, int(L / 0.6)); T = [i / k for i in range(k + 1)]; hem = [e - drop - 0.03 * math.sin(i * 2.4 + s) for i in range(k + 1)]; pt = lambda t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        for i in range(k):
            (ax, az), (bx, bz) = pt(T[i]), pt(T[i + 1]); f = [(ax, e, az), (bx, e, bz), (bx, hem[i + 1], bz), (ax, hem[i], az)]; K.poly(mat, f, (n[0], 0, n[1]))
            if ceiling: K.poly(mat, [(x - n[0] * 0.012, yy, z - n[1] * 0.012) for x, yy, z in f], (-n[0], 0, -n[1]))
        if "nesw"[s] in skirt:
            for sgn, off in ((1, 0.03), (-1, 0.045)):
                K.poly("tent_blue", [(p[0] - n[0] * off, e - drop * 0.7, p[1] - n[1] * off), (q[0] - n[0] * off, e - drop * 0.7, q[1] - n[1] * off),
                        (q[0] - n[0] * off, e - drop - 0.62, q[1] - n[1] * off), (p[0] - n[0] * off, e - drop - 0.62, p[1] - n[1] * off)], (n[0] * sgn, 0, n[1] * sgn))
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
    for a, b in ((120.3, 124.0), (124.0, 127.7), (127.7, 131.3), (131.3, 135.0), (135.0, 138.6), (138.6, 142.3)): tent(K, -98.75, -95.25, a, b, y, 2.45, 1.0)
    tent(K, -102.75, -98.95, 120.2, 123.8, y, 2.45, 1.0); tent(K, -103.55, -98.95, 123.9, 138.3, y, 2.55, 0.75, long="z"); tent(K, -102.75, -98.95, 138.5, 142.3, y, 2.45, 1.0)
    tent(K, -103.45, -95.1, 144.3, 148.7, y, 2.7, 0.55, long="x", mat="tent_peach"); K.poly("tent_top", [(-102.8, y + 2.9, 117.95), (-99.7, y + 2.9, 117.95), (-99.7, y + 2.75, 119.3), (-102.8, y + 2.75, 119.3)], (0, 1, 0))
    for x, z, a, b, h, k in ((-98.5, 152.15, 2.2, 2.43, 2.45, 1.2), (-99.95, 156.05, 1.48, 1.40, 2.3, 0.8)):
        with K.transform(turned(x, z, 26)): tent(K, -a, a, -b, b, y, h, k)
    # front yard; the barbecue tent stands a little turned in g1.jpg, with a steep roof
    tent(K, -132.6, -115.2, 168.95, 174.1, y, 2.6, 1.9, long="x"); tent(K, -122.1, -117.35, 176.2, 181.1, y, 2.3, 1.9, skirt="n", drop=0.24)
    with K.transform(turned(*BBQ)):
        tent(K, -5.6, 0.0, -9.4, 0.0, y, 2.95, 2.7, long="z", skirt="e", rolled="s", drop=0.33, legs=[(x, z) for x in (-5.5, -0.1) for z in (-0.1, -3.1, -6.2, -9.3)])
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
    c = ("mono_white", "mono_blue", "mono_green")[rng.choice(3, p=(0.6, 0.2, 0.2))]; T = turned(x, z, deg); col(K, x - 0.5, x + 0.5, y, y + 0.8, z - 0.5, z + 0.5)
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
    for x, z, d, p, k in ((-131.0, 170.6, 0, 0, 1), (-128.4, 170.7, 0, 0, 1), (-125.7, 170.6, 0, 1, 1), (-122.9, 170.7, 0, 0, 1), (-120.0, 170.6, 0, 1, 1), (-117.2, 170.7, 0, 0, 1),
            (-121.4, 178.0, -6, 1, 1), (-119.45, 177.9, -6, 0, 1), (-117.6, 177.7, -6, 0, 0), (-115.7, 177.4, -6, 1, 1)): stall(K, x, z, d, y, rng, poster=bool(p), rack=bool(k))
    heap(K, -119.45, 177.9, y + 1.015, 1.1, 0.62, 0.42, "tent_blue", 3); heap(K, -122.9, 170.7, y + 1.015, 0.95, 0.55, 0.36, "tarp_green", 8)
    for x, z, d in ((-129.6, 173.0, 4), (-126.9, 172.8, -3), (-124.0, 173.1, 2), (-119.2, 173.0, 0), (-128.3, 177.6, 78), (-126.0, 176.9, 80), (-119.6, 179.8, 6)): table(K, D, x, z, d, y, rng)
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
    """The cream house whose wall closes the yard on the east. Height, red band, windows and paintings from g1.jpg, outline from the satellite view; its street side is an estimate."""
    P1, P2, P3, P4 = (-113.9, 185.5), (-109.8, 179.0), (-109.2, 178.9), (-106.6, 171.2)
    for q in ([P1, P2, (-104.2, 179.0), (-104.2, 185.5)], [P3, P4, (-101.5, 171.2), (-101.5, 178.9)]):
        g = Polygon(q); K.group = "unlad"; K.prism("nb_wall", g, y, y + 3.86); K.prism("nb_band", g.buffer(0.03, join_style=2).difference(g.buffer(-0.16, join_style=2)), y + 3.84, y + 4.30, bottom=True)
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
        a, b = 0.05, 7.05; K.box("sheet_blue", a, b, y, y + 1.0, 0.0, 2.35, "yYz"); K.box("nb_wall", a, b, y + 1.0, y + 2.3, 0.0, 2.27, "yYzZ")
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
    neighbour(K, y); line = [(-106.55, 171.1), (-105.95, 170.0), (-100.0, 160.0), (-95.0, 150.4)]; K.group = "unlad"; wall(K, "nb_wall", line, y, y + 2.45, 0.16)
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
        K.box("shed_wall", -1.05, 1.05, y, y + 2.2, -1.45, 1.45, "yY"); slope(K, "nb_roof", [(-1.25, y + 2.20, 1.6), (1.25, y + 2.20, 1.6), (1.25, y + 2.48, -1.6), (-1.25, y + 2.48, -1.6)])
        K.poly("nb_roof", [(-1.25, y + 2.18, 1.6), (1.25, y + 2.18, 1.6), (1.25, y + 2.46, -1.6), (-1.25, y + 2.46, -1.6)], (0, -1, 0)); K.box("nb_slat", -0.45, 0.40, y, y + 1.95, 1.45, 1.48, "z"); col(K, -1.1, 1.1, y, y + 2.2, -1.5, 1.5)
    K.cyl("unlad_white", (-103.5, 162.3), 0.60, y + 0.02, y + 1.35, 20, 0.60, False); K.cyl("unlad_white", (-103.5, 162.3), 0.60, y + 1.35, y + 1.50, 20, 0.28)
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
    """Furniture of the court: stalls along both sides, tables in the middle, plants and bulbs on strings. Placed by estimate."""
    for i, z in enumerate((121.9, 125.9, 129.7, 133.4, 137.2, 140.7)): stall(K, -95.95, z, -90, y, rng, 1.6, poster=i in (1, 4), rack=False)
    for i, z in enumerate((126.0, 129.8, 133.6, 137.0)): stall(K, -102.95, z, 90, y, rng, 1.6, poster=False, rack=False)
    for x, z, d in ((-100.9, 122.0, 90), (-100.6, 127.8, 88), (-100.7, 131.7, 92), (-100.5, 135.4, 90), (-97.6, 123.9, 92), (-97.7, 131.5, 88), (-97.6, 135.2, 90), (-100.8, 140.4, 90), (-101.3, 146.4, 4), (-97.6, 146.6, -3)):
        table(K, D, x, z, d, y, rng)
    K.group = "unlad_d"
    for a, b, h in (((-103.4, 124.2), (-98.9, 130.6), 2.35), ((-98.9, 130.6), (-103.4, 137.9), 2.35), ((-98.7, 120.6), (-95.4, 127.5), 2.3), ((-95.4, 127.5), (-98.7, 134.8), 2.3),
            ((-98.7, 134.8), (-95.4, 142.0), 2.3), ((-132.3, 169.2), (-124.0, 173.9), 2.4), ((-124.0, 173.9), (-115.5, 169.2), 2.4), ((-123.4, 174.8), (-117.6, 176.4), 2.3)):
        strand(K, a, b, y + h)
    for x, z, k, s in ((-104.0 + 0.45, 143.4, "croton", 0.9), (-95.3, 143.3, "croton", 0.8), (-110.0, 167.3, "bush_green", 0.8), (-127.2, 165.4, "bush_green", 0.7), (-111.1, 165.5, "croton", 0.9),
            (-136.0, 168.2, "croton", 0.8), (-140.0, 183.0, "bush_green", 0.8), (-144.2, 183.2, "croton", 0.9), (-114.2, 167.6, "bush_green", 0.7)):
        f = y + (0.17 if XM < x < XR + 0.5 and ZS < z < 166.1 or XL < x < XM + 0.3 and ZW < z < 168.6 else 0); K.cyl("pot_clay", (x, z), 0.17, f, f + 0.36, 12, 0.23, topmat="soil")
        D.put(k, x, z, x, s, f + 0.32); col(K, x - 0.2, x + 0.2, y, y + 0.8, z - 0.2, z + 0.2)


def strand(K, a, b, h, sag=0.28, n=11):
    """Bulbs on a hanging wire."""
    p = [(a[0] + (b[0] - a[0]) * i / n, h - sag * (1 - (2 * i / n - 1) ** 2), a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
    for q, r in zip(p, p[1:]): K.tube("iron_black", q, r, 0.005, 3)
    for x, yy, z in p[1:-1]: K.cyl("bulb", (x, z), 0.012, yy - 0.10, yy - 0.045, 5, 0.026, False); K.cyl("bulb", (x, z), 0.026, yy - 0.045, yy - 0.01, 5, 0.010, False)


def build(K, D):
    pictures(); y = P.ground(-122.0, 172.0)
    building(K, y); tents(K, D, y); yard(K, D, y)
